"""
Phase 1.6 P1 Adversarial & Cross-Artifact Parity Regression Suite:
  1. Superstore Dossier + Plain Summary + Manifest + P&L + Dashboard 3-way financial parity
  2. Hotel Dossier + Plain Summary + Manifest + P&L + Dashboard ADR vs Unadjusted GBV parity
  3. Normalized Certification Status Semantics (FULLY_VERIFIED vs VERIFIED_WITH_LIMITATIONS)
  4. Full-pipeline synthetic UNRESOLVED binary target end-to-end execution + tamper rejection
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.certification_status import (
    CERTIFICATION_STATUSES,
    resolve_certification_status,
)
from autonomous_engine.master_orchestrator import run_master_pipeline


def _extract_dashboard_payload(html_path: Path) -> dict:
    txt = html_path.read_text(encoding="utf-8")
    idx = txt.find("DASHBOARD_PAYLOAD")
    assert idx >= 0
    b = txt.find("{", idx)
    obj, _ = json.JSONDecoder().raw_decode(txt[b:])
    return obj


def test_certification_status_taxonomy_never_conflates_partial_with_fully_verified():
    for required in (
        "FULLY_VERIFIED",
        "VERIFIED_WITH_LIMITATIONS",
        "STILL_INCORRECT",
        "NEEDS_HUMAN_CONFIRMATION",
        "NOT_TESTED",
        "STALE_PERSISTED_OUTPUT",
    ):
        assert required in CERTIFICATION_STATUSES

    partial = resolve_certification_status(layer1_status="PASS", layer2_status="PARTIAL_WITH_LIMITATIONS")
    assert partial["certification_status"] == "VERIFIED_WITH_LIMITATIONS"
    assert partial["certification_status"] != "FULLY_VERIFIED"
    assert partial["layer1_status"] == "PASS" and partial["layer2_status"] == "PARTIAL_WITH_LIMITATIONS"

    full = resolve_certification_status(layer1_status="PASS", layer2_status="PASS")
    assert full["certification_status"] == "FULLY_VERIFIED"

    failed = resolve_certification_status(layer1_status="PASS", layer2_status="FAIL")
    assert failed["certification_status"] == "STILL_INCORRECT"

    unres = resolve_certification_status(layer1_status="PASS", layer2_status="PASS", requires_human_confirmation=True)
    assert unres["certification_status"] == "NEEDS_HUMAN_CONFIRMATION"


def test_superstore_cross_artifact_financial_parity_and_check26_tamper(tmp_path: Path):
    raw_dir = tmp_path / "raw_super"
    out_dir = tmp_path / "out_super"
    cache_dir = tmp_path / "cache_super"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()

    csv_p = ROOT / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/raw_data/Sample - Superstore.csv"
    if csv_p.exists():
        # Copy verbatim into isolated test dir
        (raw_dir / "Sample - Superstore.csv").write_bytes(csv_p.read_bytes())
        exp_sales, exp_neg_abs, exp_net = "468,707.15", "156,131.29", "286,397.02"
    else:
        df_s = pd.DataFrame({
            "Order ID": [f"ORD-{i}" for i in range(1, 31)],
            "Sub-Category": ["Tables", "Binders", "Paper", "Copiers", "Phones"] * 6,
            "Sales": [1200.0, 400.0, 150.0, 1800.0, 500.0] * 6,
            "Discount": [0.4, 0.5, 0.0, 0.0, 0.1] * 6,
            "Profit": [-320.0, -90.0, 45.0, 620.0, 110.0] * 6,
        })
        df_s.to_csv(raw_dir / "superstore.csv", index=False)
        exp_sales, exp_neg_abs, exp_net = "9,600.00", "2,460.00", "2,190.00"

    ok = run_master_pipeline(str(raw_dir), str(out_dir), str(cache_dir), mode="deterministic", dataset_name="superstore_parity")
    assert ok is True

    dossier = (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8")
    summary = (out_dir / "PLAIN_BUSINESS_SUMMARY.md").read_text(encoding="utf-8")
    manifest = json.loads((out_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    dash_p = _extract_dashboard_payload(out_dir / "bespoke_executive_dashboard.html")

    for doc in (dossier, summary):
        assert "gross sales on loss" in doc.lower()
        assert exp_sales in doc
        assert exp_neg_abs in doc
        assert exp_net in doc

    m_ids = {m["id"]: m for m in manifest["certified_metrics"]}
    assert "m_actual_negative_profit" in m_ids
    assert dash_p["global_kpis"]["ledger_role"] == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS"
    assert exp_neg_abs.replace(",", "") in str(dash_p["global_kpis"]["financial_disclosures"]["actual_loss_amount"]) or abs(float(dash_p["global_kpis"]["financial_disclosures"]["actual_loss_amount"]) - float(exp_neg_abs.replace(",", ""))) < 0.05

    audit = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"), require_complete_evidence=True)
    assert audit["physics_invariant_violations"] == []

    # Tamper Dossier to drop negative profit distinction -> Check 26 MUST fail!
    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text("# Macro Operational Financial Impact\n- Loss: $100\n", encoding="utf-8")
    bad = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"), require_complete_evidence=True)
    assert any("Check 26" in v for v in bad["physics_invariant_violations"])


def test_hotel_cross_artifact_financial_parity_and_check26_tamper(tmp_path: Path):
    raw_dir = tmp_path / "raw_hotel"
    out_dir = tmp_path / "out_hotel"
    cache_dir = tmp_path / "cache_hotel"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()

    csv_p = ROOT / "human_vs_dataxray_benchmarks/hotel_reservations_1v1_match/Hotel_Reservations.csv"
    if csv_p.exists():
        (raw_dir / "Hotel_Reservations.csv").write_bytes(csv_p.read_bytes())
        exp_adr, exp_gbv = "1,314,361.75", "4,296,174.07"
    else:
        df_h = pd.DataFrame({
            "Booking_ID": [f"BK-{i}" for i in range(1, 41)],
            "no_of_weekend_nights": [1, 2, 0, 1] * 10,
            "no_of_week_nights": [2, 3, 2, 4] * 10,
            "market_segment_type": ["Online", "Offline", "Online", "Corporate"] * 10,
            "avg_price_per_room": [120.0, 90.0, 150.0, 80.0] * 10,
            "booking_status": ["Canceled", "Not_Canceled", "Canceled", "Not_Canceled"] * 10,
        })
        df_h.to_csv(raw_dir / "Hotel_Reservations.csv", index=False)
        exp_adr, exp_gbv = "2,700.00", "6,600.00"

    ok = run_master_pipeline(str(raw_dir), str(out_dir), str(cache_dir), mode="deterministic", dataset_name="hotel_parity")
    assert ok is True

    dossier = (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8")
    summary = (out_dir / "PLAIN_BUSINESS_SUMMARY.md").read_text(encoding="utf-8")
    manifest = json.loads((out_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    dash_p = _extract_dashboard_payload(out_dir / "bespoke_executive_dashboard.html")

    for doc in (dossier, summary):
        assert exp_adr in doc
        assert exp_gbv in doc
        assert "unadjusted gross booking value" in doc.lower()
        assert "not net lost revenue" in doc.lower()

    m_ids = {m["id"]: m for m in manifest["certified_metrics"]}
    assert "m_gross_booking_value_exposure" in m_ids
    assert dash_p["global_kpis"]["ledger_role"] == "HOTEL_ADR_AND_UNADJUSTED_GBV"
    assert "not net lost revenue" in str(dash_p["global_kpis"]["financial_disclosures"]["disclaimer"]).lower()

    audit = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"), require_complete_evidence=True)
    assert audit["physics_invariant_violations"] == []


def test_full_pipeline_synthetic_unresolved_e2e_and_downstream_override_failure(tmp_path: Path):
    raw_dir = tmp_path / "raw_unres"
    out_dir = tmp_path / "out_unres"
    cache_dir = tmp_path / "cache_unres"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()

    rng = np.random.RandomState(2026)
    n = 160
    seg = rng.choice(["North", "South", "West"], size=n)
    amt = np.round(rng.uniform(50.0, 400.0, size=n), 2)
    flag_x = np.where(seg == "North", (rng.rand(n) < 0.68), (rng.rand(n) < 0.14)).astype(int)
    df = pd.DataFrame({
        "record_id": np.arange(1, n + 1),
        "region_bucket": seg,
        "order_amount_usd": amt,
        "flag_x": flag_x,
    })
    df.to_csv(raw_dir / "ambiguous_target.csv", index=False)

    ok = run_master_pipeline(
        str(raw_dir), str(out_dir), str(cache_dir),
        mode="deterministic", target_override="flag_x", dataset_name="synthetic_unresolved",
    )
    assert ok is True

    manifest = json.loads((out_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    strat = json.loads((out_dir / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
    pl = json.loads((out_dir / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    dossier = (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8")
    summary = (out_dir / "PLAIN_BUSINESS_SUMMARY.md").read_text(encoding="utf-8")
    wl_df = pd.read_csv(out_dir / "actionable_priority_worklist.csv")
    dash_p = _extract_dashboard_payload(out_dir / "bespoke_executive_dashboard.html")

    # Core UNRESOLVED invariants across every single pipeline output
    assert manifest["target_outcome"]["target_polarity"] == "UNRESOLVED"
    assert manifest["governance"]["requires_human_confirmation"] is True
    for m in manifest["certified_metrics"]:
        if m["id"] in ("m_target_events", "m_adverse_rate", "m_system_reliability", "m_adverse_capital_drag"):
            assert m["direction"] == "unresolved"

    assert strat["requires_human_confirmation"] is True and strat["execution_roadmap"] == []
    assert pl["requires_human_confirmation"] is True and pl["loss_cutting_levers"] == [] and pl["profit_creation_levers"] == []
    assert len(wl_df) == 0, "Worklist MUST contain 0 action rows when target polarity is UNRESOLVED"
    assert "human confirmation required" in dossier.lower() and "unresolved" in dossier.lower()
    assert "autonomously unlock" not in dossier.lower()
    assert "human confirmation required" in summary.lower() and "unresolved" in summary.lower()
    assert dash_p["meta"]["target_polarity"] == "UNRESOLVED"
    assert dash_p["meta"]["requires_human_confirmation"] is True
    assert dash_p["pathways"] == []

    # Final audit cleanly passes with UNRESOLVED status
    bp_path = str(out_dir / "execution_blueprint.json")
    clean_audit = run_anti_hallucination_audit(str(out_dir), bp_path, require_complete_evidence=True)
    assert clean_audit["target_polarity"] == "UNRESOLVED"
    assert clean_audit["requires_human_confirmation"] is True
    assert clean_audit["physics_invariant_violations"] == []

    # Tamper Test A: Override dashboard pathways while UNRESOLVED -> audit MUST FAIL Check 26!
    html_p = out_dir / "bespoke_executive_dashboard.html"
    orig_html = html_p.read_text(encoding="utf-8")
    tampered_dash = json.loads(json.dumps(dash_p))
    tampered_dash["meta"]["requires_human_confirmation"] = False
    tampered_dash["pathways"] = [{"path_name": "Fake Override"}]
    html_p.write_text(
        orig_html.replace('"requires_human_confirmation": true', '"requires_human_confirmation": false')
        .replace('"pathways": []', '"pathways": [{"path_name": "Fake Override"}]'),
        encoding="utf-8",
    )
    bad_dash_audit = run_anti_hallucination_audit(str(out_dir), bp_path, require_complete_evidence=True)
    assert any("Check 26" in v for v in bad_dash_audit["physics_invariant_violations"])
    html_p.write_text(orig_html, encoding="utf-8")

    # Tamper Test B: Override strategy playbook with a Phase 1 action while UNRESOLVED -> audit MUST FAIL Check 26!
    strat_p = out_dir / "universal_strategy_playbook.json"
    orig_strat = strat_p.read_text(encoding="utf-8")
    tampered_strat = json.loads(orig_strat)
    tampered_strat["requires_human_confirmation"] = False
    tampered_strat["execution_roadmap"] = [{"phase": "Phase 1: Force Optimization"}]
    strat_p.write_text(json.dumps(tampered_strat), encoding="utf-8")
    bad_strat_audit = run_anti_hallucination_audit(str(out_dir), bp_path, require_complete_evidence=True)
    assert any("Check 26" in v for v in bad_strat_audit["physics_invariant_violations"])
    strat_p.write_text(orig_strat, encoding="utf-8")
