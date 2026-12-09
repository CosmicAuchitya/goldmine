"""
Step 3 Refactoring Regression Suite — Stage 5 Decoupling & Ordered Execution Manifest.

Verifies:
1. Full 15-step execution manifest (`stage5_execution_manifest.json`) in strict
   topological dependency order (`canonical_evidence_graph` -> V10/V12 ->
   `executive_dossier_assembly` -> `actionable_priority_worklist` ->
   `plain_business_summary` -> 4 radars), stamped with authoritative `run_id`.
2. Fault Isolation #1: Crashing `universal_business_strategist` (V10) does NOT
   silence `profit_loss_human_mind` (V12), `executive_dossier_assembly`,
   `actionable_priority_worklist`, `plain_business_summary`, or the 4 radars.
3. Fault Isolation #2: Crashing `actionable_priority_worklist` does NOT silence
   `canonical_evidence_graph`, V10, V12, `plain_business_summary`, or the 4 radars.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.stage5_bi_synthesizer import synthesize_deliverables


def _make_lending_df(n: int = 80) -> pd.DataFrame:
    rows = []
    for i in range(n):
        seg = "Enterprise" if i % 4 == 0 else "SMB"
        rows.append({
            "loan_id": f"LN-{1000 + i}",
            "segment": seg,
            "loan_amount_usd": 12000.0 + (i % 6) * 1500.0,
            "default": 1 if (seg == "Enterprise" and i % 8 == 0) or i % 10 == 0 else 0,
        })
    return pd.DataFrame(rows)


def _stage_stage4_outputs(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = _make_lending_df(80)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp = {
        "project_title": "Lending Decoupling Check",
        "fact_table": "loans",
        "target_metric": "default",
        "primary_id_column": "loan_id",
    }
    (out_dir / "execution_blueprint.json").write_text(json.dumps(bp, indent=2), encoding="utf-8")


def test_step3_stage5_topological_order_and_manifest_end_to_end(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    out_dir = tmp_path / "out"
    cache_dir = tmp_path / "cache"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()

    _make_lending_df(80).to_csv(raw_dir / "loans.csv", index=False)
    ok = run_master_pipeline(
        data_dir=str(raw_dir),
        output_dir=str(out_dir),
        cache_dir=str(cache_dir),
        mode="dag",
    )
    assert ok is True

    man_path = out_dir / "stage5_execution_manifest.json"
    assert man_path.exists()
    man = json.loads(man_path.read_text(encoding="utf-8"))
    assert man.get("run_id")
    assert man["total_steps"] == 15
    assert man["succeeded_count"] == 15
    assert man["failed_count"] == 0
    assert man["skipped_count"] == 0

    step_names = [s["step"] for s in man["steps"]]
    assert step_names.index("temporal_trends") < step_names.index("canonical_evidence_graph")
    assert step_names.index("canonical_evidence_graph") < step_names.index("universal_business_strategist")
    assert step_names.index("canonical_evidence_graph") < step_names.index("profit_loss_human_mind")
    assert step_names.index("universal_business_strategist") < step_names.index("executive_dossier_assembly")
    assert step_names.index("profit_loss_human_mind") < step_names.index("executive_dossier_assembly")
    assert step_names.index("actionable_priority_worklist") < step_names.index("plain_business_summary")

    dossier_txt = (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8")
    ceg_obj = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    v10_obj = json.loads((out_dir / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
    pl_obj = json.loads((out_dir / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    assert "Executive Summary & Capital Friction Audit" in dossier_txt
    if ceg_obj.get("causal_narrative_md_en"):
        assert ceg_obj["causal_narrative_md_en"] in dossier_txt
    if v10_obj.get("strategy_markdown_en"):
        assert v10_obj["strategy_markdown_en"] in dossier_txt
    if pl_obj.get("markdown_en"):
        assert pl_obj["markdown_en"] in dossier_txt
    assert "No-BS" in dossier_txt or "Top-10%" in dossier_txt

    audit = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"))
    assert audit["hallucination_rate_percent"] == 0.0
    assert audit["physics_invariant_violations"] == []


def test_step3_v10_crash_does_not_kill_v12_dossier_or_radars(tmp_path: Path):
    out_dir = tmp_path / "out_v10_fail"
    _stage_stage4_outputs(out_dir)

    with patch(
        "autonomous_engine.universal_business_strategist.build_and_persist_universal_strategy",
        side_effect=RuntimeError("simulated V10 failure"),
    ):
        synthesize_deliverables(str(out_dir))

    man = json.loads((out_dir / "stage5_execution_manifest.json").read_text(encoding="utf-8"))
    by_step = {s["step"]: s for s in man["steps"]}

    assert by_step["universal_business_strategist"]["status"] == "FAILED"
    assert "simulated V10 failure" in str(by_step["universal_business_strategist"]["error"])

    # Flat peer steps MUST all succeed independently!
    for must_ok in (
        "canonical_evidence_graph",
        "profit_loss_human_mind",
        "executive_dossier_assembly",
        "actionable_priority_worklist",
        "plain_business_summary",
        "growth_inventory_engine",
        "category_intelligence_engine",
        "proactive_anomaly_radar",
        "cashflow_udhaar_engine",
    ):
        assert by_step[must_ok]["status"] == "SUCCESS"

    assert (out_dir / "profit_loss_human_mind.json").exists()
    assert (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").exists()
    assert (out_dir / "actionable_priority_worklist.csv").exists()
    assert (out_dir / "PLAIN_BUSINESS_SUMMARY.md").exists()


def test_step3_worklist_crash_does_not_kill_ceg_v10_v12_or_radars(tmp_path: Path):
    out_dir = tmp_path / "out_wl_fail"
    _stage_stage4_outputs(out_dir)

    with patch(
        "autonomous_engine.business_action_exporter.generate_actionable_priority_worklist",
        side_effect=RuntimeError("simulated worklist failure"),
    ):
        synthesize_deliverables(str(out_dir))

    man = json.loads((out_dir / "stage5_execution_manifest.json").read_text(encoding="utf-8"))
    by_step = {s["step"]: s for s in man["steps"]}

    assert by_step["actionable_priority_worklist"]["status"] == "FAILED"
    assert "simulated worklist failure" in str(by_step["actionable_priority_worklist"]["error"])

    for must_ok in (
        "canonical_evidence_graph",
        "universal_business_strategist",
        "profit_loss_human_mind",
        "executive_dossier_assembly",
        "plain_business_summary",
        "growth_inventory_engine",
        "category_intelligence_engine",
        "proactive_anomaly_radar",
        "cashflow_udhaar_engine",
    ):
        assert by_step[must_ok]["status"] == "SUCCESS"

    assert (out_dir / "canonical_evidence_graph.json").exists()
    assert (out_dir / "universal_strategy_playbook.json").exists()
    assert (out_dir / "profit_loss_human_mind.json").exists()
    assert (out_dir / "PLAIN_BUSINESS_SUMMARY.md").exists()
