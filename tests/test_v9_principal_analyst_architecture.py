"""
V9.0 Principal Analyst & Single-Truth Architecture Verification Suite
Covers Layers 1 through 6:
  - Layer 1: Column Semantic World-Model (Flight/ID/Geo/Time vs true Monetary, PII float safety)
  - Layer 2: Multi-Hop Snowflake Bridge (Airlines -> airports -> runways) & bare id==id ban + <20% quarantine
  - Layer 3: Multivariate Causal Engine (Adjusted OR vs Unadjusted Risk, Confounder isolation, Top-10% triage)
  - Layer 4/5: Canonical Evidence Graph, Omni tuple-swap fix (no 433Mx), domain-native actions, Voice Brief parity
  - Layer 6: Anti-Hallucination Guard Principal Reviewer Critic (Checks 15-20)
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.column_semantic_profiler import (
    detect_time_encoding,
    format_semantic_range,
    format_semantic_value,
    is_controllable_for_advice,
    is_immutable_or_geo_column,
    is_valid_monetary_column,
    profile_dataframe_semantics,
    resolve_unified_domain,
)
from autonomous_engine.multivariate_causal_engine import (
    run_multivariate_causal_analysis,
    synthesize_domain_features,
)
from autonomous_engine.omni_leak_scanner import OmniDimensionalLeakScanner
from autonomous_engine.pii_scrubber import scrub_sample_values
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost
from autonomous_engine.templated_dag_runner import execute_templated_pipeline
from autonomous_engine.voice_brief_synthesizer import build_voice_brief_script


def test_layer1_semantic_money_blocks_flight_and_identifiers():
    df = pd.DataFrame({
        "id": range(1, 201),
        "Flight": np.random.randint(100, 6000, size=200),
        "Time": np.random.randint(15, 1435, size=200),
        "DayOfWeek": np.random.randint(1, 8, size=200),
        "Length": np.random.randint(45, 360, size=200),
        "le_longitude_deg": np.random.uniform(-122.0, -70.0, size=200),
        "Delay": np.random.randint(0, 2, size=200),
    })
    assert not is_valid_monetary_column("Flight", df["Flight"])
    assert not is_valid_monetary_column("id", df["id"])
    assert not is_valid_monetary_column("Time", df["Time"])
    assert not is_valid_monetary_column("le_longitude_deg", df["le_longitude_deg"])
    assert is_immutable_or_geo_column("le_longitude_deg")
    assert not is_controllable_for_advice("le_longitude_deg", df["le_longitude_deg"])
    assert is_valid_monetary_column("net_billed_amount", pd.Series([1500.0, 2400.0, 990.0]))

    # Even if an erroneous cost_override='Flight' is passed, target_resolver MUST reject it!
    canon = resolve_canonical_target_and_cost(df, blueprint={"target_override": "Delay", "cost_override": "Flight"})
    assert canon["cost_col"] is None
    assert canon["is_financial"] is False


def test_layer1_time_decoding_and_pii_float_safety():
    s_time = pd.Series([15, 300, 630, 860, 1030, 1439] * 10)
    assert detect_time_encoding("Time", s_time) == "minutes_since_midnight"
    assert "5:10 PM" in format_semantic_value("Time", 1030, s_time)
    assert "5:10 PM" in format_semantic_range("Time", "(1030.0, 1439.0]", s_time)

    # PII scrubber MUST NOT corrupt GPS floats as phone/Aadhaar!
    scrubbed = scrub_sample_values("latitude_deg", ["40.7128392012", "-116.4532198765"])
    assert "[REDACTED_PHONE]" not in scrubbed[0]
    assert "[REDACTED_AADHAAR]" not in scrubbed[1]
    assert scrubbed[0] == "40.7128392012"


def test_layer1_unified_domain_aviation_never_falls_back_to_b2d_or_d2c():
    dom = resolve_unified_domain(["id", "Airline", "Flight", "AirportFrom", "AirportTo", "DayOfWeek", "Time", "Length", "Delay"], target_col="Delay")
    assert dom["domain_key"] == "aviation"
    assert dom["stage7_ontology_key"] == "aviation_airlines"
    assert dom["vocab"]["entity_en"] == "flights"
    assert "whatsapp" not in dom["worklist_actions"]["preventive_en"].lower()


def test_layer2_snowflake_bridge_and_bare_id_collision_blocked(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    out_dir = tmp_path / "out"
    raw_dir.mkdir()
    out_dir.mkdir()

    # Fact: Airlines with sequential id 1..200
    airlines = pd.DataFrame({
        "id": list(range(1, 201)),
        "Airline": ["WN"] * 100 + ["DL"] * 100,
        "Flight": list(range(100, 300)),
        "AirportFrom": ["MDW"] * 100 + ["ATL"] * 100,
        "AirportTo": ["SFO"] * 100 + ["BOS"] * 100,
        "DayOfWeek": [3] * 200,
        "Time": [1100] * 100 + [500] * 100,
        "Length": [180] * 200,
        "Delay": [1] * 75 + [0] * 25 + [1] * 30 + [0] * 70,
    })
    airports = pd.DataFrame({
        "id": [9001, 9002, 9003, 9004],
        "ident": ["KMDW", "KATL", "KSFO", "KBOS"],
        "iata_code": ["MDW", "ATL", "SFO", "BOS"],
        "name": ["Chicago Midway", "Atlanta Hartsfield", "San Francisco Intl", "Boston Logan"],
        "type": ["large_airport"] * 4,
        "iso_country": ["US"] * 4,
        "municipality": ["Chicago", "Atlanta", "San Francisco", "Boston"],
        "elevation_ft": [620.0, 1026.0, 13.0, 20.0],
    })
    # Runways with colliding integer id 190..195 (only 3% accidental overlap with Airlines.id!)
    # AND valid airport_ident matching airports.ident!
    runways = pd.DataFrame({
        "id": [190, 191, 192, 193, 194, 195],
        "airport_ident": ["KMDW", "KMDW", "KATL", "KATL", "KSFO", "KBOS"],
        "length_ft": [6522, 6445, 12390, 10000, 11870, 10083],
        "lighted": [1, 1, 1, 1, 1, 1],
    })
    # Unrelated sparse table with colliding 'id' (only 5% overlap) -> MUST be quarantined!
    junk_table = pd.DataFrame({
        "id": [191, 192, 193, 194, 195, 99999],
        "random_notes": ["x"] * 6,
    })

    airlines.to_csv(raw_dir / "Airlines.csv", index=False)
    airports.to_csv(raw_dir / "airports.csv", index=False)
    runways.to_csv(raw_dir / "runways.csv", index=False)
    junk_table.to_csv(raw_dir / "junk_table.csv", index=False)

    bp_path = tmp_path / "bp.json"
    bp_path.write_text(json.dumps({"fact_table": "Airlines", "target_metric": "Delay", "primary_id_column": "id"}), encoding="utf-8")

    res = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir))
    assert res["initial_rows"] == 200
    assert res["final_fact_rows"] == 200

    df_fact = pd.read_parquet(out_dir / "bi_ready_fact.parquet")
    # 2-hop snowflake bridge succeeded cleanly with 100% match!
    assert "origin_runway_count" in df_fact.columns
    assert df_fact["origin_runway_count"].notna().mean() == 1.0
    assert "origin_max_runway_length_ft" in df_fact.columns
    # Bare id==id collision on junk_table was BLOCKED (never merged!)
    assert "random_notes" not in df_fact.columns

    ja = json.loads((out_dir / "join_audit_report.json").read_text(encoding="utf-8"))
    rw_rec = next(j for j in ja["joins"] if j["table"] == "runways")
    assert rw_rec["join_type"] == "TWO_HOP_SNOWFLAKE_AGGREGATED"
    assert rw_rec["match_rate_pct"] == 100.0


def test_layer3_multivariate_separates_true_driver_from_confounded_proxy():
    rng = np.random.RandomState(42)
    n = 3000
    # True causal driver is COD (45% fail vs 7% prepaid); UP just happens to have 70% COD!
    state = rng.choice(["Uttar Pradesh", "Maharashtra", "Karnataka"], size=n, p=[0.25, 0.40, 0.35])
    is_cod = np.where(state == "Uttar Pradesh", rng.rand(n) < 0.70, rng.rand(n) < 0.10)
    gateway = np.where(is_cod, "Cash on Delivery (COD)", "UPI Prepaid")
    prob = np.where(is_cod, 0.45, 0.07)
    y = (rng.rand(n) < prob).astype(int)

    df = pd.DataFrame({"customer_state": state, "payment_gateway": gateway, "is_rto": y})
    mv = run_multivariate_causal_analysis(df, pd.Series(y), ["customer_state", "payment_gateway"])
    assert mv["status"] == "COMPLETED"
    assert mv["model_auc"] > 0.70
    # COD must appear as strong independent driver; Uttar Pradesh must be caught as confounded proxy!
    ind_segs = {d["segment"]: d["adjusted_odds_ratio"] for d in mv["independent_drivers"]}
    proxy_segs = {d["segment"]: d["adjusted_odds_ratio"] for d in mv["confounded_proxies"]}
    assert "Cash on Delivery (COD)" in ind_segs
    assert ind_segs["Cash on Delivery (COD)"] >= 5.0
    assert "Uttar Pradesh" in proxy_segs
    assert proxy_segs["Uttar Pradesh"] < 1.3
    assert len(mv["capacity_triage_curve"]) == 3


def test_omni_scanner_multiplier_never_swaps_with_adverse_cost():
    rng = np.random.RandomState(7)
    n = 2000
    grp = rng.choice(["A", "B", "C", "D"], size=n, p=[0.5, 0.2, 0.2, 0.1])
    y = np.where(grp == "A", rng.rand(n) < 0.65, rng.rand(n) < 0.35).astype(int)
    df = pd.DataFrame({"carrier": grp, "order_amount": rng.uniform(5000, 15000, size=n), "is_delayed": y})

    rep = OmniDimensionalLeakScanner(df, blueprint={"target_override": "is_delayed", "cost_override": "order_amount"}).run_full_scan()
    leaks = rep["confirmed_leak_dimensions"]
    assert len(leaks) == 1
    lk = leaks[0]
    expected_lift = round(lk["worst_rate_pct"] / max(lk["rest_rate_pct"], 0.01), 2)
    assert abs(lk["risk_multiplier"] - expected_lift) <= 0.05
    assert lk["risk_multiplier"] < 5.0  # Must NEVER be 5,000,000x (adverse_cost)!


def test_voice_brief_quotes_plan_a_not_total_company_drag():
    pulse = {
        "total_records": 10000,
        "total_adverse_events": 4000,
        "overall_adverse_rate_pct": 40.0,
        "is_financial": True,
        "formatted_capital_drag": "$500.00M",
        "owner_friendly": {
            "en": {
                "bottleneck": {"title": "Carrier WN", "story": "WN delays 70%."},
                "pathways": [{"title": "Plan A", "action": "Add 15-min turnaround buffer.", "save_label": "$9.50M saved"}],
            },
            "hi": {
                "bottleneck": {"title": "Carrier WN", "story": "WN 70% delay."},
                "pathways": [{"title": "Plan A", "action": "15 min buffer lagayein.", "save_label": "$9.50M bachat"}],
            },
        },
    }
    vb = build_voice_brief_script(pulse, run_title="Job 1796021189 99B45D3Ee0B314C8")
    b1 = vb["beats"][0]["speech_en"]
    b4 = vb["beats"][3]["speech_en"]
    assert "Job 1796021189" not in b1
    assert "$9.50M" in b4
    assert "$500.00M" not in b4


def test_layer6_critic_gate_catches_corrupted_report(tmp_path: Path):
    out_dir = tmp_path / "bad_out"
    out_dir.mkdir()
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "Airline": ["WN", "WN", "DL", "DL"],
        "Flight": [200, 300, 400, 500],
        "Delay": [1, 1, 0, 0],
    })
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps({"target_metric": "Delay", "primary_id_column": "id"}), encoding="utf-8")

    # Inject every single catastrophic bug from the old report -> Guard Checks 15-20 MUST catch ALL of them!
    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text(
        "# Dossier\n`DayOfWeek` is within random variation (`Chi-Square p = 0.0000`).\n",
        encoding="utf-8",
    )
    (out_dir / "omni_leak_report.json").write_text(json.dumps({
        "cost_col": "Flight",
        "confirmed_leak_dimensions": [{
            "dimension": "Airline",
            "worst_segment": "WN",
            "worst_rate_pct": 69.78,
            "rest_rate_pct": 39.66,
            "risk_multiplier": 91634443.0,
        }],
    }), encoding="utf-8")
    (out_dir / "ranked_leaks_report.json").write_text(json.dumps({
        "abnormal_deviations": [{
            "leak_id": "LEAK_DIM_AirportFrom",
            "fix_action_en": "Keep Le Longitude Deg at or below 18.9533.",
            "normal_rate_pct": 44.7,
            "here_rate_pct": 75.8,
            "risk_multiplier": 999999.0,
        }],
    }), encoding="utf-8")
    (out_dir / "actionable_priority_worklist.csv").write_text(
        "id,recommended_next_step\n1,Call or WhatsApp customer now to confirm order & prevent return/cancellation\n",
        encoding="utf-8",
    )
    (out_dir / "dashboard_design_blueprint.json").write_text(json.dumps({
        "matched_ontology": {"ontology_key": "b2d_developer_tools"},
    }), encoding="utf-8")

    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path))
    assert audit["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    v_text = "\n".join(audit["physics_invariant_violations"])
    assert "Check 15" in v_text
    assert "Check 17" in v_text
    assert "Check 18" in v_text
    assert "Check 19" in v_text
    assert "Check 20" in v_text
