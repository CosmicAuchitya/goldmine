"""
Phase 1B Regression Suite: Financial Semantic Ledger
Verifies strict semantic separation across real benchmark CSVs & controlled synthetic fixtures:
  1. iFood: personal Income never corporate loss; Z_CostContact/Z_Revenue P&L; unverified currency -> MU.
  2. Superstore: Gross Sales on Loss-Making Orders separated from Actual Negative Profit.
  3. Hotel: 1-Night ADR separated from Unadjusted Gross Booking Value (ADR * Nights * Rooms), not Net Lost Revenue.
  4. E-commerce Shipping: Cost_of_the_Product labeled Product Value (not Shipping Loss/Liability); Circuit-Breaker wording.
  5. Airline: Raw CSV exact target labels preserved dynamically ('dissatisfied' & 'Neutral or Dissatisfied').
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

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.business_action_exporter import generate_plain_business_summary
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.financial_semantic_ledger import resolve_financial_semantic_ledger
from autonomous_engine.stage6_semantic_viz_synthesizer import generate_semantic_metrics_manifest
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


def test_ifood_ledger_blocks_income_and_uses_mu_on_unverified_currency(tmp_path: Path):
    csv_p = ROOT / "human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv"
    if csv_p.exists():
        df = pd.read_csv(csv_p, sep=";")
        expected_net = -3046.0
    else:
        rng = np.random.RandomState(11)
        n = 100
        cmp5 = rng.choice([0, 1], size=n, p=[0.85, 0.15])
        resp = np.where(cmp5 == 1, 1, (rng.rand(n) < 0.08).astype(int))
        df = pd.DataFrame({
            "ID": np.arange(1, n + 1),
            "Education": rng.choice(["Graduation", "PhD", "Master"], size=n),
            "Income": rng.uniform(25000, 95000, size=n),
            "AcceptedCmp5": cmp5,
            "Z_CostContact": 3,
            "Z_Revenue": 11,
            "Response": resp,
        })
        expected_net = round(int((resp == 1).sum()) * 11 - n * 3, 2)

    canon = resolve_canonical_target_and_cost(df)
    assert canon["target_col"] == "Response"
    assert canon["target_polarity"] == "POSITIVE_CONVERSION"
    assert canon["cost_col"] is None
    assert canon["is_financial"] is False

    ledger = resolve_financial_semantic_ledger(
        df_fact=df, binary_target=canon["binary_target"], target_col="Response", cost_col=canon["cost_col"], canonical=canon
    )
    assert ledger["ledger_role"] == "CAMPAIGN_UNIT_ECONOMICS"
    assert "Income" in ledger["blocked_personal_income_columns"]
    assert ledger["currency_verified"] is False
    assert ledger["currency_unit"] == "MU"
    assert ledger["campaign_unit_assumptions"]["pilot_net_profit"] == expected_net
    assert abs(ledger["campaign_unit_assumptions"]["breakeven_conversion_rate_pct"] - 27.27) < 0.05

    out_dir = tmp_path / "ifood_ledger"
    out_dir.mkdir(parents=True, exist_ok=True)
    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col="Response", cost_col=None,
        prim_dim="AcceptedCmp5", sec_dim=None, canonical=canon,
    )
    assert mf["financial_exposure"]["monetary_column"] is None
    assert mf["financial_exposure"]["currency_unit"] == "MU"
    assert mf["financial_exposure"]["ledger_role"] == "CAMPAIGN_UNIT_ECONOMICS"

    sum_p = generate_plain_business_summary(df, out_dir)
    sum_txt = sum_p.read_text(encoding="utf-8")
    assert "MU " in sum_txt
    assert "$-3,046" not in sum_txt


def test_superstore_separates_gross_sales_from_actual_negative_profit(tmp_path: Path):
    csv_p = ROOT / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/raw_data/Sample - Superstore.csv"
    if csv_p.exists():
        df = pd.read_csv(csv_p, encoding="latin-1")
        exp_gross_loss_sales = 468707.15
        exp_actual_loss = 156131.29
    else:
        df = pd.DataFrame({
            "Order ID": [f"ORD-{i}" for i in range(1, 13)],
            "Sub-Category": ["Tables", "Tables", "Binders", "Binders", "Paper", "Copiers"] * 2,
            "Sales": [1200.0, 800.0, 400.0, 250.0, 150.0, 1800.0] * 2,
            "Discount": [0.4, 0.35, 0.5, 0.0, 0.0, 0.0] * 2,
            "Profit": [-320.0, -180.0, -90.0, 60.0, 45.0, 620.0] * 2,
        })
        exp_gross_loss_sales = 4800.0
        exp_actual_loss = 1180.0

    canon = resolve_canonical_target_and_cost(df)
    assert canon["target_col"] == "Profit"
    assert canon["cost_col"] == "Sales"
    assert canon["target_polarity"] == "ADVERSE_FAILURE"

    ledger = resolve_financial_semantic_ledger(
        df_fact=df, binary_target=canon["binary_target"], target_col="Profit", cost_col="Sales", canonical=canon
    )
    assert ledger["ledger_role"] == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS"
    assert abs(ledger["gross_sales_on_loss_orders"] - exp_gross_loss_sales) < 0.05
    assert abs(ledger["actual_loss_amount"] - exp_actual_loss) < 0.05
    assert ledger["actual_negative_profit"] < 0
    assert ledger["gross_sales_on_loss_orders"] != ledger["actual_loss_amount"]

    out_dir = tmp_path / "superstore_ledger"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps({"fact_table": "superstore"}), encoding="utf-8")

    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col="Profit", cost_col="Sales",
        prim_dim="Sub-Category", sec_dim=None, canonical=canon,
    )
    by_id = {m["id"]: m for m in mf["certified_metrics"]}
    assert "Gross Sales on Loss-Making Orders" in by_id["m_adverse_capital_drag"]["name"]
    assert "m_actual_negative_profit" in by_id
    assert abs(by_id["m_actual_negative_profit"]["audited_value"] - exp_actual_loss) < 0.05

    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text(
        f"# Superstore Audit\n- Rows: {len(df)}\n- Profit < 0\n", encoding="utf-8"
    )
    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=False)
    assert audit["physics_invariant_violations"] == []

    sum_txt = generate_plain_business_summary(df, out_dir).read_text(encoding="utf-8")
    assert "actual negative profit" in sum_txt.lower()
    assert "gross sales on loss-making orders" in sum_txt.lower()
    assert "not realized loss" in sum_txt.lower()


def test_hotel_separates_adr_from_unadjusted_gbv_not_net_loss(tmp_path: Path):
    csv_p = ROOT / "human_vs_dataxray_benchmarks/hotel_reservations_1v1_match/Hotel_Reservations.csv"
    if csv_p.exists():
        df = pd.read_csv(csv_p)
        exp_adr = 1314361.75
        exp_gbv = 4296174.07
    else:
        df = pd.DataFrame({
            "Booking_ID": [f"BK-{i}" for i in range(1, 21)],
            "no_of_weekend_nights": [1, 2, 0, 1] * 5,
            "no_of_week_nights": [2, 3, 2, 4] * 5,
            "market_segment_type": ["Online", "Offline", "Online", "Corporate"] * 5,
            "avg_price_per_room": [120.0, 90.0, 150.0, 80.0] * 5,
            "booking_status": ["Canceled", "Not_Canceled", "Canceled", "Not_Canceled"] * 5,
        })
        exp_adr = 1350.0
        exp_gbv = 3300.0

    canon = resolve_canonical_target_and_cost(df)
    assert canon["target_col"] == "booking_status"
    assert canon["cost_col"] == "avg_price_per_room"
    assert canon["target_polarity"] == "ADVERSE_FAILURE"

    ledger = resolve_financial_semantic_ledger(
        df_fact=df, binary_target=canon["binary_target"], target_col="booking_status", cost_col="avg_price_per_room", canonical=canon
    )
    assert ledger["ledger_role"] == "HOTEL_ADR_AND_UNADJUSTED_GBV"
    assert abs(ledger["adr_sum_adverse"] - exp_adr) < 0.05
    assert abs(ledger["gross_booking_value_adverse"] - exp_gbv) < 0.05
    assert ledger["gross_booking_value_adverse"] > ledger["adr_sum_adverse"]

    out_dir = tmp_path / "hotel_ledger"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps({"fact_table": "hotel"}), encoding="utf-8")

    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col="booking_status", cost_col="avg_price_per_room",
        prim_dim="market_segment_type", sec_dim=None, canonical=canon,
    )
    by_id = {m["id"]: m for m in mf["certified_metrics"]}
    assert "ADR" in by_id["m_adverse_capital_drag"]["name"]
    assert "m_gross_booking_value_exposure" in by_id
    assert abs(by_id["m_gross_booking_value_exposure"]["audited_value"] - exp_gbv) < 0.05

    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text(
        f"# Hotel Audit\n- Rows: {len(df)}\n- booking_status == 'Canceled'\n", encoding="utf-8"
    )
    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=False)
    assert audit["physics_invariant_violations"] == []

    sum_txt = generate_plain_business_summary(df, out_dir).read_text(encoding="utf-8")
    assert "unadjusted gross booking value" in sum_txt.lower()
    assert "not net lost revenue" in sum_txt.lower()


def test_ecom_shipping_product_value_and_circuit_breaker_wording(tmp_path: Path):
    csv_p = ROOT / "human_vs_dataxray_benchmarks/07_ecommerce_shipping_logistics/raw_data/ecommerce_shipping.csv"
    if csv_p.exists():
        df = pd.read_csv(csv_p)
    else:
        rng = np.random.RandomState(42)
        n = 300
        df = pd.DataFrame({
            "ID": np.arange(1, n + 1),
            "Warehouse_block": rng.choice(["A", "B", "C", "D", "F"], size=n),
            "Mode_of_Shipment": rng.choice(["Ship", "Flight", "Road"], size=n),
            "Customer_care_calls": rng.choice([2, 3, 4, 5], size=n),
            "Customer_rating": rng.choice([1, 2, 3, 4, 5], size=n),
            "Cost_of_the_Product": rng.randint(100, 300, size=n),
            "Prior_purchases": rng.choice([2, 3, 4, 5], size=n),
            "Product_importance": rng.choice(["low", "medium", "high"], size=n),
            "Gender": rng.choice(["M", "F"], size=n),
            "Discount_offered": rng.randint(1, 25, size=n),
            "Weight_in_gms": rng.randint(1000, 6000, size=n),
            "Reached.on.Time_Y.N": rng.choice([0, 1], size=n),
        })

    canon = resolve_canonical_target_and_cost(df)
    assert canon["cost_col"] == "Cost_of_the_Product"
    ledger = resolve_financial_semantic_ledger(
        df_fact=df, binary_target=canon["binary_target"], target_col=canon["target_col"], cost_col="Cost_of_the_Product", canonical=canon
    )
    assert ledger["ledger_role"] == "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS"

    out_dir = tmp_path / "ecom_ledger"
    out_dir.mkdir(parents=True, exist_ok=True)
    mf = generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col=canon["target_col"], cost_col="Cost_of_the_Product",
        prim_dim="Customer_care_calls", sec_dim=None, canonical=canon,
    )
    by_id = {m["id"]: m for m in mf["certified_metrics"]}
    assert "Product Value" in by_id["m_adverse_capital_drag"]["name"]
    assert "Shipping Loss" not in by_id["m_adverse_capital_drag"]["name"]

    bp_cb = {"target_override": "Customer_rating", "target_metric": "Customer_rating"}
    sum_txt = generate_plain_business_summary(df, out_dir, blueprint=bp_cb).read_text(encoding="utf-8")
    assert "product value (`cost_of_the_product`)" in sum_txt.lower()
    assert "not verified shipping cost or direct cash loss" in sum_txt.lower()
    assert "insufficient statistical evidence" in sum_txt.lower()
    assert "does not imply $0 total business exposure" in sum_txt.lower()


def test_airline_satisfaction_preserves_dynamic_raw_csv_labels(tmp_path: Path):
    # Case A: Real Invistico_Airline.csv uses literal label 'dissatisfied'
    csv_p = ROOT / "human_vs_dataxray_benchmarks/06_airline_passenger_satisfaction/raw_data/Invistico_Airline.csv"
    if csv_p.exists():
        df_real = pd.read_csv(csv_p, nrows=2000)
        canon_real = resolve_canonical_target_and_cost(df_real)
        assert canon_real["target_col"] == "satisfaction"
        assert canon_real["target_polarity"] == "ADVERSE_FAILURE"
        assert "dissatisfied" in canon_real["raw_target_positive_labels"]
        assert "dissatisfied" in canon_real["target_desc"].lower()

    # Case B: Alternate dataset schema using literal 'Neutral or Dissatisfied'
    df_nd = pd.DataFrame({
        "Type of Travel": ["Personal Travel", "Business travel"] * 40,
        "Flight Distance": [500, 1200] * 40,
        "Inflight wifi service": [1, 5] * 40,
        "Online boarding": [1, 5] * 40,
        "satisfaction": ["Neutral or Dissatisfied", "Satisfied"] * 40,
    })
    canon_nd = resolve_canonical_target_and_cost(df_nd)
    assert canon_nd["target_col"] == "satisfaction"
    assert canon_nd["target_polarity"] == "ADVERSE_FAILURE"
    assert canon_nd["raw_target_positive_labels"] == ["Neutral or Dissatisfied"]
    assert "Neutral or Dissatisfied" in canon_nd["target_desc"]
    ceg_nd = build_and_persist_canonical_evidence_graph(
        df_nd, canon_nd["binary_target"], out_dir=tmp_path, target_col="satisfaction",
        cost_col=None, blueprint={"fact_table": "airline_nd"},
    )
    assert ceg_nd["unified_domain"]["vocab"]["fail_en"] == "are neutral or dissatisfied"
