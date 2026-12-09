"""
Step 2 Refactoring Regression Suite — Stage 1 -> Stage 2 -> Stage 3 Alignment.

Verifies:
1. Monetary truth alignment via shared `is_valid_monetary_column` (categorical
   `loan='yes'/'no'`, `speed_limit`, `credit_score`, `payment_method` never
   trigger fabricated `($)` DAX measures; verified `loan_amount_usd` does).
2. Pass-1 target selection: `signals.csv` (`region` + binary `signal_x`) selects
   `signal_x` on Pass 1 with zero Self-Healing rollbacks in `run_master_pipeline`.
3. Standalone `'y'` (Bank Telemarketing) is preserved while spatial `(x, y, z)`
   (Diamonds) still selects `cut`.
4. Dynamic Stage 1 -> Stage 2 `cardinality_defense_plan` populates real `1:N`
   hazards and concrete `join_edges` (no static boilerplate).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.stage1_topology_profiler import profile_raw_directory
from autonomous_engine.stage2_ai_blueprint import (
    build_deterministic_blueprint_from_topology,
    validate_and_sanitize_blueprint,
)
from autonomous_engine.stage3_ai_code_generator import generate_dynamic_etl_script


def test_stage2_monetary_truth_alignment_and_llm_sanitization(tmp_path: Path):
    raw_non_mon = tmp_path / "non_mon"
    raw_non_mon.mkdir()
    pd.DataFrame({
        "ride_id": [f"R-{i}" for i in range(40)],
        "speed_limit": [50, 60, 70, 80] * 10,
        "credit_score": [680, 720, 740, 710] * 10,
        "payment_method": ["Card", "Cash"] * 20,
        "loan": ["yes", "no"] * 20,
        "accident_severity": ["Minor", "Severe"] * 20,
    }).to_csv(raw_non_mon / "incidents.csv", index=False)

    top_non_mon = profile_raw_directory(str(raw_non_mon))
    assert "loan" in top_non_mon["tables"]["incidents"]["binary_candidate_columns"]
    assert "loan" not in top_non_mon["tables"]["incidents"]["numeric_columns"]

    bp_non_mon = build_deterministic_blueprint_from_topology(top_non_mon)
    dax_non_mon = bp_non_mon["bi_deliverables"]["dax_measures"]
    assert "System Reliability %" in dax_non_mon
    assert all("($)" not in m for m in dax_non_mon)

    # Adversarial / hallucinating LLM response injecting ($) and penalty_cost on non-monetary schema
    llm_hallucinated = {
        "fact_table": "incidents",
        "target_metric": "accident_severity",
        "primary_id_column": "ride_id",
        "forensic_enrichment_columns": ["friction_penalty_cost ($10000.0)"],
        "bi_deliverables": {
            "fact_table": "bi_ready_fact.parquet",
            "dimension_tables": [],
            "dax_measures": ["Total Volume", "Financial Exposure ($)", "Target Events Count"],
        },
    }
    sanitized = validate_and_sanitize_blueprint(llm_hallucinated, top_non_mon)
    assert all("($)" not in str(m) for m in sanitized["bi_deliverables"]["dax_measures"])
    assert all("$" not in str(e) for e in sanitized["forensic_enrichment_columns"])

    # Real monetary schema
    top_mon = {
        "dataset_name": "lending",
        "tables": {
            "loans": {
                "table_name": "loans",
                "estimated_rows": 500,
                "columns": ["loan_id", "loan_amount_usd", "default"],
                "numeric_columns": ["loan_amount_usd", "default"],
                "strictly_unique_primary_keys": ["loan_id"],
                "recommended_primary_key": "loan_id",
            }
        },
    }
    bp_mon = build_deterministic_blueprint_from_topology(top_mon)
    assert "Total Operational Loss ($)" in bp_mon["bi_deliverables"]["dax_measures"]


def test_stage2_pass1_binary_target_and_y_vs_spatial_guard(tmp_path: Path):
    # 1. Ambiguous signals.csv picks binary signal_x on Pass 1 (not region) -> zero self-healing rollbacks!
    raw_sig = tmp_path / "raw_sig"
    out_sig = tmp_path / "out_sig"
    cache_sig = tmp_path / "cache_sig"
    raw_sig.mkdir(); out_sig.mkdir(); cache_sig.mkdir()

    pd.DataFrame({
        "record_id": [f"REC-{i}" for i in range(60)],
        "region": ["North", "South", "East", "West"] * 15,
        "signal_x": [1 if i % 5 == 0 else 0 for i in range(60)],
        "metric_val": [100.0 + i for i in range(60)],
    }).to_csv(raw_sig / "signals.csv", index=False)

    top_sig = profile_raw_directory(str(raw_sig))
    bp_sig = build_deterministic_blueprint_from_topology(top_sig)
    assert bp_sig["target_metric"] == "signal_x"

    ok = run_master_pipeline(
        data_dir=str(raw_sig),
        output_dir=str(out_sig),
        cache_dir=str(cache_sig),
        mode="dag",
    )
    assert ok is True
    sh = json.loads((out_sig / "self_healing_report.json").read_text(encoding="utf-8"))
    assert not sh["logical_structural_audit"]["healing_actions"]

    # 2. Standalone 'y' (Bank Telemarketing) preserved when no spatial x/y/z
    bank_top = {
        "dataset_name": "bank",
        "tables": {
            "bank_marketing": {
                "table_name": "bank_marketing",
                "estimated_rows": 1000,
                "columns": ["age", "job", "marital", "education", "balance", "y"],
                "binary_candidate_columns": ["y"],
                "recommended_primary_key": "fact_surrogate_id",
            }
        },
    }
    assert build_deterministic_blueprint_from_topology(bank_top)["target_metric"] == "y"

    # 3. Spatial diamonds (x, y, z) skips geometric y and selects cut
    diamonds_top = {
        "dataset_name": "diamonds",
        "tables": {
            "diamonds": {
                "table_name": "diamonds",
                "estimated_rows": 1000,
                "columns": ["carat", "cut", "color", "clarity", "depth", "table", "price", "x", "y", "z"],
                "recommended_primary_key": "fact_surrogate_id",
            }
        },
    }
    assert build_deterministic_blueprint_from_topology(diamonds_top)["target_metric"] == "cut"


def test_stage1_to_stage2_to_stage3_dynamic_relational_plan(tmp_path: Path):
    raw_rel = tmp_path / "raw_rel"
    raw_rel.mkdir()

    pd.DataFrame({
        "order_id": [f"ORD-{i}" for i in range(1, 51)],
        "order_status": ["Canceled" if i % 5 == 0 else "Delivered" for i in range(1, 51)],
        "order_amount_usd": [150.0 + i for i in range(1, 51)],
    }).to_csv(raw_rel / "orders.csv", index=False)

    # Multiple items per order_id creates 1:N hazard against orders
    items = []
    for i in range(1, 51):
        for j in range(1, 4):
            items.append({
                "item_id": f"ITM-{i}-{j}",
                "order_id": f"ORD-{i}",
                "sku": f"SKU-{j}",
            })
    pd.DataFrame(items).to_csv(raw_rel / "order_items.csv", index=False)

    top_path = tmp_path / "schema_topology.json"
    bp_path = tmp_path / "execution_blueprint.json"
    etl_path = tmp_path / "dynamic_etl_runner.py"

    topology = profile_raw_directory(str(raw_rel), str(top_path))
    assert topology["relational_hints"]
    assert topology["cardinality_hazards"]

    bp = build_deterministic_blueprint_from_topology(topology)
    bp_path.write_text(json.dumps(bp, indent=2), encoding="utf-8")

    cdp = bp["cardinality_defense_plan"]
    assert cdp["join_edges"]
    assert cdp["detected_hazards"]
    assert "order_id" in cdp["dimension_aggregation_strategies"]
    assert "order_id" in cdp["relational_join_sequence"]

    # Stage 3 forwards relational hints & hazards without polluting DATASET TOPOLOGY SUMMARY table map
    mock_pacer = MagicMock()
    mock_pacer.generate_content.return_value = "```python\nprint('ok')\n```"
    with patch("autonomous_engine.stage3_ai_code_generator.PacedGeminiClient", return_value=mock_pacer):
        generate_dynamic_etl_script(
            blueprint_json_path=str(bp_path),
            output_script_path=str(etl_path),
            topology_json_path=str(top_path),
            data_dir=str(raw_rel),
            output_dir=str(tmp_path / "out"),
            cache_dir=str(tmp_path / "cache"),
        )
    sent_prompt = mock_pacer.generate_content.call_args.kwargs["contents"]
    assert "RELATIONAL HINTS & CARDINALITY HAZARDS:" in sent_prompt
    assert "MULTIPLICITY HAZARD" in sent_prompt
