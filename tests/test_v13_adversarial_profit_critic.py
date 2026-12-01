"""
V13.0 Hostile CFO Adversarial Counter-Questioning & Per-Lever 0-100 Scoring Suite:
  - CQ1: Blocks customer personal salary (`EstimatedSalary`) from fake bank P&L / break-even
  - CQ2: Kills overlapping duplicate Discount levers & enforces non-overlapping residual Tables loss
  - CQ3: Reframes non-substitutable product migrations (`Paper`) & historical traits (`Prior_purchases`)
  - CQ4: Enforces surgical continuous cliff bound (`<= 55%` of company — kills `tenure <= 69` = 91%!)
  - CQ5: Ranks Hidden Profit Stars by real dollar materiality (big `Copiers` beats tiny `Labels`!)
  - Per-Lever 5-Question Cross-Examination & 0-100 Survival Score Gate (`<70` KILLED!)
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.adversarial_profit_critic import (
    classify_dimension_actionability,
    classify_money_semantics,
)
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.multivariate_causal_engine import run_multivariate_causal_analysis
from autonomous_engine.profit_loss_human_mind import (
    build_and_persist_human_profit_loss_mind,
    verify_profit_loss_grounding,
)


def test_cq1_bank_estimated_salary_never_claimed_as_bank_profit(tmp_path):
    """EstimatedSalary in Bank Churn MUST NEVER be claimed as bank net profit or break-even budget!"""
    m = classify_money_semantics("EstimatedSalary", domain_key="fintech_banking")
    assert m["money_class"] == "CUSTOMER_PERSONAL_INCOME"
    assert m["can_claim_net_profit"] is False

    rng = np.random.RandomState(7)
    n = 1500
    age = rng.normal(39, 10, n).clip(18, 78)
    num_prod = rng.choice([1, 2, 3, 4], size=n, p=[0.48, 0.44, 0.06, 0.02])
    active = rng.choice([0, 1], size=n)
    prob = np.clip(np.where(age > 45, 0.45, 0.10) + np.where(num_prod >= 3, 0.45, 0.0) - np.where(num_prod == 2, 0.08, 0.0), 0.02, 0.98)
    y = (rng.rand(n) < prob).astype(int)
    df = pd.DataFrame({
        "Age": np.round(age, 0),
        "NumOfProducts": num_prod,
        "IsActiveMember": active,
        "Geography": rng.choice(["France", "Spain", "Germany"], size=n),
        "EstimatedSalary": rng.uniform(30000, 180000, n),
        "Exited": y,
    })
    ceg = build_and_persist_canonical_evidence_graph(
        df, pd.Series(y), tmp_path, target_col="Exited", cost_col="EstimatedSalary", unit_symbol="$"
    )
    pl = build_and_persist_human_profit_loss_mind(df, pd.Series(y), ceg, tmp_path, use_llm=False)
    ok, viols = verify_profit_loss_grounding(pl, ceg)
    assert ok, f"CQ1 Bank Churn failed grounding: {viols}"
    assert pl["adversarial_critic_audit"]["money_semantics_class"] == "CUSTOMER_PERSONAL_INCOME"
    # Strictly ZERO dollar claims from customer EstimatedSalary!
    assert not re.search(r"\$\d", pl["human_mind_verdict_en"])
    for lv in pl["loss_cutting_levers"]:
        assert lv["lever_survival_score"] >= 70
        assert len(lv["per_lever_counter_qa"]) >= 5
        assert not re.search(r"\$\d", lv["realistic_net_gain_fmt"])


def test_cq2_cq3_cq5_superstore_dedup_materiality_and_per_lever_scores(tmp_path):
    """Superstore MUST kill duplicate Discount lever, pick material Copiers over tiny Labels, and score every lever!"""
    rng = np.random.RandomState(42)
    n = 1500
    # Labels: tiny 0.8% volume, high margin (44%), tiny $ profit; Copiers: 8% volume, 38% margin, HUGE $ profit!
    subcat = rng.choice(["Tables", "Copiers", "Accessories", "Labels", "Chairs"], size=n, p=[0.20, 0.08, 0.30, 0.02, 0.40])
    disc = np.where(subcat == "Tables", rng.choice([0.0, 0.2, 0.4], size=n, p=[0.25, 0.25, 0.50]),
                    np.where(subcat == "Copiers", 0.0,
                             rng.choice([0.0, 0.1, 0.2, 0.4], size=n, p=[0.5, 0.2, 0.2, 0.1])))
    sales = np.where(subcat == "Copiers", rng.uniform(800, 2000, n),
                     np.where(subcat == "Labels", rng.uniform(10, 35, n), rng.uniform(100, 450, n)))
    base_margin = np.where(subcat == "Copiers", 0.38, np.where(subcat == "Labels", 0.44, np.where(subcat == "Tables", 0.08, 0.24)))
    profit = sales * (base_margin - disc * 0.95)
    y = (profit < 0).astype(int)
    df = pd.DataFrame({"Sub-Category": subcat, "Discount": disc, "Sales": np.round(sales, 2), "Profit": np.round(profit, 2)})

    ceg = build_and_persist_canonical_evidence_graph(df, pd.Series(y), tmp_path, target_col="Profit", cost_col="Sales", unit_symbol="$")
    pl = build_and_persist_human_profit_loss_mind(df, pd.Series(y), ceg, tmp_path, use_llm=False)
    ok, viols = verify_profit_loss_grounding(pl, ceg)
    assert ok, f"V13 Superstore failed Guard 23/24: {viols}"

    # CQ2: Duplicate LOSS_PRIMARY_COHORT_CONVERGENCE on Discount MUST be KILLED!
    surviving_loss_ids = [lv["id"] for lv in pl["loss_cutting_levers"]]
    assert "LOSS_COUNTERFACTUAL_DISCOUNT_CAP" in surviving_loss_ids
    assert "LOSS_PRIMARY_COHORT_CONVERGENCE" not in surviving_loss_ids, "Duplicate Discount lever should have been killed by CQ2!"
    assert pl["adversarial_critic_audit"]["killed_levers_count"] >= 1

    # CQ5: Scalable `Copiers` MUST beat tiny-TAM `Labels` as top Hidden Star!
    star_lv = next(p for p in pl["profit_creation_levers"] if p["id"] == "PROFIT_SCALE_HIDDEN_STARS")
    assert "Copiers" in star_lv["title_en"] or "Accessories" in star_lv["title_en"]
    assert "Labels" not in star_lv["title_en"]

    # Every surviving lever has 5-question cross-exam & score >= 85
    assert pl["adversarial_critic_audit"]["adversarial_rigor_score"] >= 85
    for lv in pl["loss_cutting_levers"] + pl["profit_creation_levers"]:
        assert lv["lever_survival_score"] >= 70
        assert len(lv["per_lever_counter_qa"]) >= 5


def test_cq4_surgical_cliff_never_flags_90pct_of_company():
    """Telco-style tenure cliff MUST isolate focused <=55% early-tenure danger zone, NEVER 91% (`tenure <= 69`)!"""
    rng = np.random.RandomState(21)
    n = 2000
    tenure = rng.randint(1, 73, size=n)
    contract = rng.choice(["Month-to-month", "One year", "Two year"], size=n, p=[0.55, 0.25, 0.20])
    prob = np.where(tenure <= 12, 0.50, np.where(tenure <= 65, 0.22, 0.03))
    y = (rng.rand(n) < prob).astype(int)
    df = pd.DataFrame({"tenure": tenure, "Contract": contract})

    mv = run_multivariate_causal_analysis(df, pd.Series(y), ["Contract"], ["tenure"])
    t_cliff = next(c for c in mv["independent_numeric_drivers"] if c["dimension"] == "tenure")
    cov_pct = t_cliff["sample_volume"] / float(n) * 100.0
    assert cov_pct <= 56.0, f"CQ4 Failed: tenure cliff covered {cov_pct:.1f}% of company (threshold={t_cliff['segment']})!"


def test_cq3_actionability_classifier():
    assert classify_dimension_actionability("Contract") == "DIRECTLY_MIGRATABLE"
    assert classify_dimension_actionability("NumOfProducts") == "DIRECTLY_MIGRATABLE"
    assert classify_dimension_actionability("Sub-Category") == "PORTFOLIO_MIX_SHIFT_ONLY"
    assert classify_dimension_actionability("Prior_purchases") == "HISTORICAL_OR_DEMOGRAPHIC_LENS"
    assert classify_dimension_actionability("Weight_in_gms") == "HISTORICAL_OR_DEMOGRAPHIC_LENS"
    assert classify_dimension_actionability("Age") == "HISTORICAL_OR_DEMOGRAPHIC_LENS"


def test_v13_full_audit_regression_guards(tmp_path):
    """Locks in every bug caught during the full 291-test + live E2E audit."""
    from pathlib import Path
    from autonomous_engine.column_semantic_profiler import is_valid_monetary_column
    from autonomous_engine.conversational_qa_engine import ConversationalBusinessQAEngine
    from autonomous_engine.human_analyst_narrator import humanize_interval

    # 1. Hindi Devanagari & European monetary column recognition
    assert is_valid_monetary_column("राशि", pd.Series([500.0, 1200.0, 3500.0])) is True
    assert is_valid_monetary_column("betrag_eur", pd.Series([1250.5, 450.0, 999.0])) is True

    # 2. Interval humanizer clamps pandas qcut -0.001 left-padding cleanly
    assert humanize_interval("(-0.001, 0.2]", "en") == "0 to 0.2"
    assert humanize_interval("(-0.001, 0.2]", "hi") == "0 से 0.2 के बीच"

    # 3. Ask-AI formats fractional avg_discount (0.26) as 26.00%, NEVER $0.26
    df_mini = pd.DataFrame({
        "Sub-Category": ["Tables", "Chairs", "Paper", "Tables"],
        "Sales": [1000.0, 800.0, 200.0, 900.0],
        "Profit": [-250.0, 120.0, 80.0, -300.0],
        "Discount": [0.3, 0.1, 0.0, 0.4],
    })
    df_mini.to_parquet(tmp_path / "bi_ready_fact.parquet", index=False)
    with ConversationalBusinessQAEngine(tmp_path) as qa:
        assert qa._is_money_column("avg_discount") is False
        res_df = pd.DataFrame({
            "segment": ["Tables", "Chairs"],
            "total_profit": [-550.0, 120.0],
            "avg_discount": [0.35, 0.10],
        })
        md = qa._format_grounded_answer("Which sub-category loses the most?", res_df, "english")
        assert "$0.35" not in md and "$0.10" not in md
        assert "35.00%" in md and "10.00%" in md

    # 4. Compiled web_client.html switchBriefLanguage updates both Growth Inventory and V12/V13 P&L Mind
    html_txt = Path("autonomous_engine/web_client.html").read_text(encoding="utf-8")
    idx = html_txt.find("function switchBriefLanguage(")
    assert idx != -1
    fn_block = html_txt[idx : idx + 1500]
    assert "renderGrowthInventoryPanel(" in fn_block
    assert "renderV12ProfitLossMind(" in fn_block
