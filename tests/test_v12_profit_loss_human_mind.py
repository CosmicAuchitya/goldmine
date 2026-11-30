"""
Regression & invariant suite for V12.0 Human Profit & Loss Mind + V11.1 Fixes:
  - Row-level counterfactual Discount Cap P&L + Break-Even rule + Hidden High-Margin Stars + Pricing Power
  - Non-monetary dataset zero-fake-currency lock (Guard Check 23)
  - V11.1: Reached.on.Time_Y.N beats generic Customer_rating in target_resolver
  - V11.1: Likert 0='Not Applicable' sentinel excluded from protective_benchmarks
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

from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.multivariate_causal_engine import run_multivariate_causal_analysis
from autonomous_engine.profit_loss_human_mind import (
    build_and_persist_human_profit_loss_mind,
    verify_profit_loss_grounding,
)
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


def test_v12_superstore_counterfactual_loss_cutting_and_hidden_profit_engines(tmp_path):
    """Proves V12 finds BOTH genuine loss-cutting counterfactuals AND hidden high-margin profit stars."""
    rng = np.random.RandomState(42)
    n = 1200
    subcat = rng.choice(["Tables", "Copiers", "Accessories", "Binders", "Chairs"], size=n, p=[0.18, 0.08, 0.24, 0.25, 0.25])
    disc = np.where(subcat == "Tables", rng.choice([0.0, 0.3, 0.5], size=n, p=[0.2, 0.4, 0.4]),
                    np.where(subcat == "Copiers", rng.choice([0.0, 0.1], size=n, p=[0.85, 0.15]),
                             rng.choice([0.0, 0.1, 0.2, 0.4], size=n, p=[0.5, 0.2, 0.2, 0.1])))
    sales = np.where(subcat == "Copiers", rng.uniform(500, 1500, n), rng.uniform(80, 400, n))
    # Copiers 38% margin; Tables negative when discounted > 20%; others healthy when <=20%
    base_margin = np.where(subcat == "Copiers", 0.38, np.where(subcat == "Tables", 0.08, 0.22))
    profit = sales * (base_margin - disc * 0.95)
    y = (profit < 0).astype(int)
    df = pd.DataFrame({
        "Sub-Category": subcat,
        "Discount": disc,
        "Sales": np.round(sales, 2),
        "Profit": np.round(profit, 2),
    })

    ceg = build_and_persist_canonical_evidence_graph(
        df, pd.Series(y), tmp_path, target_col="Profit", cost_col="Sales", unit_symbol="$"
    )
    pl = build_and_persist_human_profit_loss_mind(
        df_fact=df, binary_target=pd.Series(y), evidence_graph=ceg, out_dir=tmp_path, use_llm=False
    )
    ok, viols = verify_profit_loss_grounding(pl, ceg)
    assert ok, f"V12 Profit/Loss grounding failed: {viols}"

    loss_ids = [lv["id"] for lv in pl["loss_cutting_levers"]]
    prof_ids = [pv["id"] for pv in pl["profit_creation_levers"]]
    assert "LOSS_COUNTERFACTUAL_DISCOUNT_CAP" in loss_ids
    assert "PROFIT_SCALE_HIDDEN_STARS" in prof_ids
    assert "PROFIT_PRICING_POWER_TRIM_GIVEAWAYS" in prof_ids
    assert (tmp_path / "profit_loss_human_mind.json").exists()
    assert "Copiers" in json.dumps(pl)


def test_v12_non_monetary_zero_fake_currency_guard(tmp_path):
    """Non-monetary industrial dataset MUST emit ZERO currency symbols in V12 Human Profit & Loss Mind."""
    rng = np.random.RandomState(99)
    n = 800
    torque = rng.normal(40, 10, n)
    rpm = rng.normal(1500, 180, n)
    mtype = rng.choice(["L", "M", "H"], size=n, p=[0.6, 0.3, 0.1])
    y = ((torque > 52) | ((rpm < 1350) & (mtype == "L"))).astype(int)
    df = pd.DataFrame({
        "Type": mtype,
        "Torque [Nm]": np.round(torque, 1),
        "Rotational speed [rpm]": np.round(rpm, 0),
        "Machine failure": y,
    })
    ceg = build_and_persist_canonical_evidence_graph(
        df, pd.Series(y), tmp_path, target_col="Machine failure", cost_col=None
    )
    pl = build_and_persist_human_profit_loss_mind(
        df_fact=df, binary_target=pd.Series(y), evidence_graph=ceg, out_dir=tmp_path, use_llm=False
    )
    ok, viols = verify_profit_loss_grounding(pl, ceg)
    assert ok, f"Non-monetary V12 failed Guard Check 23: {viols}"
    assert not re.search(r"(?:\$|₹|€|£)\s*\d", pl["markdown_en"])


def test_v11_1_reached_on_time_outranks_customer_rating():
    """V11.1: Binary SLA target `Reached.on.Time_Y.N` MUST outrank 1-5 survey `Customer_rating`."""
    rng = np.random.RandomState(5)
    n = 300
    df = pd.DataFrame({
        "ID": np.arange(1, n + 1),
        "Warehouse_block": rng.choice(["A", "B", "C", "D", "F"], size=n),
        "Mode_of_Shipment": rng.choice(["Ship", "Flight", "Road"], size=n),
        "Customer_rating": rng.randint(1, 6, size=n),
        "Cost_of_the_Product": rng.randint(100, 310, size=n),
        "Discount_offered": rng.randint(1, 50, size=n),
        "Weight_in_gms": rng.randint(1000, 6000, size=n),
        "Reached.on.Time_Y.N": rng.choice([0, 1], size=n, p=[0.4, 0.6]),
    })
    res = resolve_canonical_target_and_cost(df)
    assert res["target_col"] == "Reached.on.Time_Y.N", f"Expected Reached.on.Time_Y.N, got {res['target_col']}"


def test_v11_1_likert_zero_na_excluded_from_protective_benchmarks():
    """V11.1: On 0..5 Likert ratings where 0=N/A, '0' MUST NOT be recommended as a protective benchmark."""
    rng = np.random.RandomState(3)
    n = 1500
    seat = rng.choice([0, 1, 2, 3, 4, 5], size=n, p=[0.05, 0.15, 0.20, 0.25, 0.20, 0.15])
    cls = rng.choice(["Eco", "Business"], size=n)
    prob = np.where(seat == 0, 0.01, np.where(seat == 5, 0.03, np.where(seat <= 3, 0.72, 0.25)))
    y = (rng.rand(n) < prob).astype(int)
    df = pd.DataFrame({"Seat comfort": seat, "Class": cls})
    mv = run_multivariate_causal_analysis(df, pd.Series(y), ["Seat comfort", "Class"])
    prot_segs = [(p["dimension"], str(p["segment"])) for p in mv["protective_benchmarks"]]
    assert ("Seat comfort", "0") not in prot_segs, "Likert 0=N/A must never be recommended as protective benchmark!"
    assert ("Seat comfort", "5") in prot_segs, "True top rating Seat comfort=5 should be the protective benchmark!"
