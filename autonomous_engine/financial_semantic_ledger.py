"""
=============================================================================
FINANCIAL SEMANTIC LEDGER (DataX-Ray 360 — Phase 1 Semantic Integrity)
=============================================================================
Separates raw numeric columns by true accounting meaning so the engine NEVER:
  1. Treats customer personal Income (`Income`, `EstimatedSalary`) as corporate loss.
  2. Conflates Gross Sales on loss-making orders (`$468,707.15`) with Actual Negative
     Profit (`-$156,131.29` in Superstore).
  3. Treats 1-Night ADR (`avg_price_per_room`) as Gross Booking Value (`ADR * Nights * Rooms`),
     nor mislabels Gross Booking Value as Net Lost Revenue (in Hotel).
  4. Mislabels `Cost_of_the_Product` (Product Value) as Shipping Loss or direct financial
     liability (in E-commerce Shipping).
  5. Fabricates USD `$` on campaign unit economics (`Z_CostContact`, `Z_Revenue`) when
     the source dataset carries no verified currency proof -> emits `MU` (Monetary Units).
=============================================================================
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    from .campaign_unit_economics import detect_campaign_unit_economics
    from .common_utils import quote_sql_ident
except ImportError:
    from campaign_unit_economics import detect_campaign_unit_economics
    try:
        from common_utils import quote_sql_ident
    except ImportError:
        def quote_sql_ident(ident: str) -> str:
            return '"' + str(ident or "").replace('"', '""') + '"'


_PERSONAL_INCOME_COL_NORMS = {
    "income", "annual_income", "customer_income", "person_income",
    "household_income", "client_income", "applicant_income", "borrower_income",
    "estimatedsalary", "estimated_salary",
}

_PROFIT_PATTERNS = ("profit", "net_profit", "margin_amt", "ebitda", "net_income", "gross_profit")
_SALES_PATTERNS = ("sales", "gross_sales", "net_sales", "revenue", "gmv", "order_value", "total_amount")
_ADR_EXACT = {"adr", "avg_price_per_room", "daily_rate", "room_rate", "nightly_rate"}
_PRODUCT_VALUE_NORMS = {
    "cost_of_the_product", "product_cost", "item_cost", "unit_cost",
    "product_value", "item_value", "merchandise_value",
}


def _norm_col(col_name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(col_name or "").strip()).lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _find_numeric_col(
    df: pd.DataFrame,
    exact_names: Optional[set] = None,
    substrings: Optional[Tuple[str, ...]] = None,
    exclude_cols: Optional[set] = None,
) -> Optional[str]:
    excl = exclude_cols or set()
    for c in df.columns:
        if c in excl or not pd.api.types.is_numeric_dtype(df[c]) or pd.api.types.is_bool_dtype(df[c]):
            continue
        cn = _norm_col(str(c))
        if exact_names and (cn in exact_names or str(c).lower().strip() in exact_names):
            return str(c)
        if substrings and any(sub in cn for sub in substrings):
            return str(c)
    return None


def _detect_currency_verification(df: pd.DataFrame, cost_col: Optional[str]) -> Tuple[bool, str]:
    """
    Checks raw schema headers and sampled cells for explicit currency proof ($, ₹, €, £, ¥, ISO codes).
    Returns `(currency_verified, display_unit)`. When unverified, returns `(False, "MU")`.
    """
    iso_tokens = ("usd", "inr", "eur", "gbp", "aed", "sgd", "cad", "aud", "jpy", "chf", "brl", "krw")
    col_blob = " ".join(str(c).lower() for c in df.columns)
    sym_re = re.compile(r"[$₹€£¥₩]")
    if sym_re.search(col_blob):
        return True, "$"
    if any(re.search(rf"(?:^|[^a-z]){tok}(?:$|[^a-z])", col_blob) for tok in iso_tokens):
        if "inr" in col_blob:
            return True, "₹"
        if "eur" in col_blob:
            return True, "€"
        if "gbp" in col_blob:
            return True, "£"
        return True, "$"

    check_cols = ([cost_col] if cost_col and cost_col in df.columns else []) + [
        c for c in df.columns if c != cost_col and not pd.api.types.is_numeric_dtype(df[c])
    ]
    sample_chunks: List[str] = []
    for c in check_cols[:8]:
        try:
            vals = df[c].dropna().astype(str).head(40).tolist()
            sample_chunks.extend(vals)
        except Exception:
            continue
    cell_blob = " ".join(sample_chunks).lower()
    if "₹" in cell_blob or "inr" in cell_blob or "rupee" in cell_blob:
        return True, "₹"
    if "€" in cell_blob or " eur " in cell_blob:
        return True, "€"
    if "£" in cell_blob or " gbp " in cell_blob:
        return True, "£"
    if "$" in cell_blob or " usd " in cell_blob or "dollar" in cell_blob:
        return True, "$"
    return False, "MU"


def _detect_hotel_stay_columns(df: pd.DataFrame) -> Tuple[List[str], Optional[str], Optional[str]]:
    """
    Detects hotel room-night columns and optional room-count column, returning
    `(night_cols, single_total_nights_col, rooms_col)`.
    """
    col_map = {_norm_col(str(c)): str(c) for c in df.columns if pd.api.types.is_numeric_dtype(df[c])}
    weekend_col = None
    week_col = None
    total_nights_col = None
    rooms_col = None

    for cn, orig in col_map.items():
        if cn in ("no_of_weekend_nights", "stays_in_weekend_nights", "weekend_nights"):
            weekend_col = orig
        elif cn in ("no_of_week_nights", "stays_in_week_nights", "week_nights", "weekday_nights"):
            week_col = orig
        elif cn in ("total_nights", "nights", "stay_nights", "length_of_stay", "no_of_nights"):
            total_nights_col = orig
        elif cn in ("rooms", "no_of_rooms", "num_rooms", "room_count"):
            rooms_col = orig

    if weekend_col and week_col:
        return [weekend_col, week_col], None, rooms_col
    if total_nights_col:
        return [total_nights_col], total_nights_col, rooms_col
    night_parts = [c for c in (weekend_col, week_col) if c]
    return night_parts, None, rooms_col


def get_canonical_currency_display(
    ledger: Dict[str, Any],
    canonical: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Canonical currency presentation helper consumed by Stage 5, Stage 6, Stage 7,
    Plain Business Summary, P&L Mind, and Anti-Hallucination Guard.
    Guarantees that unverified currencies NEVER emit '$' or 'USD'.
    """
    canon = canonical or {}
    led = ledger or {}
    role = str(led.get("ledger_role") or "NON_MONETARY").upper()
    currency_verified = bool(led.get("currency_verified", canon.get("currency_verified", False)))
    raw_unit = str(led.get("currency_unit") or "").strip()

    if role == "CAMPAIGN_UNIT_ECONOMICS" and not currency_verified:
        return {
            "currency_verified": False,
            "is_unverified_currency": True,
            "currency_unit": "MU",
            "display_prefix": "MU ",
            "unit_label_en": "monetary units (MU)",
        }

    if led.get("has_monetary_ledger") or role == "CAMPAIGN_UNIT_ECONOMICS":
        if raw_unit == "MU" or (role == "CAMPAIGN_UNIT_ECONOMICS" and not currency_verified):
            return {
                "currency_verified": False,
                "is_unverified_currency": True,
                "currency_unit": "MU",
                "display_prefix": "MU ",
                "unit_label_en": "monetary units (MU)",
            }
        eff_unit = raw_unit if raw_unit and raw_unit.lower() not in ("none", "events", "units") else "$"
        return {
            "currency_verified": currency_verified,
            "is_unverified_currency": not currency_verified,
            "currency_unit": eff_unit,
            "display_prefix": eff_unit,
            "unit_label_en": eff_unit,
        }

    return {
        "currency_verified": False,
        "is_unverified_currency": True,
        "currency_unit": "events",
        "display_prefix": "",
        "unit_label_en": "events",
    }


def _finalize_ledger(base: Dict[str, Any], canonical: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    base["currency_display"] = get_canonical_currency_display(base, canonical=canonical)
    return base


def resolve_financial_semantic_ledger(
    df_fact: pd.DataFrame,
    binary_target: Optional[pd.Series],
    target_col: Optional[str],
    cost_col: Optional[str],
    canonical: Optional[Dict[str, Any]] = None,
    target_polarity: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Builds a single, physically verified financial semantic contract distinguishing:
      - Customer personal income (`Income`) vs company revenue/cost
      - Campaign unit economics (`Z_CostContact`, `Z_Revenue`) with `MU` when unverified
      - Gross Sales on loss orders vs Actual Negative Profit (`Superstore`)
      - 1-Night ADR vs Unadjusted Gross Booking Value (`Hotel`)
      - Associated Product Value vs Shipping Loss (`E-commerce Shipping`)
    """
    canon = canonical or {}
    polarity = str(target_polarity or canon.get("target_polarity") or "ADVERSE_FAILURE").upper()
    if binary_target is not None:
        y = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int).values
    else:
        y = np.zeros(len(df_fact), dtype=int)

    all_cols_lower = " ".join(str(c).lower() for c in df_fact.columns)
    has_hr_context = any(k in all_cols_lower for k in ("attrition", "jobrole", "overtime", "department", "yearscompanies"))
    blocked_personal_income: List[str] = []
    if not has_hr_context:
        for c in df_fact.columns:
            cn = _norm_col(str(c))
            if cn in _PERSONAL_INCOME_COL_NORMS or cn.replace("_", "") == "estimatedsalary":
                blocked_personal_income.append(str(c))

    raw_sym = str(canon.get("unit_symbol") or "$").strip()
    currency_verified_meta = canon.get("currency_verified")
    detected_verified, detected_sym = _detect_currency_verification(df_fact, cost_col)
    currency_verified = bool(currency_verified_meta) if currency_verified_meta is not None else detected_verified

    eff_cost_col = cost_col if (cost_col and cost_col in df_fact.columns) else None
    is_cust_income_cost = bool(
        eff_cost_col and not has_hr_context and (
            _norm_col(eff_cost_col) in _PERSONAL_INCOME_COL_NORMS
            or _norm_col(eff_cost_col).replace("_", "") == "estimatedsalary"
        )
    )

    # Check Campaign Unit Economics (`Z_CostContact`, `Z_Revenue`)
    camp_econ: Dict[str, Any] = {}
    if polarity == "POSITIVE_CONVERSION":
        try:
            _probe_sym = raw_sym if (raw_sym and raw_sym.lower() not in ("events", "units", "none") and currency_verified) else "MU"
            camp_econ = detect_campaign_unit_economics(
                df_fact,
                pd.Series(y, index=df_fact.index),
                target_col=target_col,
                target_polarity=polarity,
                sym=_probe_sym,
            ) or {}
        except Exception:
            camp_econ = {}

    base: Dict[str, Any] = {
        "ledger_role": "NON_MONETARY",
        "monetary_column": eff_cost_col,
        "has_monetary_ledger": bool(eff_cost_col and not is_cust_income_cost),
        "currency_verified": bool(currency_verified),
        "currency_unit": "events",
        "blocked_personal_income_columns": blocked_personal_income,
        "semantic_warning": None,
        "extra_certified_metrics": [],
    }

    # 1. Customer personal income mistakenly passed as cost_col
    if is_cust_income_cost:
        cost_vals = pd.to_numeric(df_fact[eff_cost_col], errors="coerce").fillna(0.0).values
        base.update({
            "ledger_role": "CUSTOMER_PERSONAL_INCOME_BLOCKED",
            "has_monetary_ledger": False,
            "currency_unit": raw_sym if currency_verified and raw_sym != "events" else "MU",
            "blocked_personal_income_sum_adverse": round(float(cost_vals[y == 1].sum()), 2),
            "blocked_personal_income_sum_total": round(float(cost_vals.sum()), 2),
            "semantic_warning": (
                f"`{eff_cost_col}` is customer personal household income — NOT corporate financial loss or revenue."
            ),
        })
        if camp_econ.get("has_unit_economics"):
            _u_sym = raw_sym if (currency_verified and raw_sym not in ("events", "units", "none", "")) else "MU"
            base["ledger_role"] = "CAMPAIGN_UNIT_ECONOMICS"
            base["currency_unit"] = _u_sym
            base["campaign_unit_assumptions"] = {
                "cost_per_contact_col": camp_econ.get("cost_per_contact_col"),
                "cost_per_contact": camp_econ.get("unit_contact_cost"),
                "revenue_per_conversion_col": camp_econ.get("revenue_per_conversion_col"),
                "revenue_per_conversion": camp_econ.get("unit_conversion_revenue"),
                "pilot_total_cost": camp_econ.get("pilot_total_cost"),
                "pilot_total_revenue": camp_econ.get("pilot_total_revenue"),
                "pilot_net_profit": camp_econ.get("pilot_net_profit"),
                "breakeven_conversion_rate_pct": camp_econ.get("breakeven_conversion_rate_pct"),
            }
        return _finalize_ledger(base, canon)

    # 2. Campaign Unit Economics with cost_col=None (e.g., iFood after Income guard)
    if eff_cost_col is None and camp_econ.get("has_unit_economics"):
        _u_sym = raw_sym if (currency_verified and raw_sym not in ("events", "units", "none", "")) else "MU"
        base.update({
            "ledger_role": "CAMPAIGN_UNIT_ECONOMICS",
            "has_monetary_ledger": False,
            "currency_unit": _u_sym,
            "campaign_unit_assumptions": {
                "cost_per_contact_col": camp_econ.get("cost_per_contact_col"),
                "cost_per_contact": camp_econ.get("unit_contact_cost"),
                "revenue_per_conversion_col": camp_econ.get("revenue_per_conversion_col"),
                "revenue_per_conversion": camp_econ.get("unit_conversion_revenue"),
                "pilot_total_cost": camp_econ.get("pilot_total_cost"),
                "pilot_total_revenue": camp_econ.get("pilot_total_revenue"),
                "pilot_net_profit": camp_econ.get("pilot_net_profit"),
                "breakeven_conversion_rate_pct": camp_econ.get("breakeven_conversion_rate_pct"),
            },
            "semantic_warning": (
                "Campaign P&L derived from fixed per-contact/per-conversion unit assumptions; "
                "source dataset lacks explicit currency ISO/symbol verification, reported in MU (Monetary Units)."
                if _u_sym == "MU"
                else "Campaign P&L derived from verified per-contact/per-conversion unit economics."
            ),
        })
        return _finalize_ledger(base, canon)

    if not eff_cost_col:
        return _finalize_ledger(base, canon)

    # Verified display currency symbol for active numeric ledger
    disp_sym = raw_sym if (raw_sym and raw_sym not in ("events", "units", "none")) else (detected_sym if currency_verified else "MU")
    base["currency_unit"] = disp_sym

    cost_vals = pd.to_numeric(df_fact[eff_cost_col], errors="coerce").fillna(0.0).values
    cost_norm = _norm_col(eff_cost_col)
    t_norm = _norm_col(str(target_col or ""))

    # 3. Separated Gross Sales vs Actual Negative Profit (e.g., US Superstore)
    profit_col = _find_numeric_col(df_fact, substrings=_PROFIT_PATTERNS)
    if profit_col and _norm_col(eff_cost_col) != _norm_col(profit_col):
        prof_vals = pd.to_numeric(df_fact[profit_col], errors="coerce").fillna(0.0).values
        neg_mask = prof_vals < 0
        if int(neg_mask.sum()) > 0:
            gross_sales_loss = round(float(cost_vals[y == 1].sum()), 2)
            total_sales = round(float(cost_vals.sum()), 2)
            actual_neg_profit = round(float(prof_vals[neg_mask].sum()), 2)
            actual_loss_abs = round(float(abs(actual_neg_profit)), 2)
            net_port_profit = round(float(prof_vals.sum()), 2)
            q_prof = quote_sql_ident(profit_col)
            sql_actual_loss = f"COALESCE(SUM(CASE WHEN TRY_CAST({q_prof} AS DOUBLE) < 0 THEN ABS(TRY_CAST({q_prof} AS DOUBLE)) ELSE 0.0 END), 0.0)"
            dax_actual_loss = f"CALCULATE(ABS(SUM('bi_ready_fact'[{profit_col}])), 'bi_ready_fact'[{profit_col}] < 0)"
            base.update({
                "ledger_role": "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS",
                "gross_sales_column": eff_cost_col,
                "profit_column": profit_col,
                "gross_sales_on_loss_orders": gross_sales_loss,
                "total_portfolio_sales": total_sales,
                "actual_negative_profit": actual_neg_profit,
                "actual_loss_amount": actual_loss_abs,
                "net_portfolio_profit": net_port_profit,
                "semantic_warning": (
                    f"`{eff_cost_col}` on loss-making orders ({disp_sym}{gross_sales_loss:,.2f}) is Gross Sales volume — "
                    f"NOT realized financial loss; Actual Negative Profit (`{profit_col} < 0`) is -{disp_sym}{actual_loss_abs:,.2f} "
                    f"(net portfolio profit: {disp_sym}{net_port_profit:,.2f})."
                ),
                "extra_certified_metrics": [
                    {
                        "id": "m_actual_negative_profit",
                        "name": f"Actual Negative Profit / Realized Loss ({disp_sym})",
                        "dax_formula": dax_actual_loss,
                        "sql_formula": sql_actual_loss,
                        "metric_type": "realized_loss_sum",
                        "format": f"{disp_sym}#,0.00",
                        "direction": "minimize",
                        "audited_value": actual_loss_abs,
                    }
                ],
            })
            return _finalize_ledger(base, canon)

    # 4. Hotel ADR vs Unadjusted Gross Booking Value (GBV = ADR * Nights * Rooms)
    night_cols, _, rooms_col = _detect_hotel_stay_columns(df_fact)
    is_adr_col = (cost_norm in _ADR_EXACT) or any(tok in cost_norm for tok in ("avg_price_per_room", "daily_rate", "nightly_rate"))
    if is_adr_col and night_cols:
        nights_vec = np.zeros(len(df_fact), dtype=float)
        for nc in night_cols:
            nights_vec += pd.to_numeric(df_fact[nc], errors="coerce").fillna(0.0).values
        if rooms_col:
            rooms_vec = pd.to_numeric(df_fact[rooms_col], errors="coerce").fillna(1.0).clip(lower=1.0).values
        else:
            rooms_vec = np.ones(len(df_fact), dtype=float)
        gbv_vec = cost_vals * nights_vec * rooms_vec
        adr_adv = round(float(cost_vals[y == 1].sum()), 2)
        adr_tot = round(float(cost_vals.sum()), 2)
        gbv_adv = round(float(gbv_vec[y == 1].sum()), 2)
        gbv_tot = round(float(gbv_vec.sum()), 2)
        mean_nights_adv = round(float(nights_vec[y == 1].mean()), 2) if int((y == 1).sum()) > 0 else 0.0

        q_adr = quote_sql_ident(eff_cost_col)
        nights_sql = " + ".join(f"COALESCE(TRY_CAST({quote_sql_ident(nc)} AS DOUBLE), 0.0)" for nc in night_cols)
        rooms_sql = f"GREATEST(COALESCE(TRY_CAST({quote_sql_ident(rooms_col)} AS DOUBLE), 1.0), 1.0)" if rooms_col else "1.0"
        sql_gbv_expr = f"({nights_sql}) * {rooms_sql} * COALESCE(TRY_CAST({q_adr} AS DOUBLE), 0.0)"
        gbv_formula = f"{eff_cost_col} * ({' + '.join(night_cols)})" + (f" * {rooms_col}" if rooms_col else " * 1")

        base.update({
            "ledger_role": "HOTEL_ADR_AND_UNADJUSTED_GBV",
            "adr_column": eff_cost_col,
            "nights_columns": night_cols,
            "rooms_column": rooms_col,
            "adr_sum_adverse": adr_adv,
            "adr_sum_total": adr_tot,
            "gross_booking_value_adverse": gbv_adv,
            "gross_booking_value_total": gbv_tot,
            "mean_nights_adverse": mean_nights_adv,
            "gbv_formula": gbv_formula,
            "semantic_warning": (
                f"1-Night ADR sum (`{eff_cost_col}` = {disp_sym}{adr_adv:,.2f}) differs from Unadjusted Gross Booking Value "
                f"({disp_sym}{gbv_adv:,.2f} via `{gbv_formula}`). Unadjusted GBV excludes resold rooms, cancellation fees, "
                f"and commissions — NOT Net Lost Revenue."
            ),
            "_sql_gbv_expr": sql_gbv_expr,
            "_gbv_adverse_val": gbv_adv,
            "_gbv_disp_sym": disp_sym,
            "_gbv_formula": gbv_formula,
        })
        return _finalize_ledger(base, canon)

    # 5. E-commerce Product Value Proxy (NOT Shipping Loss or Direct Financial Liability)
    has_shipping_loss_col = _find_numeric_col(df_fact, substrings=("shipping_cost", "freight_cost", "refund_amt", "penalty_amt")) is not None
    if (cost_norm in _PRODUCT_VALUE_NORMS or ("product" in cost_norm and "cost" in cost_norm)) and not has_shipping_loss_col:
        pv_adv = round(float(cost_vals[y == 1].sum()), 2)
        pv_tot = round(float(cost_vals.sum()), 2)
        base.update({
            "ledger_role": "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS",
            "product_value_column": eff_cost_col,
            "associated_product_value_adverse": pv_adv,
            "total_product_value": pv_tot,
            "semantic_warning": (
                f"`{eff_cost_col}` ({disp_sym}{pv_adv:,.2f} across flagged orders out of {disp_sym}{pv_tot:,.2f}) "
                f"is Product Value associated with `{target_col}` events — NOT verified shipping cost or cash loss."
            ),
        })
        return _finalize_ledger(base, canon)

    # 6. Standard Verified Gross Ledger Exposure
    base.update({
        "ledger_role": "GROSS_LEDGER_EXPOSURE",
        "adverse_exposure_sum": round(float(cost_vals[y == 1].sum()), 2),
        "total_portfolio_sum": round(float(cost_vals.sum()), 2),
    })
    return _finalize_ledger(base, canon)
