"""
V14.0 Target-Polarity Intelligence, Campaign Unit-Economics Break-Even Engine,
Data-Hygiene Outlier Radar, and Critic Q0 Polarity Veto Test Suite.
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd

from autonomous_engine.adversarial_profit_critic import interrogate_and_harden_profit_loss_mind
from autonomous_engine.campaign_unit_economics import (
    detect_campaign_unit_economics,
    scan_data_hygiene_anomalies,
)
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.conversational_qa_engine import ConversationalBusinessQAEngine
from autonomous_engine.profit_loss_human_mind import build_and_persist_human_profit_loss_mind
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost, resolve_target_polarity
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    verify_strategy_grounding,
)


def test_v14_target_polarity_detection_never_confuses_wins_and_losses():
    # Positive conversion targets
    assert resolve_target_polarity("Response", "Response == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("subscribed", "subscribed == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("converted", "converted == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("y", "y == yes") == "POSITIVE_CONVERSION"

    # Adverse targets stay ADVERSE_FAILURE
    assert resolve_target_polarity("Churn", "Churn == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("is_canceled", "is_canceled == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Profit", "Profit < 0 (Money-Losing / Negative Profit Orders)") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Survived", "Survived == 0 (Casualty / Mortality)") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("dep_delay", "dep_delay > 15 mins (Flight Delay)") == "ADVERSE_FAILURE"


def test_v14_q0_polarity_veto_kills_180_degree_inverted_levers():
    evidence = {
        "dataset_scope": {
            "total_rows": 2240,
            "baseline_rate_pct": 14.91,
            "target_col": "Response",
            "target_polarity": "POSITIVE_CONVERSION",
            "is_financial": False,
        },
        "unified_domain": {"domain_key": "general_operations"},
        "multivariate_causal": {
            "independent_drivers": [{"dimension": "Teenhome", "segment": "0", "unadjusted_rate_pct": 20.47}],
            "protective_benchmarks": [{"dimension": "Education", "segment": "Basic", "unadjusted_rate_pct": 3.70}],
            "causal_chain": {},
        },
    }
    bad_pl = {
        "loss_cutting_levers": [
            {
                "id": "LOSS_PRIMARY_COHORT_CONVERGENCE",
                "target_dimension": "Teenhome",
                "target_label": "Teenhome = 0",
                "title_en": "Plug #1 Operational Bleed in `Teenhome = 0`",
                "realistic_net_gain_fmt": "100 records saved",
                "honest_friction_cost": "test",
                "breakeven_rule": "test",
            }
        ],
        "profit_creation_levers": [
            {
                "id": "PROFIT_CLONE_PROTECTIVE_BLUEPRINT",
                "target_dimension": "Education",
                "target_label": "Education = Basic",
                "title_en": "Shift Marketing Mix Toward High-Win `Education = Basic`",
                "realistic_upside_fmt": "38 records",
            }
        ],
    }
    out = interrogate_and_harden_profit_loss_mind(
        bad_pl,
        evidence_graph=evidence,
        money_meta={"money_class": "NON_MONETARY"},
    )
    audit = out["adversarial_critic_audit"]
    assert audit["killed_levers_count"] == 2
    assert len(out["loss_cutting_levers"]) == 0
    assert len(out["profit_creation_levers"]) == 0


def test_v14_ifood_campaign_unit_economics_and_hygiene_radar(tmp_path: Path):
    csv_path = Path("human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv")
    if csv_path.exists():
        df = pd.read_csv(csv_path, sep=";")
    else:
        rng = np.random.RandomState(42)
        n = 500
        cmp5 = rng.choice([0, 1], size=n, p=[0.9, 0.1])
        rec = rng.randint(0, 99, size=n)
        prob = np.where(cmp5 == 1, 0.65, np.where(rec <= 19, 0.30, 0.08))
        df = pd.DataFrame({
            "ID": np.arange(n),
            "Year_Birth": np.where(np.arange(n) == 0, 1893, rng.randint(1955, 1995, size=n)),
            "Education": rng.choice(["Graduation", "Basic", "PhD"], size=n, p=[0.6, 0.1, 0.3]),
            "Marital_Status": np.where(np.arange(n) < 2, "YOLO", rng.choice(["Married", "Single"], size=n)),
            "Income": np.where(np.arange(n) == 5, 666666.0, np.where(np.arange(n) < 3, np.nan, rng.normal(52000, 12000, size=n))),
            "Recency": rec,
            "AcceptedCmp5": cmp5,
            "Z_CostContact": 3,
            "Z_Revenue": 11,
            "Response": (rng.rand(n) < prob).astype(int),
        })

    canon = resolve_canonical_target_and_cost(df)
    assert canon["target_col"] == "Response"
    assert canon["target_polarity"] == "POSITIVE_CONVERSION"

    ceg = build_and_persist_canonical_evidence_graph(
        df,
        binary_target=canon["binary_target"],
        out_dir=tmp_path,
        target_col=canon["target_col"],
        cost_col=canon["cost_col"],
        target_polarity=canon["target_polarity"],
    )
    econ = ceg["campaign_unit_economics"]
    assert econ["has_unit_economics"] is True
    assert abs(econ["breakeven_conversion_rate_pct"] - 27.27) < 0.05
    if csv_path.exists():
        assert econ["pilot_net_profit"] == -3046.0
    assert econ["best_propensity_policy"]["net_profit"] > 0

    hyg = ceg["data_hygiene_anomalies"]
    a_types = {a["type"] for a in hyg["anomalies"]}
    assert "IMPOSSIBLE_BIRTH_YEAR" in a_types
    assert "EXTREME_NUMERIC_OUTLIER" in a_types

    strat = build_and_persist_universal_strategy(ceg, out_dir=tmp_path, use_llm=False)
    assert strat["operational_physics_archetype"] == "CONVERSION_AND_GROWTH_TARGETING"
    ok_s, viols_s = verify_strategy_grounding(strat, ceg)
    assert ok_s, f"Strategy grounding failed: {viols_s}"

    pl = build_and_persist_human_profit_loss_mind(df, canon["binary_target"], ceg, out_dir=tmp_path, use_llm=False)
    assert pl["money_semantics"]["money_class"] == "CAMPAIGN_UNIT_ECONOMICS"
    assert pl["adversarial_critic_audit"]["adversarial_rigor_score"] >= 90
    assert len(pl["loss_cutting_levers"]) >= 1
    assert len(pl["profit_creation_levers"]) >= 1
    # Never prefix 'events' as currency on campaign unit-economics P&L!
    assert "events" not in str(pl.get("human_mind_verdict_en", "")).lower()
    # Never recommend scaling dead Education=Basic (3.7%) as a winner!
    for pv in pl["profit_creation_levers"]:
        assert "Basic" not in str(pv.get("title_en"))


def test_v14_ask_ai_ranks_discount_cap_above_residual_reprice(tmp_path: Path):
    df_mini = pd.DataFrame({
        "Sub-Category": ["Tables", "Supplies", "Paper", "Tables"],
        "Sales": [1000.0, 800.0, 200.0, 900.0],
        "Profit": [-250.0, -120.0, 80.0, -300.0],
        "Discount": [0.4, 0.1, 0.0, 0.5],
    })
    df_mini.to_parquet(tmp_path / "bi_ready_fact.parquet", index=False)
    (tmp_path / "profit_loss_human_mind.json").write_text(
        json.dumps({
            "loss_cutting_levers": [
                {
                    "id": "LOSS_BLEEDING_SEGMENTS_REPRICE",
                    "target_dimension": "Sub-Category",
                    "target_label": "Sub-Category = Supplies",
                    "title_en": "Reprice Supplies — Incremental After Discount Cap",
                    "monday_morning_action_en": "Lift price +6.5%",
                    "realistic_net_gain_fmt": "+$4,005",
                    "breakeven_rule": "test",
                    "lever_survival_score": 99,
                },
                {
                    "id": "LOSS_COUNTERFACTUAL_DISCOUNT_CAP",
                    "target_dimension": "Discount",
                    "target_label": "Discount > 20%",
                    "title_en": "Enforce Hard 20% Discount Ceiling",
                    "monday_morning_action_en": "Lock Discount <= 20%",
                    "realistic_net_gain_fmt": "+$158,296",
                    "breakeven_rule": "test",
                    "lever_survival_score": 100,
                },
            ],
            "profit_creation_levers": [],
        }),
        encoding="utf-8",
    )
    with ConversationalBusinessQAEngine(tmp_path) as qa:
        note = qa._build_prescriptive_pnl_note("Which sub-category loses the most money and what discount cap fixes it?", "english")
        assert "Discount <= 20%" in note
        assert "Hard 20% Discount Ceiling" in note


def test_v14_online_shoppers_boolean_revenue_not_operatingsystems_substring():
    """
    Regression test for blind-match bug caught on UCI Online Shoppers Intention:
    1) Substring 'rating' MUST NOT match inside 'OperatingSystems'.
    2) Boolean 'Revenue' (True/False) MUST resolve as POSITIVE_CONVERSION target.
    3) Numeric dollar 'Revenue' (underperformance) still stays ADVERSE_FAILURE.
    4) profit_loss_human_mind._find_col MUST NOT mistake boolean Revenue for numeric $.
    """
    from pathlib import Path
    from autonomous_engine.target_resolver import resolve_canonical_target_and_cost, resolve_target_polarity
    from autonomous_engine.profit_loss_human_mind import _find_col
    from autonomous_engine.stage2_ai_blueprint import build_deterministic_blueprint_from_topology

    csv_path = Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match/online_shoppers_intention.csv")
    if csv_path.exists():
        df = pd.read_csv(csv_path)
    else:
        df = pd.DataFrame({
            "Administrative": [0, 2, 1, 4, 0, 3] * 10,
            "PageValues": [0.0, 25.4, 0.0, 42.1, 0.0, 18.2] * 10,
            "BounceRates": [0.2, 0.01, 0.15, 0.0, 0.18, 0.02] * 10,
            "Month": ["May", "Nov", "May", "Nov", "Mar", "Nov"] * 10,
            "OperatingSystems": [1, 2, 3, 2, 4, 1] * 10,
            "Browser": [1, 2, 1, 2, 5, 2] * 10,
            "Weekend": [False, True, False, False, True, False] * 10,
            "Revenue": [False, True, False, True, False, True] * 10,
        })

    # Also test deterministic Stage 2 blueprint against OperatingSystems poisoning!
    topo = {
        "tables": {
            "online_shoppers_intention": {
                "estimated_rows": len(df),
                "columns": list(df.columns),
            }
        }
    }
    bp = build_deterministic_blueprint_from_topology(topo)
    assert bp["target_metric"] != "OperatingSystems"
    assert bp["target_metric"] == "Revenue"

    res = resolve_canonical_target_and_cost(df, bp)
    assert res["target_col"] == "Revenue"
    assert res["target_polarity"] == "POSITIVE_CONVERSION"
    assert res["is_financial"] is False
    assert _find_col(df, ("sales", "revenue")) is None

    # Numeric dollar Revenue <= 100.0 (distressed numeric) MUST stay ADVERSE_FAILURE
    assert resolve_target_polarity("Revenue", "Revenue <= 100.00") == "ADVERSE_FAILURE"


def test_positive_conversion_manifest_metric_directions_and_labels(tmp_path: Path):
    """Manifest directions & labels MUST flip to maximize Positive Conversions / Conversion Rate % on POSITIVE_CONVERSION."""
    from autonomous_engine.stage6_semantic_viz_synthesizer import generate_semantic_metrics_manifest
    from autonomous_engine.target_resolver import resolve_canonical_target_and_cost

    df_conv = pd.DataFrame({
        "channel": ["Organic", "Paid", "Organic", "Email", "Paid", "Email"],
        "campaign_spend_usd": [120.0, 450.0, 200.0, 310.0, 180.0, 500.0],
        "converted": [1, 0, 1, 1, 0, 1],
    })
    canon = resolve_canonical_target_and_cost(df_conv)
    assert canon["target_polarity"] == "POSITIVE_CONVERSION"
    out_dir = tmp_path / "conv_out"
    out_dir.mkdir()
    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir,
        df_fact=df_conv,
        target_col="converted",
        cost_col=canon["cost_col"],
        prim_dim="channel",
        sec_dim=None,
        canonical=canon,
    )
    assert mf["target_outcome"]["target_polarity"] == "POSITIVE_CONVERSION"
    by_id = {m["id"]: m for m in mf["certified_metrics"]}
    assert by_id["m_target_events"]["direction"] == "maximize"
    assert by_id["m_target_events"]["name"] == "Positive Conversions"
    assert by_id["m_adverse_rate"]["direction"] == "maximize"
    assert by_id["m_adverse_rate"]["name"] == "Conversion Rate %"
    assert by_id["m_system_reliability"]["direction"] == "minimize"
    assert by_id["m_system_reliability"]["name"] == "Non-Conversion Rate %"
    if "m_adverse_capital_drag" in by_id:
        assert by_id["m_adverse_capital_drag"]["direction"] == "maximize"
        assert "Capital Drag" not in by_id["m_adverse_capital_drag"]["name"]


def test_ifood_personal_income_excluded_from_canonical_cost_col(tmp_path: Path):
    """Customer household Income on iFood / conversion campaigns MUST NOT become cost_col or company capital drag."""
    from autonomous_engine.adversarial_profit_critic import classify_money_semantics
    from autonomous_engine.business_action_exporter import generate_plain_business_summary
    from autonomous_engine.target_resolver import resolve_canonical_target_and_cost

    df_ifood = pd.DataFrame({
        "ID": list(range(1, 31)),
        "Education": (["Graduation", "PhD", "Master", "Graduation", "Basic", "PhD"] * 5),
        "Income": [58138.0, 46344.0, 71613.0, 26646.0, 58293.0, 62513.0] * 5,
        "AcceptedCmp5": [1, 0, 0, 0, 0, 1] * 5,
        "Z_CostContact": [3] * 30,
        "Z_Revenue": [11] * 30,
        "Response": [1, 0, 0, 0, 0, 1] * 5,
    })
    canon = resolve_canonical_target_and_cost(df_ifood)
    assert canon["target_col"] == "Response"
    assert canon["target_polarity"] == "POSITIVE_CONVERSION"
    assert canon["cost_col"] is None
    assert canon["is_financial"] is False

    # Also verify Plain Business Summary never renders '+events912.00' / 'events-3,046.00' on campaign P&L!
    sum_p = generate_plain_business_summary(df_ifood, tmp_path)
    sum_txt = sum_p.read_text(encoding="utf-8")
    assert "+events" not in sum_txt and "events-" not in sum_txt, "Literal 'events' currency prefix leaked into iFood summary!"

    # Direct money-semantics check: bare Income in CRM/Banking is CUSTOMER_PERSONAL_INCOME, never payroll!
    assert classify_money_semantics("Income", domain_key="d2c_ecommerce")["money_class"] == "CUSTOMER_PERSONAL_INCOME"
    assert classify_money_semantics("MonthlyIncome", domain_key="hr_workforce")["money_class"] == "PAYROLL_EXPOSURE"


def test_airline_passenger_satisfaction_vs_flight_delay_vocab():
    """Airline satisfaction target MUST emit passenger CX text, while flight delay target keeps delayed flights text."""
    from autonomous_engine.column_semantic_profiler import resolve_unified_domain
    from autonomous_engine.human_analyst_narrator import infer_domain_vocab

    cols_cx = [
        "Gender", "Customer Type", "Type of Travel", "Class", "Flight Distance",
        "Inflight wifi service", "Online boarding", "Seat comfort",
        "Departure Delay in Minutes", "Arrival Delay in Minutes", "satisfaction",
    ]
    dom_cx = resolve_unified_domain(cols_cx, target_col="satisfaction", is_financial=False)
    assert dom_cx["domain_key"] == "aviation"
    assert dom_cx["stage7_ontology_key"] == "aviation_airlines"
    assert dom_cx["vocab"]["entity_en"] == "passengers"
    assert "dissatisfaction" in dom_cx["vocab"]["fail_en"].lower()
    assert "delayed" not in dom_cx["vocab"]["fail_en"].lower()

    voc_cx = infer_domain_vocab(cols_cx, target_col="satisfaction", is_financial=False)
    assert voc_cx["entity_en"] == "passengers"
    assert "dissatisfaction" in voc_cx["fail_en"].lower()
    assert "delayed" not in voc_cx["fail_en"].lower()

    cols_delay = ["Airline", "Flight", "AirportFrom", "AirportTo", "dep_delay"]
    dom_delay = resolve_unified_domain(cols_delay, target_col="dep_delay", is_financial=False)
    voc_delay = infer_domain_vocab(cols_delay, target_col="dep_delay", is_financial=False)
    assert dom_delay["vocab"]["entity_en"] == "flights"
    assert "delayed" in dom_delay["vocab"]["fail_en"].lower()
    assert voc_delay["entity_en"] == "flights"
    assert "delayed" in voc_delay["fail_en"].lower()


