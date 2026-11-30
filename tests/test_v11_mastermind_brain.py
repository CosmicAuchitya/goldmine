"""
Regression & invariant suite for V11.0 Principal Mastermind Cognitive Brain & V10.1 Fixes:
  - Gap 1: Continuous numeric cliffs (e.g. Discount > 0.20) surfaced in independent_drivers & causal_chain
  - Gap 2: Existing-column overlap guard prevents asking for columns already present in dataset
  - Gap 3: Target-intent precedence routes Bank Customer Churn (Exited) -> RETENTION_AND_ENGAGEMENT_CLIFF
  - Gap 4: Domain-pure deterministic vocabulary (zero SaaS CSM/NRR on HR; zero OTP intake on Bank Churn)
  - Gap 5: Low-cardinality discrete integer promotion detects U-shaped paradoxes (NumOfProducts=2 safe vs 3-4 cliff)
  - Mastermind 4-Mind Cognitive Graph (`mastermind_cognitive_graph.json`) + Guard Check 22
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

from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.mastermind_cognitive_brain import (
    build_mastermind_cognitive_graph,
    unlock_overlaps_existing_columns,
)
from autonomous_engine.multivariate_causal_engine import run_multivariate_causal_analysis
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    classify_operational_physics,
    verify_strategy_grounding,
)


def test_gap1_continuous_discount_cliff_surfaced_in_causal_chain():
    """Superstore-like continuous Discount cliff (>0.20) MUST appear in independent_drivers & causal_chain."""
    rng = np.random.RandomState(42)
    n = 1200
    discount = rng.choice([0.0, 0.1, 0.2, 0.3, 0.5, 0.7], size=n, p=[0.4, 0.15, 0.15, 0.1, 0.1, 0.1])
    cat = rng.choice(["Furniture", "Office Supplies", "Technology"], size=n)
    state = rng.choice(["Texas", "California", "New York"], size=n)
    prob = np.where(discount > 0.20, 0.90, 0.05) + np.where(cat == "Furniture", 0.08, 0.0)
    prob = np.clip(prob, 0.01, 0.99)
    y = (rng.rand(n) < prob).astype(int)
    df = pd.DataFrame({"Discount": discount, "Category": cat, "State": state, "Sales": rng.uniform(50, 500, n)})

    mv = run_multivariate_causal_analysis(df, pd.Series(y), ["Category", "State"], ["Discount"])
    num_dims = [d["dimension"] for d in mv["independent_numeric_drivers"]]
    ind_dims = [d["dimension"] for d in mv["independent_drivers"]]
    assert "Discount" in num_dims, "Discount continuous cliff must be detected in independent_numeric_drivers!"
    assert "Discount" in ind_dims, "Strong Discount cliff must be promoted into unified independent_drivers!"
    assert mv["causal_chain"] is not None
    chain_blob = " ".join(mv["causal_chain"]["steps_en"])
    assert "Discount" in chain_blob


def test_gap2_existing_column_overlap_guard():
    """Strategist MUST detect and reject missing_data_unlocks that overlap existing columns."""
    existing = ["lead_time", "is_repeated_guest", "Discount", "Category", "Profit"]
    assert unlock_overlaps_existing_columns("lead_time_days_prior_to_arrival", existing) == "lead_time"
    assert unlock_overlaps_existing_columns("customer_discount_pct", existing) == "Discount"
    assert unlock_overlaps_existing_columns("guest_loyalty_tier_or_history_count", existing) == "is_repeated_guest"
    assert unlock_overlaps_existing_columns("competitor_price_index", existing) is None


def test_gap3_and_gap5_bank_churn_retention_and_u_shaped_num_products(tmp_path):
    """Bank Churn (Exited) MUST route to RETENTION_AND_ENGAGEMENT_CLIFF and catch NumOfProducts U-shape."""
    rng = np.random.RandomState(7)
    n = 2000
    num_prod = rng.choice([1, 2, 3, 4], size=n, p=[0.48, 0.44, 0.06, 0.02])
    active = rng.choice([0, 1], size=n, p=[0.5, 0.5])
    geo = rng.choice(["France", "Spain", "Germany"], size=n, p=[0.5, 0.25, 0.25])
    age = rng.normal(39, 10, size=n).clip(18, 80)
    # U-shape: 1 -> 28%, 2 -> 6%, 3 -> 85%, 4 -> 96%
    base_p = np.where(num_prod == 2, 0.06, np.where(num_prod == 1, 0.26, np.where(num_prod == 3, 0.85, 0.96)))
    base_p = np.clip(base_p + np.where(active == 0, 0.12, -0.05) + np.where(geo == "Germany", 0.10, 0.0), 0.01, 0.99)
    y = (rng.rand(n) < base_p).astype(int)
    df = pd.DataFrame({
        "CreditScore": rng.randint(450, 850, n),
        "Geography": geo,
        "Age": np.round(age, 1),
        "NumOfProducts": num_prod,
        "IsActiveMember": active,
        "EstimatedSalary": rng.uniform(20000, 150000, n),
        "Exited": y,
    })

    ceg = build_and_persist_canonical_evidence_graph(
        df, pd.Series(y), tmp_path, target_col="Exited", cost_col="EstimatedSalary", unit_symbol="$"
    )
    mv = ceg["multivariate_causal"]
    assert "NumOfProducts" in mv["promoted_discrete_factors"]
    paradox_dims = [p["dimension"] for p in mv["nonlinear_paradoxes"]]
    assert "NumOfProducts" in paradox_dims, f"Expected U-shaped paradox on NumOfProducts, got {mv['nonlinear_paradoxes']}"
    prot_dims = [(p["dimension"], p["segment"]) for p in mv["protective_benchmarks"]]
    assert any(d == "NumOfProducts" and s == "2" for d, s in prot_dims)

    primary_arch, _ = classify_operational_physics(ceg)
    assert primary_arch == "RETENTION_AND_ENGAGEMENT_CLIFF", f"Bank Churn misrouted to {primary_arch}!"

    strat = build_and_persist_universal_strategy(ceg, tmp_path, use_llm=False)
    ok, viols = verify_strategy_grounding(strat, ceg)
    assert ok, f"Bank Churn strategy failed grounding: {viols}"
    assert "otp / document / eligibility gate" not in strat["strategy_markdown_en"].lower()
    assert (tmp_path / "mastermind_cognitive_graph.json").exists()
    mm = json.loads((tmp_path / "mastermind_cognitive_graph.json").read_text(encoding="utf-8"))
    assert len(mm["mind_3_data_scientist_hypotheses"]) == 5
    assert mm["causal_confidence_index"] >= 55


def test_gap4_hr_workforce_deterministic_purity(tmp_path):
    """HR Attrition deterministic strategy MUST NOT leak SaaS CSM/NRR/LTV jargon."""
    rng = np.random.RandomState(11)
    n = 1000
    overtime = rng.choice(["Yes", "No"], size=n, p=[0.3, 0.7])
    stock = rng.choice([0, 1, 2], size=n, p=[0.45, 0.35, 0.20])
    role = rng.choice(["Sales Representative", "Research Scientist", "Manager"], size=n, p=[0.2, 0.5, 0.3])
    prob = np.clip(0.08 + np.where(overtime == "Yes", 0.22, 0.0) + np.where(stock == 0, 0.14, 0.0), 0.02, 0.95)
    y = (rng.rand(n) < prob).astype(int)
    df = pd.DataFrame({
        "OverTime": overtime,
        "StockOptionLevel": stock,
        "JobRole": role,
        "MonthlyIncome": rng.uniform(2500, 15000, n),
        "Attrition": y,
    })

    ceg = build_and_persist_canonical_evidence_graph(
        df, pd.Series(y), tmp_path, target_col="Attrition", cost_col="MonthlyIncome", unit_symbol="$"
    )
    strat = build_and_persist_universal_strategy(ceg, tmp_path, use_llm=False)
    ok, viols = verify_strategy_grounding(strat, ceg)
    assert ok, f"HR strategy failed grounding: {viols}"
    low_md = strat["strategy_markdown_en"].lower()
    assert "ltv/cac" not in low_md and "(nrr)" not in low_md and "csm/hr" not in low_md
    assert "stay-interview" in low_md or "overtime" in low_md or "retention" in low_md
