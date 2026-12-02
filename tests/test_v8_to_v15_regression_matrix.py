"""
=============================================================================
DATAX-RAY V8–V15.1 MANDATORY REGRESSION MATRIX & EVIDENCE AUDIT GATE
=============================================================================
Step 04 (+ Step 03 fail-closed evidence verification) single-suite matrix
covering every critical engine generation on 100% self-contained data:
  - V8    : Cashflow/Udhaar Aging, Side-by-Side Comparator, Goal Pace Tracker, Multi-Sheet Excel
  - V9    : Principal Analyst / Canonical Evidence Graph & Lineage Invariants
  - V10-11: Universal Business Strategist, Operational Physics, Mastermind Cognitive Graph
  - V12-13: Counterfactual Profit/Loss Mind, Hostile CFO 5Q Critic & Money Semantics
  - V14   : Target Polarity (`Response=1` / `Revenue=True` vs `Churn=1`) & Campaign Direction
  - V15   : Domain Causal World Model, Galat-vs-Sahi Judge & Action-Reaction Simulator
  - V15.1 : Retail POS Money Semantics (`SPEND` vs `SALES_AREA_SIZE_NUM`) & Volume Leakage
  - Step 3: Fail-closed Evidence Artifact & Anti-Hallucination Audit Gate
=============================================================================
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from autonomous_engine.action_reaction_simulator import simulate_lever_action_reaction
from autonomous_engine.adversarial_profit_critic import (
    classify_money_semantics,
    interrogate_and_harden_profit_loss_mind,
)
from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.cashflow_udhaar_engine import run_cashflow_udhaar_radar
from autonomous_engine.column_semantic_profiler import is_valid_monetary_column
from autonomous_engine.domain_causal_world_model import build_domain_world_model
from autonomous_engine.domain_sanity_judge import judge_and_reframe_lever_galat_sahi
from autonomous_engine.excel_multisheet_cleaner import clean_and_merge_excel_workbook
from autonomous_engine.goal_pace_tracker import evaluate_goal_pace, save_goal_config
from autonomous_engine.mastermind_cognitive_brain import build_mastermind_cognitive_graph
from autonomous_engine.multivariate_causal_engine import run_multivariate_causal_analysis
from autonomous_engine.profit_loss_human_mind import (
    build_and_persist_human_profit_loss_mind,
    verify_profit_loss_grounding,
)
from autonomous_engine.side_by_side_comparator import (
    list_compare_options,
    run_side_by_side_comparison,
)
from autonomous_engine.target_resolver import (
    is_deterministic_target_leakage,
    resolve_canonical_target_and_cost,
    resolve_target_polarity,
)
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    classify_operational_physics,
    verify_strategy_grounding,
)


def _build_superstore_ar_dataset(n: int = 800) -> pd.DataFrame:
    """Self-contained synthetic commerce + AR dataset with real discount cliff & star category."""
    rng = np.random.default_rng(2026)
    subcat = rng.choice(["Tables", "Copiers", "Binders", "Chairs"], size=n, p=[0.22, 0.14, 0.34, 0.30])
    disc = np.where(
        subcat == "Tables",
        rng.choice([0.0, 0.30, 0.45], size=n, p=[0.2, 0.4, 0.4]),
        np.where(subcat == "Copiers", rng.choice([0.0, 0.10], size=n, p=[0.85, 0.15]), rng.choice([0.0, 0.10, 0.25], size=n, p=[0.5, 0.3, 0.2])),
    )
    sales = np.where(subcat == "Copiers", rng.uniform(550.0, 1400.0, size=n), rng.uniform(90.0, 420.0, size=n)).round(2)
    base_margin = np.where(subcat == "Copiers", 0.36, np.where(subcat == "Tables", 0.08, 0.22))
    profit = np.round(sales * (base_margin - disc * 0.95), 2)
    is_loss = (profit < 0).astype(int)
    days_overdue = np.where(is_loss == 1, rng.choice([18, 45, 75, 110], size=n), 0)
    return pd.DataFrame({
        "order_date": pd.date_range("2025-01-01", "2025-06-30", periods=n).strftime("%Y-%m-%d"),
        "party_name": rng.choice(["Metro Retail", "Kiran Distributors", "Apex Traders", "Beacon Mart"], size=n),
        "region": np.where(disc > 0.20, "West_Zone", rng.choice(["North_Zone", "South_Zone"], size=n)),
        "Sub-Category": subcat,
        "Discount": disc,
        "Sales": sales,
        "Profit": profit,
        "days_overdue": days_overdue,
        "is_unpaid_or_loss": is_loss,
    })


def test_matrix_v8_to_v15_end_to_end_contract(tmp_path: Path):
    """Runs V8 -> V9 -> V10/V11 -> V12/V13 -> V15 sequentially on one audited dataset."""
    df = _build_superstore_ar_dataset(800)
    y = df["is_unpaid_or_loss"]
    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)

    # --- V8: Cashflow Radar, Comparator & Goal Pace ---
    wb_path = tmp_path / "v8_multi.xlsx"
    with pd.ExcelWriter(wb_path, engine="openpyxl") as writer:
        pd.DataFrame([["Summary Cover", None], ["Total", 100]]).to_excel(writer, sheet_name="Summary", header=False, index=False)
        pd.DataFrame([["Inv No.", "Amt."], ["INV-1", "1000"], ["Grand Total", "1000"]]).to_excel(writer, sheet_name="Jan", header=False, index=False)
    cleaned = clean_and_merge_excel_workbook(wb_path)
    assert cleaned["receipt"]["rows_final"] == 1

    cf = run_cashflow_udhaar_radar(
        df,
        output_dir=out_dir,
        canonical_target={"target_col": "is_unpaid_or_loss", "cost_col": "Sales", "binary_target": y},
        currency_symbol="$",
        is_financial=True,
    )
    assert cf["is_applicable"] is True
    assert len(cf["aging_buckets"]) == 4

    opts = list_compare_options(df, {"target_col": "is_unpaid_or_loss", "cost_col": "Sales"})
    assert opts["has_periods"] is True
    cmp_res = run_side_by_side_comparison(
        df,
        mode="segment",
        dimension="Sub-Category",
        value_a="Copiers",
        value_b="Tables",
        canonical_target={"target_col": "is_unpaid_or_loss", "cost_col": "Sales", "binary_target": y},
        currency_symbol="$",
        is_financial=True,
    )
    assert cmp_res["deltas"]["is_statistically_significant"] is True

    goal_store = tmp_path / "goals.json"
    save_goal_config("t_matrix", "run_matrix", sales_target=250_000, max_problem_rate_pct=15.0, max_at_risk_budget=40_000, store_path=goal_store)
    goal_pace = evaluate_goal_pace(
        df,
        {
            "is_financial": True,
            "unit_symbol": "$",
            "total_portfolio_volume": float(df["Sales"].sum()),
            "total_capital_drag": float(df.loc[y == 1, "Sales"].sum()),
            "overall_adverse_rate_pct": round(float(y.mean()) * 100.0, 2),
            "total_records": len(df),
        },
        tenant_id="t_matrix",
        run_id="run_matrix",
        store_path=goal_store,
    )
    assert goal_pace["is_custom_saved"] is True and len(goal_pace["gauges"]) == 3

    # --- V9: Canonical Evidence Graph & Lineage ---
    ceg = build_and_persist_canonical_evidence_graph(
        df, y, out_dir=out_dir, target_col="is_unpaid_or_loss", cost_col="Sales", unit_symbol="$"
    )
    assert (out_dir / "canonical_evidence_graph.json").exists()
    assert ceg["dataset_scope"]["total_rows"] == len(df)
    assert ceg["dataset_scope"]["target_polarity"] == "ADVERSE_FAILURE"
    assert len(ceg["multivariate_causal"]["capacity_triage_curve"]) >= 1

    # --- V10-V11: Universal Business Strategist + Mastermind Cognitive Graph ---
    physics, _ = classify_operational_physics(ceg, cliffs=[{"column": "Discount", "is_significant": True, "max_delta": 0.35}])
    assert physics in {"UNIT_ECONOMICS_AND_MARGIN_BLEED", "RETENTION_AND_ENGAGEMENT_CLIFF", "QUEUING_AND_CASCADE_BOTTLENECK", "PROCESS_AND_QUALITY_TOLERANCE_CLIFF"}
    strat = build_and_persist_universal_strategy(
        evidence_graph=ceg,
        out_dir=out_dir,
        cliffs=[{"column": "Discount", "is_significant": True, "max_delta": 0.35}],
        use_llm=False,
    )
    s_ok, s_viols = verify_strategy_grounding(strat, ceg)
    assert s_ok, f"V10 strategy grounding failed: {s_viols}"

    mm = build_mastermind_cognitive_graph(evidence_graph=ceg, out_dir=out_dir, strat_dossier=strat)
    assert (out_dir / "mastermind_cognitive_graph.json").exists()
    assert int(mm.get("audited_fact_records", -1)) == len(df)
    assert len(mm.get("mind_3_data_scientist_hypotheses") or []) == 5

    # --- V12-V13: Human Profit/Loss Mind + 5Q Hostile Critic ---
    pl = build_and_persist_human_profit_loss_mind(df_fact=df, binary_target=y, evidence_graph=ceg, out_dir=out_dir, use_llm=False)
    pl_ok, pl_viols = verify_profit_loss_grounding(pl, ceg)
    assert pl_ok, f"V12 P&L grounding failed: {pl_viols}"

    money_meta = classify_money_semantics("Sales", domain_key="retail_commerce")
    hardened = interrogate_and_harden_profit_loss_mind(
        pl, evidence_graph=ceg, money_meta=money_meta, df_fact=df, binary_target=y
    )
    for lv in hardened.get("loss_cutting_levers") or []:
        assert int(lv.get("lever_survival_score", 0)) >= 70
    assert int((hardened.get("adversarial_critic_audit") or {}).get("adversarial_rigor_score", 0)) >= 70

    # --- V15: Domain World-Model, Galat-vs-Sahi Judge & Action-Reaction Simulator ---
    wm = build_domain_world_model(df, binary_target=y, target_col="is_unpaid_or_loss", target_polarity="ADVERSE_FAILURE", cost_col="Sales")
    ceg["domain_world_model"] = wm
    assert wm.get("entity_grain")
    assert len(wm.get("allowed_action_channels") or []) >= 1

    sample_lever = (hardened.get("loss_cutting_levers") or pl.get("loss_cutting_levers") or [{}])[0]
    if sample_lever:
        verdict = judge_and_reframe_lever_galat_sahi(sample_lever, "loss_cutting", world_model=wm, evidence_graph=ceg)
        assert verdict["q6_pts"] >= 0 and verdict["q7_pts"] >= 0
        sim = simulate_lever_action_reaction(sample_lever, "loss_cutting", df_fact=df, binary_target=y, evidence_graph=ceg)
        assert sim.get("first_order_effect_en")
        assert sim.get("second_order_reaction_en")
        assert sim.get("net_equilibrium_output_en")
        assert sim.get("kill_switch_kpi_en")


def test_matrix_v14_target_polarity_and_objective_direction():
    """Step 02 / Step 04 V14 Matrix: Positive outcomes vs adverse outcomes never invert."""
    assert resolve_target_polarity("Response", "Response == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("Revenue", "Revenue == True") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("subscribed", "subscribed == 1") == "POSITIVE_CONVERSION"
    assert resolve_target_polarity("Churn", "Churn == 1") == "ADVERSE_FAILURE"
    assert resolve_target_polarity("Exited", "Exited == 1") == "ADVERSE_FAILURE"

    # Critic Q0 polarity veto must kill inverted 'plug bleed in Response = 1' lever!
    ceg_pos = {
        "dataset_scope": {
            "total_rows": 500,
            "baseline_rate_pct": 18.0,
            "target_col": "Response",
            "target_polarity": "POSITIVE_CONVERSION",
            "is_financial": False,
        },
        "unified_domain": {"domain_key": "general_operations"},
        "multivariate_causal": {
            "independent_drivers": [{"dimension": "Campaign_Tier", "segment": "Gold", "unadjusted_rate_pct": 35.0}],
            "protective_benchmarks": [],
            "causal_chain": {},
        },
    }
    inverted_pl = {
        "loss_cutting_levers": [
            {
                "id": "LOSS_PRIMARY_COHORT_CONVERGENCE",
                "target_dimension": "Campaign_Tier",
                "target_label": "Campaign_Tier = Gold",
                "title_en": "Plug #1 Operational Bleed in `Campaign_Tier = Gold`",
                "realistic_net_gain_fmt": "40 records saved",
                "honest_friction_cost": "test",
                "breakeven_rule": "test",
            }
        ],
        "profit_creation_levers": [],
    }
    res = interrogate_and_harden_profit_loss_mind(
        inverted_pl, evidence_graph=ceg_pos, money_meta=classify_money_semantics("", "general_operations")
    )
    assert len(res.get("loss_cutting_levers") or []) == 0


def test_matrix_v15_1_retail_pos_money_and_leakage_guards():
    """Step 02 / Step 04 V15.1 Matrix: Currency vs physical area & contemporaneous volume leakage."""
    rng = np.random.default_rng(151)
    n = 300
    units = rng.integers(1, 30, size=n)
    price = rng.uniform(2.0, 12.0, size=n).round(2)
    df = pd.DataFrame({
        "STORE_ID": rng.choice([101, 102, 103], size=n),
        "CATEGORY": rng.choice(["CEREAL", "SNACKS", "DAIRY"], size=n),
        "SALES_AREA_SIZE_NUM": rng.integers(25000, 90000, size=n),
        "STORE_AREA_SQFT": rng.integers(25000, 90000, size=n),
        "PARKING_SPACE_QTY": rng.integers(50, 400, size=n),
        "UNITS": units,
        "VISITS": np.maximum(1, units),
        "SPEND": np.round(units * price, 2),
        "PRICE": price,
        "FEATURE": rng.choice([0, 1], size=n),
    })
    assert is_valid_monetary_column("SPEND", df["SPEND"]) is True
    assert is_valid_monetary_column("SALES_AREA_SIZE_NUM", df["SALES_AREA_SIZE_NUM"]) is False
    assert is_valid_monetary_column("STORE_AREA_SQFT", df["STORE_AREA_SQFT"]) is False
    assert is_valid_monetary_column("PARKING_SPACE_QTY", df["PARKING_SPACE_QTY"]) is False

    canon = resolve_canonical_target_and_cost(df, {})
    assert canon["cost_col"] == "SPEND"

    df_mv = df.copy()
    spend_target = (df["SPEND"] > df["SPEND"].median()).astype(int)
    assert is_deterministic_target_leakage("UNITS", df_mv["UNITS"], spend_target, target_col="SPEND") is True
    assert is_deterministic_target_leakage("VISITS", df_mv["VISITS"], spend_target, target_col="SPEND") is True


def test_matrix_step3_mandatory_audit_fails_closed_on_missing_or_tampered_evidence(tmp_path: Path):
    """Step 03 Gate: Tampered/ungrounded evidence or row drift MUST fail closed."""
    df = _build_superstore_ar_dataset(400)
    y = df["is_unpaid_or_loss"]
    out_dir = tmp_path / "audit_out"
    out_dir.mkdir(parents=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp = out_dir / "execution_blueprint.json"
    bp.write_text(json.dumps({"target_metric": "is_unpaid_or_loss"}), encoding="utf-8")

    ceg = build_and_persist_canonical_evidence_graph(
        df, y, out_dir=out_dir, target_col="is_unpaid_or_loss", cost_col="Sales", unit_symbol="$"
    )
    mm = build_mastermind_cognitive_graph(evidence_graph=ceg, out_dir=out_dir)
    assert len(mm["mind_3_data_scientist_hypotheses"]) == 5

    # Clean audit has 0 V9-V12 violations
    clean_audit = run_anti_hallucination_audit(str(out_dir), str(bp))
    assert clean_audit["physics_invariant_violations"] == []

    # Tamper Canonical Evidence Graph row count & Mastermind row count -> MUST FAIL CLOSED!
    bad_ceg = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    bad_ceg["dataset_scope"]["total_rows"] = 999999
    (out_dir / "canonical_evidence_graph.json").write_text(json.dumps(bad_ceg), encoding="utf-8")

    bad_mm = json.loads((out_dir / "mastermind_cognitive_graph.json").read_text(encoding="utf-8"))
    bad_mm["audited_fact_records"] = 999999
    (out_dir / "mastermind_cognitive_graph.json").write_text(json.dumps(bad_mm), encoding="utf-8")

    tampered_audit = run_anti_hallucination_audit(str(out_dir), str(bp))
    viols = tampered_audit["physics_invariant_violations"]
    assert tampered_audit["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Canonical Evidence Graph Row Drift" in v for v in viols)
    assert any("Mastermind Cognitive Graph Row Drift" in v for v in viols)
