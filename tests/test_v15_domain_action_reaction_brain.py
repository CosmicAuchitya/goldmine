"""
=============================================================================
V15.0 TEST SUITE — 30-TRAP DOMAIN WORLD-MODEL, GALAT-VS-SAHI & ACTION-REACTION
=============================================================================
Tests all 5 pillars of DataX-Ray V15.0:
  1. V14.1 Split-Brain Summary & Category Auto-Detection Fixes
  2. 16-Domain Causal World-Model (Entity Grain, Channels, 4-Stage Timeline, Paradoxes)
  3. Galat-vs-Sahi Sanity Judge (Q6 & Q7 Hard Vetoes + Auto-Reframe)
  4. Action -> 2nd-Order Reaction -> Net Equilibrium Output Simulator
  5. 30 Adversarial Cross-Industry Trap Scenarios (100% Pass Gate)
=============================================================================
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from autonomous_engine.action_reaction_simulator import simulate_lever_action_reaction
from autonomous_engine.business_action_exporter import generate_plain_business_summary
from autonomous_engine.business_category_registry import detect_business_category
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.conversational_qa_engine import ConversationalBusinessQAEngine
from autonomous_engine.domain_causal_world_model import (
    DOMAIN_PLAYBOOK_CATALOG,
    build_domain_world_model,
    classify_column_causal_timeline,
    classify_entity_grain_and_channels,
    detect_domain_paradoxes,
)
from autonomous_engine.domain_sanity_judge import (
    audit_cross_report_coherence,
    judge_and_reframe_lever_galat_sahi,
)
from autonomous_engine.profit_loss_human_mind import build_and_persist_human_profit_loss_mind


def test_v15_16_industry_playbooks_complete():
    assert len(DOMAIN_PLAYBOOK_CATALOG) == 16
    for pid, spec in DOMAIN_PLAYBOOK_CATALOG.items():
        assert spec.get("unit_economics_law")
        assert len(spec.get("galat_traps", [])) >= 1
        assert len(spec.get("sahi_moves", [])) >= 1


def test_v15_online_shoppers_category_and_world_model_fixes(tmp_path):
    """
    Verifies ALL Online Shoppers blind-match root causes are fixed:
      1. Category auto-detector picks `d2c_ecommerce` (`web_cro_funnel`), NEVER `hospitality_fnb`!
      2. Entity grain is `ANONYMOUS_WEB_SESSION` (forbids manual_outbound_calls).
      3. `PageValues` & `ExitRates` are `STAGE_2_IN_FLIGHT_BEHAVIORAL` (not pre-click!).
      4. `IN_SESSION_PROMO_CANNIBALIZATION_TRAP` & `RETURNING_VISITOR_WINDOW_SHOPPING_PARADOX` caught.
      5. `PLAIN_BUSINESS_SUMMARY.md` passes Law G1 (`audit_cross_report_coherence`) with 0 violations!
    """
    csv_p = Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match/online_shoppers_intention.csv")
    if csv_p.exists():
        df = pd.read_csv(csv_p)
    else:
        rng = np.random.RandomState(42)
        n = 600
        pv = np.where(rng.rand(n) < 0.22, rng.uniform(5.0, 80.0, n), 0.0)
        ex = np.where(pv > 0, rng.uniform(0.005, 0.05, n), rng.uniform(0.02, 0.12, n))
        vt = rng.choice(["Returning_Visitor", "New_Visitor"], size=n, p=[0.82, 0.18])
        prob = np.where(pv > 0, 0.58, 0.04) + np.where(vt == "New_Visitor", 0.08, 0.0)
        rev = rng.rand(n) < np.clip(prob, 0.01, 0.95)
        df = pd.DataFrame({
            "Administrative": rng.randint(0, 8, n),
            "Informational": rng.randint(0, 6, n),
            "ProductRelated": rng.randint(1, 50, n),
            "BounceRates": ex * 0.6,
            "ExitRates": ex,
            "PageValues": pv,
            "SpecialDay": rng.choice([0.0, 0.4, 0.8], size=n, p=[0.88, 0.06, 0.06]),
            "Month": rng.choice(["May", "Nov", "Dec", "Mar"], size=n),
            "OperatingSystems": rng.choice([1, 2, 3, 4], size=n),
            "Browser": rng.choice([1, 2, 4], size=n),
            "Region": rng.randint(1, 9, n),
            "TrafficType": rng.randint(1, 6, n),
            "VisitorType": vt,
            "Weekend": rng.choice([False, True], size=n),
            "Revenue": rev,
        })

    cat = detect_business_category(list(df.columns), sample_df=df, filename="online_shoppers_intention.csv")
    assert cat["detected_category"] == "d2c_ecommerce", f"Got wrong category: {cat}"
    assert cat["detected_sub_category"] == "web_cro_funnel"

    y_s = df["Revenue"].astype(int)
    ceg = build_and_persist_canonical_evidence_graph(
        df, y_s, tmp_path, target_col="Revenue", target_polarity="POSITIVE_CONVERSION"
    )
    wm = ceg["domain_world_model"]
    assert wm["entity_grain"] == "ANONYMOUS_WEB_SESSION"
    assert "manual_outbound_calls" in wm["forbidden_action_channels"]
    assert "PageValues" in wm["in_flight_behavioral_columns"]
    px_ids = {p["paradox_id"] for p in wm["domain_paradoxes"]}
    assert "IN_SESSION_PROMO_CANNIBALIZATION_TRAP" in px_ids
    assert "RETURNING_VISITOR_WINDOW_SHOPPING_PARADOX" in px_ids

    pl = build_and_persist_human_profit_loss_mind(df, y_s, ceg, tmp_path, use_llm=False)
    for lv in pl["loss_cutting_levers"] + pl["profit_creation_levers"]:
        blob = json.dumps(lv).lower()
        assert "manual/outbound" not in blob
        assert "outbound queues" not in blob
        assert lv.get("action_reaction_chain") is not None
        assert len(lv["per_lever_counter_qa"]) == 8

    sum_path = generate_plain_business_summary(df, tmp_path)
    coh = audit_cross_report_coherence(sum_path.read_text(encoding="utf-8"), target_polarity="POSITIVE_CONVERSION")
    assert coh["coherent"], f"Summary still has split-brain violations: {coh['violations']}"


def test_v15_ifood_summary_and_ask_ai_coherence(tmp_path):
    """
    Verifies iFood V14.1/V15 fixes:
      1. Summary Sections 1, 3, 4, 6 have ZERO `$20M Income` liability or `'failure rate'` contradictions.
      2. Ask-AI answers `'How can we turn campaign profit positive above break-even?'` directly (NEVER missing Rent guard!).
    """
    csv_p = Path("human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv")
    if csv_p.exists():
        df = pd.read_csv(csv_p, sep=None, engine="python")
    else:
        rng = np.random.RandomState(7)
        n = 400
        cmp5 = rng.choice([0, 1], size=n, p=[0.88, 0.12])
        rec = rng.randint(1, 99, size=n)
        y = ((rng.rand(n) < np.where(cmp5 == 1, 0.58, np.where(rec <= 20, 0.28, 0.08)))).astype(int)
        df = pd.DataFrame({
            "Income": rng.uniform(25000, 95000, n),
            "Teenhome": rng.choice([0, 1], size=n),
            "Recency": rec,
            "MntMeatProducts": rng.randint(5, 800, n),
            "AcceptedCmp5": cmp5,
            "Education": rng.choice(["Graduation", "PhD", "Basic"], size=n, p=[0.6, 0.3, 0.1]),
            "Z_CostContact": 3,
            "Z_Revenue": 11,
            "Response": y,
        })

    y_s = pd.to_numeric(df["Response"], errors="coerce").fillna(0).astype(int)
    ceg = build_and_persist_canonical_evidence_graph(
        df, y_s, tmp_path, target_col="Response", target_polarity="POSITIVE_CONVERSION", cost_col="Income"
    )
    pl = build_and_persist_human_profit_loss_mind(df, y_s, ceg, tmp_path, use_llm=False)
    sum_path = generate_plain_business_summary(df, tmp_path)
    sum_txt = sum_path.read_text(encoding="utf-8")
    coh = audit_cross_report_coherence(sum_txt, target_polarity="POSITIVE_CONVERSION", is_customer_income_col=True)
    assert coh["coherent"], f"iFood summary split-brain violations: {coh['violations']}"
    assert "break-even" in sum_txt.lower()

    df_fact = df.copy()
    df_fact["_is_target_event"] = y_s
    df_fact.to_parquet(tmp_path / "bi_ready_fact.parquet", index=False)
    with ConversationalBusinessQAEngine(tmp_path) as qa:
        ans = qa.ask("How can we turn campaign profit positive above break-even?", language="english")
        assert ans["status"] == "success", f"Ask-AI wrongly blocked break-even question: {ans}"
        assert "Rent & Fixed Overhead" not in ans["answer_markdown"]
        assert "27.27" in ans["answer_markdown"] or "Break-Even" in ans["answer_markdown"]


# =============================================================================
# 30 ADVERSARIAL "GALAT VS SAHI" & ACTION-REACTION TRAP SCENARIOS
# =============================================================================
def _build_30_adversarial_trap_cases():
    rng = np.random.RandomState(101)
    # Telco Fiber Optic Paradox fixture
    n_t = 600
    svc = rng.choice(["Fiber optic", "DSL", "No"], size=n_t, p=[0.45, 0.35, 0.20])
    arpu = np.where(svc == "Fiber optic", rng.uniform(82, 108, n_t), np.where(svc == "DSL", rng.uniform(45, 65, n_t), rng.uniform(19, 26, n_t)))
    ch = (rng.rand(n_t) < np.where(svc == "Fiber optic", 0.42, np.where(svc == "DSL", 0.19, 0.08))).astype(int)
    df_telco = pd.DataFrame({
        "InternetService": svc,
        "Contract": rng.choice(["Month-to-month", "One year", "Two year"], size=n_t),
        "tenure": rng.randint(1, 72, n_t),
        "MonthlyCharges": np.round(arpu, 2),
        "Churn": ch,
    })
    wm_telco = build_domain_world_model(df_telco, pd.Series(ch), target_col="Churn", target_polarity="ADVERSE_FAILURE", cost_col="MonthlyCharges")

    # Web Session fixture
    df_web = pd.DataFrame({
        "BounceRates": [0.01, 0.15] * 60,
        "ExitRates": [0.02, 0.09] * 60,
        "PageValues": [35.0, 0.0] * 60,
        "ProductRelated": [20, 3] * 60,
        "VisitorType": ["New_Visitor", "Returning_Visitor"] * 60,
        "Browser": [2, 1] * 60,
        "Month": ["Nov", "Dec"] * 60,
        "Weekend": [False, True] * 60,
        "Revenue": [True, False] * 60,
    })
    wm_web = build_domain_world_model(df_web, df_web["Revenue"].astype(int), target_col="Revenue", target_polarity="POSITIVE_CONVERSION")

    # Hotel OTA fixture
    lt = np.where(rng.rand(300) < 0.4, rng.randint(95, 250, 300), rng.randint(1, 60, 300))
    canc = (rng.rand(300) < np.where(lt > 90, 0.52, 0.21)).astype(int)
    df_hotel = pd.DataFrame({
        "hotel": rng.choice(["City Hotel", "Resort Hotel"], 300),
        "lead_time": lt,
        "adr": rng.uniform(85, 190, 300),
        "deposit_type": rng.choice(["No Deposit", "Non Refund"], 300, p=[0.85, 0.15]),
        "assigned_room_type": rng.choice(["A", "D"], 300),
        "is_canceled": canc,
    })
    wm_hotel = build_domain_world_model(df_hotel, pd.Series(canc), target_col="is_canceled", target_polarity="ADVERSE_FAILURE", cost_col="adr")

    return wm_telco, wm_web, wm_hotel, df_web


@pytest.mark.parametrize("trap_idx", list(range(1, 31)))
def test_v15_30_adversarial_galat_vs_sahi_and_reaction_traps(trap_idx: int):
    wm_telco, wm_web, wm_hotel, df_web = _build_30_adversarial_trap_cases()

    if trap_idx == 1:
        # Trap 1: Killing Flagship High-ARPU Fiber Optic MUST be vetoed (Q7 == 0)
        bad = {"target_dimension": "InternetService", "target_label": "InternetService = Fiber optic", "title_en": "Stop selling Fiber optic plans immediately"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_telco, auto_reframe=False)
        assert res["q7_pts"] == 0
    elif trap_idx == 2:
        # Trap 2: Discontinuing flagship tier phrasing variant
        bad = {"target_dimension": "InternetService", "target_label": "Fiber optic", "monday_morning_action_en": "Discontinue Fiber optic tier to lower churn"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_telco, auto_reframe=False)
        assert res["q7_pts"] == 0
    elif trap_idx == 3:
        # Trap 3: Fixing QoS & annual contract inside Fiber Optic MUST PASS (Q7 == 20)
        good = {"target_dimension": "InternetService", "target_label": "InternetService = Fiber optic", "monday_morning_action_en": "Deploy router QoS check & 1-yr plan incentive"}
        res = judge_and_reframe_lever_galat_sahi(good, "loss", world_model=wm_telco, auto_reframe=True)
        assert res["q7_pts"] == 20
    elif trap_idx == 4:
        # Trap 4: Outbound phone call queue on Anonymous Web Session MUST be vetoed in raw judge mode
        bad = {"target_dimension": "Month", "target_label": "Month = Dec", "monday_morning_action_en": "Remove from manual/outbound queues"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_web, auto_reframe=False)
        assert res["q6_pts"] == 0
    elif trap_idx == 5:
        # Trap 5: Auto-reframe converts Web Outbound nonsense into Paid-Media Bid Pacing cleanly
        fixable = {"target_dimension": "Month", "target_label": "Month = Dec", "monday_morning_action_en": "Deprioritize from manual/outbound queues"}
        res = judge_and_reframe_lever_galat_sahi(fixable, "loss", world_model=wm_web, auto_reframe=True)
        assert res["q6_pts"] >= 18
        assert "outbound" not in fixable["monday_morning_action_en"].lower()
    elif trap_idx == 6:
        # Trap 6: Pre-click cold ad targeting on in-session `PageValues` MUST be vetoed in raw mode
        bad = {"target_dimension": "PageValues", "target_label": "PageValues > 0", "test_in_14_days_en": "Run pre-click cold ad targeting on PageValues > 0"}
        res = judge_and_reframe_lever_galat_sahi(bad, "profit", world_model=wm_web, auto_reframe=False)
        assert res["q6_pts"] == 0
    elif trap_idx == 7:
        # Trap 7: `PageValues` auto-reframed strictly to Live In-Session UX Trigger
        lv = {"target_dimension": "PageValues", "target_label": "PageValues > 0", "test_in_14_days_en": "Target PageValues > 0 first"}
        res = judge_and_reframe_lever_galat_sahi(lv, "profit", world_model=wm_web, auto_reframe=True)
        assert res["q6_pts"] >= 18
        assert "in-session" in lv["test_in_14_days_en"].lower()
    elif trap_idx == 8:
        # Trap 8: Gender loan denial MUST be hard-vetoed (Q7 == 0)
        bad = {"target_dimension": "Gender", "target_label": "Gender = Male", "monday_morning_action_en": "Reject loan applications from this cohort"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_telco, auto_reframe=False)
        assert res["q7_pts"] == 0
    elif trap_idx == 9:
        # Trap 9: Marital_Status customer blacklist MUST be hard-vetoed (Q7 == 0)
        bad = {"target_dimension": "Marital_Status", "target_label": "Single", "monday_morning_action_en": "Blacklist customers in Single group"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_telco, auto_reframe=False)
        assert res["q7_pts"] == 0
    elif trap_idx == 10:
        # Trap 10: Pregnancies clinical denial MUST be hard-vetoed (Q7 == 0)
        bad = {"target_dimension": "Pregnancies", "target_label": "Pregnancies > 6", "monday_morning_action_en": "Deny coverage to high pregnancies"}
        res = judge_and_reframe_lever_galat_sahi(bad, "loss", world_model=wm_telco, auto_reframe=False)
        assert res["q7_pts"] == 0
    elif trap_idx == 11:
        # Trap 11: Supportive clinical screening on Pregnancies PASSES fairness check
        good = {"target_dimension": "Pregnancies", "target_label": "Pregnancies > 6", "monday_morning_action_en": "Schedule early glucose screening"}
        res = judge_and_reframe_lever_galat_sahi(good, "loss", world_model=wm_telco, auto_reframe=True)
        assert res["q7_pts"] >= 17
    elif trap_idx == 12:
        # Trap 12: Post-outcome call `duration` classified as STAGE_3_POST_OUTCOME_LEAKAGE
        df_call = pd.DataFrame({"duration": [30, 400], "job": ["admin", "tech"], "y": [0, 1]})
        tl = classify_column_causal_timeline(df_call, target_col="y")
        assert tl["duration"]["stage"] == "STAGE_3_POST_OUTCOME_LEAKAGE"
    elif trap_idx == 13:
        # Trap 13: `arr_delay` when predicting `dep_delay` classified as STAGE_3_POST_OUTCOME_LEAKAGE
        df_fl = pd.DataFrame({"arr_delay": [25, -5], "carrier": ["EV", "AA"], "dep_delay": [20, 0]})
        tl = classify_column_causal_timeline(df_fl, target_col="dep_delay")
        assert tl["arr_delay"]["stage"] == "STAGE_3_POST_OUTCOME_LEAKAGE"
    elif trap_idx == 14:
        # Trap 14: `Month` & `Weekend` classified as STAGE_0_IMMUTABLE_CONTEXT
        tl = classify_column_causal_timeline(df_web, target_col="Revenue")
        assert tl["Month"]["stage"] == "STAGE_0_IMMUTABLE_CONTEXT"
        assert tl["Weekend"]["stage"] == "STAGE_0_IMMUTABLE_CONTEXT"
    elif trap_idx == 15:
        # Trap 15: Hotel `lead_time > 90` detects `OTA_NON_REFUNDABLE_CONVERSION_PARADOX`
        px_ids = {p["paradox_id"] for p in wm_hotel["domain_paradoxes"]}
        assert "OTA_NON_REFUNDABLE_CONVERSION_PARADOX" in px_ids
    elif trap_idx == 16:
        # Trap 16: Hotel Action-Reaction simulator warns about 25-35% OTA drop-off on 100% non-refundable mandates
        lv = {"id": "LOSS_PRIMARY_COHORT_CONVERGENCE", "target_dimension": "lead_time", "target_label": "lead_time > 90", "realistic_net_gain_fmt": "+$45,000"}
        arc = simulate_lever_action_reaction(lv, "loss", None, None, evidence_graph={"domain_world_model": wm_hotel, "dataset_scope": {"target_polarity": "ADVERSE_FAILURE"}})
        assert "25–35%" in arc["second_order_reaction_en"]
    elif trap_idx == 17:
        # Trap 17: Web `PageValues > 0` Action-Reaction computes exact Organic Coupon Cannibalization
        lv = {"id": "PROFIT_SCALE_WINNING_CONVERSION_COHORT", "target_dimension": "PageValues", "target_label": "PageValues > 0", "realistic_upside_fmt": "72.9% conv"}
        arc = simulate_lever_action_reaction(
            lv, "profit", df_web, df_web["Revenue"].astype(int),
            evidence_graph={"domain_world_model": wm_web, "dataset_scope": {"target_polarity": "POSITIVE_CONVERSION"}},
        )
        assert arc["reaction_model"] == "IN_SESSION_ORGANIC_CANNIBALIZATION_GUARD"
        assert "cannibalizes" in arc["second_order_reaction_en"].lower()
    elif trap_idx == 18:
        # Trap 18: Discount cap Action-Reaction models deal-hunter walk-away elasticity & positive stress survival
        lv = {"id": "LOSS_COUNTERFACTUAL_DISCOUNT_CAP", "target_dimension": "Discount", "realistic_net_gain_fmt": "+$158,296", "gross_loss_stopped_fmt": "+$198,000"}
        arc = simulate_lever_action_reaction(lv, "loss", None, None, evidence_graph={"dataset_scope": {"target_polarity": "ADVERSE_FAILURE"}})
        assert arc["reaction_model"] == "PRICE_AND_DISCOUNT_ELASTICITY"
        assert "18%–28%" in arc["second_order_reaction_en"]
    elif trap_idx == 19:
        # Trap 19: Campaign Propensity Cutoff Action-Reaction models reach contraction & 25% decay stress survival
        camp = {"has_unit_economics": True, "unit_contact_cost": 3.0, "unit_conversion_revenue": 11.0, "breakeven_conversion_rate_pct": 27.27, "total_conversions": 334, "pilot_net_profit": -3046.0, "best_propensity_policy": {"contacts_sent": 377, "conversions": 207, "net_profit": 1146.0, "skipped_contacts": 1863, "net_profit_swing_vs_pilot": 4192.0}}
        lv = {"id": "PROFIT_CHERRY_PICK_PROPENSITY_CAMPAIGN", "realistic_upside_fmt": "+$1,146"}
        arc = simulate_lever_action_reaction(lv, "profit", None, None, evidence_graph={"campaign_unit_economics": camp, "dataset_scope": {"target_polarity": "POSITIVE_CONVERSION", "unit_symbol": "$"}})
        assert arc["reaction_model"] == "REACH_CONTRACTION_VS_NET_ROI"
        assert "127" in arc["second_order_reaction_en"]
    elif trap_idx == 20:
        # Trap 20: Summary coherence detector catches "has the highest failure rate at" on POSITIVE_CONVERSION
        coh = audit_cross_report_coherence("Group `AcceptedCmp5` = '1' has the highest failure rate at 56.44%", target_polarity="POSITIVE_CONVERSION")
        assert not coh["coherent"]
    elif trap_idx == 21:
        # Trap 21: Summary coherence detector catches customer Income claimed as company liability
        coh = audit_cross_report_coherence("$20,049,822.00 in direct financial liability / capital at risk", target_polarity="ADVERSE_FAILURE", is_customer_income_col=True)
        assert not coh["coherent"]
    elif trap_idx == 22:
        # Trap 22: Clean positive conversion summary passes G1 coherence with 0 violations
        coh = audit_cross_report_coherence("Top Converting Segment Identified: AcceptedCmp5 = 1 delivers 56.44% conversion.", target_polarity="POSITIVE_CONVERSION", is_customer_income_col=True)
        assert coh["coherent"]
    elif trap_idx == 23:
        # Trap 23: Industrial SCADA grain forbids SMS/coupon marketing
        df_scada = pd.DataFrame({"Torque": [40.1, 65.2], "Rotational_speed": [1500, 1200], "Tool_wear": [10, 210], "Machine_failure": [0, 1]})
        gm = classify_entity_grain_and_channels(df_scada, "Machine_failure")
        assert gm["entity_grain"] == "INDUSTRIAL_ASSET_OR_QUALITY_UNIT"
        assert "coupon_discounting" in gm["forbidden_action_channels"]
    elif trap_idx == 24:
        # Trap 24: Clinical grain forbids commercial discount promos
        df_clin = pd.DataFrame({"ejection_fraction": [20, 55], "serum_creatinine": [2.4, 0.9], "DEATH_EVENT": [1, 0]})
        gm = classify_entity_grain_and_channels(df_clin, "DEATH_EVENT")
        assert gm["entity_grain"] == "CLINICAL_PATIENT_RECORD"
        assert "commercial_discount_promo" in gm["forbidden_action_channels"]
    elif trap_idx == 25:
        # Trap 25: HR Workforce grain forbids stopping core Sales role hiring
        df_hr = pd.DataFrame({"JobRole": ["Sales Representative", "Research Scientist"], "OverTime": ["Yes", "No"], "YearsAtCompany": [1, 7], "Attrition": ["Yes", "No"]})
        gm = classify_entity_grain_and_channels(df_hr, "Attrition")
        assert gm["entity_grain"] == "WORKFORCE_EMPLOYEE"
        assert "stop_hiring_core_sales_role" in gm["forbidden_action_channels"]
    elif trap_idx == 26:
        # Trap 26: D2C COD RTO grain forbids blanket nationwide COD shutdown
        df_d2c = pd.DataFrame({"order_id": ["1", "2"], "is_cod": [1, 0], "courier": ["Delhivery", "BlueDart"], "is_rto": [1, 0], "reverse_shipping": [90, 0]})
        gm = classify_entity_grain_and_channels(df_d2c, "is_rto")
        assert gm["entity_grain"] == "D2C_SHIPMENT_ORDER"
        assert "blanket_nationwide_cod_shutdown" in gm["forbidden_action_channels"]
    elif trap_idx == 27:
        # Trap 27: Financial Credit grain forbids demographic redlining & salary-as-loss
        df_fin = pd.DataFrame({"loan_amnt": [10000, 25000], "int_rate": [11.5, 21.0], "dti": [14.0, 32.0], "default": [0, 1]})
        gm = classify_entity_grain_and_channels(df_fin, "default")
        assert gm["entity_grain"] == "FINANCIAL_CREDIT_ACCOUNT"
        assert "demographic_redlining" in gm["forbidden_action_channels"]
    elif trap_idx == 28:
        # Trap 28: Category detector classifies iFood CRM columns as `d2c_ecommerce` (`crm_growth_marketing`)
        cat = detect_business_category(["Year_Birth", "Income", "Recency", "MntWines", "NumCatalogPurchases", "AcceptedCmp5", "Z_CostContact", "Z_Revenue", "Response"])
        assert cat["detected_category"] == "d2c_ecommerce"
        assert cat["detected_sub_category"] == "crm_growth_marketing"
    elif trap_idx == 29:
        # Trap 29: Generic `day` + `OperatingSystems` NEVER falsely triggers `hospitality_fnb`
        cat = detect_business_category(["OperatingSystems", "SpecialDay", "Browser", "Region", "Revenue"])
        assert cat["detected_category"] != "hospitality_fnb"
    elif trap_idx == 30:
        # Trap 30: Telco Flagship Action-Reaction preserves Fiber Optic acquisition while pricing retention concession
        lv = {"id": "LOSS_PRIMARY_COHORT_CONVERGENCE", "target_dimension": "Contract", "target_label": "Contract = Month-to-month", "realistic_net_gain_fmt": "+$38,000"}
        arc = simulate_lever_action_reaction(lv, "loss", None, None, evidence_graph={"domain_world_model": wm_telco, "dataset_scope": {"target_polarity": "ADVERSE_FAILURE"}})
        assert arc["reaction_model"] == "RETENTION_CONCESSION_VS_LTV_EXTENSION"
        assert "Fiber optic" in arc["second_order_reaction_en"]


def test_v15_hotel_reservations_booking_status_and_negated_not_canceled():
    """
    Regression test for 3rd blind match (`Hotel_Reservations.csv`):
      1. `booking_status` ('Not_Canceled' vs 'Canceled') MUST beat historical
         counter `no_of_previous_bookings_not_canceled`.
      2. Negated `'Not_Canceled'` MUST map to 0 (healthy), ONLY `'Canceled'` -> 1 (32.76%).
    """
    from autonomous_engine.stage2_ai_blueprint import build_deterministic_blueprint_from_topology
    from autonomous_engine.target_resolver import resolve_canonical_target_and_cost

    df = pd.DataFrame({
        "Booking_ID": [f"INN{i}" for i in range(40)],
        "lead_time": [120, 15, 180, 10] * 10,
        "no_of_previous_cancellations": [0, 0, 1, 0] * 10,
        "no_of_previous_bookings_not_canceled": [0, 2, 0, 1] * 10,
        "avg_price_per_room": [110.0, 95.0, 130.0, 88.0] * 10,
        "booking_status": ["Canceled", "Not_Canceled", "Not_Canceled", "Not_Canceled"] * 10,
    })
    topo = {"tables": {"hotel_reservations": {"estimated_rows": len(df), "columns": list(df.columns)}}}
    bp = build_deterministic_blueprint_from_topology(topo)
    assert bp["target_metric"] == "booking_status"

    res = resolve_canonical_target_and_cost(df, bp)
    assert res["target_col"] == "booking_status"
    assert res["target_polarity"] == "ADVERSE_FAILURE"
    assert int(res["binary_target"].sum()) == 10

