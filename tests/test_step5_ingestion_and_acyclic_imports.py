"""
Step 5 Refactoring Regression Suite — Ingestion Unification (K-04) & Circular Import Removal (K-05).

Verifies:
1. AST Acyclicity Gate across ingestion modules (`accounting_cleaners.py`,
   `robust_excel_scanner.py`, `tally_pdf_ingestion.py`, `excel_multisheet_cleaner.py`,
   `intelligent_date_normalizer.py`, `robust_csv_sniffer.py`): ZERO cycles and zero
   internal dependencies in `accounting_cleaners.py`, plus full backward compatibility.
2. `excel_multisheet_cleaner` wired into Stage 1 (`stage1_topology_profiler.py`):
   homogeneous multi-tab Excel workbooks (`Jan` + `Feb` + `Summary`) merge into ONE
   clean CSV with standardized headers, stripped banners/subtotals, exact monetary sum,
   and 0 Cartesian drift through Stage 4 (`execute_templated_pipeline`).
3. Relational multi-tab Excel workbooks (`Orders` + `Customers` with <70% overlap) still
   unpack separately into relational tables with join hints intact.
4. `intelligent_date_normalizer` wired into Stage 4 (`templated_dag_runner.py`):
   normalizes numeric Excel 5-digit serial dates (`45413 -> 2024-05-01`), mixed UK/ISO
   strings, and US MM/DD/YYYY timestamps (preserving `HH:MM:SS`) without corrupting
   monetary numeric columns carrying identical integer magnitudes.
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path
from typing import Dict, Set

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.robust_excel_scanner import (
    clean_accounting_series,
    smart_read_tabular,
    strip_accounting_summary_rows,
)
from autonomous_engine.stage1_topology_profiler import profile_raw_directory
from autonomous_engine.templated_dag_runner import (
    execute_templated_pipeline,
    load_entity_dataframe,
)


def _extract_engine_imports(py_path: Path) -> Set[str]:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    deps: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = str(alias.name or "")
                if name.startswith("autonomous_engine."):
                    deps.add(name.split(".", 1)[1].split(".", 1)[0])
                elif "." not in name:
                    deps.add(name)
        elif isinstance(node, ast.ImportFrom):
            mod = str(node.module or "")
            if mod.startswith("autonomous_engine."):
                deps.add(mod.split(".", 1)[1].split(".", 1)[0])
            elif mod:
                deps.add(mod.split(".", 1)[0])
            elif node.level > 0:
                for alias in node.names:
                    deps.add(str(alias.name or "").split(".", 1)[0])
    return deps


def test_ingestion_modules_have_zero_circular_imports():
    eng_dir = ROOT / "autonomous_engine"
    modules = {
        "accounting_cleaners",
        "robust_excel_scanner",
        "tally_pdf_ingestion",
        "excel_multisheet_cleaner",
        "intelligent_date_normalizer",
        "robust_csv_sniffer",
    }

    all_engine_stems = {p.stem for p in eng_dir.glob("*.py") if p.stem != "__init__"}
    assert "accounting_cleaners" in all_engine_stems

    # Zero internal autonomous_engine dependencies in leaf module
    leaf_imports = _extract_engine_imports(eng_dir / "accounting_cleaners.py")
    assert (leaf_imports & all_engine_stems) == set(), f"Leaf accounting_cleaners must have 0 internal deps, found {leaf_imports & all_engine_stems}"

    # Breakage check: tally_pdf_ingestion must NOT import robust_excel_scanner
    pdf_imports = _extract_engine_imports(eng_dir / "tally_pdf_ingestion.py") & all_engine_stems
    assert "robust_excel_scanner" not in pdf_imports, f"Cycle hazard: tally_pdf_ingestion still imports robust_excel_scanner ({pdf_imports})"

    # Directed graph over ingestion subsystem MUST be strictly acyclic (DAG)
    graph: Dict[str, Set[str]] = {
        m: (_extract_engine_imports(eng_dir / f"{m}.py") & modules) - {m}
        for m in modules
    }

    state: Dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done

    def _has_cycle(node: str) -> bool:
        st = state.get(node, 0)
        if st == 1:
            return True
        if st == 2:
            return False
        state[node] = 1
        for nxt in graph.get(node, ()):
            if _has_cycle(nxt):
                return True
        state[node] = 2
        return False

    for m in modules:
        assert not _has_cycle(m), f"Circular import cycle detected in ingestion graph: {graph}"

    # Verify backward-compatible re-exports on robust_excel_scanner
    s_clean = clean_accounting_series(pd.Series(["₹ 1,200.00", "(300.00)", "500 Dr"]))
    assert list(s_clean) == [1200.0, -300.0, 500.0]
    assert callable(strip_accounting_summary_rows)
    assert callable(smart_read_tabular)


def test_stage1_homogeneous_multisheet_excel_merges_via_cleaner(tmp_path: Path):
    raw_dir = tmp_path / "raw_ms"
    out_dir = tmp_path / "out_ms"
    cache_dir = tmp_path / "cache_ms"
    raw_dir.mkdir()
    out_dir.mkdir()
    cache_dir.mkdir()

    xlsx_path = raw_dir / "sales_q1.xlsx"
    jan_rows = [
        ["ACME DISTRIBUTORS — Q1 LEDGER", None, None, None],
        ["Region: West", None, None, None],
        ["Inv Dt", "Cust Nm", "Qty", "Amt."],
        ["01/01/2025", "Alpha Store", 10, "₹ 1,200"],
        ["05/01/2025", "Beta Mart", 5, "₹ 800"],
        ["09/01/2025", "Gamma Traders", 4, "₹ 500"],
        ["Grand Total", None, 19, "₹ 2,500"],
    ]
    feb_rows = [
        ["ACME DISTRIBUTORS — FEB LEDGER", None, None, None],
        ["Region: West", None, None, None],
        ["Inv Dt", "Cust Nm", "Qty", "Amt."],
        ["02/02/2025", "Delta Corp", 8, "₹ 1,500"],
        ["10/02/2025", "Alpha Store", 6, "₹ 900"],
        ["14/02/2025", "Epsilon Shop", 3, "₹ 600"],
        ["Sub Total", None, 17, "₹ 3,000"],
    ]
    summary_rows = [
        ["Month", "Total Sales"],
        ["Jan", 2500],
        ["Feb", 3000],
    ]

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        pd.DataFrame(jan_rows).to_excel(writer, sheet_name="Jan", index=False, header=False)
        pd.DataFrame(feb_rows).to_excel(writer, sheet_name="Feb", index=False, header=False)
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Summary", index=False, header=False)

    topo = profile_raw_directory(str(raw_dir))
    merged_csv = raw_dir / "sales_q1__merged_sheets.csv"
    assert merged_csv.exists(), f"Expected merged CSV, got files: {[p.name for p in raw_dir.iterdir()]}"
    assert list(topo["tables"].keys()) == ["sales_q1__merged_sheets"]

    t_meta = topo["tables"]["sales_q1__merged_sheets"]
    assert t_meta["estimated_rows"] == 6
    for expected_col in ("invoice_date", "customer_name", "quantity", "amount", "_source_sheet"):
        assert expected_col in t_meta["columns"]

    bp_path = tmp_path / "bp_ms.json"
    bp_path.write_text(
        json.dumps({
            "project_title": "Homogeneous Multi-Sheet Test",
            "fact_table": "sales_q1__merged_sheets",
            "target_metric": "amount",
            "primary_id_column": "fact_surrogate_id",
        }),
        encoding="utf-8",
    )

    summary = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), str(cache_dir))
    assert summary["status"] == "PASSED"
    assert summary["cartesian_drift"] == 0

    df_fact = pd.read_parquet(out_dir / "bi_ready_fact.parquet")
    assert len(df_fact) == 6
    assert set(df_fact["_source_sheet"].unique()) == {"Jan", "Feb"}
    # Exact sum: (1200+800+500) + (1500+900+600) = 5500 (Grand Total & Sub Total rows stripped)
    assert abs(float(df_fact["amount"].sum()) - 5500.0) < 0.01


def test_stage1_relational_multisheet_excel_still_unpacks_separately(tmp_path: Path):
    raw_dir = tmp_path / "raw_rel"
    raw_dir.mkdir()

    xlsx_path = raw_dir / "erp.xlsx"
    df_orders = pd.DataFrame({
        "order_id": ["ORD-1", "ORD-2", "ORD-3", "ORD-4"],
        "customer_id": ["C-1", "C-2", "C-1", "C-3"],
        "amount": [1200.0, 800.0, 950.0, 400.0],
        "is_rto": [0, 1, 0, 1],
    })
    df_customers = pd.DataFrame({
        "customer_id": ["C-1", "C-2", "C-3"],
        "segment": ["Enterprise", "SMB", "Retail"],
        "city": ["Mumbai", "Delhi", "Pune"],
    })

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        df_orders.to_excel(writer, sheet_name="Orders", index=False)
        df_customers.to_excel(writer, sheet_name="Customers", index=False)

    topo = profile_raw_directory(str(raw_dir))
    tables = topo["tables"]
    assert "erp__Orders" in tables
    assert "erp__Customers" in tables
    assert "erp__merged_sheets" not in tables

    hints = topo.get("relational_hints", [])
    assert any(
        {h["source_table"], h["target_table"]} == {"erp__Orders", "erp__Customers"}
        and h["source_key"] == "customer_id"
        for h in hints
    )


def test_templated_dag_normalizes_excel_serial_dates_and_mixed_dates_via_shared_normalizer(tmp_path: Path):
    raw_dir = tmp_path / "raw_dates"
    out_dir = tmp_path / "out_dates"
    cache_dir = tmp_path / "cache_dates"
    raw_dir.mkdir()
    out_dir.mkdir()
    cache_dir.mkdir()

    csv_path = raw_dir / "shipments.csv"
    pd.DataFrame({
        "shipment_id": ["SHP-1", "SHP-2", "SHP-3", "SHP-4", "SHP-5"],
        "order_date": [45413, 45414, 45415, 45416, 45417],
        "dispatch_date": ["15/05/2024", "02/05/2024", "2024-05-03", "20/05/2024", "04/05/2024"],
        "invoice_ts": ["12/1/2024 9:15", "12/15/2024 14:30", "12/2/2024 10:00", "12/18/2024 11:45", "12/3/2024 8:00"],
        "revenue": [45413, 45414, 45415, 45416, 45417],
        "is_late": [0, 1, 0, 1, 0],
    }).to_csv(csv_path, index=False)

    df_loaded = load_entity_dataframe(csv_path)
    assert df_loaded["order_date"].tolist() == [
        "2024-05-01", "2024-05-02", "2024-05-03", "2024-05-04", "2024-05-05"
    ]
    assert df_loaded["dispatch_date"].tolist() == [
        "2024-05-15", "2024-05-02", "2024-05-03", "2024-05-20", "2024-05-04"
    ]
    assert df_loaded["invoice_ts"].tolist() == [
        "2024-12-01 09:15:00",
        "2024-12-15 14:30:00",
        "2024-12-02 10:00:00",
        "2024-12-18 11:45:00",
        "2024-12-03 08:00:00",
    ]
    # Revenue carrying identical numeric range must remain numeric!
    assert pd.api.types.is_numeric_dtype(df_loaded["revenue"])
    assert int(df_loaded["revenue"].sum()) == 227075

    bp_path = tmp_path / "bp_dates.json"
    bp_path.write_text(
        json.dumps({
            "project_title": "Mixed & Serial Date Normalizer Test",
            "fact_table": "shipments",
            "target_metric": "is_late",
            "primary_id_column": "shipment_id",
        }),
        encoding="utf-8",
    )
    summary = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), str(cache_dir))
    assert summary["status"] == "PASSED"
    assert summary["cartesian_drift"] == 0

    df_fact = pd.read_parquet(out_dir / "bi_ready_fact.parquet")
    assert len(df_fact) == 5
    assert df_fact["order_date"].tolist() == [
        "2024-05-01", "2024-05-02", "2024-05-03", "2024-05-04", "2024-05-05"
    ]
    assert pd.api.types.is_numeric_dtype(df_fact["revenue"])
    assert int(df_fact["revenue"].sum()) == 227075
