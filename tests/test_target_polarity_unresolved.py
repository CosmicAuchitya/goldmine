"""
Phase 1A Regression Suite: 3-State Target Polarity Intelligence
  - POSITIVE_CONVERSION -> direction='maximize'
  - ADVERSE_FAILURE     -> direction='minimize'
  - UNRESOLVED          -> halts prescriptive recommendations, no maximize/minimize,
                          requests human confirmation, flagged UNRESOLVED in audit.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.business_action_exporter import generate_plain_business_summary
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.profit_loss_human_mind import (
    build_and_persist_human_profit_loss_mind,
    verify_profit_loss_grounding,
)
from autonomous_engine.stage6_semantic_viz_synthesizer import generate_semantic_metrics_manifest
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost, resolve_target_polarity
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    verify_strategy_grounding,
)


def test_3state_polarity_known_positive_adverse_and_unknown_targets():
    # Positive conversions
    assert resolve_target_polarity("Response", "Response == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("Revenue", "Revenue == True (Purchase / Conversion)") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("y", "y == yes") == "POSITIVE_CONVERSION"

    # Explicit adverse failures
    assert resolve_target_polarity("Churn", "Churn == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Default", "Default == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Cancellation", "Cancellation == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("is_canceled", "is_canceled == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Profit", "Profit < 0 (Money-Losing / Negative Profit Orders)") == "ADVERSE_FAILURE"

    # Unknown / ambiguous targets MUST resolve to UNRESOLVED (never silently default to ADVERSE_FAILURE)
    for ambig_col in ("flag_x", "label", "target_bin", "class_code", "status_bit", "outcome", ""):
        assert resolve_target_polarity(ambig_col, f"{ambig_col} == 1") == "UNRESOLVED", (
            f"Ambiguous target '{ambig_col}' wrongly resolved instead of UNRESOLVED!"
        )

    # Human explicit override resolves ambiguity deterministically
    assert resolve_target_polarity("flag_x", "flag_x == 1", explicit_polarity="POSITIVE_CONVERSION") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("flag_x", "flag_x == 1", explicit_polarity="ADVERSE_FAILURE") == "ADVERSE_FAILURE"


def test_unresolved_polarity_halts_prescriptive_advice_and_audits_cleanly(tmp_path: Path):
    rng = np.random.RandomState(2026)
    n = 120
    seg = rng.choice(["Alpha", "Beta", "Gamma"], size=n)
    amt = np.round(rng.uniform(100.0, 500.0, size=n), 2)
    flag_x = np.where(seg == "Alpha", (rng.rand(n) < 0.70), (rng.rand(n) < 0.15)).astype(int)
    df = pd.DataFrame({
        "record_id": np.arange(1, n + 1),
        "segment": seg,
        "order_amount_usd": amt,
        "flag_x": flag_x,
    })

    out_dir = tmp_path / "unresolved_out"
    out_dir.mkdir(parents=True, exist_ok=True)
    bp = {
        "fact_table": "ambig_orders",
        "primary_id_column": "record_id",
        "target_override": "flag_x",
        "target_metric": "flag_x",
        "region_profile": "US",
    }
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps(bp), encoding="utf-8")
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)

    canon = resolve_canonical_target_and_cost(df, blueprint=bp)
    assert canon["target_col"] == "flag_x"
    assert canon["target_polarity"] == "UNRESOLVED"
    assert canon["polarity_requires_human_confirmation"] is True

    # 1. Manifest MUST NOT mark maximize or minimize when UNRESOLVED
    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir,
        df_fact=df,
        target_col="flag_x",
        cost_col=canon["cost_col"],
        prim_dim="segment",
        sec_dim=None,
        canonical=canon,
        blueprint=bp,
    )
    assert mf["target_outcome"]["target_polarity"] == "UNRESOLVED"
    assert mf["target_outcome"]["requires_human_confirmation"] is True
    assert mf["governance"]["requires_human_confirmation"] is True
    by_id = {m["id"]: m for m in mf["certified_metrics"]}
    for check_id in ("m_target_events", "m_adverse_rate", "m_system_reliability", "m_adverse_capital_drag"):
        assert by_id[check_id]["direction"] == "unresolved", f"{check_id} leaked direction {by_id[check_id]['direction']}"

    # 2. CEG + Strategist + P&L Mind + Plain Summary MUST halt prescriptive recommendations
    ceg = build_and_persist_canonical_evidence_graph(
        df, canon["binary_target"], out_dir=out_dir, target_col="flag_x",
        cost_col=canon["cost_col"], unit_symbol=canon["unit_symbol"], blueprint=bp, target_polarity=canon["target_polarity"],
    )
    assert ceg["dataset_scope"]["target_polarity"] == "UNRESOLVED"
    assert ceg["dataset_scope"]["polarity_requires_human_confirmation"] is True

    strat = build_and_persist_universal_strategy(ceg, out_dir=out_dir, blueprint=bp, use_llm=False)
    assert strat["polarity_status"] == "UNRESOLVED"
    assert strat["requires_human_confirmation"] is True
    assert strat["execution_roadmap"] == []
    ok_s, viols_s = verify_strategy_grounding(strat, ceg)
    assert ok_s, f"UNRESOLVED strategy grounding failed: {viols_s}"

    pl = build_and_persist_human_profit_loss_mind(df, canon["binary_target"], ceg, out_dir=out_dir, use_llm=False)
    assert pl["polarity_status"] == "UNRESOLVED"
    assert pl["requires_human_confirmation"] is True
    assert pl["loss_cutting_levers"] == []
    assert pl["profit_creation_levers"] == []
    ok_pl, viols_pl = verify_profit_loss_grounding(pl, ceg)
    assert ok_pl, f"UNRESOLVED P&L grounding failed: {viols_pl}"

    sum_path = generate_plain_business_summary(df, out_dir, blueprint=bp)
    sum_txt = sum_path.read_text(encoding="utf-8")
    assert "UNRESOLVED" in sum_txt
    assert "Human Confirmation Required" in sum_txt

    # 3. Minimal minimal Dossier for audit check + Verify UNRESOLVED recorded in audit
    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text(
        f"# Executive Dossier\n- Records audited: {n}\n- Target: flag_x (UNRESOLVED)\n", encoding="utf-8"
    )
    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=False)
    assert audit["target_polarity"] == "UNRESOLVED"
    assert audit["polarity_audit_status"] == "UNRESOLVED"
    assert audit["requires_human_confirmation"] is True
    assert audit["physics_invariant_violations"] == []

    # 4. Negative security check: tampering UNRESOLVED manifest direction to 'minimize' MUST fail Check 9.1b
    bad_mf = json.loads((out_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    for m in bad_mf["certified_metrics"]:
        if m["id"] == "m_adverse_rate":
            m["direction"] = "minimize"
    (out_dir / "semantic_metrics_manifest.json").write_text(json.dumps(bad_mf), encoding="utf-8")
    bad_audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=False)
    assert any("Check 9.1b" in v for v in bad_audit["physics_invariant_violations"])

    # 5. Human confirmation override unblocks directional objective
    bp_confirmed = dict(bp, target_polarity="POSITIVE_CONVERSION")
    canon_ok = resolve_canonical_target_and_cost(df, blueprint=bp_confirmed)
    assert canon_ok["target_polarity"] == "POSITIVE_CONVERSION"
    assert canon_ok["polarity_requires_human_confirmation"] is False
    mf_ok = generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col="flag_x", cost_col=canon_ok["cost_col"],
        prim_dim="segment", sec_dim=None, canonical=canon_ok, blueprint=bp_confirmed,
    )
    assert {m["id"]: m["direction"] for m in mf_ok["certified_metrics"]}["m_adverse_rate"] == "maximize"
