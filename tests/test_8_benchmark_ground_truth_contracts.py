"""
Phase 1 Contract Gate: 8-Benchmark Machine-Checked Ground-Truth Schema & Semantic Contracts
Runs against actual benchmark CSVs (when present locally) or exact-schema synthetic fallbacks
for clean-clone CI portability — zero existing benchmark outputs are modified.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.financial_semantic_ledger import resolve_financial_semantic_ledger
from autonomous_engine.stage2_ai_blueprint import build_deterministic_blueprint_from_topology
from autonomous_engine.stage6_semantic_viz_synthesizer import generate_semantic_metrics_manifest
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


def _load_or_synth_benchmark(name: str) -> pd.DataFrame:
    paths = {
        "ifood_marketing": ROOT / "human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv",
        "online_shoppers": ROOT / "human_vs_dataxray_benchmarks/online_shoppers_1v1_match/online_shoppers_intention.csv",
        "bank_telemarketing": ROOT / "kaggle_benchmarks/bank_telemarketing/raw_data/bank-additional-full.csv",
        "airline_satisfaction": ROOT / "human_vs_dataxray_benchmarks/06_airline_passenger_satisfaction/raw_data/Invistico_Airline.csv",
        "dunnhumby_grocery": ROOT / "human_vs_dataxray_benchmarks/dunnhumby_grocery_1v1_match/dunnhumby_grocery_524k.csv",
        "ecom_shipping": ROOT / "human_vs_dataxray_benchmarks/07_ecommerce_shipping_logistics/raw_data/ecommerce_shipping.csv",
        "superstore_control": ROOT / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/raw_data/Sample - Superstore.csv",
        "hotel_reservations_control": ROOT / "human_vs_dataxray_benchmarks/hotel_reservations_1v1_match/Hotel_Reservations.csv",
    }
    p = paths[name]
    if p.exists():
        # Sample cleanly to keep contract test fast while preserving full column schema & distributions
        sep = ";" if name in ("ifood_marketing", "bank_telemarketing") else ","
        enc = "latin-1" if name == "superstore_control" else "utf-8"
        return pd.read_csv(p, sep=sep, encoding=enc, nrows=5000 if name == "dunnhumby_grocery" else None)

    rng = np.random.RandomState(99)
    n = 120
    if name == "ifood_marketing":
        return pd.DataFrame({
            "ID": np.arange(1, n + 1), "Education": rng.choice(["Graduation", "PhD"], size=n),
            "Income": rng.uniform(30000, 90000, size=n), "AcceptedCmp5": rng.choice([0, 1], size=n, p=[0.85, 0.15]),
            "Z_CostContact": 3, "Z_Revenue": 11, "Response": rng.choice([0, 1], size=n, p=[0.85, 0.15]),
        })
    if name == "online_shoppers":
        return pd.DataFrame({
            "PageValues": rng.uniform(0, 40, size=n), "ExitRates": rng.uniform(0, 0.2, size=n),
            "OperatingSystems": rng.choice([1, 2, 3], size=n), "VisitorType": rng.choice(["New_Visitor", "Returning_Visitor"], size=n),
            "Revenue": rng.choice([False, True], size=n, p=[0.85, 0.15]),
        })
    if name == "bank_telemarketing":
        return pd.DataFrame({
            "age": rng.randint(25, 65, size=n), "job": rng.choice(["admin.", "technician"], size=n),
            "duration": rng.randint(30, 800, size=n), "poutcome": rng.choice(["nonexistent", "failure", "success"], size=n, p=[0.7, 0.2, 0.1]),
            "y": rng.choice(["no", "yes"], size=n, p=[0.88, 0.12]),
        })
    if name == "airline_satisfaction":
        return pd.DataFrame({
            "Type of Travel": rng.choice(["Personal Travel", "Business travel"], size=n),
            "Flight Distance": rng.randint(200, 2500, size=n), "Inflight entertainment": rng.choice([1, 2, 4, 5], size=n),
            "Ease of Online booking": rng.choice([1, 2, 4, 5], size=n),
            "satisfaction": rng.choice(["satisfied", "dissatisfied"], size=n, p=[0.55, 0.45]),
        })
    if name == "dunnhumby_grocery":
        return pd.DataFrame({
            "STORE_NUM": rng.randint(100, 200, size=n), "MANUFACTURER": rng.choice(["CHATTEM", "P & G", "GENERAL MI"], size=n),
            "UNITS": rng.choice([1, 2, 3, 5, 10, 20], size=n), "SPEND": rng.uniform(2.5, 45.0, size=n),
            "PARKING_SPACE_QTY": rng.randint(10, 100, size=n), "SALES_AREA_SIZE_NUM": rng.randint(10000, 50000, size=n),
        })
    if name == "ecom_shipping":
        return pd.DataFrame({
            "ID": np.arange(1, n + 1), "Customer_care_calls": rng.choice([2, 3, 4, 5], size=n),
            "Customer_rating": rng.choice([1, 2, 3, 4, 5], size=n), "Cost_of_the_Product": rng.randint(120, 280, size=n),
            "Reached.on.Time_Y.N": rng.choice([0, 1], size=n),
        })
    if name == "superstore_control":
        return pd.DataFrame({
            "Order ID": [f"ORD-{i}" for i in range(n)], "Sub-Category": rng.choice(["Tables", "Paper", "Copiers"], size=n),
            "Sales": rng.uniform(50.0, 1500.0, size=n), "Discount": rng.choice([0.0, 0.4], size=n),
            "Profit": rng.choice([-250.0, 180.0], size=n, p=[0.2, 0.8]),
        })
    return pd.DataFrame({
        "Booking_ID": [f"BK-{i}" for i in range(n)], "no_of_weekend_nights": rng.choice([0, 1, 2], size=n),
        "no_of_week_nights": rng.choice([1, 2, 3], size=n), "market_segment_type": rng.choice(["Online", "Offline"], size=n),
        "avg_price_per_room": rng.uniform(75.0, 180.0, size=n), "booking_status": rng.choice(["Not_Canceled", "Canceled"], size=n, p=[0.67, 0.33]),
    })


GROUND_TRUTH_CONTRACTS = {
    "ifood_marketing": {
        "target_col": "Response",
        "polarity": "POSITIVE_CONVERSION",
        "cost_col": None,
        "ledger_role": "CAMPAIGN_UNIT_ECONOMICS",
        "metric_dir": "maximize",
        "forbidden_cost_cols": {"Income", "Z_Revenue", "Z_CostContact"},
    },
    "online_shoppers": {
        "target_col": "Revenue",
        "polarity": "POSITIVE_CONVERSION",
        "cost_col": None,
        "ledger_role": "NON_MONETARY",
        "metric_dir": "maximize",
        "forbidden_cost_cols": {"Revenue", "OperatingSystems", "PageValues"},
    },
    "bank_telemarketing": {
        "target_col": "y",
        "polarity": "POSITIVE_CONVERSION",
        "cost_col": None,
        "ledger_role": "NON_MONETARY",
        "metric_dir": "maximize",
        "forbidden_cost_cols": {"duration", "euribor3m", "cons.price.idx"},
    },
    "airline_satisfaction": {
        "target_col": "satisfaction",
        "polarity": "ADVERSE_FAILURE",
        "cost_col": None,
        "ledger_role": "NON_MONETARY",
        "metric_dir": "minimize",
        "forbidden_cost_cols": {"Flight Distance", "Departure Delay in Minutes"},
    },
    "dunnhumby_grocery": {
        "target_col": "UNITS",
        "polarity": "ADVERSE_FAILURE",
        "cost_col": "SPEND",
        "ledger_role": "GROSS_LEDGER_EXPOSURE",
        "metric_dir": "minimize",
        "forbidden_cost_cols": {"SALES_AREA_SIZE_NUM", "PARKING_SPACE_QTY", "VISITS", "HHS"},
    },
    "ecom_shipping": {
        "target_col": "Customer_rating",
        "polarity": "ADVERSE_FAILURE",
        "cost_col": "Cost_of_the_Product",
        "ledger_role": "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS",
        "metric_dir": "minimize",
        "forbidden_cost_cols": {"Customer_care_calls", "Weight_in_gms"},
    },
    "superstore_control": {
        "target_col": "Profit",
        "polarity": "ADVERSE_FAILURE",
        "cost_col": "Sales",
        "ledger_role": "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS",
        "metric_dir": "minimize",
        "forbidden_cost_cols": {"Discount", "Quantity"},
    },
    "hotel_reservations_control": {
        "target_col": "booking_status",
        "polarity": "ADVERSE_FAILURE",
        "cost_col": "avg_price_per_room",
        "ledger_role": "HOTEL_ADR_AND_UNADJUSTED_GBV",
        "metric_dir": "minimize",
        "forbidden_cost_cols": {"lead_time", "no_of_week_nights"},
    },
}


def test_all_8_benchmarks_meet_ground_truth_contracts(tmp_path: Path):
    for b_name, contract in GROUND_TRUTH_CONTRACTS.items():
        df = _load_or_synth_benchmark(b_name)
        topo = {"tables": {b_name: {"estimated_rows": len(df), "columns": list(df.columns)}}}
        bp = build_deterministic_blueprint_from_topology(topo)
        canon = resolve_canonical_target_and_cost(df, blueprint=bp)

        assert canon["target_col"] == contract["target_col"], f"{b_name}: wrong target {canon['target_col']}"
        assert canon["target_polarity"] == contract["polarity"], f"{b_name}: wrong polarity {canon['target_polarity']}"
        assert canon["cost_col"] == contract["cost_col"], f"{b_name}: wrong cost_col {canon['cost_col']}"
        assert canon["cost_col"] not in contract["forbidden_cost_cols"], f"{b_name}: picked forbidden money col {canon['cost_col']}"

        ledger = resolve_financial_semantic_ledger(
            df_fact=df,
            binary_target=canon["binary_target"],
            target_col=canon["target_col"],
            cost_col=canon["cost_col"],
            canonical=canon,
            target_polarity=canon["target_polarity"],
        )
        assert ledger["ledger_role"] == contract["ledger_role"], f"{b_name}: wrong ledger_role {ledger['ledger_role']}"

        out_b = tmp_path / b_name
        out_b.mkdir(parents=True, exist_ok=True)
        mf = generate_semantic_metrics_manifest(
            out_dir=out_b, df_fact=df, target_col=canon["target_col"], cost_col=canon["cost_col"],
            prim_dim=None, sec_dim=None, canonical=canon,
        )
        dirs = {m["id"]: m["direction"] for m in mf["certified_metrics"]}
        assert dirs["m_target_events"] == contract["metric_dir"], f"{b_name}: m_target_events direction {dirs['m_target_events']}"
        assert dirs["m_adverse_rate"] == contract["metric_dir"], f"{b_name}: m_adverse_rate direction {dirs['m_adverse_rate']}"


def test_persisted_benchmark_outputs_not_overwritten():
    """Acceptance Criterion 8: No persisted benchmark JSON/output overwritten without explicit comparison/reconciliation."""
    try:
        out = subprocess.check_output(
            ["git", "diff", "--name-only", "--", "human_vs_dataxray_benchmarks", "kaggle_benchmarks"],
            cwd=str(ROOT),
            text=True,
        ).strip()
        assert out == "", f"Persisted benchmark outputs modified unexpectedly: {out}"
    except FileNotFoundError:
        pass
