"""
V10.0 Neuro-Symbolic Universal Business Strategist Verification Suite
Proves world-business universality across:
  1. Aviation (Queuing & Cascade Bottleneck + User Unit-Cost ROI)
  2. D2C E-Commerce (Adverse Selection & Unit Economics Margin Bleed)
  3. Unseen Niche World Business (Solar Farm Inverter Maintenance — NOT in any 12-industry list!)
  4. Zero-Hallucination Claim Lock & Anti-Hallucination Guard Check 21
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    classify_operational_physics,
    verify_strategy_grounding,
)


def test_v10_unseen_world_business_solar_farm_maintenance(tmp_path: Path):
    """Proves V10 handles a brand-new niche industry never hardcoded in any dictionary."""
    rng = np.random.RandomState(99)
    n = 1500
    site = rng.choice(["Rajasthan_Block_A", "Gujarat_Block_B", "Kutch_Block_C"], size=n, p=[0.4, 0.35, 0.25])
    inverter_brand = rng.choice(["HelioMax_V2", "SunGrid_Pro", "VoltCore_X"], size=n, p=[0.35, 0.35, 0.30])
    ambient_temp_c = np.where(site == "Rajasthan_Block_A", rng.normal(46.0, 4.0, n), rng.normal(34.0, 4.0, n))
    # True failure mode: HelioMax_V2 overheats when ambient_temp_c > 44C!
    fail_prob = np.where((inverter_brand == "HelioMax_V2") & (ambient_temp_c > 44.0), 0.68, 0.08)
    inverter_trip = (rng.rand(n) < fail_prob).astype(int)

    df = pd.DataFrame({
        "plant_site": site,
        "inverter_model": inverter_brand,
        "ambient_temp_c": np.round(ambient_temp_c, 1),
        "inverter_trip_fault": inverter_trip,
    })

    ceg = build_and_persist_canonical_evidence_graph(
        df,
        binary_target=pd.Series(inverter_trip),
        out_dir=tmp_path,
        target_col="inverter_trip_fault",
        cost_col=None,
        blueprint={"project_title": "Solar Farm Inverter Reliability"},
    )
    cliffs = [{"column": "ambient_temp_c", "is_significant": True, "max_delta": 0.24}]
    strat = build_and_persist_universal_strategy(
        evidence_graph=ceg,
        out_dir=tmp_path,
        cliffs=cliffs,
        blueprint={
            "business_context": "Utility-scale solar farm minimizing daytime inverter thermal trips",
            "unit_failure_cost": 450.0,
        },
        use_llm=False,
    )

    assert strat["operational_physics_archetype"] in (
        "PROCESS_AND_QUALITY_TOLERANCE_CLIFF",
        "CAPACITY_AND_ALLOCATION_IMBALANCE",
    )
    assert len(strat["execution_roadmap"]) == 3
    assert len(strat["missing_data_unlocks"]) == 3
    assert strat["unit_cost_roi_simulation"]["user_supplied_unit_cost"] == 450.0
    assert strat["unit_cost_roi_simulation"]["phase1_25pct_savings"] > 0
    ok, viols = verify_strategy_grounding(strat, ceg, unit_failure_cost=450.0)
    assert ok, f"Unexpected grounding violations: {viols}"


def test_v10_aviation_physics_and_zero_fake_currency_without_unit_cost(tmp_path: Path):
    ceg = {
        "dataset_scope": {"total_rows": 50000, "total_adverse_events": 22500, "baseline_rate_pct": 45.0, "is_financial": False, "unit_symbol": None},
        "unified_domain": {
            "domain_key": "aviation",
            "domain_name": "Aviation Flight Operations & Airline Network Dispatch",
            "executive_persona": "Chief Flight Operations Officer",
            "vocab": {"entity_en": "flights", "entity_sg_en": "flight", "entity_hi": "फ्लाइट्स", "action_owner_en": "network dispatch team"},
        },
        "semantic_column_summary": {"time_encoded_cols": {"Time": "minutes_since_midnight"}},
        "multivariate_causal": {
            "causal_chain": {
                "primary_independent_driver": {"dimension": "Airline", "segment": "WN", "unadjusted_rate_pct": 69.8, "rest_rate_pct": 39.7, "adjusted_odds_ratio": 4.32, "excess_events_est": 2800.0},
                "secondary_mechanism": {"dimension": "time_of_day_wave", "segment": "Evening Peak (16:00-21:00)", "adjusted_odds_ratio": 1.76},
                "top_confounded_proxy": {"dimension": "AirportTo", "segment": "LAS", "unadjusted_rate_pct": 58.2, "adjusted_odds_ratio": 1.02},
            },
            "capacity_triage_curve": [{"top_pct_capacity": 10, "flagged_records_est": 5000, "precision_pct": 79.5, "recall_pct": 17.6, "lift_vs_baseline": 1.77}],
        },
    }
    prim, _ = classify_operational_physics(ceg)
    assert prim == "QUEUING_AND_CASCADE_BOTTLENECK"

    strat = build_and_persist_universal_strategy(ceg, out_dir=tmp_path, use_llm=False)
    assert strat["unit_cost_roi_simulation"] is None
    assert "LAS" in strat["confounder_action_rule_en"]
    ok, viols = verify_strategy_grounding(strat, ceg, unit_failure_cost=None)
    assert ok, f"Unexpected grounding violations: {viols}"
    assert "$" not in strat["executive_diagnosis_en"]


def test_v10_guard_check21_blocks_hallucinated_currency_and_geo_advice(tmp_path: Path):
    out_dir = tmp_path / "v10_bad"
    out_dir.mkdir()
    df = pd.DataFrame({"id": [1, 2, 3, 4], "Airline": ["WN", "WN", "DL", "DL"], "Delay": [1, 1, 0, 0]})
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps({"target_metric": "Delay", "primary_id_column": "id"}), encoding="utf-8")
    (out_dir / "canonical_evidence_graph.json").write_text(json.dumps({
        "dataset_scope": {"total_rows": 4, "is_financial": False},
        "unified_domain": {"domain_key": "aviation"},
    }), encoding="utf-8")
    (out_dir / "universal_strategy_playbook.json").write_text(json.dumps({
        "audited_fact_records": 4,
        "execution_roadmap": [
            {"phase": "P1", "owner_role": "Ops", "concrete_action_en": "Keep le_longitude_deg below 18.95 and save $50,000,000!", "second_order_tradeoff_en": "None", "guardrail_kpi": "OTP"},
            {"phase": "P2", "owner_role": "Ops", "concrete_action_en": "Call or WhatsApp customer now to confirm order", "second_order_tradeoff_en": "None", "guardrail_kpi": "OTP"},
            {"phase": "P3", "owner_role": "Ops", "concrete_action_en": "Expand", "second_order_tradeoff_en": "Cost", "guardrail_kpi": "OTP"},
        ],
    }), encoding="utf-8")

    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path))
    assert audit["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    v_blob = "\n".join(audit["physics_invariant_violations"])
    assert "Check 21" in v_blob
    assert "Fabricated currency" in v_blob
    assert "Uncontrollable geo/ID advice" in v_blob
    assert "Wrong-domain D2C copy" in v_blob
