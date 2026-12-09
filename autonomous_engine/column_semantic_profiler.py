"""
=============================================================================
LAYER 1: SEMANTIC COLUMN & DOMAIN WORLD-MODEL (DataX-Ray V9.0)
=============================================================================
Single authoritative semantic classifier for every column and industry domain
across the entire autonomous pipeline.

Eliminates:
  - Non-monetary IDs/codes (e.g., Flight numbers, IDs, Time, Zip) treated as $
  - Immutable geo/physical columns (lat/lon/heading/ident) given as fix advice
  - Split-brain domain classification across 7 downstream engines
  - Hardcoded D2C/WhatsApp copy leaking into Aviation/Healthcare/Finance runs
  - Raw opaque encodings (e.g., Time=1030 instead of 5:10 PM)
=============================================================================
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

# Canonical semantic column roles
ROLE_PRIMARY_KEY = "PRIMARY_KEY"
ROLE_IDENTIFIER_CODE = "IDENTIFIER_CODE"
ROLE_MONETARY_FLOW = "MONETARY_FLOW"
ROLE_TIME_OR_CYCLICAL = "TIME_OR_CYCLICAL"
ROLE_IMMUTABLE_GEO_OR_PHYSICAL = "IMMUTABLE_GEO_OR_PHYSICAL"
ROLE_POST_EVENT_LEAKAGE = "POST_EVENT_LEAKAGE"
ROLE_CONTROLLABLE_LEVER = "CONTROLLABLE_LEVER"
ROLE_OPERATIONAL_METRIC = "OPERATIONAL_METRIC"
ROLE_TARGET_OUTCOME = "TARGET_OUTCOME"
ROLE_LOW_INFO_CONSTANT = "LOW_INFO_CONSTANT"


def _snake_tokens(col_name: str) -> Tuple[str, List[str]]:
    raw = str(col_name or "").strip()
    norm = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", raw).lower()
    norm = re.sub(r"[^a-z0-9]+", "_", norm).strip("_")
    tokens = [t for t in norm.split("_") if t]
    return norm, tokens


# Strict non-monetary tokens that can NEVER be treated as currency/revenue/cost
_NON_MONETARY_EXACT_NAMES: Set[str] = {
    "id", "uid", "udi", "idx", "index", "row_id", "fact_surrogate_id",
    "flight", "flight_no", "flight_num", "flight_number", "tailnum", "tail_num",
    "time", "dep_time", "arr_time", "sched_dep_time", "sched_arr_time",
    "length", "duration", "air_time", "elapsed_time", "distance",
    "day", "dayofweek", "day_of_week", "dayofmonth", "day_of_month",
    "weekday", "week", "month", "year", "quarter", "hour", "minute", "second",
    "age", "tenure", "pregnancies", "cylinders", "horsepower", "weight",
    "displacement", "acceleration", "mpg", "mileage",
    "latitude", "longitude", "lat", "lon", "lng", "x", "y", "z",
    "elevation", "elevation_ft", "altitude", "heading", "length_ft", "width_ft",
    "airport_ref", "airport_ident", "le_ident", "he_ident",
    "lighted", "closed", "pclass", "sibsp", "parch",
    "zip", "zipcode", "postal", "postal_code", "pincode", "phone", "mobile",
    "sku", "upc", "ean", "asin", "isbn", "vin", "imei",
    "quantity", "qty", "units", "count", "num", "number", "rank", "rating", "score",
    "csat", "nps", "stars", "votes", "reviews",
    "visits", "hhs", "households", "baskets", "area", "size", "sqft", "sqm", "parking",
    "glucose", "insulin", "bmi", "bloodpressure", "skin_thickness",
    "ejection_fraction", "creatinine", "sodium", "platelets",
    "rpm", "torque", "tool_wear", "temperature", "pressure", "ph", "density",
    "depth", "table", "carat",
}

_NON_MONETARY_SUBSTRINGS: Tuple[str, ...] = (
    "latitude", "longitude", "_lat", "_lon", "lat_", "lon_",
    "heading", "elevation", "altitude", "displaced_threshold",
    "_ident", "ident_", "_ref", "_code", "_id", "_key", "_no", "_num",
    "flight", "tailnum", "runway", "length_ft", "width_ft",
    "sales_area", "floor_area", "store_size", "_area", "area_", "_sqft", "sqft_",
    "_sqm", "sqm_", "_size", "size_", "_space", "space_", "parking",
    "_baskets", "baskets_", "_visits", "visits_", "_hhs", "households",
    "zipcode", "postal", "pincode", "phone", "mobile",
    "dayofweek", "day_of_week", "timestamp", "datetime",
    "percent", "percentage", "_pct", "_ratio", "_rate", "_index",
    "p_value", "z_stat", "t_stat",
)

_MONETARY_POSITIVE_TOKENS: Set[str] = {
    "revenue", "sales", "sale", "price", "cost", "amount", "amt",
    "salary", "wage", "wages", "income", "payroll", "compensation",
    "margin", "profit", "loss", "ebitda", "ebit", "cogs",
    "fee", "fees", "charge", "charges", "fare", "fares",
    "premium", "claim", "claims", "payout", "liability",
    "loan", "loanamount", "principal", "emi", "installment", "instalment",
    "balance", "credit", "debit", "debt", "receivable", "payable", "overdue", "udhaar",
    "bill", "billed", "billing", "invoice", "invoiced", "payment", "paid",
    "spend", "spending", "expense", "expenses", "budget", "capex", "opex",
    "tax", "gst", "vat", "discount", "rebate", "refund", "cashback",
    "rent", "lease", "adr", "mrp", "freight", "tariff", "commission",
    "mrr", "arr", "acv", "tcv", "ltv", "clv", "gmv", "gbv", "aov", "arpu",
    "valor", "valormensal", "totalgasto", "gasto", "fatura", "preco", "bikri",
    "turnover", "approval", "disbursed", "funded", "sanctioned", "retainer",
    "gross", "net", "value", "valuation", "worth", "deposit",
    "importe", "monto", "montant", "betrag", "umsatz", "preis", "kosten",
    "precio", "prix", "prezzo", "eur", "inr", "usd", "gbp", "jpy",
}

# Non-ASCII / multilingual monetary column terms (Devanagari, CJK, Arabic) matching target_resolver.py
_MULTILINGUAL_MONETARY_TERMS: Tuple[str, ...] = (
    "राशि", "रकम", "रुपये", "रुपए", "कीमत", "मूल्य", "बिल", "बिक्री",
    "खर्च", "लागत", "किराया", "आय", "वेतन", "भुगतान", "लाभ", "मुनाफा",
    "मुनाफ़ा", "नुकसान", "उधार", "बकाया", "ब्याज",
    "金額", "売上", "金额", "المبلغ",
)

_MONETARY_PHRASE_EXCEPTIONS: Tuple[str, ...] = (
    "p_value", "t_value", "z_value", "eigenvalue", "missing_value", "null_value",
    "credit_score", "credit_history", "loan_term", "loan_duration", "loan_count",
    "loan_status", "claim_status", "payment_method", "payment_gateway",
    "payment_mode", "payment_status", "price_tier", "discount_code", "coupon_code",
    "tax_id", "account_id", "invoice_id", "order_id", "bill_id",
)

_CURRENCY_SYMBOL_RE = re.compile(
    r"(?:[₹$€£¥]|/-\s*$|\b(?:inr|usd|eur|gbp|rs\.?)\b)",
    re.IGNORECASE,
)

_IMMUTABLE_GEO_EXACT: Set[str] = {
    "latitude", "longitude", "lat", "lon", "lng", "x", "y", "z",
    "latitude_deg", "longitude_deg", "le_latitude_deg", "le_longitude_deg",
    "he_latitude_deg", "he_longitude_deg", "le_heading_degt", "he_heading_degt",
    "elevation_ft", "le_elevation_ft", "he_elevation_ft",
    "origin_airport_elevation_ft", "dest_airport_elevation_ft",
    "le_displaced_threshold_ft", "he_displaced_threshold_ft",
    "le_ident", "he_ident", "airport_ident", "airport_ref",
    "ident", "gps_code", "iata_code", "icao_code", "local_code",
    "iso_country", "iso_region", "continent",
    "origin_airport_iso_country", "dest_airport_iso_country",
    "gender", "sex", "race", "ethnicity", "nationality", "dob", "birth_year",
    "home_link", "wikipedia_link", "keywords",
}

_IMMUTABLE_GEO_SUBSTRINGS: Tuple[str, ...] = (
    "latitude", "longitude", "_lat", "_lon", "coord",
    "heading_deg", "azimuth", "elevation_ft", "altitude_ft",
    "displaced_threshold", "_ident", "gps_code", "iata_code", "icao_code",
    "local_code", "iso_country", "iso_region", "home_link", "wikipedia_link",
    "zipcode", "postal_code", "pincode", "fips",
)

_IDENTIFIER_EXACT: Set[str] = {
    "id", "uid", "udi", "idx", "index", "row_id", "fact_surrogate_id",
    "flight", "flight_no", "flight_num", "flight_number", "tailnum",
    "airport_ref", "airport_ident", "le_ident", "he_ident", "ident",
    "order_id", "customer_id", "user_id", "account_id", "policy_id",
    "invoice_id", "ticket_id", "employee_id", "patient_id", "loan_id",
    "transaction_id", "shipment_id", "booking_id", "sku_id", "product_id",
    "stock_code", "stockcode", "invoice_no", "invoiceno", "item_code", "product_code",
    "sku", "asin", "upc", "ean", "isbn", "postal_code", "zip_code", "ship_postal_code", "pincode",
    "vin", "imei", "ssn", "aadhaar", "pan", "gstin",
}

_IDENTIFIER_SUFFIXES: Tuple[str, ...] = (
    "_id", "_uid", "_key", "_ref", "_ident", "_guid", "_uuid", "_hash",
)


def is_immutable_or_geo_column(col_name: str) -> bool:
    norm, tokens = _snake_tokens(col_name)
    if not norm:
        return False
    if norm in _IMMUTABLE_GEO_EXACT:
        return True
    if any(sub in norm for sub in _IMMUTABLE_GEO_SUBSTRINGS):
        return True
    if set(tokens) & {"latitude", "longitude", "heading", "azimuth", "elevation", "altitude", "continent"}:
        return True
    return False


def is_identifier_column(col_name: str, series: Optional[pd.Series] = None) -> bool:
    norm, tokens = _snake_tokens(col_name)
    if not norm:
        return False
    if norm in _IDENTIFIER_EXACT:
        return True
    if norm.endswith(_IDENTIFIER_SUFFIXES):
        return True
    if "flight" in tokens and not (set(tokens) & {"delay", "delayed", "price", "fare", "cost", "revenue", "status", "length", "duration"}):
        # e.g. 'Flight', 'FlightNum', 'Flight_Number'
        return True
    if any(k in norm for k in ("serial_no", "seq_no", "record_no", "invoice_no", "order_no", "bill_no", "account_no", "policy_no", "tracking_no", "awb_no")):
        return True
    if series is not None and len(series) >= 50:
        try:
            if pd.api.types.is_integer_dtype(series):
                s_nn = series.dropna()
                if len(s_nn) >= 50 and s_nn.nunique() == len(s_nn):
                    diffs = s_nn.diff().dropna()
                    if len(diffs) > 0 and (diffs == 1).mean() >= 0.95:
                        return True
        except Exception:
            pass
    return False


def is_valid_monetary_column(col_name: str, series: Optional[pd.Series] = None) -> bool:
    """
    Strict semantic proof that a column represents a real monetary / financial ledger
    quantity — NOT a Flight number, ID, duration, coordinate, count, or ratio.
    """
    raw_name = str(col_name or "").strip()
    norm, tokens = _snake_tokens(raw_name)
    has_multilingual_money = any(term in raw_name for term in _MULTILINGUAL_MONETARY_TERMS)
    if not norm and not has_multilingual_money:
        return False

    # 1. Explicit phrase exceptions (e.g. credit_score, payment_gateway, loan_status)
    if norm and any(ex in norm for ex in _MONETARY_PHRASE_EXCEPTIONS):
        return False

    # 2. Hard bans: identifiers, coordinates, time, physical dimensions
    if norm:
        if is_identifier_column(col_name, series):
            return False
        if is_immutable_or_geo_column(col_name):
            return False
        if norm in _NON_MONETARY_EXACT_NAMES:
            return False
        if any(sub in norm for sub in _NON_MONETARY_SUBSTRINGS):
            return False

    # 3. Check raw string currency symbols if series provided
    has_currency_fmt = False
    if series is not None and (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        try:
            samp = series.dropna().astype(str).head(40)
            if not samp.empty and float(samp.str.contains(_CURRENCY_SYMBOL_RE, na=False).mean()) >= 0.25:
                has_currency_fmt = True
        except Exception:
            pass

    # 4. Require explicit monetary semantic signal (name token, multilingual money term, OR currency formatting)
    token_set = set(tokens)
    has_monetary_token = (
        has_multilingual_money
        or bool(token_set & _MONETARY_POSITIVE_TOKENS)
        or norm in ("total", "total_num", "total_clean", "total_val")
    )
    if not has_monetary_token:
        # Substring fallback for compound words like 'monthlycharges', 'loanamount', 'grossapproval'
        if any(k in norm for k in (
            "amount", "revenue", "sales", "price", "cost", "salary", "income",
            "charge", "margin", "profit", "expense", "billing", "invoice",
            "payment", "fare", "premium", "claim", "balance", "installment",
            "instalment", "approval", "valormensal", "totalgasto", "gasto",
            "fatura", "freight", "discount", "refund", "udhaar", "overdue",
        )):
            has_monetary_token = True

    if not (has_monetary_token or has_currency_fmt):
        return False

    # 5. If series provided, verify it is numeric (or numeric after stripping currency symbols)
    if series is not None and len(series) > 0:
        if pd.api.types.is_bool_dtype(series):
            return False
        if pd.api.types.is_numeric_dtype(series):
            s_nn = pd.to_numeric(series, errors="coerce").dropna()
            if len(s_nn) == 0:
                return False
            # Pure binary 0/1 flag is NOT a monetary column (e.g., is_paid, has_discount)
            uniq = set(s_nn.unique())
            if uniq.issubset({0, 1, 0.0, 1.0}):
                return False
            return True
        else:
            s_clean = series.dropna().astype(str).str.replace(r"[₹$€£¥,\s]", "", regex=True)
            s_num = pd.to_numeric(s_clean, errors="coerce")
            return len(s_num) > 0 and float(s_num.notna().mean()) >= 0.75

    return True


def detect_time_encoding(col_name: str, series: Optional[pd.Series] = None) -> Optional[str]:
    """Detects encoded cyclical/time columns so reports decode them into human units."""
    norm, tokens = _snake_tokens(col_name)
    token_set = set(tokens)

    if norm in ("dayofweek", "day_of_week", "weekday") or ("day" in token_set and "week" in token_set):
        return "day_of_week"
    if norm in ("hour", "dep_hour", "departure_hour", "order_hour", "txn_hour") or (norm.endswith("_hour") and "hours" not in norm):
        return "hour_of_day"
    if norm in ("month", "order_month", "txn_month") or norm.endswith("_month"):
        return "month_of_year"
    if norm in ("time", "dep_time", "sched_dep_time", "departure_time") and series is not None and pd.api.types.is_numeric_dtype(series):
        s_nn = pd.to_numeric(series, errors="coerce").dropna()
        if len(s_nn) >= 20:
            mn, mx = float(s_nn.min()), float(s_nn.max())
            if 0 <= mn <= 120 and 720 <= mx <= 1440:
                return "minutes_since_midnight"
            if 0 <= mn <= 2 and 18 <= mx <= 24:
                return "hour_of_day"
    return None


def _minutes_to_clock(val: float) -> str:
    mins = int(round(val))
    mins = max(0, min(1439, mins))
    hh, mm = divmod(mins, 60)
    ampm = "AM" if hh < 12 else "PM"
    h12 = hh % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{mm:02d} {ampm}"


def format_semantic_value(
    col_name: str,
    val: Any,
    series: Optional[pd.Series] = None,
    encoding: Optional[str] = None,
) -> str:
    """Formats raw encoded values (like Time=1030 or DayOfWeek=3) into human-readable labels."""
    enc = encoding or detect_time_encoding(col_name, series)
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return "N/A"
    try:
        if enc == "minutes_since_midnight":
            fv = float(val)
            return f"{_minutes_to_clock(fv)} ({int(round(fv))} min)"
        if enc == "hour_of_day":
            hh = int(round(float(val))) % 24
            ampm = "AM" if hh < 12 else "PM"
            h12 = hh % 12 or 12
            return f"{h12}:00 {ampm} (Hr {hh})"
        if enc == "day_of_week":
            d = int(round(float(val)))
            names = {1: "Day 1 (Mon)", 2: "Day 2 (Tue)", 3: "Day 3 (Wed)", 4: "Day 4 (Thu)", 5: "Day 5 (Fri)", 6: "Day 6 (Sat)", 7: "Day 7 (Sun)"}
            return names.get(d, f"Day {d}")
    except Exception:
        pass
    if isinstance(val, float):
        return f"{val:,.2f}".rstrip("0").rstrip(".")
    return str(val)


def format_semantic_range(
    col_name: str,
    range_str: str,
    series: Optional[pd.Series] = None,
    encoding: Optional[str] = None,
) -> str:
    """Formats pandas interval strings like '(1030.0, 1439.0]' into '5:10 PM – 11:59 PM'."""
    enc = encoding or detect_time_encoding(col_name, series)
    if not enc:
        return str(range_str)
    m = re.match(r"^\s*[\(\[]\s*(-?[\d\.]+)\s*,\s*(-?[\d\.]+)\s*[\)\]]\s*$", str(range_str or ""))
    if not m:
        return str(range_str)
    try:
        lo, hi = float(m.group(1)), float(m.group(2))
        if enc == "minutes_since_midnight":
            return f"{_minutes_to_clock(max(0.0, lo))} – {_minutes_to_clock(min(1439.0, hi))}"
        if enc == "hour_of_day":
            return f"{format_semantic_value(col_name, lo, encoding=enc)} – {format_semantic_value(col_name, hi, encoding=enc)}"
    except Exception:
        pass
    return str(range_str)


def is_controllable_for_advice(
    col_name: str,
    series: Optional[pd.Series] = None,
    max_null_frac: float = 0.55,
) -> bool:
    """
    Returns True ONLY if a column can sensibly be cited in an operational
    recommendation ('keep X below Y' / 'audit X').
    Blocks GPS coordinates, IDs, Flight numbers, headings, URLs, and >55% NULL garbage joins.
    """
    if is_identifier_column(col_name, series):
        return False
    if is_immutable_or_geo_column(col_name):
        return False
    norm, _ = _snake_tokens(col_name)
    if norm in ("origin_airport_type", "dest_airport_type", "airport_type", "continent", "iso_country"):
        return False
    if series is not None and len(series) > 0:
        try:
            null_frac = float(series.isna().mean())
            if null_frac > max_null_frac:
                return False
        except Exception:
            pass
    return True


# =============================================================================
# SINGLE UNIFIED DOMAIN RESOLVER (End of Split-Brain Domain Detection)
# =============================================================================

UNIFIED_DOMAIN_SPECS: Dict[str, Dict[str, Any]] = {
    "aviation": {
        "domain_key": "aviation",
        "domain_name": "Aviation Flight Operations & Airline Network Dispatch",
        "executive_persona": "Chief Flight Operations Officer / VP of Network Control",
        "stage7_ontology_key": "aviation_airlines",
        "stage7_archetype": "nordic_saas_command",
        "triage_verb": "Turnaround Triage if",
        "signals": [
            "airline", "airlines", "flight", "airport", "airportfrom", "airportto",
            "runway", "runways", "iata", "icao", "tailnum", "dep_delay", "arr_delay",
            "origin_airport", "dest_airport", "le_ident", "he_ident", "boarding",
        ],
        "vocab": {
            "domain": "aviation",
            "entity_en": "flights",
            "entity_sg_en": "flight",
            "entity_hi": "फ्लाइट्स",
            "entity_sg_hi": "फ्लाइट",
            "fail_en": "are delayed",
            "fail_short_en": "get delayed",
            "fail_hi": "देर से (Delay) चल रही हैं",
            "safe_en": "depart on time",
            "safe_hi": "समय पर उड़ान भर रही हैं",
            "leak_label_en": "delay hotspot",
            "leak_label_hi": "देरी (Delay) का बड़ा कारण",
            "action_owner_en": "network dispatch & ground ops team",
            "action_owner_hi": "नेटवर्क डिस्पैच व ग्राउंड ऑप्स टीम",
        },
        "worklist_actions": {
            "preventive_en": "Pre-assign priority turnaround ground crew, gate buffer & backup aircraft routing before departure wave",
            "preventive_hi": "डिपार्चर से पहले प्रायोरिटी ग्राउंड क्रू, गेट बफ़र और बैकअप एयरक्राफ्ट स्लॉट तैयार रखें",
            "recovery_en": "Audit turnaround bottleneck, crew rotation & ATC slot hold on this delayed flight to prevent evening cascade",
            "recovery_hi": "इस देरी वाली फ्लाइट के टर्नअराउंड, क्रू रोटेशन व स्लॉट होल्ड की जाँच कर आगे की चेन-देरी रोकें",
        },
        "pathway_playbooks": {
            "A_en": "Add 10–15 min proactive turnaround alerts & priority gate-crew dispatch on top evening-wave flights in {cohort}",
            "B_en": "Re-balance schedule padding, crew-swap buffers & hub gate allocation across {cohort} peak congestion windows",
            "C_en": "Structural schedule bank redesign, spare aircraft positioning & hub slot renegotiation to achieve network parity for {cohort}",
        },
    },
    "d2c_ecommerce": {
        "domain_key": "d2c_ecommerce",
        "domain_name": "E-Commerce, Retail & D2C Fulfillment Operations",
        "executive_persona": "VP of E-Commerce Operations & Growth",
        "stage7_ontology_key": "d2c_brands",
        "stage7_archetype": "editorial_commerce_studio",
        "triage_verb": "Order Verification if",
        "signals": [
            "order_id", "is_rto", "rto_flag", "payment_gateway", "courier_partner",
            "fulfillment_warehouse", "coupon_code", "sku_code", "transit_days",
            "dispatch_delay", "customer_state", "city_tier", "cart", "shopify",
            "reverse_shipping", "net_contribution_margin", "order_status",
        ],
        "vocab": {
            "domain": "ecommerce",
            "entity_en": "orders",
            "entity_sg_en": "order",
            "entity_hi": "ऑर्डर",
            "entity_sg_hi": "ऑर्डर",
            "fail_en": "fail or return (RTO)",
            "fail_short_en": "fail/return",
            "fail_hi": "रिटर्न/फेल (RTO) हो रहे हैं",
            "safe_en": "deliver smoothly",
            "safe_hi": "सही समय पर डिलीवर हो रहे हैं",
            "leak_label_en": "money leak",
            "leak_label_hi": "नुकसान का बड़ा कारण",
            "action_owner_en": "fulfillment & customer ops team",
            "action_owner_hi": "फुलफिलमेंट व कस्टमर ऑप्स टीम",
        },
        "worklist_actions": {
            "preventive_en": "Verify order via automated OTP/WhatsApp confirmation or partial prepaid deposit before warehouse dispatch",
            "preventive_hi": "वेयरहाउस से डिस्पैच से पहले OTP/व्हाट्सएप कन्फर्मेशन या छोटा एडवांस पेमेंट वेरिफाई करें",
            "recovery_en": "Audit courier SLA breach, reverse-shipping loss & promo/COD stacking on this failed order",
            "recovery_hi": "इस फेल/RTO ऑर्डर पर कूरियर देरी, रिवर्स शिपिंग नुकसान और COD/कूपन कारण की जाँच करें",
        },
        "pathway_playbooks": {
            "A_en": "Enable automated OTP/WhatsApp checkout verification & pre-dispatch address check strictly on {cohort}",
            "B_en": "Enforce prepaid-only/partial-deposit rules, block toxic coupon+COD stacking & reroute {cohort} to faster couriers",
            "C_en": "Re-architect checkout risk scoring, regional warehouse inventory placement & courier SLA contracts for {cohort}",
        },
    },
    "retail_pos": {
        "domain_key": "retail_pos",
        "domain_name": "Retail Store, Grocery POS & Merchandising Operations",
        "executive_persona": "VP of Retail Merchandising & Store Operations",
        "stage7_ontology_key": "d2c_brands",
        "stage7_archetype": "editorial_commerce_studio",
        "triage_verb": "Merchandising Audit if",
        "signals": [
            "upc", "store_id", "store_num", "store_name", "base_price", "tpr_only",
            "avg_weekly_baskets", "sales_area_size_num", "product_size", "sub_category",
            "grocery", "supermarket", "aisle", "shelf", "endcap", "markdown",
            "pos_scanner", "ship_mode",
        ],
        "vocab": {
            "domain": "retail_pos",
            "entity_en": "SKU-store weeks",
            "entity_sg_en": "SKU-store week",
            "entity_hi": "SKU-स्टोर रिकॉर्ड्स",
            "entity_sg_hi": "SKU-स्टोर रिकॉर्ड",
            "fail_en": "stall in slow-moving velocity",
            "fail_short_en": "stall / sell slowly",
            "fail_hi": "धीमी बिक्री / स्लो-मूविंग स्थिति में हैं",
            "safe_en": "sell at healthy velocity",
            "safe_hi": "तेज़ी से बिक रहे हैं",
            "leak_label_en": "merchandising & velocity drag",
            "leak_label_hi": "धीमी बिक्री व शेल्फ नुकसान का कारण",
            "action_owner_en": "category management & store merchandising team",
            "action_owner_hi": "कैटेगरी मैनेजमेंट व स्टोर मर्चेंडाइज़िंग टीम",
        },
        "worklist_actions": {
            "preventive_en": "Audit shelf facing allocation, end-cap display pairing & base-price elasticity before running unfeatured markdowns",
            "preventive_hi": "बिना डिस्प्ले के सिर्फ़ प्राइस कट करने से पहले शेल्फ लोकेशन, एंड-कैप डिस्प्ले और कीमत का असर जांचें",
            "recovery_en": "Review dead-stock SKU velocity, rationalize unproductive facings or pair promotion with circular feature + display",
            "recovery_hi": "धीमे बिकने वाले SKU की शेल्फ जगह घटाएँ, डेड-स्टॉक हटाएँ या ऑफर को फीचर व डिस्प्ले के साथ चलाएँ",
        },
        "pathway_playbooks": {
            "A_en": "Audit shelf facings, price-vs-base-price gaps & slow-mover SKUs in {cohort} via a 2-week store test",
            "B_en": "Reallocate promotional budget from margin-eroding silent price cuts toward high-lift display & feature placement in {cohort}",
            "C_en": "Rationalize underperforming SKU assortments & localize planograms across store tiers in {cohort}",
        },
    },
    "logistics_freight": {
        "domain_key": "logistics_freight",
        "domain_name": "Supply Chain, Freight & Fleet Logistics",
        "executive_persona": "VP of Supply Chain & Fleet Logistics",
        "stage7_ontology_key": "logistics_freight",
        "stage7_archetype": "nordic_saas_command",
        "triage_verb": "Dispatch Audit if",
        "signals": [
            "shipment", "consignment", "freight", "demurrage", "origin_hub",
            "destination_hub", "warehouse", "fleet", "truck", "vessel", "cargo",
            "delivery_sla", "transit_delay", "dropoff_borough", "pickup_borough",
        ],
        "vocab": {
            "domain": "logistics",
            "entity_en": "shipments",
            "entity_sg_en": "shipment",
            "entity_hi": "शिपमेंट",
            "entity_sg_hi": "शिपमेंट",
            "fail_en": "breach delivery SLA",
            "fail_short_en": "miss SLA",
            "fail_hi": "डिलीवरी SLA तोड़ रहे हैं",
            "safe_en": "arrive on time",
            "safe_hi": "समय पर पहुँच रहे हैं",
            "leak_label_en": "logistics bottleneck",
            "leak_label_hi": "लॉजिस्टिक्स रुकावट",
            "action_owner_en": "dispatch & fleet ops team",
            "action_owner_hi": "डिस्पैच व फ्लीट ऑप्स टीम",
        },
        "worklist_actions": {
            "preventive_en": "Escalate shipment to priority lane routing & verify hub dock slot before cutoff",
            "preventive_hi": "कट-ऑफ से पहले शिपमेंट को प्रायोरिटी रूट व हब डॉक स्लॉट पर शिफ्ट करें",
            "recovery_en": "Audit carrier transit hold, hub dwell time & demurrage penalty on this breached shipment",
            "recovery_hi": "इस लेट शिपमेंट पर कैरियर होल्ड, हब देरी व पेनल्टी की रूट-कॉज़ जाँच करें",
        },
        "pathway_playbooks": {
            "A_en": "Deploy pre-cutoff dwell alerts & priority lane escalation on high-risk {cohort} loads",
            "B_en": "Reallocate carrier lane mix, dock shift staffing & SLA penalty enforcement across {cohort}",
            "C_en": "Redesign hub-and-spoke network capacity, multi-carrier failover & transit contracts for {cohort}",
        },
    },
    "fintech_banking": {
        "domain_key": "fintech_banking",
        "domain_name": "Banking, Credit Risk & Retail Lending",
        "executive_persona": "Chief Risk Officer / Head of Credit Underwriting",
        "stage7_ontology_key": "fintech_lending",
        "stage7_archetype": "swiss_institutional_terminal",
        "triage_verb": "Underwriting Audit if",
        "signals": [
            "loan", "loan_amount", "loanamount", "default", "interest_rate", "dti",
            "fico", "cibil", "dpd", "npa", "emi", "installment", "borrower",
            "credit_score", "credit_limit", "not_fully_paid", "charged_off", "fraud",
            "loan_status", "gross_approval", "sba_guaranteed_approval",
            "initial_interest_rate", "revolver_status", "collateral_ind", "chargeoff",
        ],
        "vocab": {
            "domain": "finance",
            "entity_en": "accounts",
            "entity_sg_en": "account",
            "entity_hi": "खाते",
            "entity_sg_hi": "खाता",
            "fail_en": "default or turn delinquent",
            "fail_short_en": "default",
            "fail_hi": "डिफ़ॉल्ट / बकाया हो रहे हैं",
            "safe_en": "repay on schedule",
            "safe_hi": "समय पर भुगतान कर रहे हैं",
            "leak_label_en": "credit loss exposure",
            "leak_label_hi": "क्रेडिट नुकसान का जोखिम",
            "action_owner_en": "credit risk & collections team",
            "action_owner_hi": "क्रेडिट रिस्क व कलेक्शन टीम",
        },
        "worklist_actions": {
            "preventive_en": "Trigger manual underwriting review, income/DTI verification & early-delinquency outreach",
            "preventive_hi": "मैन्युअल अंडरराइटिंग जाँच, आय/DTI वेरिफिकेशन और अर्ली-रिमाइंडर शुरू करें",
            "recovery_en": "Initiate structured collections workout, collateral check & loss-mitigation audit on defaulted account",
            "recovery_hi": "डिफ़ॉल्ट खाते पर रिकवरी वर्कआउट, कोलैटरल जाँच व अंडरराइटिंग ऑडिट शुरू करें",
        },
        "pathway_playbooks": {
            "A_en": "Tighten manual underwriting review & early-warning DPD reminders for new originations in {cohort}",
            "B_en": "Adjust risk-based pricing, DTI/LTV cutoffs & collateral requirements across {cohort}",
            "C_en": "Rebuild automated credit-scoring cutoffs, portfolio concentration limits & recovery workflows for {cohort}",
        },
    },
    "insurance": {
        "domain_key": "insurance",
        "domain_name": "Insurance Underwriting & Actuarial Claims",
        "executive_persona": "Chief Underwriting Officer / Chief Actuary",
        "stage7_ontology_key": "fintech_lending",
        "stage7_archetype": "swiss_institutional_terminal",
        "triage_verb": "Actuarial Review if",
        "signals": ["policy_id", "claim", "claims", "premium", "deductible", "actuarial", "underwriting", "smoker", "insured"],
        "vocab": {
            "domain": "insurance",
            "entity_en": "policies",
            "entity_sg_en": "policy",
            "entity_hi": "पॉलिसियाँ",
            "entity_sg_hi": "पॉलिसी",
            "fail_en": "trigger high-loss claims",
            "fail_short_en": "file claims",
            "fail_hi": "क्लेम / नुकसान पैदा कर रही हैं",
            "safe_en": "stay claim-free",
            "safe_hi": "बिना क्लेम सुरक्षित चल रही हैं",
            "leak_label_en": "loss-ratio leak",
            "leak_label_hi": "क्लेम नुकसान का कारण",
            "action_owner_en": "underwriting & actuarial team",
            "action_owner_hi": "अंडरराइटिंग व एक्चुरियल टीम",
        },
        "worklist_actions": {
            "preventive_en": "Review policy risk tier, deductible structure & renewal underwriting pricing",
            "preventive_hi": "पॉलिसी रिस्क टियर, डिडक्टिबल और रिन्यूअल प्रीमियम की समीक्षा करें",
            "recovery_en": "Audit claim severity, fraud indicators & subrogation recovery potential on realized claim",
            "recovery_hi": "क्लेम की गंभीरता, फ्रॉड संकेतों और रिकवरी संभावना का ऑडिट करें",
        },
        "pathway_playbooks": {
            "A_en": "Flag high-risk renewals in {cohort} for secondary actuarial underwriting review",
            "B_en": "Recalibrate deductibles, co-pay tiers & risk-adjusted pricing schedules for {cohort}",
            "C_en": "Restructure actuarial rating tables, claims triage automation & reinsurance treaties for {cohort}",
        },
    },
    "saas_telecom": {
        "domain_key": "saas_telecom",
        "domain_name": "Subscription, SaaS & Telecom Retention",
        "executive_persona": "Chief Customer Officer / VP of Retention",
        "stage7_ontology_key": "b2b_enterprise",
        "stage7_archetype": "nordic_saas_command",
        "triage_verb": "Churn Intervention if",
        "signals": [
            "churn", "mrr", "arr", "subscription", "contract", "monthlycharges",
            "totalcharges", "tipocontrato", "telecom", "telco", "renewal", "saas",
        ],
        "vocab": {
            "domain": "saas",
            "entity_en": "subscribers",
            "entity_sg_en": "subscriber",
            "entity_hi": "सब्सक्राइबर",
            "entity_sg_hi": "सब्सक्राइबर",
            "fail_en": "churn / cancel",
            "fail_short_en": "churn",
            "fail_hi": "सर्विस छोड़ (Churn) रहे हैं",
            "safe_en": "stay subscribed",
            "safe_hi": "सक्रिय बने हुए हैं",
            "leak_label_en": "churn leak",
            "leak_label_hi": "चर्न (ग्राहक छूटने) का कारण",
            "action_owner_en": "customer success & retention team",
            "action_owner_hi": "कस्टमर सक्सेस व रिटेंशन टीम",
        },
        "worklist_actions": {
            "preventive_en": "Launch proactive CSM health check & annual-plan upgrade incentive before renewal date",
            "preventive_hi": "रिन्यूअल से पहले CSM कॉल और वार्षिक प्लान अपग्रेड ऑफर देकर चर्न रोकें",
            "recovery_en": "Conduct exit root-cause audit & targeted win-back offer on churned account",
            "recovery_hi": "छोड़ चुके खाते के कारण की जाँच कर लक्षित विन-बैक अभियान चलाएँ",
        },
        "pathway_playbooks": {
            "A_en": "Trigger proactive 30-day pre-renewal CSM outreach on highest-risk accounts in {cohort}",
            "B_en": "Introduce annual-contract migration incentives & onboarding milestones for {cohort}",
            "C_en": "Re-design pricing packaging, product stickiness loops & automated health scoring for {cohort}",
        },
    },
    "healthcare": {
        "domain_key": "healthcare",
        "domain_name": "Clinical Operations & Patient Safety",
        "executive_persona": "Chief Medical Officer / Clinical Operations Board",
        "stage7_ontology_key": "healthcare_operations",
        "stage7_archetype": "clinical_diagnostic_clarity",
        "triage_verb": "Clinical Screen if",
        "signals": [
            "patient", "hospital", "clinical", "diagnosis", "readmission", "glucose",
            "insulin", "bmi", "ejection_fraction", "hypertension", "stroke", "diabetes",
            "mortality", "death_event", "ward", "physician",
            "patient_age", "patient_sex", "medical_condition", "medication", "doctor",
            "health_professional", "device_operator", "device_class", "severe_patient_harm",
            "admission_type", "blood_type", "malignant", "tumor", "biopsy", "mdr_report_key",
        ],
        "vocab": {
            "domain": "healthcare",
            "entity_en": "patients",
            "entity_sg_en": "patient",
            "entity_hi": "मरीज़",
            "entity_sg_hi": "मरीज़",
            "fail_en": "experience adverse clinical events",
            "fail_short_en": "face clinical risk",
            "fail_hi": "चिकित्सीय जोखिम में हैं",
            "safe_en": "remain clinically stable",
            "safe_hi": "स्थिर स्थिति में हैं",
            "leak_label_en": "clinical risk cluster",
            "leak_label_hi": "चिकित्सीय जोखिम केंद्र",
            "action_owner_en": "clinical care & triage team",
            "action_owner_hi": "क्लिनिकल केयर व ट्राइएज टीम",
        },
        "worklist_actions": {
            "preventive_en": "Schedule priority clinical screening, biomarker review & preventive care consult",
            "preventive_hi": "प्राथमिकता के आधार पर क्लिनिकल जाँच व डॉक्टर परामर्श शेड्यूल करें",
            "recovery_en": "Conduct clinical case audit & post-event follow-up care protocol review",
            "recovery_hi": "इस केस का क्लिनिकल ऑडिट व फॉलो-अप प्रोटोकॉल समीक्षा करें",
        },
        "pathway_playbooks": {
            "A_en": "Deploy automated EHR risk flags for early clinician screening in {cohort}",
            "B_en": "Implement structured diagnostic follow-up & specialist referral pathways for {cohort}",
            "C_en": "Establish longitudinal care-management protocols & preventive monitoring infrastructure for {cohort}",
        },
    },
    "manufacturing_industrial": {
        "domain_key": "manufacturing_industrial",
        "domain_name": "Industrial Manufacturing, QA & Predictive Maintenance",
        "executive_persona": "VP of Plant Operations & Quality Engineering",
        "stage7_ontology_key": "manufacturing_industrial",
        "stage7_archetype": "industrial_scada_telemetry",
        "triage_verb": "QA Inspection if",
        "signals": [
            "machine", "sensor", "scada", "downtime", "oee", "torque", "rpm",
            "tool_wear", "scrap", "defect", "batch", "acidity", "sulphates",
            "cylinders", "horsepower", "mpg", "carat", "clarity", "cut",
            "vin", "drive_train", "fuel_type", "trans_type", "tire_size", "crash",
            "maketxt", "modeltxt",
        ],
        "vocab": {
            "domain": "manufacturing",
            "entity_en": "units",
            "entity_sg_en": "unit",
            "entity_hi": "यूनिट्स",
            "entity_sg_hi": "यूनिट",
            "fail_en": "fail quality / breakdown",
            "fail_short_en": "fail QA",
            "fail_hi": "क्वालिटी फेल / खराब हो रही हैं",
            "safe_en": "pass within tolerance",
            "safe_hi": "सही मानक पर चल रही हैं",
            "leak_label_en": "defect / failure hotspot",
            "leak_label_hi": "खराबी का प्रमुख केंद्र",
            "action_owner_en": "plant QA & maintenance team",
            "action_owner_hi": "प्लांट QA व मेंटेनेंस टीम",
        },
        "worklist_actions": {
            "preventive_en": "Schedule preventive maintenance calibration & inline QA tolerance check before next shift",
            "preventive_hi": "अगली शिफ्ट से पहले प्रिवेंटिव मेंटेनेंस व क्वालिटी टॉलरेंस जाँच करें",
            "recovery_en": "Run root-cause failure teardown & sensor threshold recalibration on failed unit",
            "recovery_hi": "खराब यूनिट की रूट-कॉज़ जाँच व मशीन कैलिब्रेशन ऑडिट करें",
        },
        "pathway_playbooks": {
            "A_en": "Set pre-shift SCADA tolerance alerts & inline spot checks for {cohort}",
            "B_en": "Tighten preventive maintenance intervals & process control limits across {cohort}",
            "C_en": "Upgrade tooling, automated inline QA sensors & line engineering for {cohort}",
        },
    },
    "hr_workforce": {
        "domain_key": "hr_workforce",
        "domain_name": "Workforce Analytics & Employee Retention",
        "executive_persona": "Chief People Officer / VP of HR",
        "stage7_ontology_key": "b2b_enterprise",
        "stage7_archetype": "editorial_commerce_studio",
        "triage_verb": "Retention Check-In if",
        "signals": [
            "attrition", "employee", "jobrole", "department", "overtime", "monthlyincome",
            "worklifebalance", "empid", "emp_id", "dateofhire", "date_of_hire",
            "dateoftermination", "termd", "perfscoreid", "recruitment_source", "engagement_survey",
        ],
        "vocab": {
            "domain": "hr",
            "entity_en": "employees",
            "entity_sg_en": "employee",
            "entity_hi": "कर्मचारी",
            "entity_sg_hi": "कर्मचारी",
            "fail_en": "leave (attrition)",
            "fail_short_en": "exit",
            "fail_hi": "नौकरी छोड़ रहे हैं",
            "safe_en": "stay retained",
            "safe_hi": "कंपनी में बने हुए हैं",
            "leak_label_en": "attrition hotspot",
            "leak_label_hi": "कर्मचारी छोड़ने का कारण",
            "action_owner_en": "HR & people managers",
            "action_owner_hi": "HR व टीम मैनेजर",
        },
        "worklist_actions": {
            "preventive_en": "Schedule manager stay-interview, workload review & career-growth check-in",
            "preventive_hi": "मैनेजर स्टे-इंटरव्यू, वर्कलोड और ग्रोथ प्लान की समीक्षा करें",
            "recovery_en": "Analyze exit interview feedback, compensation parity & team turnover drivers",
            "recovery_hi": "एग्ज़िट फीडबैक, वेतन तुलना और टीम टर्नओवर कारणों की समीक्षा करें",
        },
        "pathway_playbooks": {
            "A_en": "Conduct structured manager stay-interviews & overtime audits inside {cohort}",
            "B_en": "Rebalance compensation bands, shift/overtime caps & career progression paths in {cohort}",
            "C_en": "Redesign role architecture, leadership enablement & retention incentive programs for {cohort}",
        },
    },
    "hospitality_travel": {
        "domain_key": "hospitality_travel",
        "domain_name": "Hospitality, Hotel Revenue & Guest Operations",
        "executive_persona": "VP of Revenue Management & Guest Operations",
        "stage7_ontology_key": "food_beverage_qsr",
        "stage7_archetype": "editorial_commerce_studio",
        "triage_verb": "Booking Review if",
        "signals": ["hotel", "is_canceled", "adr", "lead_time", "room_type", "market_segment", "restaurant", "dining", "tip", "smoker"],
        "vocab": {
            "domain": "hospitality",
            "entity_en": "bookings",
            "entity_sg_en": "booking",
            "entity_hi": "बुकिंग",
            "entity_sg_hi": "बुकिंग",
            "fail_en": "cancel or drop",
            "fail_short_en": "cancel",
            "fail_hi": "कैंसिल हो रही हैं",
            "safe_en": "complete smoothly",
            "safe_hi": "सफलतापूर्वक पूरी हो रही हैं",
            "leak_label_en": "cancellation leak",
            "leak_label_hi": "बुकिंग कैंसिलेशन का कारण",
            "action_owner_en": "revenue & guest ops team",
            "action_owner_hi": "रेवेन्यू व गेस्ट ऑप्स टीम",
        },
        "worklist_actions": {
            "preventive_en": "Confirm reservation with deposit policy check or targeted pre-arrival guest outreach",
            "preventive_hi": "प्री-अराइवल कन्फर्मेशन और डिपॉज़िट नीति के साथ बुकिंग सुरक्षित करें",
            "recovery_en": "Audit channel cancellation terms, overbooking buffer & lead-time pricing on lost booking",
            "recovery_hi": "चैनल कैंसिलेशन नियम, लीड-टाइम प्राइसिंग और ओवरबुकिंग बफ़र की जाँच करें",
        },
        "pathway_playbooks": {
            "A_en": "Add automated pre-arrival confirmation reminders for high-risk bookings in {cohort}",
            "B_en": "Enforce tiered deposit rules & dynamic overbooking buffers across {cohort}",
            "C_en": "Re-architect OTA channel mix, cancellation policies & yield management for {cohort}",
        },
    },
    "real_estate": {
        "domain_key": "real_estate",
        "domain_name": "Real Estate Valuation & Property Portfolio",
        "executive_persona": "Chief Real Estate Investment Officer",
        "stage7_ontology_key": "real_estate_proptech",
        "stage7_archetype": "nordic_saas_command",
        "triage_verb": "Valuation Appraisal if",
        "signals": ["house_value", "median_house_value", "ocean_proximity", "sqft", "property", "tenant", "occupancy", "lease"],
        "vocab": {
            "domain": "real_estate",
            "entity_en": "properties",
            "entity_sg_en": "property",
            "entity_hi": "प्रॉपर्टी",
            "entity_sg_hi": "प्रॉपर्टी",
            "fail_en": "underperform valuation",
            "fail_short_en": "underperform",
            "fail_hi": "कम मूल्यांकन / जोखिम में हैं",
            "safe_en": "hold strong value",
            "safe_hi": "मज़बूत मूल्य पर हैं",
            "leak_label_en": "valuation drag",
            "leak_label_hi": "मूल्यांकन गिरावट",
            "action_owner_en": "portfolio & valuation team",
            "action_owner_hi": "पोर्टफोलियो व वैल्यूएशन टीम",
        },
        "worklist_actions": {
            "preventive_en": "Run localized appraisal audit & rent/yield benchmarking before capital allocation",
            "preventive_hi": "पूंजी निवेश से पहले लोकल वैल्यूएशन व रेंटल यील्ड ऑडिट करें",
            "recovery_en": "Review distressed asset repositioning, pricing adjustment or divestment options",
            "recovery_hi": "कमजोर संपत्ति के रिपोजिशनिंग, मूल्य सुधार या एग्ज़िट विकल्पों की जाँच करें",
        },
        "pathway_playbooks": {
            "A_en": "Institute automated valuation variance checks for assets in {cohort}",
            "B_en": "Rebalance acquisition underwriting criteria & pricing benchmarks across {cohort}",
            "C_en": "Restructure regional portfolio allocation & capital deployment strategy for {cohort}",
        },
    },
    "dairy_agri": {
        "domain_key": "dairy_agri",
        "domain_name": "Dairy, Cold-Chain & Agri-Supply Operations",
        "executive_persona": "VP of Dairy & Agri Supply Chain Operations",
        "stage7_ontology_key": "manufacturing_industrial",
        "stage7_archetype": "industrial_scada_telemetry",
        "triage_verb": "Quality & Cold-Chain Audit if",
        "signals": [
            "milk", "dairy", "number_of_cows", "farm_size", "turbidity", "paneer",
            "curd", "ghee", "buttermilk", "sweetness", "crunchiness", "juiciness",
            "ripeness", "brix", "harvest", "crop", "cold_chain",
        ],
        "vocab": {
            "domain": "dairy_ops",
            "entity_en": "dairy batches",
            "entity_sg_en": "dairy batch",
            "entity_hi": "डेरी बैच",
            "entity_sg_hi": "बैच",
            "fail_en": "face quality or cold-chain risk",
            "fail_short_en": "face spoilage/quality risk",
            "fail_hi": "खराबी / क्वालिटी जोखिम में हैं",
            "safe_en": "pass cold-chain standards",
            "safe_hi": "तय मानक पर सुरक्षित हैं",
            "leak_label_en": "spoilage & quality leak",
            "leak_label_hi": "खराबी व क्वालिटी का कारण",
            "action_owner_en": "dairy quality & cold-chain team",
            "action_owner_hi": "डेरी क्वालिटी व कोल्ड-चेन टीम",
        },
        "worklist_actions": {
            "preventive_en": "Verify cold-chain temperature, packaging barrier & intake quality before batch dispatch",
            "preventive_hi": "डिस्पैच से पहले कोल्ड-चेन तापमान, पैकेजिंग व शुरुआती क्वालिटी जाँचें",
            "recovery_en": "Audit storage condition, transit time & supplier BMC compliance on flagged batch",
            "recovery_hi": "प्रभावित बैच के स्टोरेज, ट्रांज़िट समय व सप्लायर केंद्र की जाँच करें",
        },
        "pathway_playbooks": {
            "A_en": "Enforce cold-chain logger & intake QA red-line checks on high-risk {cohort}",
            "B_en": "Shift perishable volume out of weak packaging/storage regimes across {cohort}",
            "C_en": "Upgrade village chilling, FEFO routing & cold-chain packaging infrastructure for {cohort}",
        },
    },
    "general_operations": {
        "domain_key": "general_operations",
        "domain_name": "Enterprise Operations & Risk Intelligence",
        "executive_persona": "Chief Operating Officer / VP of Operations",
        "stage7_ontology_key": "b2b_enterprise",
        "stage7_archetype": "nordic_saas_command",
        "triage_verb": "Operational Review if",
        "signals": [],
        "vocab": {
            "domain": "general",
            "entity_en": "records",
            "entity_sg_en": "record",
            "entity_hi": "रिकॉर्ड्स",
            "entity_sg_hi": "रिकॉर्ड",
            "fail_en": "experience adverse events",
            "fail_short_en": "fail",
            "fail_hi": "समस्या में आ रहे हैं",
            "safe_en": "operate normally",
            "safe_hi": "सामान्य रूप से चल रहे हैं",
            "leak_label_en": "operational bottleneck",
            "leak_label_hi": "प्रमुख ऑपरेशनल रुकावट",
            "action_owner_en": "operations team",
            "action_owner_hi": "ऑपरेशंस टीम",
        },
        "worklist_actions": {
            "preventive_en": "Inspect flagged high-risk record and apply preventive operational guardrail before breach",
            "preventive_hi": "हाई-रिस्क रिकॉर्ड की जाँच कर समस्या होने से पहले रोकथाम नियम लागू करें",
            "recovery_en": "Audit root cause on breached record to eliminate recurring systemic friction",
            "recovery_hi": "प्रभावित रिकॉर्ड के मूल कारण की जाँच कर बार-बार होने वाली गड़बड़ी रोकें",
        },
        "pathway_playbooks": {
            "A_en": "Run a focused 2-week early-warning triage pilot on top risk drivers in {cohort}",
            "B_en": "Execute targeted process & SLA controls directly on controllable bottlenecks in {cohort}",
            "C_en": "Implement structural workflow redesign & capacity rebalancing to bring {cohort} to baseline parity",
        },
    },
}


_UNIFIED_AMBIGUOUS_SIGNALS: Set[str] = {
    "shelf", "tip", "smoker", "cut", "contract", "department", "property",
    "batch", "defect", "balance", "charges", "default", "branch", "segment",
}


def resolve_unified_domain(
    columns: Sequence[str],
    filename: str = "",
    sample_df: Optional[pd.DataFrame] = None,
    target_col: Optional[str] = None,
    is_financial: bool = False,
) -> Dict[str, Any]:
    """
    Single Source of Truth for domain classification across ALL pipeline stages
    (Stage 5 Dossier, Omni Scanner, Ranked Leaks, Worklist, Voice Brief, Stage 7 Dashboard).
    """
    col_norms = [_snake_tokens(c)[0] for c in columns]
    token_bag: Set[str] = set()
    for c in columns:
        _, toks = _snake_tokens(c)
        token_bag.update(toks)
    if filename:
        fn_norm, fn_toks = _snake_tokens(filename)
        col_norms.append(fn_norm)
        token_bag.update(fn_toks)
    if target_col:
        tc_norm, tc_toks = _snake_tokens(target_col)
        col_norms.append(tc_norm)
        token_bag.update(tc_toks)

    joined_corpus = " " + " ".join(col_norms) + " "
    norm_set = set(col_norms)

    best_key = "general_operations"
    best_score = 0
    for dkey, spec in UNIFIED_DOMAIN_SPECS.items():
        if dkey == "general_operations":
            continue
        score = 0
        for sig in spec["signals"]:
            s_low = sig.lower()
            is_ambig = s_low in _UNIFIED_AMBIGUOUS_SIGNALS
            if "_" in s_low:
                if s_low in norm_set or re.search(rf"(?<![a-z0-9]){re.escape(s_low)}(?![a-z0-9])", joined_corpus):
                    score += 3
            else:
                if s_low in norm_set:
                    score += 1 if is_ambig else 2
                elif s_low in token_bag or re.search(rf"(?<![a-z0-9]){re.escape(s_low)}(?![a-z0-9])", joined_corpus):
                    score += 0 if is_ambig else 2
        if dkey == "retail_pos":
            if {"store", "item", "sales"} <= token_bag:
                score += 3
            if {"sub_category", "ship_mode"} <= norm_set or ({"sub_category", "profit"} <= norm_set):
                score += 2
        if score > best_score:
            best_score = score
            best_key = dkey

    if best_score < 2:
        best_key = "general_operations"

    spec = dict(UNIFIED_DOMAIN_SPECS[best_key])
    spec["match_score"] = best_score
    spec["vocab"] = dict(spec["vocab"])
    spec["worklist_actions"] = dict(spec.get("worklist_actions") or {})
    spec["pathway_playbooks"] = dict(spec.get("pathway_playbooks") or {})

    # Specialize Aviation CX / Passenger Satisfaction vs Flight Delay Dispatch
    if best_key == "aviation":
        tc_low = str(target_col or "").lower()
        is_aviation_cx = (
            (any(k in tc_low for k in ("satisf", "csat", "rating", "sentiment", "nps", "experience"))
             and not any(k in tc_low for k in ("delay", "cancel")))
            or (
                not tc_low
                and any(k in token_bag for k in ("satisfaction", "dissatisfied", "satisfied", "wifi", "cleanliness", "leg_room"))
                and not any(k in token_bag for k in ("dep_delay", "arr_delay", "delay", "delays", "late_aircraft"))
            )
        )
        if is_aviation_cx:
            _joined_all = (str(target_col or "") + " " + " ".join(str(c) for c in columns)).lower()
            if sample_df is not None and target_col and target_col in sample_df.columns:
                try:
                    _samp_vals = " ".join(sample_df[target_col].dropna().astype(str).unique()[:10]).lower()
                    _joined_all = _joined_all + " " + _samp_vals
                except Exception:
                    pass
            _is_neutral_dissat = "neutral or dissatisfied" in _joined_all
            _fail_en_cx = "are neutral or dissatisfied" if _is_neutral_dissat else "report dissatisfaction"
            _fail_short_cx = "neutral/dissatisfied" if _is_neutral_dissat else "are dissatisfied"
            _fail_hi_cx = "तटस्थ या असंतुष्ट हैं" if _is_neutral_dissat else "यात्रा अनुभव से असंतुष्ट हैं"
            spec["domain_name"] = "Aviation Passenger Experience & In-Flight Satisfaction"
            spec["executive_persona"] = "VP of Guest Experience & Airline Service Quality"
            spec["triage_verb"] = "CX Service Audit if"
            spec["vocab"].update({
                "entity_en": "passengers",
                "entity_sg_en": "passenger",
                "entity_hi": "यात्री",
                "entity_sg_hi": "यात्री",
                "fail_en": _fail_en_cx,
                "fail_short_en": _fail_short_cx,
                "fail_hi": _fail_hi_cx,
                "safe_en": "report satisfaction",
                "safe_hi": "यात्रा से संतुष्ट हैं",
                "leak_label_en": "dissatisfaction driver",
                "leak_label_hi": "असंतोष का बड़ा कारण",
                "action_owner_en": "cabin experience & digital onboarding team",
                "action_owner_hi": "कैबिन एक्सपीरियंस व डिजिटल बोर्डिंग टीम",
            })
            spec["worklist_actions"] = {
                "preventive_en": "Proactively upgrade digital online boarding, pre-flight WiFi pass & cabin service touchpoints",
                "preventive_hi": "ऑनलाइन बोर्डिंग, वाई-फाई एक्सेस और केबिन सर्विस टचपॉइंट्स को पहले से बेहतर बनाएं",
                "recovery_en": "Trigger passenger service-recovery outreach & friction audit across WiFi, check-in, and seat comfort",
                "recovery_hi": "यात्री के लिए सर्विस रिकवरी संपर्क करें और वाई-फाई, चेक-इन व सीट आराम की जाँच करें",
            }
            spec["pathway_playbooks"] = {
                "A_en": "Enable proactive digital check-in prompts & fast-track boarding reminders for {cohort}",
                "B_en": "Targeted cabin comfort, inflight WiFi & online-boarding UX upgrades across {cohort}",
                "C_en": "End-to-end passenger journey redesign across digital booking, gate check-in & cabin tiers for {cohort}",
            }

    if not is_financial and spec["vocab"].get("leak_label_en") == "money leak":
        spec["vocab"]["leak_label_en"] = "risk hotspot"
    return spec


def profile_dataframe_semantics(
    df: pd.DataFrame,
    target_col: Optional[str] = None,
    blueprint: Optional[Dict[str, Any]] = None,
    filename: str = "",
) -> Dict[str, Any]:
    """
    Builds the Layer 1 Column Semantic World-Model for an entire DataFrame.
    Returns per-column roles, null rates, controllability, time encodings,
    near-constant warnings, and the unified domain contract.
    """
    n_rows = max(len(df), 1)
    # Use a fast representative sample on very large tables for O(1) profiling latency
    sample_df = df.sample(n=min(len(df), 15000), random_state=42) if len(df) > 15000 else df

    col_profiles: Dict[str, Dict[str, Any]] = {}
    monetary_candidates: List[str] = []
    controllable_levers: List[str] = []
    immutable_geo_cols: List[str] = []
    identifier_cols: List[str] = []
    high_null_cols: List[str] = []
    near_constant_cols: List[str] = []
    time_encoded_cols: Dict[str, str] = {}

    for col in df.columns:
        s_full = df[col]
        s_samp = sample_df[col]
        null_pct = round(float(s_full.isna().mean() * 100.0), 2)
        s_nn = s_samp.dropna()
        nunique_samp = int(s_nn.nunique()) if len(s_nn) > 0 else 0
        top_share = 0.0
        if len(s_nn) > 0:
            try:
                top_share = round(float(s_nn.value_counts(normalize=True).iloc[0]), 4)
            except Exception:
                top_share = 0.0

        time_enc = detect_time_encoding(col, s_samp)
        is_id = is_identifier_column(col, s_samp)
        is_geo = is_immutable_or_geo_column(col)
        is_mon = is_valid_monetary_column(col, s_samp)

        if target_col and col == target_col:
            role = ROLE_TARGET_OUTCOME
        elif null_pct >= 99.0 or (nunique_samp <= 1 and len(s_nn) > 0):
            role = ROLE_LOW_INFO_CONSTANT
        elif is_id:
            role = ROLE_IDENTIFIER_CODE
        elif is_geo:
            role = ROLE_IMMUTABLE_GEO_OR_PHYSICAL
        elif time_enc is not None:
            role = ROLE_TIME_OR_CYCLICAL
        elif is_mon:
            role = ROLE_MONETARY_FLOW
        elif top_share >= 0.96 and not pd.api.types.is_numeric_dtype(s_samp):
            role = ROLE_LOW_INFO_CONSTANT
        elif pd.api.types.is_numeric_dtype(s_samp):
            role = ROLE_OPERATIONAL_METRIC
        else:
            role = ROLE_CONTROLLABLE_LEVER

        controllable = (
            role in (ROLE_CONTROLLABLE_LEVER, ROLE_OPERATIONAL_METRIC, ROLE_MONETARY_FLOW, ROLE_TIME_OR_CYCLICAL)
            and null_pct <= 55.0
            and top_share < 0.96
            and not is_geo
            and not is_id
        )

        if is_mon:
            monetary_candidates.append(col)
        if is_id:
            identifier_cols.append(col)
        if is_geo:
            immutable_geo_cols.append(col)
        if null_pct > 55.0:
            high_null_cols.append(col)
        if top_share >= 0.95:
            near_constant_cols.append(col)
        if time_enc:
            time_encoded_cols[col] = time_enc
        if controllable:
            controllable_levers.append(col)

        col_profiles[col] = {
            "role": role,
            "dtype": str(s_full.dtype),
            "null_pct": null_pct,
            "nunique_sample": nunique_samp,
            "top_value_share": top_share,
            "is_valid_monetary": is_mon,
            "is_controllable_for_advice": controllable,
            "is_immutable_geo": is_geo,
            "is_identifier": is_id,
            "time_encoding": time_enc,
        }

    domain_contract = resolve_unified_domain(
        columns=list(df.columns),
        filename=filename or (str(blueprint.get("project_title", "")) if isinstance(blueprint, dict) else ""),
        sample_df=sample_df,
        target_col=target_col,
        is_financial=len(monetary_candidates) > 0,
    )

    return {
        "schema_version": "1.0",
        "total_rows": n_rows,
        "total_columns": len(df.columns),
        "domain_contract": domain_contract,
        "monetary_candidates": monetary_candidates,
        "controllable_levers": controllable_levers,
        "immutable_geo_cols": immutable_geo_cols,
        "identifier_cols": identifier_cols,
        "high_null_cols": high_null_cols,
        "near_constant_cols": near_constant_cols,
        "time_encoded_cols": time_encoded_cols,
        "columns": col_profiles,
    }
