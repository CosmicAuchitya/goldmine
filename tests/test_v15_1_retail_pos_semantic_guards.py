"""
V15.1 Regression Suite: Retail POS Semantic Money, Promo-Flag Guard,
Stage 2 Surrogate PK Integrity, Contemporaneous Volume Leakage, & Multi-Sheet Excel Guards.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from autonomous_engine.column_semantic_profiler import (
    is_valid_monetary_column,
    resolve_unified_domain,
)
from autonomous_engine.domain_causal_world_model import classify_entity_grain_and_channels
from autonomous_engine.growth_inventory_engine import (
    analyze_growth_and_inventory,
    detect_commercial_schema,
)
from autonomous_engine.multivariate_causal_engine import run_multivariate_causal_analysis
from autonomous_engine.stage1_topology_profiler import unpack_multisheet_excel_workbooks
from autonomous_engine.stage2_ai_blueprint import build_deterministic_blueprint_from_topology
from autonomous_engine.target_resolver import (
    is_deterministic_target_leakage,
    resolve_canonical_target_and_cost,
)
from autonomous_engine.universal_business_strategist import classify_operational_physics


def _make_grocery_pos_df(n: int = 400, two_weeks_only: bool = False) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    cats = rng.choice(["COLD CEREAL", "BAG SNACKS", "FROZEN PIZZA", "ORAL HYGIENE PRODUCTS"], size=n)
    feature = rng.choice([0, 1], size=n, p=[0.9, 0.1])
    display = rng.choice([0, 1], size=n, p=[0.88, 0.12])
    tpr_only = np.where((feature == 0) & (display == 0), rng.choice([0, 1], size=n, p=[0.8, 0.2]), 0)
    base_units = np.where(cats == "ORAL HYGIENE PRODUCTS", 2.0, np.where(cats == "COLD CEREAL", 35.0, 16.0))
    units = np.maximum(1, np.round(base_units * (1 + 1.5 * display + 1.4 * feature) + rng.normal(0, 3, size=n))).astype(int)
    visits = np.maximum(1, np.round(units * 0.92)).astype(int)
    hhs = np.maximum(1, np.round(visits * 0.98)).astype(int)
    base_price = np.where(cats == "FROZEN PIZZA", 5.5, 2.8)
    price = np.round(base_price * np.where(tpr_only == 1, 0.78, 1.0), 2)
    spend = np.round(units * price, 2)
    weeks = rng.choice(["2009-01-14", "2009-01-21"], size=n) if two_weeks_only else rng.choice(
        pd.date_range("2009-01-14", periods=20, freq="7D").strftime("%Y-%m-%d"), size=n
    )
    return pd.DataFrame({
        "WEEK_END_DATE": weeks,
        "STORE_ID": rng.choice([367, 389, 2277, 401], size=n),
        "STORE_NAME": rng.choice(["SILVERLAKE", "ANDERSON", "MIDTOWN", "WESTSIDE"], size=n),
        "UPC": rng.choice([1600027527, 1111009477, 3500068914, 4116709565], size=n),
        "DESCRIPTION": rng.choice(["HONEY NUT CHEERIOS", "MINI TWIST PRETZELS", "COLG WISP", "ACT RINSE"], size=n),
        "MANUFACTURER": rng.choice(["GENERAL MI", "PRIVATE LABEL", "COLGATE", "CHATTEM"], size=n),
        "CATEGORY": cats,
        "SUB_CATEGORY": np.where(cats == "ORAL HYGIENE PRODUCTS", "MOUTHWASH", "MAIN"),
        "SEG_VALUE_NAME": rng.choice(["UPSCALE", "MAINSTREAM", "VALUE"], size=n),
        "PARKING_SPACE_QTY": rng.integers(100, 900, size=n),
        "SALES_AREA_SIZE_NUM": rng.integers(30000, 85000, size=n),
        "AVG_WEEKLY_BASKETS": rng.uniform(12000, 50000, size=n).round(2),
        "UNITS": units,
        "VISITS": visits,
        "HHS": hhs,
        "SPEND": spend,
        "PRICE": price,
        "BASE_PRICE": base_price,
        "FEATURE": feature,
        "DISPLAY": display,
        "TPR_ONLY": tpr_only,
    })


def test_non_monetary_store_area_never_becomes_currency():
    df = _make_grocery_pos_df(300)
    assert is_valid_monetary_column("SALES_AREA_SIZE_NUM", df["SALES_AREA_SIZE_NUM"]) is False
    assert is_valid_monetary_column("STORE_AREA_SQFT") is False
    assert is_valid_monetary_column("PARKING_SPACE_QTY", df["PARKING_SPACE_QTY"]) is False
    assert is_valid_monetary_column("AVG_WEEKLY_BASKETS", df["AVG_WEEKLY_BASKETS"]) is False
    assert is_valid_monetary_column("SPEND", df["SPEND"]) is True

    canon = resolve_canonical_target_and_cost(df, {})
    assert canon["cost_col"] == "SPEND"
    assert canon["cost_col"] != "SALES_AREA_SIZE_NUM"
    assert canon["target_col"] == "UNITS"
    assert "Slow-Moving" in canon["target_desc"]


def test_growth_engine_uses_real_spend_not_sales_area_sqft():
    df = _make_grocery_pos_df(300)
    schema = detect_commercial_schema(df)
    assert schema["revenue_col"] == "SPEND"
    assert schema["qty_col"] == "UNITS"

    rep = analyze_growth_and_inventory(df, blueprint={"region_profile": "US"})
    assert rep["is_applicable"] is True
    assert rep["revenue_source"] == "SPEND"
    assert abs(float(rep["kpis"]["total_revenue"]) - float(df["SPEND"].sum())) < 1.0


def test_promo_flags_and_two_week_dates_never_hijack_target():
    df_2wk = _make_grocery_pos_df(300, two_weeks_only=True)
    canon = resolve_canonical_target_and_cost(df_2wk, {})
    assert canon["target_col"] == "UNITS"
    assert canon["target_col"] not in ("WEEK_END_DATE", "TPR_ONLY", "FEATURE", "DISPLAY")
    assert canon["cost_col"] == "SPEND"


def test_contemporaneous_volume_mirrors_blocked_but_store_covariates_kept():
    df = _make_grocery_pos_df(300)
    canon = resolve_canonical_target_and_cost(df, {})
    y_bin = canon["binary_target"]
    assert is_deterministic_target_leakage("VISITS", df["VISITS"], y_bin, "UNITS") is True
    assert is_deterministic_target_leakage("HHS", df["HHS"], y_bin, "UNITS") is True
    assert is_deterministic_target_leakage("SPEND", df["SPEND"], y_bin, "UNITS") is True
    assert is_deterministic_target_leakage("AVG_WEEKLY_BASKETS", df["AVG_WEEKLY_BASKETS"], y_bin, "UNITS") is False


def test_stage2_blueprint_preserves_surrogate_pk_and_rejects_sales_area():
    df = _make_grocery_pos_df(200)
    topo = {
        "dataset_name": "grocery_pos",
        "tables": {
            "grocery_pos": {
                "estimated_rows": 524950,
                "columns": list(df.columns),
                "recommended_primary_key": "fact_surrogate_id",
                "strictly_unique_primary_keys": [],
            }
        },
    }
    bp = build_deterministic_blueprint_from_topology(topo)
    assert bp["primary_id_column"] == "fact_surrogate_id"
    assert bp["target_metric"] == "UNITS"
    assert bp["target_metric"] != "SALES_AREA_SIZE_NUM"


def test_retail_pos_domain_and_physics_never_default_to_manufacturing():
    df = _make_grocery_pos_df(200)
    dom = resolve_unified_domain(list(df.columns), sample_df=df, target_col="UNITS", is_financial=True)
    assert dom["domain_key"] == "retail_pos"
    assert "OTP" not in dom["worklist_actions"]["preventive_en"]
    assert "WhatsApp" not in dom["worklist_actions"]["preventive_en"]

    arch, sec = classify_operational_physics(
        {"unified_domain": dom, "dataset_scope": {"target_col": "UNITS", "target_polarity": "ADVERSE_FAILURE"}},
        cliffs=[{"is_significant": True, "max_delta": 0.25}],
    )
    assert arch == "UNIT_ECONOMICS_AND_MARGIN_BLEED"
    assert arch != "PROCESS_AND_QUALITY_TOLERANCE_CLIFF"


def test_multisheet_excel_skips_glossary_and_detects_row2_headers(tmp_path):
    wb_path = tmp_path / "grocery_multi.xlsx"
    with pd.ExcelWriter(wb_path, engine="openpyxl") as writer:
        pd.DataFrame({"A": ["Glossary banner", "VAR", "UNITS"], "B": ["", "DESC", "Qty sold"]}).to_excel(
            writer, sheet_name="Glossary", index=False, header=False
        )
        # Row-1 title banner, Row-2 real headers
        pd.DataFrame([
            ["Title Banner", None, None],
            ["STORE_ID", "STORE_NAME", "SEG_VALUE_NAME"],
            [101, "Alpha", "UPSCALE"],
            [102, "Beta", "VALUE"],
        ]).to_excel(writer, sheet_name="Store Lookup", index=False, header=False)
        pd.DataFrame([
            ["Title Banner", None, None],
            ["STORE_ID", "UNITS", "SPEND"],
            [101, 20, 50.0],
            [102, 2, 5.0],
        ]).to_excel(writer, sheet_name="Transactions", index=False, header=False)

    unpacked = unpack_multisheet_excel_workbooks(tmp_path)
    assert wb_path.resolve() in unpacked
    csvs = sorted(p.name for p in tmp_path.glob("*.csv"))
    assert len(csvs) == 2
    assert all("Glossary" not in name for name in csvs)
    df_tx = pd.read_csv(tmp_path / "grocery_multi__Transactions.csv")
    assert list(df_tx.columns) == ["STORE_ID", "UNITS", "SPEND"]
    assert len(df_tx) == 2


def test_mv_causal_blocks_visits_and_hhs_when_target_is_units():
    df = _make_grocery_pos_df(400)
    canon = resolve_canonical_target_and_cost(df, {})
    mv = run_multivariate_causal_analysis(
        df,
        binary_target=canon["binary_target"],
        candidate_dims=["CATEGORY", "MANUFACTURER", "SEG_VALUE_NAME", "FEATURE", "DISPLAY", "TPR_ONLY"],
        candidate_nums=["VISITS", "HHS", "PRICE", "BASE_PRICE", "AVG_WEEKLY_BASKETS"],
        cost_col="SPEND",
        target_col="UNITS",
    )
    all_drv_dims = {d["dimension"] for d in (mv.get("independent_drivers") or []) + (mv.get("independent_numeric_drivers") or [])}
    assert "VISITS" not in all_drv_dims
    assert "HHS" not in all_drv_dims
    assert len(all_drv_dims) > 0


def test_world_model_never_triggers_cod_on_msa_code():
    df = _make_grocery_pos_df(100)
    df["MSA_CODE"] = 17140
    df["ADDRESS_STATE_PROV_CODE"] = "OH"
    wm = classify_entity_grain_and_channels(df, target_col="UNITS")
    assert wm["entity_grain"] == "RETAIL_SKU_STORE_WEEK"
    assert wm["playbook_id"] == "retail_pos_inventory"
    assert wm["entity_grain"] != "D2C_SHIPMENT_ORDER"

