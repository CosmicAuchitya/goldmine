"""
Step 4 Refactoring Regression Suite — Canonical Fact Parquet Naming Contract +
Safe Integration of key_sanitizer, fuzzy_entity_matcher, and sentinel_and_outlier_guard.

Verifies:
1. Canonical Fact Parquet locator (`locate_primary_fact_parquet`): prefers
   `bi_ready_fact.parquet`, supports legacy `fact_bi_ready.parquet` when
   `allow_legacy=True`, and strictly rejects `bi_enriched_fact.parquet` across
   common_utils, stage5_bi_synthesizer, semantic_contract, and anti_hallucination_guard.
2. Safe `key_sanitizer.clean_key_series` integration in `templated_dag_runner` and
   `stage1_topology_profiler`: matches `'001045' -> 1045` & `' 1046.0 ' -> 1046`,
   blocks `NaN == NaN` / `'nan'` / `''` false joins, keeps zero Cartesian drift,
   and preserves original leading-zero keys (`'001045'`) verbatim in `bi_ready_fact.parquet`.
3. Guarded `fuzzy_entity_matcher.build_fuzzy_entity_bridge` in `templated_dag_runner`:
   bridges `'Apple Inc.' -> 'Apple'`, `'Microsoft Corp' -> 'Microsoft Corporation'`,
   and `'Google LLC' -> 'Google'` before Layer 2 Coverage Gate without altering raw strings.
4. Non-destructive, P&L-aware `sentinel_and_outlier_guard.audit_sentinel_values`
   in `campaign_unit_economics` & `stage1_topology_profiler`: surfaces `-999`/`999999`
   placeholders without false-flagging or clipping negative `Profit`, negative
   `Quantity`, early negative `dep_delay`, or `price=9999.0`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.campaign_unit_economics import scan_data_hygiene_anomalies
from autonomous_engine.common_utils import (
    ENRICHED_FACT_PARQUET_FILENAME,
    FACT_PARQUET_FILENAME,
    locate_primary_fact_parquet,
)
from autonomous_engine.semantic_contract import _locate_primary_fact_parquet
from autonomous_engine.sentinel_and_outlier_guard import audit_sentinel_values
from autonomous_engine.stage1_topology_profiler import (
    _has_strong_value_overlap,
    profile_raw_directory,
)
from autonomous_engine.stage5_bi_synthesizer import find_primary_fact_table
from autonomous_engine.templated_dag_runner import execute_templated_pipeline


def test_canonical_fact_parquet_locator(tmp_path: Path):
    df_sample = pd.DataFrame({"order_id": ["O1", "O2"], "amount": [100.0, 200.0], "is_late": [0, 1]})

    # 1. Enriched-only directory MUST NOT resolve as primary physical fact
    enriched_only = tmp_path / "enriched_only"
    enriched_only.mkdir()
    df_sample.to_parquet(enriched_only / ENRICHED_FACT_PARQUET_FILENAME, index=False)

    assert locate_primary_fact_parquet(enriched_only) is None
    assert _locate_primary_fact_parquet(enriched_only) is None
    with pytest.raises(FileNotFoundError):
        find_primary_fact_table(enriched_only)
    audit_res = run_anti_hallucination_audit(str(enriched_only))
    assert audit_res["status"] == "FAILED"

    # 2. Legacy alias resolution controlled by allow_legacy flag
    legacy_dir = tmp_path / "legacy_dir"
    legacy_dir.mkdir()
    df_sample.to_parquet(legacy_dir / "fact_bi_ready.parquet", index=False)
    df_sample.to_parquet(legacy_dir / ENRICHED_FACT_PARQUET_FILENAME, index=False)

    assert locate_primary_fact_parquet(legacy_dir, allow_legacy=True) == legacy_dir / "fact_bi_ready.parquet"
    assert locate_primary_fact_parquet(legacy_dir, allow_legacy=False) is None

    # 3. Canonical bi_ready_fact.parquet always wins over legacy and enriched
    canon_dir = tmp_path / "canon_dir"
    canon_dir.mkdir()
    df_sample.to_parquet(canon_dir / "fact_bi_ready.parquet", index=False)
    df_sample.to_parquet(canon_dir / ENRICHED_FACT_PARQUET_FILENAME, index=False)
    df_sample.to_parquet(canon_dir / FACT_PARQUET_FILENAME, index=False)

    resolved = locate_primary_fact_parquet(canon_dir)
    assert resolved == canon_dir / FACT_PARQUET_FILENAME
    assert find_primary_fact_table(canon_dir) == canon_dir / FACT_PARQUET_FILENAME
    assert _locate_primary_fact_parquet(canon_dir) == canon_dir / FACT_PARQUET_FILENAME


def test_templated_dag_key_sanitizer_and_null_safety(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    out_dir = tmp_path / "out"
    cache_dir = tmp_path / "cache"
    raw_dir.mkdir()
    out_dir.mkdir()
    cache_dir.mkdir()

    # Fact table saved as Parquet so string leading zeros and pseudo-null strings reach ETL intact
    pd.DataFrame({
        "order_id": ["ORD-1", "ORD-2", "ORD-3", "ORD-4", "ORD-5"],
        "customer_id": ["001045", " 1046.0 ", "nan", "001047", ""],
        "revenue": [100.0, 200.0, 300.0, 400.0, 500.0],
        "is_churn": [1, 0, 1, 0, 1],
    }).to_parquet(raw_dir / "orders.parquet", index=False)

    pd.DataFrame({
        "customer_id": [1045, 1046, 1047, np.nan],
        "tier": ["Gold", "Silver", "Bronze", "BAD_NULL_MATCH"],
    }).to_csv(raw_dir / "customers.csv", index=False)

    bp_path = tmp_path / "blueprint.json"
    bp_path.write_text(
        json.dumps({
            "project_title": "Key Sanitizer Null Safety Test",
            "fact_table": "orders",
            "target_metric": "is_churn",
            "primary_id_column": "order_id",
        }),
        encoding="utf-8",
    )

    summary = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), str(cache_dir))
    assert summary["status"] == "PASSED"
    assert summary["cartesian_drift"] == 0

    df_fact = pd.read_parquet(out_dir / FACT_PARQUET_FILENAME)
    assert len(df_fact) == 5

    # Original leading-zero keys must remain verbatim in output Parquet
    by_order = df_fact.set_index("order_id")
    assert by_order.loc["ORD-1", "customer_id"] == "001045"
    assert by_order.loc["ORD-1", "tier"] == "Gold"
    assert by_order.loc["ORD-2", "tier"] == "Silver"
    assert by_order.loc["ORD-4", "tier"] == "Bronze"

    # Pseudo-null 'nan' and empty '' MUST NEVER falsely join dim NaN ('BAD_NULL_MATCH')
    assert pd.isna(by_order.loc["ORD-3", "tier"])
    assert pd.isna(by_order.loc["ORD-5", "tier"])

    # Stage 1 normalized value-overlap detection across leading-zero string IDs vs numeric ints
    s_left = pd.Series([f"00{1045 + i}" for i in range(15)])
    s_right = pd.Series([1045 + i for i in range(15)])
    assert _has_strong_value_overlap(s_left, s_right, min_overlap=0.50) is True


def test_templated_dag_fuzzy_entity_bridge(tmp_path: Path):
    raw_dir = tmp_path / "raw_fuzzy"
    out_dir = tmp_path / "out_fuzzy"
    cache_dir = tmp_path / "cache_fuzzy"
    raw_dir.mkdir()
    out_dir.mkdir()
    cache_dir.mkdir()

    pd.DataFrame({
        "po_id": ["PO-1", "PO-2", "PO-3", "PO-4"],
        "vendor_name": ["Apple Inc.", "Microsoft Corp", "Google LLC", "Apple Inc."],
        "amount": [500.0, 600.0, 700.0, 800.0],
        "is_delayed": [1, 0, 1, 0],
    }).to_csv(raw_dir / "purchases.csv", index=False)

    pd.DataFrame({
        "vendor_name": ["Apple", "Microsoft Corporation", "Google"],
        "vendor_sla": ["A", "B", "A"],
    }).to_csv(raw_dir / "vendors.csv", index=False)

    bp_path = tmp_path / "bp_fuzzy.json"
    bp_path.write_text(
        json.dumps({
            "project_title": "Fuzzy Entity Bridge Test",
            "fact_table": "purchases",
            "target_metric": "is_delayed",
            "primary_id_column": "po_id",
        }),
        encoding="utf-8",
    )

    summary = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), str(cache_dir))
    assert summary["status"] == "PASSED"
    assert summary["cartesian_drift"] == 0

    audit_report = json.loads((out_dir / "join_audit_report.json").read_text(encoding="utf-8"))
    vendor_join = [j for j in audit_report["joins"] if j["table"] == "vendors"][0]
    assert vendor_join["status"] == "VERIFIED"
    assert vendor_join["fuzzy_matches_bridged"] >= 3
    assert vendor_join["match_rate_pct"] == 100.0

    df_fact = pd.read_parquet(out_dir / FACT_PARQUET_FILENAME).set_index("po_id")
    assert len(df_fact) == 4
    assert df_fact.loc["PO-1", "vendor_sla"] == "A"
    assert df_fact.loc["PO-2", "vendor_sla"] == "B"
    assert df_fact.loc["PO-3", "vendor_sla"] == "A"
    assert df_fact.loc["PO-4", "vendor_sla"] == "A"
    # Raw fact vendor labels stay untouched
    assert df_fact.loc["PO-1", "vendor_name"] == "Apple Inc."


def test_sentinel_guard_detects_placeholders_without_corrupting_pnl(tmp_path: Path):
    n = 30
    df = pd.DataFrame({
        "order_id": [f"ORD-{i}" for i in range(n)],
        "Profit": [(-999.0 if i == 0 else (-250.0 if i == 1 else 120.0 + i)) for i in range(n)],
        "Quantity": [(-999 if i == 0 else (-4 if i == 1 else 2 + (i % 5))) for i in range(n)],
        "dep_delay": [(-999 if i == 0 else (-12 if i == 1 else 5 + (i % 10))) for i in range(n)],
        "price": [(9999.0 if i == 0 else 150.0 + i) for i in range(n)],
        "customer_age": [(-999 if i in (2, 3) else 25 + (i % 20)) for i in range(n)],
        "lead_time_days": [(999999 if i == 4 else 3 + (i % 7)) for i in range(n)],
    })

    expected_profit_sum = float(df["Profit"].sum())
    expected_qty_sum = int(df["Quantity"].sum())
    expected_delay_sum = int(df["dep_delay"].sum())
    expected_price_sum = float(df["price"].sum())

    findings = audit_sentinel_values(df)
    flagged_cols = {f["column"] for f in findings}
    assert flagged_cols == {"customer_age", "lead_time_days"}

    by_col = {f["column"]: f for f in findings}
    assert by_col["customer_age"]["count"] == 2
    assert -999 in by_col["customer_age"]["sentinel_values"]
    assert by_col["lead_time_days"]["count"] == 1
    assert 999999 in by_col["lead_time_days"]["sentinel_values"]

    # Wire check through Stage 5 Hygiene Radar (non-destructive, bilingual)
    radar = scan_data_hygiene_anomalies(df)
    sentinel_anomalies = [a for a in radar["anomalies"] if a.get("type") == "SENTINEL_PLACEHOLDER_VALUES"]
    assert {a["column"] for a in sentinel_anomalies} == {"customer_age", "lead_time_days"}
    assert all(a.get("detail_en") and a.get("detail_hi") for a in sentinel_anomalies)

    # Confirm zero mutation of signed/monetary columns
    assert float(df["Profit"].sum()) == expected_profit_sum
    assert int(df["Quantity"].sum()) == expected_qty_sum
    assert int(df["dep_delay"].sum()) == expected_delay_sum
    assert float(df["price"].sum()) == expected_price_sum

    # Wire check through Stage 1 Topology Profiler
    raw_dir = tmp_path / "raw_sentinel"
    raw_dir.mkdir()
    df.to_csv(raw_dir / "operations.csv", index=False)
    top = profile_raw_directory(str(raw_dir), str(tmp_path / "schema_topology.json"))

    assert {w["column"] for w in top["sentinel_warnings"]} == {"customer_age", "lead_time_days"}
    assert {w["column"] for w in top["tables"]["operations"]["sentinel_warnings"]} == {"customer_age", "lead_time_days"}
