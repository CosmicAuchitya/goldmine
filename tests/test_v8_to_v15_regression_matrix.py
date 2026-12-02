"""
=============================================================================
DATAX-RAY V8–V15.1 MANDATORY REGRESSION MATRIX & EVIDENCE AUDIT GATE
=============================================================================
Step 04 (+ Step 03 fail-closed evidence verification) single-suite matrix
covering every critical engine generation on 100% self-contained data:
  - V8    : Cashflow/Udhaar Aging (on `is_unpaid` & actual unpaid invoice balance),
            Side-by-Side Comparator, Goal Pace Tracker, Multi-Sheet Excel
  - V9    : Principal Analyst / Canonical Evidence Graph & Lineage Invariants
  - V10-11: Universal Business Strategist, Operational Physics, Mastermind Cognitive Graph
  - V12-13: Counterfactual Profit/Loss Mind (on `is_loss` & `Profit < 0`), Hostile CFO Critic
  - V14   : Target Polarity (`Response=1` / `Revenue=True` vs `Churn=1`) & Campaign Direction
  - V15   : Domain Causal World Model, Mandatory Galat-vs-Sahi Judge & Action-Reaction Simulator
  - V15.1 : Retail POS Money Semantics (`SPEND` vs `SALES_AREA_SIZE_NUM`) & Volume Leakage
  - Step 3: Fail-closed Evidence Audit (missing artifact, malformed JSON, wrong run/dataset ID,
            row count drift, and tampered financial calculations)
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


def _build_commerce_and_ar_dataset(n: int = 800) -> pd.DataFrame:
    """
    Self-contained synthetic commerce + AR dataset with strictly separated business targets:
      - `is_unpaid` + `invoice_amount` + `unpaid_invoice_balance` + `days_overdue`: Accounts Receivable behavior
      - `is_loss` + `Profit` + `margin_loss_amount`: Negative-profit / discount margin behavior
    """
    rng = np.random.default_rng(2026)

    # 1. Margin / Profit-Loss physics (Tables heavily discounted > 20% lose money; Copiers are high-margin stars)
    subcat = rng.choice(["Tables", "Copiers", "Binders", "Chairs"], size=n, p=[0.22, 0.14, 0.34, 0.30])
    disc = np.where(
        subcat == "Tables",
        rng.choice([0.0, 0.30, 0.45], size=n, p=[0.20, 0.40, 0.40]),
        np.where(
            subcat == "Copiers",
            rng.choice([0.0, 0.10], size=n, p=[0.85, 0.15]),
            rng.choice([0.0, 0.10, 0.25], size=n, p=[0.50, 0.30, 0.20]),
        ),
    )
    sales = np.where(
        subcat == "Copiers",
        rng.uniform(550.0, 1400.0, size=n),
        rng.uniform(90.0, 420.0, size=n),
    ).round(2)
    base_margin = np.where(subcat == "Copiers", 0.36, np.where(subcat == "Tables", 0.08, 0.22))
    profit = np.round(sales * (base_margin - disc * 0.95), 2)
    is_loss = (profit < 0).astype(int)
    margin_loss_amount = np.round(np.maximum(0.0, -profit), 2)

    # 2. Accounts Receivable / Invoice payment physics (distinct from margin loss!)
    parties = rng.choice(["Metro Retail", "Kiran Distributors", "Apex Traders", "Beacon Mart"], size=n, p=[0.30, 0.25, 0.25, 0.20])
    unpaid_prob = np.where(parties == "Kiran Distributors", 0.42, np.where(parties == "Apex Traders", 0.28, 0.08))
    is_unpaid = (rng.random(n) < unpaid_prob).astype(int)
    invoice_amount = np.round(sales * 1.18, 2)  # GST-inclusive billed invoice total
    unpaid_invoice_balance = np.where(is_unpaid == 1, invoice_amount, 0.0).round(2)
    days_overdue = np.where(is_unpaid == 1, rng.choice([18, 45, 75, 110], size=n), 0)

    return pd.DataFrame({
        "order_date": pd.date_range("2025-01-01", "2025-06-30", periods=n).strftime("%Y-%m-%d"),
        "party_name": parties,
        "region": np.where(disc > 0.20, "West_Zone", rng.choice(["North_Zone", "South_Zone"], size=n)),
        "Sub-Category": subcat,
        "Discount": disc,
        "Sales": sales,
        "Profit": profit,
        "margin_loss_amount": margin_loss_amount,
        "is_loss": is_loss,
        "invoice_amount": invoice_amount,
        "unpaid_invoice_balance": unpaid_invoice_balance,
        "days_overdue": days_overdue,
        "is_unpaid": is_unpaid,
    })


def test_matrix_v8_to_v15_end_to_end_contract(tmp_path: Path):
    """Runs V8 (AR/unpaid semantics) -> V9 -> V10/V11 -> V12/V13 (margin-loss semantics) -> mandatory V15."""
    df = _build_commerce_and_ar_dataset(800)
    y_unpaid = df["is_unpaid"]
    y_loss = df["is_loss"]

    # Confirm the two business targets are genuinely distinct (not aliases of each other)
    assert not y_unpaid.equals(y_loss)
    expected_ar_exposure = float(df["unpaid_invoice_balance"].sum())
    expected_margin_loss = float(df["margin_loss_amount"].sum())
    assert expected_ar_exposure > 0.0 and expected_margin_loss > 0.0

    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)

    # --- V8: Multi-Sheet Excel, Cashflow/Udhaar (AR semantics), Comparator & Goal Pace ---
    wb_path = tmp_path / "v8_multi.xlsx"
    with pd.ExcelWriter(wb_path, engine="openpyxl") as writer:
        pd.DataFrame([["Summary Cover", None], ["Total", 100]]).to_excel(writer, sheet_name="Summary", header=False, index=False)
        pd.DataFrame([["Inv No.", "Amt."], ["INV-1", "1000"], ["Grand Total", "1000"]]).to_excel(writer, sheet_name="Jan", header=False, index=False)
    cleaned = clean_and_merge_excel_workbook(wb_path)
    assert cleaned["receipt"]["rows_final"] == 1

    cf = run_cashflow_udhaar_radar(
        df,
        output_dir=out_dir,
        canonical_target={"target_col": "is_unpaid", "cost_col": "invoice_amount", "binary_target": y_unpaid},
        currency_symbol="$",
        is_financial=True,
    )
    assert cf["is_applicable"] is True
    assert len(cf["aging_buckets"]) == 4
    # Stuck cash MUST equal actual unpaid invoice balance, NEVER margin-loss Sales!
    assert cf["cash_summary"]["total_stuck_cash"] == pytest.approx(expected_ar_exposure, rel=1e-4)

    opts = list_compare_options(df, {"target_col": "is_loss", "cost_col": "Sales"})
    assert opts["has_periods"] is True
    cmp_res = run_side_by_side_comparison(
        df,
        mode="segment",
        dimension="Sub-Category",
        value_a="Copiers",
        value_b="Tables",
        canonical_target={"target_col": "is_loss", "cost_col": "margin_loss_amount", "binary_target": y_loss},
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
            "total_portfolio_volume": float(df["invoice_amount"].sum()),
            "total_capital_drag": expected_ar_exposure,
            "overall_adverse_rate_pct": round(float(y_unpaid.mean()) * 100.0, 2),
            "total_records": len(df),
        },
        tenant_id="t_matrix",
        run_id="run_matrix",
        store_path=goal_store,
    )
    assert goal_pace["is_custom_saved"] is True and len(goal_pace["gauges"]) == 3

    # --- V9: Canonical Evidence Graph & Lineage (Margin-Loss Scope: Profit < 0) ---
    df_pnl = df[["order_date", "region", "Sub-Category", "Discount", "Sales", "Profit", "is_loss"]].copy()
    ceg = build_and_persist_canonical_evidence_graph(
        df_pnl, y_loss, out_dir=out_dir, target_col="Profit", cost_col="Sales", unit_symbol="$"
    )
    assert (out_dir / "canonical_evidence_graph.json").exists()
    assert ceg["dataset_scope"]["total_rows"] == len(df_pnl)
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
    assert int(mm.get("audited_fact_records", -1)) == len(df_pnl)
    assert len(mm.get("mind_3_data_scientist_hypotheses") or []) == 5

    # --- V12-V13: Human Profit/Loss Mind (actual negative profit) + 5Q Hostile Critic ---
    pl = build_and_persist_human_profit_loss_mind(df_fact=df_pnl, binary_target=y_loss, evidence_graph=ceg, out_dir=out_dir, use_llm=False)
    pl_ok, pl_viols = verify_profit_loss_grounding(pl, ceg)
    assert pl_ok, f"V12 P&L grounding failed: {pl_viols}"

    money_meta = classify_money_semantics("Profit", domain_key="retail_commerce")
    hardened = interrogate_and_harden_profit_loss_mind(
        pl, evidence_graph=ceg, money_meta=money_meta, df_fact=df_pnl, binary_target=y_loss
    )
    surviving_loss_levers = list(hardened.get("loss_cutting_levers") or [])
    assert len(surviving_loss_levers) >= 1, "V12/V13 must produce at least one surviving loss-cutting lever for mandatory V15 simulation!"
    for lv in surviving_loss_levers:
        assert int(lv.get("lever_survival_score", 0)) >= 70
    assert int((hardened.get("adversarial_critic_audit") or {}).get("adversarial_rigor_score", 0)) >= 70

    # --- V15: Domain World-Model + MANDATORY Galat-vs-Sahi Judge & Action-Reaction Simulator ---
    wm = build_domain_world_model(df_pnl, binary_target=y_loss, target_col="Profit", target_polarity="ADVERSE_FAILURE", cost_col="Sales")
    ceg["domain_world_model"] = wm
    assert wm.get("entity_grain")
    assert len(wm.get("allowed_action_channels") or []) >= 1

    sample_lever = surviving_loss_levers[0]
    assert sample_lever, "V15 sample_lever must be non-empty"
    verdict = judge_and_reframe_lever_galat_sahi(sample_lever, "loss_cutting", world_model=wm, evidence_graph=ceg)
    assert verdict["q6_pts"] >= 0 and verdict["q7_pts"] >= 0
    sim = simulate_lever_action_reaction(sample_lever, "loss_cutting", df_fact=df_pnl, binary_target=y_loss, evidence_graph=ceg)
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

    spend_target = (df["SPEND"] > df["SPEND"].median()).astype(int)
    assert is_deterministic_target_leakage("UNITS", df["UNITS"], spend_target, target_col="SPEND") is True
    assert is_deterministic_target_leakage("VISITS", df["VISITS"], spend_target, target_col="SPEND") is True


def _seed_complete_evidence_dir(out_dir: Path, df: pd.DataFrame, *, run_id: str = "run_audit_001", dataset_name: str = "commerce_orders") -> Path:
    """Writes a complete, physically grounded evidence bundle for fail-closed audit tests."""
    out_dir.mkdir(parents=True, exist_ok=True)
    y_loss = df["is_loss"]
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)

    bp = out_dir / "execution_blueprint.json"
    bp.write_text(json.dumps({"run_id": run_id, "dataset_name": dataset_name, "target_metric": "is_loss"}), encoding="utf-8")

    ceg = build_and_persist_canonical_evidence_graph(
        df, y_loss, out_dir=out_dir, target_col="is_loss", cost_col="margin_loss_amount", unit_symbol="$"
    )
    ceg["run_id"] = run_id
    ceg["dataset_name"] = dataset_name
    (out_dir / "canonical_evidence_graph.json").write_text(json.dumps(ceg, indent=2), encoding="utf-8")

    mm = build_mastermind_cognitive_graph(evidence_graph=ceg, out_dir=out_dir)
    assert len(mm["mind_3_data_scientist_hypotheses"]) == 5
    build_and_persist_human_profit_loss_mind(df_fact=df, binary_target=y_loss, evidence_graph=ceg, out_dir=out_dir, use_llm=False)

    total_loss_exposure = round(float(df.loc[y_loss == 1, "margin_loss_amount"].sum()), 2)
    total_loss_portfolio = round(float(df["margin_loss_amount"].sum()), 2)
    manifest = {
        "run_id": run_id,
        "dataset_name": dataset_name,
        "governance": {
            "audited_fact_records": len(df),
            "cartesian_multiplicity_drift": 0,
            "run_id": run_id,
            "dataset_name": dataset_name,
        },
        "target_outcome": {
            "column_name": "is_loss",
            "total_adverse_events": int(y_loss.sum()),
            "adverse_event_rate_pct": round(float(y_loss.mean()) * 100.0, 2),
        },
        "financial_exposure": {
            "monetary_column": "margin_loss_amount",
            "currency_unit": "$",
            "total_adverse_capital_drag": total_loss_exposure,
            "total_portfolio_volume": total_loss_portfolio,
        },
    }
    (out_dir / "semantic_metrics_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text(
        f"# Executive Dossier\nAudited {len(df):,} records for `{dataset_name}`.\n", encoding="utf-8"
    )
    (out_dir / "PLAIN_BUSINESS_SUMMARY.md").write_text(
        f"## Executive Business Summary\nAudited {len(df):,} total records with {int(y_loss.sum()):,} margin-loss events.\n\n"
        f"## Business X-Ray Summary\nKul {len(df):,} records ka audit complete hua aur {int(y_loss.sum()):,} loss events mile.\n",
        encoding="utf-8",
    )
    return bp


def test_matrix_step3_mandatory_audit_fails_closed_all_scenarios(tmp_path: Path):
    """
    Step 03 Fail-Closed Evidence Audit Gate — verifies ALL 5 adversarial scenarios fail closed:
      1. Missing required evidence artifact (both fact Parquet and required JSON evidence files)
      2. Malformed evidence JSON (manifest, CEG, blueprint)
      3. Wrong run ID & wrong dataset ID (identity mismatch)
      4. Evidence row count mismatch (CEG + Mastermind)
      5. Tampered financial calculations (portfolio volume & adverse capital drag)
    """
    df = _build_commerce_and_ar_dataset(400)

    # Baseline: Complete grounded bundle MUST pass cleanly
    base_dir = tmp_path / "clean"
    bp = _seed_complete_evidence_dir(base_dir, df, run_id="run_audit_001", dataset_name="commerce_orders")
    clean = run_anti_hallucination_audit(
        str(base_dir),
        str(bp),
        require_complete_evidence=True,
        expected_run_id="run_audit_001",
        expected_dataset_name="commerce_orders",
    )
    assert clean["physics_invariant_violations"] == []
    assert clean["grounding_confidence"] == "100.0% VERIFIED TRUTH"

    # Scenario 1a: Missing fact Parquet -> MUST fail closed
    empty_dir = tmp_path / "no_parquet"
    empty_dir.mkdir()
    res_no_pq = run_anti_hallucination_audit(str(empty_dir), require_complete_evidence=True)
    assert res_no_pq.get("status") == "FAILED"
    assert res_no_pq.get("grounding_confidence") != "100.0% VERIFIED TRUTH"

    # Scenario 1b: Missing required evidence artifact (deleted semantic_metrics_manifest.json)
    miss_dir = tmp_path / "missing_artifact"
    bp_miss = _seed_complete_evidence_dir(miss_dir, df)
    (miss_dir / "semantic_metrics_manifest.json").unlink()
    res_miss = run_anti_hallucination_audit(str(miss_dir), str(bp_miss), require_complete_evidence=True)
    assert res_miss["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Missing Mandatory Evidence Artifact" in v and "semantic_metrics_manifest.json" in v for v in res_miss["physics_invariant_violations"])

    # Scenario 2: Malformed JSON in evidence artifacts (manifest + CEG + blueprint)
    bad_json_dir = tmp_path / "malformed_json"
    bp_bad = _seed_complete_evidence_dir(bad_json_dir, df)
    (bad_json_dir / "semantic_metrics_manifest.json").write_text("{corrupt_json::", encoding="utf-8")
    (bad_json_dir / "canonical_evidence_graph.json").write_text("{broken_ceg", encoding="utf-8")
    bp_bad.write_text("{broken_bp", encoding="utf-8")
    res_mal = run_anti_hallucination_audit(str(bad_json_dir), str(bp_bad), require_complete_evidence=True)
    assert res_mal["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Malformed Execution Blueprint JSON" in v for v in res_mal["physics_invariant_violations"])
    assert any("Semantic Manifest corrupted" in v for v in res_mal["physics_invariant_violations"])
    assert any("Canonical Evidence Graph Parse Error" in v for v in res_mal["physics_invariant_violations"])

    # Scenario 3: Wrong run ID and wrong dataset ID
    wrong_id_dir = tmp_path / "wrong_identity"
    bp_id = _seed_complete_evidence_dir(wrong_id_dir, df, run_id="run_wrong_999", dataset_name="unrelated_dataset")
    res_id = run_anti_hallucination_audit(
        str(wrong_id_dir),
        str(bp_id),
        require_complete_evidence=True,
        expected_run_id="run_expected_001",
        expected_dataset_name="commerce_orders",
    )
    assert res_id["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Run Identity Mismatch" in v for v in res_id["physics_invariant_violations"])
    assert any("Dataset Identity Mismatch" in v for v in res_id["physics_invariant_violations"])

    # Scenario 4: Evidence row count mismatch
    drift_dir = tmp_path / "row_drift"
    bp_dr = _seed_complete_evidence_dir(drift_dir, df)
    bad_ceg = json.loads((drift_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    bad_ceg["dataset_scope"]["total_rows"] = 999999
    (drift_dir / "canonical_evidence_graph.json").write_text(json.dumps(bad_ceg), encoding="utf-8")
    bad_mm = json.loads((drift_dir / "mastermind_cognitive_graph.json").read_text(encoding="utf-8"))
    bad_mm["audited_fact_records"] = 999999
    (drift_dir / "mastermind_cognitive_graph.json").write_text(json.dumps(bad_mm), encoding="utf-8")
    res_dr = run_anti_hallucination_audit(str(drift_dir), str(bp_dr), require_complete_evidence=True)
    assert res_dr["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Canonical Evidence Graph Row Drift" in v for v in res_dr["physics_invariant_violations"])
    assert any("Mastermind Cognitive Graph Row Drift" in v for v in res_dr["physics_invariant_violations"])

    # Scenario 5: Tampered financial calculation (inflated portfolio volume & adverse drag)
    fin_dir = tmp_path / "tampered_financials"
    bp_fin = _seed_complete_evidence_dir(fin_dir, df)
    bad_mf = json.loads((fin_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    bad_mf["financial_exposure"]["total_portfolio_volume"] = 9_999_999.99
    bad_mf["financial_exposure"]["total_adverse_capital_drag"] = 8_888_888.88
    (fin_dir / "semantic_metrics_manifest.json").write_text(json.dumps(bad_mf), encoding="utf-8")
    res_fin = run_anti_hallucination_audit(str(fin_dir), str(bp_fin), require_complete_evidence=True)
    assert res_fin["grounding_confidence"] != "100.0% VERIFIED TRUTH"
    assert any("Tampered Financial Portfolio Volume" in v for v in res_fin["physics_invariant_violations"])
    assert any("Tampered Financial Exposure / Capital Drag" in v for v in res_fin["physics_invariant_violations"])

    # Explicit 'benchmark' profile allows legacy benchmark dirs with manifest+dossier while 'production' fails closed
    legacy_dir = tmp_path / "legacy_benchmark"
    legacy_dir.mkdir()
    df.to_parquet(legacy_dir / "bi_ready_fact.parquet", index=False)
    (legacy_dir / "execution_blueprint.json").write_text(bp.read_text(encoding="utf-8"), encoding="utf-8")
    (legacy_dir / "semantic_metrics_manifest.json").write_text(
        (base_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"), encoding="utf-8"
    )
    (legacy_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text("# Legacy Benchmark Dossier\n", encoding="utf-8")
    res_legacy_ok = run_anti_hallucination_audit(str(legacy_dir), str(legacy_dir / "execution_blueprint.json"), evidence_profile="benchmark")
    assert res_legacy_ok["grounding_confidence"] == "100.0% VERIFIED TRUTH"
    res_legacy_prod_fail = run_anti_hallucination_audit(str(legacy_dir), str(legacy_dir / "execution_blueprint.json"), evidence_profile="production")
    assert res_legacy_prod_fail["grounding_confidence"] != "100.0% VERIFIED TRUTH"


def test_matrix_production_pipeline_and_worker_enforce_strict_fail_closed_audit(tmp_path: Path):
    """Proves real production pipeline stamps authoritative run/dataset identity and worker fails closed on missing evidence."""
    from autonomous_engine.db_adapter import DatabaseAdapter
    from autonomous_engine.master_orchestrator import run_master_pipeline
    from autonomous_engine.queue_backend import DistributedQueueBackend
    from autonomous_engine.storage_backend import LocalStorageBackend
    from autonomous_engine.worker_entry import execute_pipeline_job_task

    # 1. Production orchestrator stamps authoritative run_id & dataset_name and passes strict production audit
    raw_dir = tmp_path / "raw_data"
    out_dir = tmp_path / "output"
    cache_dir = tmp_path / "cache"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()
    rng = np.random.default_rng(77)
    n_prod = 240
    courier = rng.choice(["BlueDart", "SlowExpress", "Delhivery"], size=n_prod, p=[0.4, 0.3, 0.3])
    transit_days = np.where(courier == "SlowExpress", rng.uniform(5.0, 14.0, n_prod), rng.uniform(1.0, 6.0, n_prod)).round(2)
    is_rto = ((courier == "SlowExpress") & (transit_days > 8.0) | (rng.random(n_prod) < 0.08)).astype(int)
    pd.DataFrame({
        "order_id": [f"ORD-{i:04d}" for i in range(n_prod)],
        "order_date": pd.date_range("2025-01-01", periods=n_prod, freq="D").strftime("%Y-%m-%d"),
        "courier": courier,
        "region": rng.choice(["North", "South", "West"], size=n_prod),
        "transit_days": transit_days,
        "amount": rng.uniform(350.0, 2800.0, n_prod).round(2),
        "is_rto": is_rto,
    }).to_csv(raw_dir / "prod_orders.csv", index=False)
    ok = run_master_pipeline(
        data_dir=str(raw_dir),
        output_dir=str(out_dir),
        cache_dir=str(cache_dir),
        mode="templated",
        run_id="run_prod_strict_001",
        dataset_name="prod_orders",
    )
    assert ok is True
    strict_res = run_anti_hallucination_audit(
        str(out_dir),
        str(out_dir / "execution_blueprint.json"),
        require_complete_evidence=True,
        evidence_profile="production",
        expected_run_id="run_prod_strict_001",
        expected_dataset_name="prod_orders",
    )
    assert strict_res["grounding_confidence"] == "100.0% VERIFIED TRUTH"
    assert strict_res["evidence_profile"] == "production"

    # 2. Stateless worker MUST fail closed (status=FAILED, never COMPLETED) when mandatory evidence is missing!
    db = DatabaseAdapter(tmp_path / "worker_jobs.sqlite")
    with db.connect() as conn:
        conn.execute(
            "CREATE TABLE jobs (job_id TEXT PRIMARY KEY, tenant_id TEXT, run_root TEXT, mode TEXT, "
            "region_profile TEXT, language TEXT, target_override TEXT, cost_override TEXT, "
            "status TEXT, current_stage TEXT, progress_pct INTEGER, created_at REAL, "
            "started_at REAL, completed_at REAL, error TEXT, result_json TEXT)"
        )
        conn.execute(
            "INSERT INTO jobs (job_id, tenant_id, run_root, mode, region_profile, language, status, current_stage, progress_pct, created_at) "
            "VALUES ('job_incomplete_1', 't_sec', '.', 'templated', 'IN', 'en', 'QUEUED', 'QUEUED', 0, 1.0)"
        )
    store = LocalStorageBackend(tmp_path / "obj_store")
    store.sync_dir_up(raw_dir, "tenants/t_sec/runs/job_incomplete_1/raw_data")
    q_bus = DistributedQueueBackend(redis_url="", max_local_workers=1)

    with pytest.raises(RuntimeError, match="Production Anti-Hallucination Audit Gate Failed"):
        execute_pipeline_job_task(
            {"job_id": "job_incomplete_1", "tenant_id": "t_sec", "remote_prefix": "tenants/t_sec/runs/job_incomplete_1"},
            db_adapter=db,
            storage=store,
            queue_backend=q_bus,
            pipeline_runner=lambda **_kw: True,  # writes ZERO artifacts -> MUST fail closed!
        )
    with db.connect() as conn:
        row = conn.execute("SELECT status, error FROM jobs WHERE job_id = 'job_incomplete_1'").fetchone()
    assert row["status"] == "FAILED"
    assert "Anti-Hallucination Audit Gate Failed" in str(row["error"])
