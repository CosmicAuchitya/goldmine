import re
from typing import Optional, Dict, Any, Tuple, Set, List
import numpy as np
import pandas as pd

def is_index_artifact(col_name: str, series: Optional[pd.Series] = None) -> bool:
    """
    Detects CSV row index artifacts (e.g. Unnamed: 0, index, level_0, row_id)
    which must never be treated as primary business features, keys, or targets.
    """
    c = str(col_name).strip().lower()
    if re.match(r'^(?:unnamed\s*:?\s*\d*|index|level_\d+|row[\s_]?(?:id|num|number)|_surrogate_id_key)$', c):
        return True
    if series is not None and len(series) > 10:
        # Check monotonic sequence 0, 1, 2, ...
        try:
            s_clean = pd.to_numeric(series.dropna(), errors='coerce')
            if s_clean.notna().mean() > 0.95:
                diffs = s_clean.diff().dropna()
                if (diffs == 1).mean() > 0.95 and s_clean.min() in [0, 1]:
                    if any(k in c for k in ['unnamed', 'index', 'row', 'id']):
                        return True
        except Exception:
            pass
    return False

def is_synthetic_column(col_name: str, blueprint: Optional[Dict[str, Any]] = None) -> bool:
    """
    Identifies stage 3 synthesized feature engineering columns.
    These must not be used as real financial ledgers, primary dimensions, or primary confounders.
    """
    c = str(col_name).strip().lower()
    c_norm = re.sub(r'[.\s\-]+', '_', c).strip('_')
    if blueprint and isinstance(blueprint, dict):
        for f in blueprint.get("forensic_enrichment_columns", []):
            f_name = f.split("=")[0].strip().lower() if "=" in str(f) else str(f).strip().lower()
            if c == f_name or c_norm == re.sub(r'[\s\-]+', '_', f_name):
                return True
    synthetic_suffixes = (
        '_velocity', '_ratio', '_diff', '_log', '_scaled', '_pct', '_tier',
        '_bin', '_bucket', '_norm', '_normed', '_sq', '_zscore', '_score_',
        '_score', '_flag', '_surrogate', '_index', '_impurity', '_is_target', '_penalty',
        '_penalty_index', '_spend_velocity', '_risk_index', '_friction_index'
    )
    # Explicit synthetic derivation markers always remain synthetic unless a physical raw column was renamed cleanly
    _always_synthetic_markers = (
        'friction_penalty', 'market_friction', 'service_friction',
        'penalty_index', 'spend_velocity', 'penalty_score', 'composite_risk', 'synthetic_',
        '_zscore', '_scaled', '_normed', '_bin', '_bucket', '_tier', '_log', '_sq', '_impurity', '_is_target',
    )
    if any(k in c_norm for k in _always_synthetic_markers) or c_norm.startswith(('fact_', '_', 'surrogate_')):
        return True
    # Preserve genuine raw business ratios/scores/pct/flags (e.g. debt_burden_ratio, workplace_score, promo_rebate_pct)
    # unless explicitly enumerated in blueprint['forensic_enrichment_columns'] (checked above).
    _physical_domain_roots = (
        'debt', 'burden', 'credit', 'loan', 'income', 'dti', 'ltv', 'util',
        'discount', 'rebate', 'promo', 'margin', 'tax', 'gst', 'interest',
        'commission', 'increment', 'salary', 'pay', 'loss', 'claim', 'sla',
        'nps', 'csat', 'satisfaction', 'workplace', 'balance', 'happiness',
        'health', 'churn', 'retention', 'conversion', 'bounce', 'exit',
        'click', 'engagement', 'coverage', 'efficiency', 'yield', 'savings',
        'repayment', 'occupancy', 'utilization', 'turnover', 'attendance',
        'quality', 'bmi', 'glucose', 'blood_pressure', 'heart_rate', 'risk_proxy',
    )
    if any(tok in c_norm for tok in _physical_domain_roots):
        return False
    if any(c_norm.endswith(s) for s in synthetic_suffixes):
        return True
    return False


def is_demographic_attribute(col_name: str) -> bool:
    """
    Detects protected/demographic attributes across English, Portuguese, Spanish, French, and German
    (e.g., Sex, Gender, Genero, Race, Ethnicity, Marital Status, Religion, Nationality, Patient/Person Age)
    so operational business dimensions and outcomes are prioritized over personal attributes.
    """
    c = str(col_name).strip().lower()
    c_norm = re.sub(r'[.\s\-]+', '_', c).strip('_')
    exact_demo = {
        'sex', 'gender', 'genero', 'género', 'gênero', 'sexe', 'geschlecht', 'sesso',
        'race', 'ethnicity', 'marital_status', 'maritalstatus', 'estado_civil', 'estadocivil',
        'casado', 'married', 'partner', 'dependentes', 'dependents',
        'religion', 'nationality', 'age_group', 'seniorcitizen', 'aposentado',
        'age', 'patient_age', 'patient_age_yrs', 'patient_age_years', 'customer_age',
        'client_age', 'user_age', 'employee_age', 'driver_age', 'rider_age', 'age_yrs', 'age_years',
        'birth_year', 'dob'
    }
    if c in exact_demo or c_norm in exact_demo:
        return True
    if re.search(r'\b(?:sex|gender|genero|género|gênero|race|ethnicity|marital_status|estado_civil|religion|nationality)\b', c_norm):
        return True
    if re.search(r'\b(?:patient|customer|client|user|employee|driver|rider)_?age\b', c_norm):
        return True
    return False

def is_pseudo_numeric_identifier(col_name: str, series: Optional[pd.Series] = None) -> bool:
    """
    Detects nominal identifiers stored as numbers (e.g., Room Number, Postal Code,
    Zip Code, Phone Number, Account Number, Serial Number, ID/Code suffixes).
    Such columns have no ordinal/cardinal physical meaning and must never be
    sliced into quantile threshold cliffs or operational triage rules.
    """
    if is_index_artifact(col_name, series):
        return True
    c_camel = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(col_name).strip()).lower()
    c = re.sub(r'[.\s\-]+', '_', c_camel).strip('_')
    # Block bare surrogate / record ID names universally (e.g. `id`, `uid`, `pk`, `seq`)
    if c in {'id', 'uid', 'uuid', 'guid', 'pk', 'sk', 'sno', 'sr_no', 'sl_no', 'seq', 'seq_no', 'record_no', 'row_no'}:
        return True
    # Explicit nominal number patterns (handles both snake_case and CamelCase like StockCode, InvoiceNo)
    nominal_patterns = (
        r'(?:\broom[\s_]*(?:number|num|no|id)\b|'
        r'\b(?:zip|postal)[\s_]*(?:code)?\b|'
        r'\b(?:phone|mobile|tel|ssn|sin|pin|fips|serial|routing|iban|barcode|upc|ean|asin|isbn)[\s_]*(?:number|num|no|code|id)?\b|'
        r'\b(?:account|card|flight|ticket|invoice|voucher|order|customer|patient|doctor|hospital|employee|store|branch|emp|dept|merchant|vendor|product|item|stock|sku|part|batch|lot|station|ward|bed)[\s_]*(?:number|num|no|id|code|key)\b)'
    )
    if re.search(nominal_patterns, c):
        return True
    # Suffixes that denote nominal identifiers rather than cardinal quantities
    if c.endswith(('_id', ' id', '_key', ' key', '_uuid', ' uuid', '_code', ' code', ' number', '_number')):
        if not c.startswith(('number_of', 'number of', 'num_of', 'total_', 'count_')):
            return True
    return False


def is_categorical_or_string_series(series: pd.Series) -> bool:
    """
    Compatible across Pandas 1.x, 2.x, and 3.0+ (where string columns have 'str' / StringDtype
    instead of legacy 'object' dtype).
    """
    if series is None:
        return False
    dt_str = str(series.dtype).lower()
    if dt_str == 'category' or dt_str == 'object' or dt_str.startswith('str'):
        return True
    if pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series):
        return True
    return False


_TEMPORAL_NAME_TOKENS = (
    "_date", "date_", "timestamp", "datetime", "created_at", "updated_at",
    "received_dt", "dob", "fecha", "tarih", "datum", "data_pedido", "order_time",
    "ship_date", "date_received", "event_date", "invoice_date", "bill_date",
)
_TEMPORAL_EXACT_NAMES = {
    "date", "time", "datetime", "timestamp", "fecha", "tarih", "datum", "created",
}
_TEMPORAL_VALUE_REGEX = re.compile(
    r"^(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}(?:[T\s]\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?)?|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}(?:\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?)?)$",
    re.IGNORECASE,
)


def is_temporal_column(series: Optional[pd.Series], col_name: str = "") -> bool:
    """
    Canonical single source of truth for detecting date/timestamp columns
    (English + multilingual headers, CamelCase headers, datetime64 dtypes, and ISO/DMY/MDY date strings).
    """
    c_camel = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(col_name or "").strip()).lower()
    c_norm = re.sub(r"[.\-\s]+", "_", c_camel)
    if c_norm in _TEMPORAL_EXACT_NAMES or any(tok in c_norm for tok in _TEMPORAL_NAME_TOKENS):
        return True
    if series is None:
        return False
    try:
        if pd.api.types.is_datetime64_any_dtype(series):
            return True
        if pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
            return False
        sample = series.dropna().astype(str).str.strip().head(40)
        if len(sample) < 5:
            return False
        return float(sample.str.match(_TEMPORAL_VALUE_REGEX, na=False).mean()) >= 0.80
    except Exception:
        return False


def is_deterministic_target_leakage(
    col_name: str,
    series: pd.Series,
    binary_target: Optional[pd.Series],
    target_col: Optional[str] = None
) -> bool:
    """
    Detects tautological post-event target sub-mode flags (e.g., HDF, OSF, PWF, TWF in AI4I
    where HDF=1 deterministically implies Machine failure=1 with 100.0% certainty, or RNF
    random failure flags) that represent decompositions of the target event itself rather than
    pre-event operational dimensions or continuous physical predictors.
    """
    if series is None or binary_target is None:
        return False
    if target_col and str(col_name).strip().lower() == str(target_col).strip().lower():
        return True
    c_low = str(col_name).strip().lower()
    t_low = str(target_col).strip().lower() if target_col else ""

    # Explicit post-event status/date columns when target is an event outcome
    if any(k in c_low for k in ['reservation_status', 'cancellation_date', 'cancellation_status', 'exit_date', 'order_status', 'delivery_status']):
        return True

    # Post-event customer feedback / reverse-logistics / penalty consequences when target is operational failure/RTO/cancel/churn/status
    if any(k in t_low for k in ['rto', 'cancel', 'churn', 'default', 'fail', 'attrition', 'fraud', 'breach', 'status', 'outcome']):
        if not any(k in t_low for k in ['csat', 'rating', 'score', 'satisfaction', 'review']):
            if any(k in c_low for k in ['csat', 'review_score', 'feedback_score', 'satisfaction_rating', 'customer_rating']):
                return True
        if not any(k in t_low for k in ['margin', 'profit', 'shipping', 'refund', 'penalty']):
            if any(k in c_low for k in [
                'reverse_shipping', 'return_shipping', 'refund_amount', 'net_contribution_margin', 'realized_margin',
                'sla_penalty', 'penalty_inr', 'penalty_usd', 'penalty_amount', 'late_fee', 'demurrage',
                'chargeback_amount', 'damage_cost', 'spoilage_cost', 'writeoff_amount', 'write_off', 'claim_payout', 'compensation_amount'
            ]):
                return True

    # Post-event / backward-causality temporal leakage when target is departure delay
    if any(k in t_low for k in ['dep_delay', 'delay']):
        if c_low in ('arr_delay', 'avgdelay', 'dep_time', 'arr_time', 'air_time') or (
            any(k in c_low for k in ['arr_delay', 'avgdelay', 'air_time']) and 'sched' not in c_low
        ):
            return True

    # Post-call duration leakage when target is telemarketing conversion outcome
    if t_low in ('y', 'deposit', 'subscribed', 'response') and c_low == 'duration':
        return True

    # Post-payment meter tip leakage when target is payment method (credit card meters never log cash tips)
    if t_low in ('payment', 'payment_type') and c_low in ('tip', 'tips'):
        return True

    # Post-rating derived display labels / color bands (e.g. Zomato 'Rating text' / 'Rating color' for 'Aggregate rating')
    if any(k in t_low for k in ['rating', 'score', 'grade']):
        if any(k in c_low for k in ['rating', 'score', 'grade']) and any(
            k in c_low for k in ['text', 'color', 'colour', 'label', 'band', 'tier', 'category', 'bucket']
        ):
            return True

    # Contemporaneous transaction-volume mirrors when target is retail/POS sales velocity (UNITS/QTY):
    # VISITS, HHS (households buying that SKU in the same week), and SPEND (= UNITS * PRICE) are
    # realizations of the exact same purchase volume, not pre-sale causal levers.
    if t_low in ('units', 'units_sold', 'quantity', 'qty', 'sold_qty', 'order_qty', 'billed_qty', 'volume'):
        if c_low in ('visits', 'hhs', 'households', 'buyers', 'shoppers', 'spend', 'total_spend', 'line_revenue', 'line_gross_value', 'gross_sales', 'net_sales'):
            return True
    if t_low in ('spend', 'total_spend', 'line_revenue', 'revenue', 'sales'):
        if c_low in ('units', 'units_sold', 'quantity', 'qty', 'visits', 'hhs', 'households'):
            return True

    if len(series) < 50:
        return False

    # 1. Check categorical / string leakage (e.g. reservation_status where Canceled/Check-Out perfectly encodes target)
    if is_categorical_or_string_series(series):
        if series.nunique() <= 30:
            try:
                grp = binary_target.groupby(series)
                counts = grp.count()
                means = grp.mean()
                valid_cats = counts[counts >= 10].index
                if len(valid_cats) >= 2:
                    if all(means[c] >= 0.995 or means[c] <= 0.005 for c in valid_cats):
                        return True
            except Exception:
                pass
        return False

    # Check numeric columns for deterministic zero-vs-positive accounting leakage (e.g. P(Target=1 | X > 0) == 0.0 or 1.0)
    s_num = pd.to_numeric(series, errors='coerce')
    if s_num.notna().mean() < 0.98:
        return False
    pos_gt_zero = (s_num > 0)
    zero_eq = (s_num == 0)
    if int(pos_gt_zero.sum()) >= 50 and int(zero_eq.sum()) >= 50 and int(binary_target.sum()) >= 20:
        p_given_pos = float(binary_target.loc[pos_gt_zero].mean())
        if p_given_pos == 0.0 or p_given_pos == 1.0:
            return True

    # Check binary 0/1 indicator columns
    u_vals = set(s_num.dropna().unique())
    if not u_vals.issubset({0, 1, 0.0, 1.0}) or len(u_vals) != 2:
        return False

    # 1. Explicit industrial failure-mode acronym indicators when target is a failure outcome
    if target_col and any(k in str(target_col).lower() for k in ['failure', 'defect', 'fault', 'breach']):
        if re.match(r'^(?:twf|hdf|pwf|osf|rnf)$', c_low):
            return True

    # 2. Empirical tautological implication check:
    # If Flag == 1 occurs >= 10 times AND P(Target == 1 | Flag == 1) >= 0.995 (near-100% deterministic subset of target)
    pos_mask = (s_num == 1)
    n_pos = int(pos_mask.sum())
    total_target = int(binary_target.sum())
    if n_pos >= 10 and total_target > 0 and n_pos <= total_target:
        cond_prob = float(binary_target.loc[pos_mask].mean())
        if cond_prob >= 0.995:
            return True

    # Also check inverse coding where Flag == 0 is a deterministic subset of Target == 1
    zero_mask = (s_num == 0)
    n_zero = int(zero_mask.sum())
    if n_zero >= 10 and total_target > 0 and n_zero <= total_target:
        cond_prob_zero = float(binary_target.loc[zero_mask].mean())
        if cond_prob_zero >= 0.995:
            return True

    return False

def resolve_currency_metadata(
    df: pd.DataFrame,
    cost_col: Optional[str] = None,
    region_profile: Optional[str] = None
) -> Dict[str, Any]:
    """
    Detects authentic currency code, unit symbol, formatting scale, and multi-currency
    mixing hazards across US (USD $), UK (GBP £), EU (EUR €), and India (INR ₹) datasets.
    """
    if not cost_col or cost_col not in df.columns:
        return {
            "currency_code": None,
            "unit_symbol": "events",
            "numbering_system": "western",
            "is_financial": False,
            "currency_verified": False,
            "is_multi_currency": False,
            "currency_col": None,
            "detected_currencies": [],
            "currency_breakdown": {},
        }

    # 0. Multi-Currency Column Audit (Defends CFOs against silent 1:1 USD + INR mixing)
    KNOWN_ISO_CURRENCIES = {"INR", "USD", "EUR", "GBP", "AED", "SGD", "CAD", "AUD", "JPY", "CHF"}
    SYMBOL_MAP = {
        "INR": ("₹", "indian"),
        "USD": ("$", "western"),
        "EUR": ("€", "western"),
        "GBP": ("£", "western"),
        "AED": ("AED ", "western"),
        "SGD": ("S$", "western"),
        "CAD": ("C$", "western"),
        "AUD": ("A$", "western"),
        "JPY": ("¥", "western"),
        "CHF": ("CHF ", "western"),
    }
    is_multi_currency = False
    currency_col = None
    detected_currencies: List[str] = []
    currency_breakdown: Dict[str, Dict[str, Any]] = {}
    dominant_col_currency: Optional[str] = None

    for c in df.columns:
        cl = str(c).strip().lower()
        if any(tok in cl for tok in ("currency", "curr_code", "billing_curr", "fx_code")) and not pd.api.types.is_numeric_dtype(df[c]):
            vals = df[c].dropna().astype(str).str.strip().str.upper()
            vc = vals[vals.isin(KNOWN_ISO_CURRENCIES)].value_counts()
            if len(vc) >= 1 and int(vc.sum()) >= max(5, int(len(df) * 0.25)):
                currency_col = c
                dominant_col_currency = str(vc.index[0])
                detected_currencies = [str(k) for k in vc.index.tolist()]
                cost_num = pd.to_numeric(df[cost_col], errors="coerce").fillna(0.0)
                for code_k, cnt_v in vc.items():
                    mask_k = (df[c].astype(str).str.strip().str.upper() == code_k)
                    sym_k = SYMBOL_MAP.get(str(code_k), ("", "western"))[0]
                    currency_breakdown[str(code_k)] = {
                        "count": int(cnt_v),
                        "share_pct": round(100.0 * int(cnt_v) / max(len(df), 1), 2),
                        "total_volume": round(float(cost_num.loc[mask_k].sum()), 2),
                        "symbol": sym_k,
                    }
                if len(vc) >= 2 and int(vc.iloc[1]) >= max(5, int(len(df) * 0.005)):
                    is_multi_currency = True
                break

    # Inspect all column headers for explicit currency clues
    all_col_text = " ".join([str(c).lower() for c in df.columns])
    cost_col_low = str(cost_col).lower()

    # Inspect actual cell data for explicit currency symbols and regional entities
    # Skip free-text person/name/note columns so surnames like "Nguyen" never trigger 'yen'!
    _skip_sample_tokens = (
        "surname", "last_name", "first_name", "customer_name", "full_name",
        "emp_name", "patient_name", "email", "phone", "comment", "note", "review_text",
    )
    cell_sample_text = ""
    for col in [cost_col] + [c for c in df.columns if c != cost_col]:
        if col in df.columns:
            c_low_i = str(col).lower()
            if col != cost_col and (c_low_i == "name" or any(tok in c_low_i for tok in _skip_sample_tokens)):
                continue
            non_null_strs = df[col].dropna().astype(str).head(80)
            cell_sample_text += " " + " ".join(non_null_strs.str.lower())
            if len(cell_sample_text) > 4000:
                break

    # 1. Check UK indicators
    is_uk = any(k in cost_col_low or f"_{k}" in all_col_text or f"({k})" in all_col_text for k in ['gbp', '£', 'pound', 'pence', 'sterling'])
    is_uk = is_uk or any(k in cell_sample_text for k in ['£', ' gbp ', 'pound', 'pence'])
    if not is_uk and 'united kingdom' in cell_sample_text:
        if not any(k in cell_sample_text for k in ['$', '€', '₹', ' usd ', ' eur ', ' inr ']):
            is_uk = True

    # 2. Check India indicators (including Devanagari Hindi currency column/value clues)
    is_in = any(k in cost_col_low or f"_{k}" in all_col_text or f"({k})" in all_col_text for k in ['inr', '₹', 'rs', 'rupee', 'rupees', 'lakh', 'crore', 'gst', 'mrp', 'tally', 'रुपये', 'रुपए', 'रकम', 'राशि'])
    is_in = is_in or any(k in cell_sample_text for k in ['₹', 'â‚¹', 'rs.', ' rs ', 'inr', 'rupee', 'rupees', 'lakh', 'crore', 'रुपये', 'रुपए', 'दिल्ली', 'मुंबई', 'जयपुर'])
    indian_entities = ['uttar pradesh', ' delhi', 'maharashtra', ' bihar', 'haryana', 'punjab', 'karnataka', 'gujarat', 'tamil nadu', 'delhivery', 'ekart', 'shiprocket', 'xpressbees', ' dtdc', 'bluedart', 'shadowfax', 'cash on delivery']
    if not is_in and any(k in cell_sample_text for k in indian_entities):
        if not any(k in cell_sample_text for k in ['$', '€', '£', ' usd ', ' eur ', ' gbp ']):
            is_in = True

    # 3. Check Euro indicators
    is_eu = any(k in cost_col_low or f"_{k}" in all_col_text or f"({k})" in all_col_text for k in ['eur', '€', 'euro'])
    is_eu = is_eu or any(k in cell_sample_text for k in ['€', ' eur ', 'euro'])

    # 3.5 Check Japanese Yen / Global Asian & Regional Currency indicators
    is_jp = any(k in cost_col_low or f"_{k}" in all_col_text or f"({k})" in all_col_text for k in ['jpy', '¥', '￥', 'yen', '円'])
    is_jp = is_jp or bool(re.search(r'(?:¥|￥|円|\bjpy\b|\byen\b)', cell_sample_text))
    is_kr = any(k in cost_col_low or f"_{k}" in all_col_text for k in ['krw', '₩', 'won']) or ('₩' in cell_sample_text)
    is_br = any(k in cost_col_low or f"_{k}" in all_col_text for k in ['brl', 'r$']) or ('r$' in cell_sample_text)
    is_ae = any(k in cost_col_low or f"_{k}" in all_col_text for k in ['aed', 'dirham'])
    is_ch = any(k in cost_col_low or f"_{k}" in all_col_text for k in ['chf'])

    # 4. Check USD indicators
    is_us = any(k in cost_col_low or f"_{k}" in all_col_text or f"({k})" in all_col_text for k in ['usd', '$', 'dollar', 'cents'])
    is_us = is_us or any(k in cell_sample_text for k in ['$', ' usd ', 'dollar'])

    reg_norm = str(region_profile).strip().upper() if region_profile else None

    if dominant_col_currency and dominant_col_currency in SYMBOL_MAP:
        currency_code = dominant_col_currency
        unit_symbol, numbering_system = SYMBOL_MAP[dominant_col_currency]
    elif is_in or reg_norm in ("IN", "INDIA"):
        currency_code = "INR"
        unit_symbol = "₹"
        numbering_system = "indian"
    elif is_uk or reg_norm in ("UK", "GB", "GREAT_BRITAIN"):
        currency_code = "GBP"
        unit_symbol = "£"
        numbering_system = "western"
    elif is_eu or reg_norm in ("EU", "EUROPE"):
        currency_code = "EUR"
        unit_symbol = "€"
        numbering_system = "western"
    elif is_jp or reg_norm in ("JP", "JAPAN"):
        currency_code = "JPY"
        unit_symbol = "¥"
        numbering_system = "western"
    elif is_kr or reg_norm in ("KR", "KOREA"):
        currency_code = "KRW"
        unit_symbol = "₩"
        numbering_system = "western"
    elif is_br or reg_norm in ("BR", "BRAZIL"):
        currency_code = "BRL"
        unit_symbol = "R$"
        numbering_system = "western"
    elif is_ae or reg_norm in ("AE", "UAE"):
        currency_code = "AED"
        unit_symbol = "AED "
        numbering_system = "western"
    elif is_ch or reg_norm in ("CH", "SWITZERLAND"):
        currency_code = "CHF"
        unit_symbol = "CHF "
        numbering_system = "western"
    else:
        # Default financial currency is USD ($)
        currency_code = "USD"
        unit_symbol = "$"
        numbering_system = "western"

    has_explicit_currency_proof = bool(
        dominant_col_currency or is_in or is_uk or is_eu or is_jp or is_kr or is_br or is_ae or is_ch or is_us
    )

    return {
        "currency_code": currency_code,
        "unit_symbol": unit_symbol,
        "numbering_system": numbering_system,
        "is_financial": True,
        "currency_verified": has_explicit_currency_proof,
        "is_multi_currency": is_multi_currency,
        "currency_col": currency_col,
        "detected_currencies": detected_currencies,
        "currency_breakdown": currency_breakdown,
    }


def format_currency_value(
    amount: float,
    currency_code: str = "USD",
    numbering_system: str = "western",
    include_symbol: bool = True
) -> str:
    """
    Formats monetary values according to regional accounting standards:
    - Western: $117.70K, $4.29B, £65.00K
    - Indian: ₹9.85 Lakh, ₹1.42 Cr, ₹25.50K
    """
    if pd.isna(amount) or np.isneginf(amount) or np.isposinf(amount):
        return "N/A"

    symbol_map = {"USD": "$", "GBP": "£", "EUR": "€", "INR": "₹"}
    sym = symbol_map.get(str(currency_code).upper(), "$") if include_symbol else ""

    val = float(amount)
    abs_val = abs(val)
    sign = "-" if val < 0 else ""

    if numbering_system == "indian":
        if abs_val >= 10000000:
            return f"{sign}{sym}{abs_val / 10000000:.2f} Cr"
        elif abs_val >= 100000:
            return f"{sign}{sym}{abs_val / 100000:.2f} Lakh"
        elif abs_val >= 1000:
            return f"{sign}{sym}{abs_val / 1000:.2f}K"
        else:
            return f"{sign}{sym}{abs_val:,.2f}"
    else:
        if abs_val >= 1000000000:
            return f"{sign}{sym}{abs_val / 1000000000:.2f}B"
        elif abs_val >= 1000000:
            return f"{sign}{sym}{abs_val / 1000000:.2f}M"
        elif abs_val >= 1000:
            return f"{sign}{sym}{abs_val / 1000:.2f}K"
        else:
            return f"{sign}{sym}{abs_val:,.2f}"


import threading

_TARGET_CACHE_LOCK = threading.Lock()
_CANONICAL_TARGET_CACHE: Dict[Tuple[Any, ...], Dict[str, Any]] = {}
_SHARED_TELEMETRY_STORE: Dict[Tuple[Any, ...], Dict[str, Any]] = {}


def _dataframe_content_fingerprint(df: pd.DataFrame) -> Tuple[Any, ...]:
    """Fast O(1) structural + boundary value fingerprint preventing Python id(df) reuse collisions."""
    if df.empty:
        return (0, 0)
    sample_cols = list(df.columns[:6])
    head_vals = tuple(str(x) for x in df[sample_cols].head(2).values.ravel().tolist())
    tail_vals = tuple(str(x) for x in df[sample_cols].tail(2).values.ravel().tolist())
    return (df.shape, head_vals, tail_vals)


def get_shared_telemetry(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Returns a shared per-DataFrame telemetry dictionary (storing pre-computed
    Chi-Square p-values and numeric series across Stage 5 engines) without
    attaching non-JSON-serializable pd.Series objects to `df.attrs`.
    """
    if not isinstance(df, pd.DataFrame) or df.empty:
        return {"rows": 0, "chi2_map": {}, "num_series": {}}
    key = (id(df), len(df), tuple(df.columns), _dataframe_content_fingerprint(df))
    with _TARGET_CACHE_LOCK:
        if key not in _SHARED_TELEMETRY_STORE:
            if len(_SHARED_TELEMETRY_STORE) > 8:
                _SHARED_TELEMETRY_STORE.clear()
            _SHARED_TELEMETRY_STORE[key] = {"rows": len(df), "chi2_map": {}, "num_series": {}}
        return _SHARED_TELEMETRY_STORE[key]


def _map_target_column_to_binary(
    df: pd.DataFrame,
    target_col: str,
    erp_credit_note_target: Optional[pd.Series] = None,
    erp_credit_note_desc: Optional[str] = None,
    pnl_loss_target: Optional[pd.Series] = None,
    pnl_loss_desc: Optional[str] = None,
) -> Tuple[pd.Series, str, List[str]]:
    """
    Canonical Binary Target Mapper (`1 = adverse/event, 0 = normal`) shared across
    both target-candidate positive-yield validation and final target output.
    """
    s_raw = df[target_col]
    is_num = pd.api.types.is_numeric_dtype(s_raw)
    target_desc = f"{target_col} Adverse Breach"

    unconditional_adverse = (
        r'\b(?:bad|default|defaulted|charged off|chgoff|delinquent|fraud|fraudulent|'
        r'churn|churned|attrition|attrited|defect|defective|fail|failed|failure|'
        r'cancel|cancelled|canceled|delayed|delay|late|anomaly|substandard|poor|'
        r'low quality|malignant|dead|death|deceased|fatal|fatality|injury|injured|injuries|'
        r'harm|hospitalized|hospitalization|disability|life threatening|complication|malpractice|'
        r'disease|stroke|diabetic|'
        r'return|returned|rto|undelivered|rejected|lost|disputed|'
        r'damaged|damage|spoiled|spoilage|corrupt|corrupted|broken|shortage|missing|stolen|'
        r'breach|breached|excursion|overdue|expired|contaminated|chargeback|writeoff|write off|'
        r'rework|scrap|scrapped|outage|downtime|unfulfilled|refused|bounced|declined|void|voided|'
        r'unacceptable|dissatisfied|exited|abnormal|emergency|'
        r'cancelado|cancelada|devuelto|devuelta|devolvido|devolvida|reembolsado|rechazado|rechazada|'
        r'fallido|fallida|fallo|impagado|moroso|vencido|retrasado|retraso|dañado|danado|perdido|anulado|fraude|'
        r'annulé|annule|retourné|retourne|remboursé|rembourse|échoué|echoue|refusé|refuse|retard|retardé|endommagé|impayé|défaut|'
        r'storniert|retourniert|zurückgegeben|fehlgeschlagen|abgelehnt|verspätet|beschädigt|verloren|überfällig|zahlungsausfall|'
        r'annullato|cancellato|reso|rimborsato|rifiutato|ritardo|danneggiato|scaduto)\b'
    )
    conditional_adverse = r'\b(?:1|yes|y|true|t|sim|si|ja|oui|high|high risk|severe|critical|positive|pos)\b'
    col_denotes_adverse = any(k in target_col.lower() for k in [
        'risk', 'default', 'churn', 'fraud', 'defect', 'fail', 'bad', 'loss', 'delay',
        'late', 'cancel', 'disease', 'stroke', 'death', 'mortality', 'complication',
        'severity', 'adverse_event', 'event_type', 'harm',
        'attrition', 'anomaly', 'claim', 'target', 'label', 'class', 'outcome', 'status',
        'estado', 'statut', 'stato', 'ergebnis', '状態', '状态', 'الحالة',
        'test results', 'test_results', 'admission'
    ])

    raw_pos_labels: List[str] = []
    if erp_credit_note_target is not None:
        return erp_credit_note_target, (erp_credit_note_desc or f"{target_col} < 0 (ERP Return)"), [f"{target_col} < 0"]
    if pnl_loss_target is not None:
        return pnl_loss_target, (pnl_loss_desc or f"{target_col} < 0 (Money-Losing Order)"), [f"{target_col} < 0"]

    if not is_num:
        s_str = s_raw.astype(str).str.lower().str.strip()
        s_str_norm = s_str.str.replace(r'[_\-/]+', ' ', regex=True).str.replace(r'\s+', ' ', regex=True).str.strip()
        s_str_unneg = s_str_norm.str.replace(
            r'\b(?:not|non|no|never|without)\s+(?:cancel\w*|default\w*|fraud\w*|return\w*|delay\w*|fail\w*|defect\w*|churn\w*|damage\w*|late|bad|abnormal|disput\w*|overdue)\b',
            'healthy_non_adverse',
            regex=True,
        )
        is_adv = s_str_unneg.str.contains(unconditional_adverse, regex=True)
        non_latin_adverse_tokens = (
            'वापस', 'वापसी', 'रिटर्न', 'रद्द', 'कैंसल', 'खराब', 'फेल', 'विफल', 'नुकसान', 'देरी', 'डिफ़ॉल्ट', 'टूटा',
            'キャンセル', '取消', '返品', '返金', '失敗', '遅延', '破損', '未払', '不正',
            '退货', '退款', '失败', '延迟', '损坏', '违约', '逾期',
            'ملغي', 'مرتجع', 'مرفوض', 'فشل', 'متأخر', 'تالف', 'متعثر',
            '취소', '반품', '환불', '실패', '지연', '파손', '연체',
        )
        is_adv_nl = s_str_norm.apply(lambda v: any(ht in v for ht in non_latin_adverse_tokens))
        if is_adv_nl.any():
            is_adv = is_adv | is_adv_nl
        known_missing = {'unknown', 'none', 'null', 'nan', '', 'na', 'n/a'}
        clean_mask = s_raw.notna() & ~s_str.isin(known_missing)
        clean_unique = [str(v).lower().strip() for v in s_raw.dropna().unique() if str(v).lower().strip() not in known_missing]

        if int((is_adv & clean_mask).sum()) == 0:
            t2_adv = s_str_norm.str.contains(r'\b(?:malfunction|recall|warning|incident)\b', regex=True) & clean_mask
            n_clean = max(int(clean_mask.sum()), 1)
            if 0 < int(t2_adv.sum()) < int(0.95 * n_clean):
                is_adv = t2_adv

        n_clean_tot = max(int(clean_mask.sum()), 1)
        if int((is_adv & clean_mask).sum()) >= int(0.98 * n_clean_tot):
            t1_severe = s_str_norm.str.contains(
                r'\b(?:dead|death|deceased|fatal|fatality|injury|injured|injuries|hospitalized|hospitalization|critical|severe|life threatening)\b',
                regex=True,
            ) & clean_mask
            if 5 <= int(t1_severe.sum()) <= int(0.85 * n_clean_tot):
                is_adv = t1_severe

        if target_col.lower() == 'cut' and any(k in s_str.unique() for k in ['ideal', 'premium', 'fair']):
            is_cut_sub = s_str.isin(['fair', 'good'])
            binary_target = is_cut_sub.astype(int)
            raw_pos_labels = sorted(s_raw[is_cut_sub].dropna().astype(str).unique().tolist())
            target_desc = f"{target_col} in ['Fair', 'Good'] (Substandard Cut)"
        elif any(k in target_col.lower() for k in ['quality', 'grade', 'rating', 'condition']) and s_str_norm.str.contains(
            r'\b(?:low|poor|substandard|bad|weak|inferior|rejected|spoiled|grade\s*[cdf])\b', regex=True
        ).any():
            is_low_q = s_str_norm.str.contains(
                r'\b(?:low|poor|substandard|bad|weak|inferior|rejected|spoiled|grade\s*[cdf])\b', regex=True
            ) & clean_mask
            binary_target = is_low_q.astype(int)
            raw_pos_labels = sorted(s_raw[is_low_q].dropna().astype(str).unique().tolist())
            target_desc = f"{target_col} Low / Substandard Quality"
        elif is_adv.sum() > 0:
            binary_target = is_adv.astype(int)
            raw_pos_labels = sorted(s_raw[is_adv].dropna().astype(str).unique().tolist())
            if len(raw_pos_labels) == 1:
                target_desc = f"{target_col} == '{raw_pos_labels[0]}'"
            elif raw_pos_labels:
                target_desc = f"{target_col} in {raw_pos_labels[:5]}"
            else:
                target_desc = f"{target_col} Adverse State"
        elif col_denotes_adverse:
            is_cond = s_str_norm.str.contains(conditional_adverse, regex=True) & clean_mask
            if is_cond.sum() > 0:
                binary_target = is_cond.astype(int)
                raw_pos_labels = sorted(s_raw[is_cond].dropna().astype(str).unique().tolist())
                adv_name = s_raw[is_cond].iloc[0] if is_cond.sum() > 0 else 'Positive'
                target_desc = f"{target_col} == {adv_name}"
            elif len(clean_unique) == 2:
                min_val = s_raw[clean_mask].value_counts().index[-1]
                binary_target = ((s_raw == min_val) & clean_mask).astype(int)
                raw_pos_labels = [str(min_val)]
                target_desc = f"{target_col} == {min_val}"
            else:
                binary_target = pd.Series(0, index=df.index)
        elif len(clean_unique) == 2:
            is_pos = s_str_norm.str.contains(r'\b(?:good|success|pass|approved|performing|normal|clean)\b', regex=True)
            if is_pos.sum() > 0:
                adv_mask = (~is_pos) & clean_mask
                binary_target = adv_mask.astype(int)
                raw_pos_labels = sorted(s_raw[adv_mask].dropna().astype(str).unique().tolist())
                target_desc = f"{target_col} Non-Good Event"
            else:
                min_val = s_raw[clean_mask].value_counts().index[-1]
                binary_target = ((s_raw == min_val) & clean_mask).astype(int)
                raw_pos_labels = [str(min_val)]
                target_desc = f"{target_col} == {min_val}"
        else:
            binary_target = pd.Series(0, index=df.index)
    else:
        s_clean = pd.to_numeric(s_raw, errors='coerce').fillna(0)
        if s_raw.nunique() <= 2 and set(s_clean.unique()).issubset({0, 1, 0.0, 1.0}):
            tc_norm = re.sub(r'[.\-\s]+', '_', target_col.lower())
            is_neg_prefix = any(k in tc_norm for k in ('not_', 'unpaid', 'non_', 'undelivered', 'incomplete', 'failed', 'default'))
            if (not is_neg_prefix) and any(k in tc_norm for k in ['survive', 'survival', 'pass', 'retention', 'policy', 'approved', 'delivered', 'retained']):
                binary_target = (s_clean == 0).astype(int)
                raw_pos_labels = ["0"]
                target_desc = f"{target_col} == 0 (Casualty / Mortality)" if any(k in tc_norm for k in ['survive', 'survival']) else f"{target_col} == 0 (Non-Compliant / Breach)"
            else:
                binary_target = s_clean.astype(int)
                if pd.api.types.is_bool_dtype(s_raw) and tc_norm in {'revenue', 'converted', 'purchased', 'purchase', 'subscribed', 'response', 'clicked', 'won'}:
                    raw_pos_labels = ["True"]
                    target_desc = f"{target_col} == True (Purchase / Conversion)"
                else:
                    raw_pos_labels = ["1"]
                    target_desc = f"{target_col} == 1"
        elif any(k in target_col.lower() for k in ['quality', 'score', 'rating', 'grade']):
            if s_clean.max() <= 5.5:
                q25 = float(s_clean.quantile(0.25))
                if q25 < s_clean.max() and q25 >= s_clean.min() and (s_clean <= q25).mean() <= 0.45:
                    thresh = q25
                elif (s_clean <= 3.8).sum() > 0:
                    thresh = 3.8
                else:
                    thresh = 3.5
            elif s_clean.max() <= 10.5:
                q25 = float(s_clean.quantile(0.25))
                if q25 < 5.0 and q25 >= s_clean.min():
                    thresh = q25
                elif s_clean.min() >= 5.0:
                    thresh = q25
                else:
                    thresh = 5.0
            else:
                thresh = float(s_clean.quantile(0.25)) if s_clean.quantile(0.25) > 0 else float(s_clean.median())
            if (s_clean <= thresh).sum() == len(s_clean) and s_clean.nunique() > 1:
                thresh = float(s_clean.quantile(0.25))
                if (s_clean <= thresh).sum() == len(s_clean):
                    thresh = float(s_clean.min())
            binary_target = (s_clean <= thresh).astype(int)
            target_desc = f"{target_col} <= {thresh:.2f}"
        elif any(k in target_col.lower() for k in ['dep_delay', 'arr_delay', 'delay']):
            thresh = 15.0 if s_clean.max() >= 15 else float(s_clean.quantile(0.75))
            binary_target = (s_clean > thresh).astype(int)
            target_desc = f"{target_col} > {thresh:.0f} mins (Flight Delay)"
        elif target_col.lower() in ['mpg', 'fuel_efficiency', 'mileage']:
            thresh = 20.0 if ((s_clean <= 20).sum() > 0 and (s_clean <= 20).mean() <= 0.60) else float(s_clean.quantile(0.25))
            binary_target = (s_clean <= thresh).astype(int)
            target_desc = f"{target_col} <= {thresh:.1f} mpg (Low Fuel Efficiency)"
        elif any(k in target_col.lower() for k in ['house_value', 'property_value', 'asset_value', 'stream', 'streams', 'sales', 'revenue', 'view', 'views', 'profit', 'yield', 'conversion', 'units', 'units_sold', 'quantity', 'qty', 'sold_qty', 'spend']):
            if any(k in target_col.lower() for k in ['profit', 'margin', 'ebitda', 'net_income']) and 0.01 <= float((s_clean < 0).mean()) <= 0.48 and int((s_clean < 0).sum()) >= 5:
                binary_target = (s_clean < 0).astype(int)
                target_desc = f"{target_col} < 0 (Money-Losing / Negative Profit Orders)"
            else:
                thresh = float(s_clean.quantile(0.25)) if s_clean.quantile(0.25) > 0 else float(s_clean.median())
                binary_target = (s_clean <= thresh).astype(int)
                if 'value' in target_col.lower():
                    target_desc = f"{target_col} <= ${thresh:,.0f} (Distressed Asset Valuation)"
                elif target_col.lower().strip() in ('units', 'units_sold', 'sold_qty', 'quantity', 'qty', 'order_qty', 'billed_qty'):
                    target_desc = f"{target_col} <= {thresh:.0f} (Slow-Moving / Low Sales Velocity)"
                else:
                    target_desc = f"{target_col} <= {thresh:.2f}"
        else:
            if col_denotes_adverse:
                thresh = float(s_clean.median())
                binary_target = (s_clean > thresh).astype(int)
                target_desc = f"{target_col} > {thresh:.2f}"
            else:
                thresh = float(s_clean.quantile(0.25))
                binary_target = (s_clean <= thresh).astype(int)
                target_desc = f"{target_col} <= {thresh:.2f}"
    return binary_target, target_desc, raw_pos_labels


def _has_valid_binary_yield(df: pd.DataFrame, col_name: str) -> bool:
    """True when mapping `col_name` yields both minority and majority classes."""
    if len(df) < 4:
        return True
    try:
        bt, _, _ = _map_target_column_to_binary(df, col_name)
        pos = int(bt.sum())
        return 0 < pos < len(bt)
    except Exception:
        return False


def resolve_canonical_target_and_cost(
    df: pd.DataFrame,
    blueprint: Optional[Dict[str, Any]] = None,
    raw_source_cols: Optional[Set[str]] = None,
    region_profile: Optional[str] = None
) -> Dict[str, Any]:
    """
    Single Canonical Ground-Truth Resolver for Target Outcome and Financial Exposure.
    Guarantees that Stage 5, Decision Matrix, and Micro-Forensic Engine share
    the exact same binary classification target and physical monetary column.
    Uses thread-safe content-fingerprinted caching across Stage 5 engines.
    """
    cols = list(df.columns)
    cache_key = (
        id(df),
        len(df),
        tuple(cols),
        _dataframe_content_fingerprint(df),
        str(blueprint.get("target_override")) if isinstance(blueprint, dict) else None,
        str(blueprint.get("cost_override")) if isinstance(blueprint, dict) else None,
        str(blueprint.get("target_variable_candidate")) if isinstance(blueprint, dict) else None,
        str(region_profile or (blueprint.get("region_profile") if isinstance(blueprint, dict) else None)),
        str(blueprint.get("business_category") if isinstance(blueprint, dict) else None),
        str(blueprint.get("target_polarity") if isinstance(blueprint, dict) else None),
        tuple(sorted(raw_source_cols)) if raw_source_cols else None,
    )
    with _TARGET_CACHE_LOCK:
        cached = _CANONICAL_TARGET_CACHE.get(cache_key)
    if isinstance(cached, dict) and len(cached.get("binary_target", [])) == len(df):
        return cached

    target_col = None
    cost_col = None
    
    # -------------------------------------------------------------
    # 1. Target Column Identification
    # -------------------------------------------------------------
    # 1.2 Target Keywords search if blueprint candidate absent or invalid
    target_keywords = [
        'not_fully_paid', 'not.fully.paid', 'unpaid', 'charged_off', 'charge_off', 'delinquent', 'writeoff', 'write_off',
        'is_rto', 'rto_flag', 'rto_status',
        'no_show', 'no-show', 'noshow', 'dropout', 'absent', 'absenteeism', 'missed',
        'loan_status', 'loanstatus', 'claim_status', 'claim', 'death', 'mortality', 'fatal', 'fatality', 'crash', 'collision', 'fire', 'injured', 'injury',
        'event_type', 'adverse_event', 'severity', 'complication', 'harm', 'malfunction', 'churn', 'fraud', 'default', 'stroke',
        'readmit', 'attrition', 'reached_on_time', 'on_time', 'ontime', 'satisfaction', 'dissatisfied', 'exited', 'failure', 'fail', 'defect', 'fault', 'incident', 'hazard', 'reach',
        'time_y', 'y_n', 'cancel', 'is_returned', 'returned', 'refund', 'chargeback', 'error', 'late', 'delay', 'smoker', 'survived', 'survival', 'cut',
        'risk', 'outcome', 'status', 'event', 'target', 'label', 'class', 'quality',
        'grade', 'rating', 'score', 'test results', 'test_results', 'test result',
        'admission type', 'admission_type', 'diagnosis', 'abnormal', 'emergency',
        'estado', 'statut', 'stato', 'ergebnis', '状態', '状态', 'الحالة', '상태',
        'स्थिति', 'स्टेटस', 'परिणाम', 'नतीजा'
    ]
    # Safe Category Tie-Breaker Boost (only when explicit non-auto business_category is set)
    _bp_cat = str(blueprint.get("business_category") or "").strip().lower() if isinstance(blueprint, dict) else ""
    if _bp_cat and _bp_cat != "auto":
        try:
            try:
                from .business_category_registry import get_category_spec
            except ImportError:
                from business_category_registry import get_category_spec
            _cat_prio = [str(k).lower() for k in get_category_spec(_bp_cat).get("target_priority_keywords", [])]
            if _cat_prio:
                target_keywords = _cat_prio + [k for k in target_keywords if k not in _cat_prio]
        except Exception:
            pass

    def _matches_target_kw(col_name: str, kw: str) -> bool:
        c_low_k = col_name.lower().strip()
        c_snake_k = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', col_name).lower()
        c_snake_k = re.sub(r'[.\-\s]+', '_', c_snake_k).strip('_')
        kw_l = str(kw).lower().strip()
        kw_snake = re.sub(r'[.\-\s]+', '_', kw_l).strip('_')
        if not kw_snake:
            return False
        tokens = set(re.split(r'_+', c_snake_k))
        # Exact match or explicit multi-word phrase match (safe from inside-word collisions like 'rating' in 'operatingsystems')
        if c_low_k == kw_l or c_snake_k == kw_snake:
            return True
        if '_' in kw_snake:
            return kw_snake in c_snake_k or kw_l in c_low_k
        # Single-word keywords must match at a token/CamelCase boundary!
        if kw_snake in tokens:
            return True
        # Allow unambiguous longer English/domain roots as substrings ONLY when not an ambiguous short stem
        ambiguous_short = {
            'rating', 'score', 'grade', 'class', 'status', 'label', 'target', 'event',
            'cut', 'risk', 'fail', 'loss', 'late', 'error', 'claim', 'fire', 'harm',
            'rto', 'star', 'y', 'y_n', 'reach', 'bad', 'good'
        }
        if kw_snake not in ambiguous_short and len(kw_snake) >= 5:
            return kw_snake in c_snake_k
        return False

    # 1.0 Explicit User Override Gate (from 1-Second Intent Handshake)
    _is_explicit_override = False
    _from_blueprint_hint = False
    if blueprint and blueprint.get("target_override") in cols:
        target_col = blueprint.get("target_override")
        _is_explicit_override = True

    # 1.1 Check Blueprint hint first (excluding artifacts, URLs, free text, dates, demographics, or pure monetary ledgers when discrete target exists)
    if not target_col and blueprint and blueprint.get("target_metric") in cols:
        bp_cand = blueprint.get("target_metric")
        c_low = bp_cand.lower()
        is_bad_bp = any(b in c_low for b in [
            'link', 'url', 'poster', 'image', 'photo', 'overview', 'description', 'desc', 'summary',
            'path', 'href', 'title', 'longitude', 'latitude', 'pickup', 'dropoff', 'datetime', 'timestamp',
            'sales_area', 'floor_area', 'store_size', 'parking_space', 'avg_weekly_baskets',
            'आईडी', 'क्रमांक'
        ]) or c_low in ['lon', 'lat', 'sku', 'upc', 'ean', 'asin', 'isbn', 'imei', 'vin', 'tailnum'] or c_low.endswith(('_id', '_key', '_code', '_sku', '_num', '_sqft', '_sqm')) or any(
            tok in c_low.split('_') for tok in ('sku', 'upc', 'ean', 'asin', 'isbn', 'area', 'sqft', 'sqm', 'parking')
        ) or (
            any(t in c_low for t in ('year', 'month', 'weeknum', 'week_num', 'quarter', 'qtr', 'date_'))
            and not any(ok in c_low for ok in ('delay', 'tenure', 'age', 'maturity'))
        ) or ('_date' in c_low or c_low == 'date') or (
            not pd.api.types.is_numeric_dtype(df[bp_cand]) and len(df) >= 10 and (df[bp_cand].nunique() / max(len(df), 1)) >= 0.90
        )
        is_artifact = is_index_artifact(bp_cand)
        is_spatial = c_low in ('x', 'y', 'z') and 'x' in [col.lower() for col in cols] and 'y' in [col.lower() for col in cols]
        is_bool_bp = bool(pd.api.types.is_bool_dtype(df[bp_cand]) or (df[bp_cand].nunique(dropna=True) == 2 and set(df[bp_cand].dropna().astype(str).str.lower().str.strip()).issubset({'true', 'false', '0', '1', 'yes', 'no'})))
        is_monetary = (not is_bool_bp) and any(k in c_low for k in ['amount', 'price', 'cost', 'revenue', 'sales', 'billing', 'charge', 'balance', 'salary', 'income', 'fare', 'value']) and pd.api.types.is_numeric_dtype(df[bp_cand]) and df[bp_cand].nunique() > 50
        is_continuous_delay_driver = any(k in c_low for k in ['delay_days', 'transit_days', 'delivery_days', 'dispatch_delay', 'lead_time_days', 'sla_days']) and pd.api.types.is_numeric_dtype(df[bp_cand]) and df[bp_cand].nunique() > 10
        is_historical_counter = bool(re.search(r'(?:^|_)(?:previous|prior|past|no_of|num_of|number_of|count_of)_', re.sub(r'[.\-\s]+', '_', c_low)))
        is_demographic = is_demographic_attribute(bp_cand)
        is_high_card_non_outcome = (
            (not pd.api.types.is_numeric_dtype(df[bp_cand]))
            and df[bp_cand].nunique() > 12
            and not any(_matches_target_kw(bp_cand, k) for k in target_keywords)
        )
        has_discrete_targets = any(
            any(_matches_target_kw(c, k) for k in target_keywords)
            and not bool(re.search(r'(?:^|_)(?:previous|prior|past|no_of|num_of|number_of|count_of)_', re.sub(r'[.\-\s]+', '_', c.lower())))
            and (df[c].nunique() <= 10)
            and not c.lower().endswith(('_id', '_key', '_code', '_num'))
            and not is_index_artifact(c)
            for c in cols
        )
        is_unresolved_bp = False
        try:
            _bp_pol = resolve_target_polarity(bp_cand, f"{bp_cand} == 1")
            if _bp_pol == "UNRESOLVED":
                _strong_resolved_exists = any(
                    c != bp_cand
                    and not is_index_artifact(c)
                    and not is_demographic_attribute(c)
                    and not c.lower().endswith(('_id', '_key', '_code', '_num'))
                    and not bool(re.search(r'(?:^|_)(?:previous|prior|past|no_of|num_of|number_of|count_of)_', re.sub(r'[.\-\s]+', '_', c.lower())))
                    and any(_matches_target_kw(c, k) for k in target_keywords)
                    and resolve_target_polarity(c, f"{c} == 1") != "UNRESOLVED"
                    and _has_valid_binary_yield(df, c)
                    for c in cols
                )
                if _strong_resolved_exists:
                    is_unresolved_bp = True
        except Exception:
            is_unresolved_bp = False
        if not is_bad_bp and not is_artifact and not is_spatial and not is_unresolved_bp and not (is_monetary and has_discrete_targets) and not (is_continuous_delay_driver and has_discrete_targets) and not (is_historical_counter and has_discrete_targets) and not (is_demographic and has_discrete_targets) and not (is_high_card_non_outcome and has_discrete_targets):
            target_col = bp_cand
            _from_blueprint_hint = True
    if not target_col:
        has_spatial = 'x' in [col.lower() for col in cols] and 'y' in [col.lower() for col in cols]
        if has_spatial:
            canonical_targets = [
                'dep_delay', 'arr_delay', 'delay', 'mpg', 'no_show', 'no-show', 'noshow', 'dropout',
                'reached.on.time_y.n', 'reached_on_time',
                'is_canceled', 'booking_status', 'churn', 'death_event', 'crash', 'survived', 'survival', 'cut', 'outcome',
                'deposit', 'subscribed', 'smoker', 'default', 'fraud', 'customer stratification rating',
                'median_house_value', 'payment', 'target', 'response', 'label'
            ]
        else:
            canonical_targets = [
                'dep_delay', 'arr_delay', 'delay', 'mpg', 'not.fully.paid', 'not_fully_paid',
                'no_show', 'no-show', 'noshow', 'dropout', 'reached.on.time_y.n', 'reached_on_time',
                'y', 'target', 'response', 'label', 'deposit', 'subscribed', 'is_canceled', 'booking_status', 'is_returned', 'churn',
                'death_event', 'crash', 'smoker', 'survived', 'survival', 'cut', 'outcome', 'default', 'fraud',
                'customer stratification rating', 'median_house_value', 'payment'
            ]
        for cand_name in canonical_targets:
            for c in cols:
                if c.lower() == cand_name and not is_index_artifact(c):
                    s_test = pd.to_numeric(df[c], errors='coerce')
                    if s_test.notna().mean() > 0.90:
                        n_pos = int((s_test == 1).sum()) if set(s_test.dropna().unique()).issubset({0, 1}) else 0
                        if n_pos >= 10:
                            target_col = c
                            break
                        elif cand_name in ['dep_delay', 'arr_delay', 'delay', 'mpg', 'median_house_value']:
                            target_col = c
                            break
                    elif df[c].nunique() == 2 or (c.lower() == 'cut' and df[c].nunique() <= 10):
                        target_col = c
                        break
            if target_col:
                break

    # Check exact boolean conversion outcome columns (e.g. UCI Online Shoppers `Revenue` True/False)
    if not target_col:
        _bool_conv_names = ('converted', 'is_converted', 'purchased', 'purchase', 'revenue', 'subscribed', 'response', 'clicked', 'won')
        for bname in _bool_conv_names:
            for c in cols:
                if c.lower().strip() == bname and not is_index_artifact(c):
                    is_bin_like = pd.api.types.is_bool_dtype(df[c]) or (
                        df[c].nunique(dropna=True) == 2
                        and set(df[c].dropna().astype(str).str.lower().str.strip()).issubset({'true', 'false', '0', '1', 'yes', 'no'})
                    )
                    if is_bin_like:
                        target_col = c
                        break
            if target_col:
                break

    if not target_col:
        target_candidates = []
        for c in cols:
            if is_index_artifact(c):
                continue
            c_low = c.lower()
            c_norm = re.sub(r'[.\-\s]+', '_', c_low)
            if bool(re.search(r'(?:^|_)(?:previous|prior|past|no_of|num_of|number_of|count_of)_', c_norm)):
                continue
            is_rating_scale = any(_matches_target_kw(c, k) for k in ['rating', 'quality', 'score', 'grade']) and pd.api.types.is_numeric_dtype(df[c]) and (df[c].nunique() <= 100 or (df[c].min() >= 0 and df[c].max() <= 10.5))
            is_multi_status = (_matches_target_kw(c, 'status') or _matches_target_kw(c, 'outcome')) and (not pd.api.types.is_numeric_dtype(df[c])) and (2 <= df[c].nunique() <= 25)
            if (any(_matches_target_kw(c, k) for k in target_keywords) or (df[c].nunique(dropna=True) == 2 and c_norm.endswith(('_left', '_quit', '_resigned', '_terminated', '_departed', '_gaya', '_chhoda')))) and (df[c].nunique() <= 10 or is_rating_scale or is_multi_status) and not c_norm.endswith(('_id', '_key', '_code', '_num')):
                if c_low == 'class' and any(val in ['eco', 'business', 'first'] for val in df[c].astype(str).str.lower().unique()):
                    continue
                target_candidates.append(c)
        
        priority_targets = [
            'not_fully_paid', 'unpaid', 'charged_off', 'charge_off', 'chgoff', 'delinquent', 'is_rto',
            'no_show', 'no-show', 'noshow', 'dropout', 'absent', 'missed',
            'loan_status', 'loanstatus', 'claim_status', 'fraud', 'churn', 'default', 'attrition', 'defect', 'defective', 'failure', 'fault',
            '_left', '_quit', '_resigned', '_terminated', '_departed', '_gaya', '_chhoda',
            'claim', 'death', 'mortality', 'fatal', 'fatality', 'crash', 'collision', 'fire', 'injured', 'injury',
            'adverse_event', 'event_type', 'severity', 'complication', 'harm', 'malfunction',
            'stroke', 'readmit', 'reached_on_time', 'reached.on.time_y.n', 'on_time', 'ontime', 'satisfaction', 'exited', 'cancel', 'order_status', 'delivery_status', 'fulfillment_status', 'payment_status',
            'smoker', 'survived', 'survival', 'cut', 'outcome', 'incident', 'hazard', 'fail', 'status', 'event', 'delay',
            'late', 'risk', 'quality', 'grade', 'rating', 'test results', 'test_results', 'test result', 'abnormal', 'emergency'
        ]
        _generic_idx = priority_targets.index('outcome')
        _adv_val_re = re.compile(
            r'\b(?:bad|default|defaulted|charged off|charge off|chgoff|delinquent|fraud|churn|attrition|'
            r'defect|fail|failed|failure|cancel|cancelled|canceled|delayed|delay|late|returned|rto|rejected|overdue|writeoff|write off|'
            r'injury|injured|injuries|harm|dead|death|deceased|fatal|fatality|hospitalized|hospitalization|complication|malfunction|recall|critical|severe)\b'
        )
        _flag_status_cols = {'revolver_status', 'revolverstatus', 'marital_status', 'maritalstatus', 'family_status', 'familystatus', 'employment_status', 'tax_status'}

        def _cand_sort_key(col: str) -> Tuple[int, int, int]:
            c_l = col.lower()
            c_n = re.sub(r'[.\-\s]+', '_', c_l)
            has_adv_val = 1
            if not pd.api.types.is_numeric_dtype(df[col]):
                s_samp = df[col].dropna().astype(str).head(250).str.lower().str.replace(r'[_\-/]+', ' ', regex=True)
                if s_samp.str.contains(_adv_val_re, regex=True).any():
                    has_adv_val = 0
            # Structural class/tier codes (e.g. device_class '1','2','3') without adverse value tokens rank strictly below genuine event columns
            is_structural_class = 1 if ('class' in c_l and has_adv_val == 1) else 0
            kw_rank = next((i for i, pt in enumerate(priority_targets) if pt in c_l or pt in c_n), 999)
            if kw_rank < _generic_idx and is_structural_class == 0:
                return (0, kw_rank, 0)
            is_flag = 1 if (c_l in _flag_status_cols or c_n in _flag_status_cols or is_demographic_attribute(col)) else 0
            return (1, is_structural_class * 20 + is_flag * 10 + has_adv_val, kw_rank)

        target_candidates.sort(key=_cand_sort_key)
        # Positive-Yield Guard: never let a 0-yield status/class/grade attribute hijack valid positive-yield candidates
        yield_candidates = [c for c in target_candidates if _has_valid_binary_yield(df, c)]
        if yield_candidates:
            target_col = yield_candidates[0]
        elif target_candidates:
            # Only fall back to 0-yield candidate if Step 1.3 has NO true non-demographic binary outcome column
            _top_c = target_candidates[0]
            _top_c_norm = re.sub(r'[.\-\s]+', '_', _top_c.lower())
            if _top_c.lower() not in _flag_status_cols and _top_c_norm not in _flag_status_cols and not is_demographic_attribute(_top_c) and pd.api.types.is_numeric_dtype(df[_top_c]):
                target_col = _top_c

    # 1.3 Binary fallback (avoid input policy/calendar/promotional lever flag columns; prefer outcome-named binary columns)
    _fallback_input_binary_cols: List[str] = []
    if not target_col:
        _input_flag_tokens = (
            'policy', 'approved', 'eligible', 'has_', 'is_active', 'is_member', 'is_vip',
            'verified', 'consent', 'opted', 'weekend', 'holiday', 'weekday', 'adult_flag',
            'feature', 'display', 'tpr', 'promo', 'promotion', 'on_sale', 'in_ad',
            'circular', 'endcap', 'bogo', 'markdown', 'is_promo', 'is_featured',
            'is_displayed', 'discount_flag', 'coupon_flag', 'extra_shift', 'overtime', 'over_time',
        )
        _outcome_bin_suffixes = (
            '_left', '_churn', '_churned', '_exit', '_exited', '_quit', '_resigned', '_departed',
            '_lost', '_gaya', '_chhoda', '_failed', '_clicked', '_converted', '_won', '_income',
        )
        def _is_true_binary_outcome_col(col_c: str) -> bool:
            if df[col_c].nunique(dropna=True) != 2:
                return False
            cl_c = col_c.lower().strip()
            c_n = re.sub(r'[.\-\s]+', '_', cl_c).strip('_')
            _non_outcome_dim_tokens = (
                'price', 'cost', 'spend', 'amount', 'salary', 'income', 'fee', 'fare', 'rent',
                'area', 'size', 'sqft', 'parking', 'baskets',
                'category', 'sub_category', 'subcategory', 'department', 'brand', 'manufacturer',
                'store', 'branch', 'warehouse', 'region', 'state', 'city', 'country',
                'segment', 'seg_value', 'channel', 'product', 'item', 'description',
            )
            # Only block monetary tokens (`income`, `salary`, `fee`) when column is numeric, NOT categorical outcomes like `'<=50K'/'>50K'`
            is_num_c = pd.api.types.is_numeric_dtype(df[col_c]) and not pd.api.types.is_bool_dtype(df[col_c])
            _num_only_tokens = {'price', 'cost', 'spend', 'amount', 'salary', 'income', 'fee', 'fare', 'rent'}
            for k in _non_outcome_dim_tokens:
                if k in c_n and (is_num_c or k not in _num_only_tokens):
                    return False
            if is_num_c:
                u_num = set(pd.to_numeric(df[col_c], errors='coerce').dropna().unique())
                if not u_num.issubset({0, 1, 0.0, 1.0}):
                    return False
            return True

        strictly_binary = [
            c for c in cols
            if not is_index_artifact(c)
            and not is_demographic_attribute(c)
            and not is_temporal_column(df[c], c)
            and not re.sub(r'[.\-\s]+', '_', c.lower()).endswith(('_id', '_key', '_code', '_num', '_date'))
            and not any(t in re.sub(r'[.\-\s]+', '_', c.lower()).split('_') for t in ('date', 'week', 'month', 'year', 'quarter', 'timestamp', 'datetime'))
            and _is_true_binary_outcome_col(c)
        ]
        non_policy_binary = [
            c for c in strictly_binary
            if not any(tok in re.sub(r'[.\-\s]+', '_', c.lower()) for tok in _input_flag_tokens)
        ]
        _fallback_input_binary_cols = strictly_binary
        cand_bin = non_policy_binary
        outcome_named_bin = [
            c for c in cand_bin
            if (
                re.sub(r'[.\-\s]+', '_', c.lower()).strip('_') in {'income', 'click', 'left', 'attrition', 'churn', 'exited', 'default'}
                or re.sub(r'[.\-\s]+', '_', c.lower()).strip('_').endswith(_outcome_bin_suffixes)
            )
            and _has_valid_binary_yield(df, c)
        ]
        yes_no_cols = [
            c for c in cand_bin
            if any(str(val).strip().lower() in ['yes', 'y', '1', 'true', 't', 'sim', 'si'] for val in df[c].dropna().unique())
            and not is_demographic_attribute(c)
            and _has_valid_binary_yield(df, c)
        ]
        if outcome_named_bin:
            target_col = outcome_named_bin[-1]
        elif yes_no_cols:
            target_col = yes_no_cols[-1]
        elif cand_bin:
            valid_cbin = [c for c in cand_bin if _has_valid_binary_yield(df, c)]
            target_col = valid_cbin[-1] if valid_cbin else cand_bin[-1]

    # 1.4 Raw ERP Invoice Credit-Note / Negative-Quantity Return Auto-Detector (Tally/SAP/Shopify/UK Retail)
    erp_credit_note_target: Optional[pd.Series] = None
    erp_credit_note_desc: Optional[str] = None
    _bp_picked_qty = bool(
        not _is_explicit_override
        and _from_blueprint_hint
        and target_col
        and re.sub(r'[\s\-]+', '_', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(target_col).strip())).lower()
        in ('quantity', 'qty', 'units', 'order_qty', 'billed_qty', 'sold_qty')
    )
    if (not target_col) or _bp_picked_qty:
        inv_col = next(
            (
                c for c in cols
                if any(k in re.sub(r'[\s\-]+', '_', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(c).strip())).lower()
                       for k in ('invoice_no', 'invoiceno', 'invoice_id', 'voucher_no', 'voucherno', 'order_no', 'orderno', 'bill_no', 'billno'))
                and not pd.api.types.is_numeric_dtype(df[c])
            ),
            None,
        )
        qty_col = next(
            (
                c for c in cols
                if re.sub(r'[\s\-]+', '_', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(c).strip())).lower()
                in ('quantity', 'qty', 'units', 'order_qty', 'billed_qty', 'sold_qty')
                and pd.api.types.is_numeric_dtype(df[c])
            ),
            None,
        )
        if qty_col is not None:
            q_num = pd.to_numeric(df[qty_col], errors='coerce').fillna(0)
            neg_q = q_num < 0
            neg_cnt = int(neg_q.sum())
            neg_rate = float(neg_q.mean()) if len(df) else 0.0
            inv_c = df[inv_col].astype(str).str.strip().str.upper().str.match(r'^(?:C\d|CN[-_\s]?\d|CR[-_\s]?\d)') if inv_col else pd.Series(False, index=df.index)
            if neg_cnt >= 5 and 0.002 <= neg_rate <= 0.45:
                # Single-column separable on qty_col < 0 so SQL & DAX predicates match 100.00% exactly
                target_col = qty_col
                erp_credit_note_target = neg_q.astype(int)
                erp_credit_note_desc = f"ERP Return / Credit Note ({qty_col} < 0)"
            elif inv_col is not None:
                inv_cnt = int(inv_c.sum())
                inv_rate = float(inv_c.mean()) if len(df) else 0.0
                if inv_cnt >= 5 and 0.002 <= inv_rate <= 0.45:
                    target_col = inv_col
                    erp_credit_note_target = inv_c.astype(int)
                    erp_credit_note_desc = f"ERP Credit Note ({inv_col} 'C'/CN/CR prefix)"

    # 1.5 Raw P&L Profit-Loss Auto-Detector (Negative Profit / Loss-Making Orders when no binary status column exists)
    pnl_loss_target: Optional[pd.Series] = None
    pnl_loss_desc: Optional[str] = None
    if not target_col:
        pnl_cols = [
            c for c in cols
            if not is_index_artifact(c) and not is_synthetic_column(c, blueprint)
            and any(k in c.lower() for k in ('profit', 'net_margin', 'operating_margin', 'ebitda', 'net_income'))
            and pd.api.types.is_numeric_dtype(df[c])
        ]
        for pc in pnl_cols:
            p_num = pd.to_numeric(df[pc], errors='coerce').dropna()
            if len(p_num) >= 20:
                neg_mask = pd.to_numeric(df[pc], errors='coerce').fillna(0) < 0
                loss_rate = float(neg_mask.mean())
                if int(neg_mask.sum()) >= 5 and 0.01 <= loss_rate <= 0.48:
                    target_col = pc
                    pnl_loss_target = neg_mask.astype(int)
                    pnl_loss_desc = f"{pc} < 0 (Money-Losing / Negative Profit Orders)"
                    break

    # 1.6 Retail POS / Commercial Sales Velocity Slow-Mover Auto-Detector
    # When no explicit churn/return/profit-loss outcome exists (only promotional input flags like FEATURE/DISPLAY/TPR_ONLY),
    # choose transactional demand volume (UNITS / QTY) so the engine answers "what sold vs what didn't sell".
    if not target_col:
        _col_lows = {c.lower().strip() for c in cols}
        _has_retail_context = any(
            k in _col_lows or any(k in cl for cl in _col_lows)
            for k in ('spend', 'price', 'base_price', 'revenue', 'upc', 'sku', 'category', 'store_id', 'store_num', 'store_name', 'manufacturer')
        )
        if _has_retail_context:
            _vol_priority = ('units', 'units_sold', 'sold_qty', 'quantity', 'qty', 'order_qty', 'billed_qty', 'volume')
            for vk in _vol_priority:
                cand_v = next(
                    (
                        c for c in cols
                        if c.lower().strip() == vk
                        and pd.api.types.is_numeric_dtype(df[c])
                        and df[c].nunique(dropna=True) >= 5
                        and not is_index_artifact(c)
                        and not is_synthetic_column(c, blueprint)
                    ),
                    None,
                )
                if cand_v is not None:
                    target_col = cand_v
                    break

    # 1.7 Binary input-flag fallback ONLY if neither outcomes, returns, P&L loss, nor retail velocity exist
    if not target_col and _fallback_input_binary_cols:
        yes_no_fb = [
            c for c in _fallback_input_binary_cols
            if any(str(val).strip().lower() in ['yes', 'y', '1', 'true', 't', 'sim', 'si'] for val in df[c].dropna().unique())
            and not is_demographic_attribute(c)
        ]
        target_col = yes_no_fb[-1] if yes_no_fb else _fallback_input_binary_cols[-1]

    # Fallback to last column if still none
    if not target_col:
        BAD_FALLBACK_TARGETS = [
            'tz', 'timezone', 'tzone', 'dst', 'longitude', 'latitude', 'lat', 'lon', 'coord',
            'pickup', 'dropoff', 'datetime', 'timestamp', 'date', 'time', 'sched', 'arr_time', 'dep_time', 'hour', 'minute',
            'weeknum', 'week_num', 'week', 'year', 'month', 'quarter', 'qtr'
        ]
        valid_cols = [
            c for c in cols
            if not is_index_artifact(c)
            and not is_demographic_attribute(c)
            and not c.lower().endswith(('_id', '_key'))
            and not any(b in c.lower() for b in BAD_FALLBACK_TARGETS)
        ]
        target_col = valid_cols[-1] if valid_cols else cols[-1]

    # -------------------------------------------------------------
    # 2. Canonical Binary Target Mapping (_is_target_event: 1 = adverse, 0 = normal)
    # -------------------------------------------------------------
    binary_target, target_desc, raw_pos_labels = _map_target_column_to_binary(
        df,
        target_col,
        erp_credit_note_target=erp_credit_note_target,
        erp_credit_note_desc=erp_credit_note_desc,
        pnl_loss_target=pnl_loss_target,
        pnl_loss_desc=pnl_loss_desc,
    )

    # -------------------------------------------------------------
    # 3. Canonical Physical Financial / Cost Column Detection
    # -------------------------------------------------------------
    _explicit_pol = blueprint.get("target_polarity") if isinstance(blueprint, dict) else None
    target_polarity = resolve_target_polarity(
        target_col=target_col,
        target_desc=target_desc,
        binary_target=binary_target,
        explicit_polarity=_explicit_pol,
    )
    _is_pos_conv_target = (target_polarity == "POSITIVE_CONVERSION")
    _cols_low_str = " ".join(c.lower() for c in cols)
    _has_hr_context = any(k in _cols_low_str for k in ("attrition", "jobrole", "overtime", "department", "yearscompanies"))
    _has_campaign_context = any(
        any(k in c.lower() for k in ("z_cost", "z_revenue", "costcontact", "cost_per_contact", "revenue_per_conversion", "acceptedcmp"))
        for c in cols
    )
    _personal_income_norms = {
        "income", "annual_income", "customer_income", "person_income",
        "household_income", "client_income", "applicant_income", "borrower_income",
        "estimatedsalary", "estimated_salary",
    }

    def _is_blocked_personal_income_col(col_name: str) -> bool:
        cl_raw = str(col_name or "").lower().strip()
        c_norm_clean = re.sub(r'[^a-z0-9]+', '_', cl_raw).strip('_')
        is_personal_inc = (c_norm_clean in _personal_income_norms) or (c_norm_clean.replace('_', '') == 'estimatedsalary')
        return bool(is_personal_inc and not _has_hr_context and (_is_pos_conv_target or _has_campaign_context))

    # Strict financial keywords representing physical currency ledgers
    cost_keywords = [
        'loan_amount', 'loanamount', 'gross_approval', 'grossapproval', 'guaranteed_approval', 'guaranteedapproval', 'loan_approval', 'disbursed_amount', 'funded_amount', 'sanctioned_amount', 'loan', 'credit_amount', 'installment', 'instalment', 'emi', 'monthly_payment', 'amount', 'credit', 'price', 'cost', 'revenue', 'mrr', 'sales', 'spend', 'total_spend', 'net_spend', 'gross_spend', 'balance',
        'loss', 'claim', 'charge', 'charges', 'billing_amount', 'billing', 'salary', 'income', 'expense', 'payment', 'fee',
        'valormensal', 'totalgasto', 'valor', 'gasto', 'fatura', 'adr', 'daily_rate', 'fare', 'house_value', 'property_value', 'asset_value',
        'total_bill', 'total_amount', 'total_sales', 'total_price', 'total_cost', 'total_revenue', 'gross income', 'gross_income',
        'order_value', 'contract_value', 'deal_value', 'invoice_value', 'line_gross_value', 'line_revenue', 'line_value', 'line_total', 'order_bill', 'bill_inr', 'bill_usd',
        'premium', 'retainer', 'monthly_rent', 'annual_rent', 'rent_inr', 'rent_usd', 'freight', 'tariff', 'principal', 'tuition', 'commission',
        'importe', 'monto', 'montant', 'betrag', 'umsatz', 'preis', 'kosten', 'precio', 'prix', 'prezzo', '金額', '売上', '金额', 'المبلغ',
        'रकम', 'राशि', 'रुपये', 'रुपए', 'कीमत', 'मूल्य', 'बिल', 'बिक्री', 'खर्च', 'लागत', 'किराया', 'आय', 'वेतन', 'भुगतान'
    ]
    # Synthetic / non-financial terms to explicitly exclude
    excluded_cost_terms = [
        'penalty', 'friction', 'weighted', 'index', 'idx', 'euribor', 'score', 'ratio', 'scaled',
        'rate', 'pct', 'percent', 'rank', 'density', 'satisfaction', 'rating', 'level',
        'hours', 'work_life', 'worklife', 'working', 'distance', 'age', 'duration', 'pdays', 'previous', 'campaign', 'day_of_week',
        'area', 'sqft', 'sqm', 'space', 'parking', 'baskets', 'visits', 'hhs', 'households', 'size', 'qty', 'quantity', 'units'
    ]
    time_units = ['year', 'years', 'month', 'months', 'day', 'days', 'date']

    is_target_valuation = bool(target_col and any(k in target_col.lower() for k in ['house_value', 'property_value', 'asset_value']))
    candidate_cost_cols = []
    for c in cols:
        if (c == target_col and not is_target_valuation) or is_index_artifact(c) or is_synthetic_column(c, blueprint):
            continue
        c_low = c.lower().strip()
        c_words = re.sub(r'[^a-z0-9]+', ' ', re.sub(r'([a-z])([A-Z])', r'\1 \2', c).lower()).strip()
        # Use word-boundary matching for short/ambiguous tokens like 'age' (so 'Average Cost' / 'Package' isn't wrongly blocked)
        _word_boundary_excl = {'age', 'rate', 'rank', 'idx', 'level', 'hours', 'range', 'tier', 'bracket', 'band', 'bucket', 'area', 'size', 'space', 'qty', 'units'}
        _substr_excl = [x for x in excluded_cost_terms if x not in _word_boundary_excl]
        if c_low not in ['adr', 'daily_rate', 'hourly_rate', 'fare']:
            if any(x in c_low for x in _substr_excl):
                continue
            if any(re.search(rf'\b{re.escape(w)}\b', c_words) for w in _word_boundary_excl):
                continue
        # Exclude count metrics (preserving 'discount')
        if bool(re.search(r'(?<!dis)count', c_low)):
            continue
        has_anchored_arr = bool(re.search(r'(?:^|_|annual|monthly|account|net|gross|total)arr(?:$)', c_low)) or (c_low.startswith('arr_') and not any(k in c_low for k in ['time', 'delay', 'date', 'hour', 'min', 'minute', 'airport', 'city', 'loc', 'flight', 'station']))
        has_currency_suffix = bool(re.search(r'(?:_inr|_usd|_eur|_gbp|_aed|_sgd|_jpy|_cny|_cad|_aud|_chf|_sar|_brl|_mxn|_krw|_zar|_hkd)$', c_low))
        is_exact_total = c_low in ('total', 'total_num', 'total_clean', 'total_val')
        # Exclude pure ID/key/code suffix unless column explicitly contains money words
        money_words = [
            'amount', 'price', 'cost', 'revenue', 'mrr', 'sales', 'spend', 'total_spend', 'net_spend', 'gross_spend', 'net_sale', 'gross_sale', 'total_sale',
            'sale_amount', 'sale_value', 'net_bill', 'bill_amount', 'bill_value', 'invoice_total', 'order_total', 'mrp', 'billing', 'charge', 'salary', 'income', 'expense', 'fee', 'payment',
            'credit', 'balance', 'claim', 'valormensal', 'totalgasto', 'valor', 'gasto', 'fatura', 'adr', 'fare',
            'importe', 'monto', 'montant', 'betrag', 'umsatz', 'preis', 'kosten', 'precio', 'prix', 'prezzo', '金額', '売上', '金额', 'المبلغ',
            'house_value', 'property_value', 'asset_value', 'total_bill', 'gross income', 'gross_income',
            'order_value', 'contract_value', 'deal_value', 'invoice_value', 'order_bill', 'premium', 'retainer', 'rent', 'freight', 'tariff', 'principal'
        ]
        if any(c_low.endswith(('_' + sfx, sfx)) for sfx in ['id', 'key', 'code', 'number', 'num']) and not (is_exact_total):
            continue
        # Exclude pure date/time/tenure columns that end with time units unless they contain explicit money words
        if any(c_low == t or c_low.endswith(t) for t in time_units) and not (any(m in c_low for m in money_words) or has_anchored_arr or has_currency_suffix):
            continue
        if any(k in c_low for k in cost_keywords) or has_anchored_arr or has_currency_suffix or is_exact_total:
            if pd.api.types.is_numeric_dtype(df[c]):
                s_raw_cost = pd.to_numeric(df[c], errors='coerce')
            else:
                s_cleaned_cost = df[c].dropna().astype(str).str.replace(r'[₹$€£¥,\s]', '', regex=True)
                s_parsed_cost = pd.to_numeric(s_cleaned_cost, errors='coerce')
                if len(s_parsed_cost) == 0 or s_parsed_cost.notna().mean() < 0.80:
                    continue
                s_raw_cost = pd.to_numeric(df[c].astype(str).str.replace(r'[₹$€£¥,\s]', '', regex=True), errors='coerce')
            # If raw_source_cols provided, ensure it was an authentic raw column or a clean numeric parse of one
            # Also permit physically synthesized POS line totals (line_revenue / line_gross_value) when raw qty + unit_price exist
            if raw_source_cols:
                raw_low = {r.lower() for r in raw_source_cols}
                raw_snk = {re.sub(r'[\s\-]+', '_', re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(r).strip())).lower() for r in raw_source_cols}
                base_c = c_low.replace('_num', '').replace('_clean', '').replace('_parsed', '').replace('_val', '')
                is_phys_pos_line = c_low in ('line_revenue', 'line_gross_value') and (
                    any(k in raw_snk for k in ('quantity', 'qty', 'units', 'order_qty', 'billed_qty', 'sold_qty'))
                    and any(k in raw_snk for k in ('unit_price', 'selling_price', 'sale_price', 'item_price', 'price', 'rate', 'mrp'))
                )
                if c not in raw_source_cols and base_c not in raw_low and not is_phys_pos_line:
                    continue
            s_nonnull = s_raw_cost.dropna()
            # Exclude constant campaign metadata parameters (e.g. Z_CostContact=3, Z_Revenue=11) from variable transaction cost_col
            if len(s_nonnull) > 0 and s_nonnull.nunique() <= 1 and any(k in c_low for k in ('z_cost', 'z_revenue', 'costcontact', 'cost_per_contact', 'revenue_per_conversion')):
                continue
            # Exclude customer personal household income (`Income`/`EstimatedSalary`) on CRM/marketing conversion campaigns
            # so personal income is never misreported as company revenue or adverse capital drag (campaign P&L uses unit economics).
            if _is_blocked_personal_income_col(c):
                continue
            if len(s_nonnull) >= max(1, int(len(df) * 0.50)) and (s_nonnull > 0).mean() > 0.85 and float(s_nonnull.sum()) > 0:
                # On credit-note return ledgers, avoid signed negative line_revenue as adverse exposure column when unsigned line_gross_value exists
                if c_low == 'line_revenue' and 'line_gross_value' in cols:
                    try:
                        if float(s_raw_cost.loc[binary_target == 1].sum()) < 0:
                            continue
                    except Exception:
                        pass
                # Unified Semantic Money Gate (100% aligned with Anti-Hallucination Guard Check 15)
                try:
                    try:
                        from .column_semantic_profiler import is_valid_monetary_column as _is_valid_mon
                    except ImportError:
                        from column_semantic_profiler import is_valid_monetary_column as _is_valid_mon
                    if not _is_valid_mon(str(c), df[c]):
                        continue
                except Exception:
                    pass
                candidate_cost_cols.append(c)

    if blueprint and str(blueprint.get("cost_override", "")).upper() in ("__NONE__", "NONE"):
        cost_col = None
    elif blueprint and blueprint.get("cost_override") in cols:
        _ov_cost = blueprint.get("cost_override")
        # Layer 1 Semantic Money Guard: Reject non-monetary identifiers/coordinates/time even if passed as override!
        _ov_valid = True
        try:
            try:
                from .column_semantic_profiler import is_valid_monetary_column
            except ImportError:
                from column_semantic_profiler import is_valid_monetary_column
            _ov_valid = is_valid_monetary_column(str(_ov_cost), df[_ov_cost])
        except Exception:
            _ov_valid = True
        if _ov_valid and not _is_blocked_personal_income_col(str(_ov_cost)):
            cost_col = _ov_cost
        elif _is_blocked_personal_income_col(str(_ov_cost)):
            print(f"    [!] Campaign/Income Money Guard: Rejected customer personal income cost_override '{_ov_cost}' on marketing/conversion table.")
            cost_col = candidate_cost_cols[0] if candidate_cost_cols else None
        else:
            print(f"    [!] Semantic Money Guard: Rejected non-monetary cost_override '{_ov_cost}' (identifier/code/time/geo — zero fake currency).")
            cost_col = candidate_cost_cols[0] if candidate_cost_cols else None
    elif candidate_cost_cols:
        priority_cost = [
            'loan_amount', 'loanamount', 'gross_approval', 'grossapproval', 'loan_approval', 'disbursed_amount', 'funded_amount', 'sanctioned_amount', 'guaranteed_approval', 'guaranteedapproval', 'loan', 'credit_amount', 'installment', 'instalment', 'emi', 'house_value', 'median_house_value', 'property_value',
            'invoiced_amount', 'net_billed', 'net_bill', 'net_revenue', 'net_sales', 'net_sale', 'line_gross_value', 'line_revenue', 'selling_price', 'net_amount', 'bill_amount', 'bill_value',
            'revenue', 'mrr', 'arr', 'total_spend', 'net_spend', 'gross_spend', 'spend', 'sales', 'gross_sale', 'total_sale', 'sale_amount', 'sale_value', 'total_bill', 'order_bill', 'order_total', 'invoice_total', 'line_value', 'line_total', 'total_amount', 'total_sales', 'exact_total',
            'order_value', 'contract_value', 'deal_value', 'invoice_value', 'invoice_amount', 'premium', 'retainer', 'monthly_rent', 'rent',
            'gross income', 'gross_income', 'billing_amount', 'gross_billing', 'billing',
            'valormensal', 'totalgasto', 'salary', 'income',
            'amount', 'credit', 'price', 'cost', 'expense', 'claim', 'charges', 'balance', 'adr', 'fare', 'daily_rate', 'payment', 'fee', 'freight', 'tariff', 'principal', 'valor', 'gasto', 'fatura'
        ]
        def _cost_priority(col: str) -> int:
            cl = col.lower().strip()
            for i, pc in enumerate(priority_cost):
                if pc == 'exact_total':
                    if cl in ('total', 'total_num', 'total_clean', 'total_val'):
                        return i
                elif pc in cl:
                    return i
            return 999
        candidate_cost_cols.sort(key=_cost_priority)
        cost_col = candidate_cost_cols[0]

    eff_region = region_profile or (blueprint.get("region_profile") if isinstance(blueprint, dict) else None)
    is_financial = (cost_col is not None)
    curr_meta = resolve_currency_metadata(df, cost_col, eff_region)
    unit_symbol = curr_meta["unit_symbol"]

    result = {
        "target_col": target_col,
        "binary_target": binary_target,
        "target_desc": target_desc,
        "target_polarity": target_polarity,
        "polarity_requires_human_confirmation": (target_polarity == "UNRESOLVED"),
        "raw_target_positive_labels": raw_pos_labels if target_col else [],
        "cost_col": cost_col,
        "is_financial": is_financial,
        "unit_symbol": unit_symbol,
        "currency_code": curr_meta["currency_code"],
        "currency_verified": bool(curr_meta.get("currency_verified", False)),
        "numbering_system": curr_meta["numbering_system"],
        "is_multi_currency": bool(curr_meta.get("is_multi_currency", False)),
        "currency_col": curr_meta.get("currency_col"),
        "detected_currencies": curr_meta.get("detected_currencies", []),
        "currency_breakdown": curr_meta.get("currency_breakdown", {}),
    }
    with _TARGET_CACHE_LOCK:
        if len(_CANONICAL_TARGET_CACHE) > 16:
            _CANONICAL_TARGET_CACHE.clear()
        _CANONICAL_TARGET_CACHE[cache_key] = result
    return result


def resolve_target_polarity(
    target_col: Optional[str],
    target_desc: Optional[str] = None,
    binary_target: Optional[pd.Series] = None,
    explicit_polarity: Optional[str] = None,
) -> str:
    """
    3-State Target-Polarity Intelligence:
      - `POSITIVE_CONVERSION`: Desirable business win/sale/conversion to MAXIMIZE
        (e.g., Response=1, Subscribed=yes, Converted=1, Purchased=1, Won=1, y=yes, boolean Revenue=True).
      - `ADVERSE_FAILURE`: Explicit risk/failure/loss/churn/dissatisfaction event to MINIMIZE
        (e.g., Churn=1, Default=1, Delay>15, IsCanceled=1, Profit<0, Mortality=1, Dissatisfied).
      - `UNRESOLVED`: Unknown or ambiguous target (e.g., binary `flag_x`, `label`, `target_bin`,
        `class_code`, `outcome`) where neither target name nor target description proves
        win vs failure semantics — halts directional advice until a human confirms.
    """
    if explicit_polarity:
        exp_norm = str(explicit_polarity).strip().upper()
        if exp_norm in ("POSITIVE_CONVERSION", "ADVERSE_FAILURE", "UNRESOLVED"):
            return exp_norm

    tc = re.sub(r"[^a-z0-9]+", "_", str(target_col or "").lower()).strip("_")
    td = str(target_desc or "").lower()
    if not tc:
        return "UNRESOLVED"

    # 1. Explicit adverse description tokens (e.g., Profit < 0, Survival == 0, Canceled, Dissatisfied, Failed)
    if any(k in td for k in (
        "< 0", "<=", "> ", "adverse", "casualty", "mortality", "non-compliant", "breach",
        "substandard", "low /", "low fuel", "flight delay", "money-losing", "distressed",
        "slow-moving", "negative profit", "cancel", "dissatisf", "neutral or dissatisfied",
        "poor", "fail", "defect", "loss", "churn", "default", "attrition", "delay", "fraud",
        "rto", "return", "complaint", "smoker", "death", "stroke", "diabetes", "readmit",
        "injury", "malfunction", "downtime", "scrap", "overdue", "unpaid", "not fully paid",
        "not_fully_paid", "rejected", "spoiled", "low quality", "non-good", "inactive",
        "dropped", "expired", "chargeback", "dispute", "no_show", "no-show",
    )):
        return "ADVERSE_FAILURE"

    # 2. Explicit positive conversion / campaign response column names
    pos_exact = {
        "response", "subscribed", "is_subscribed", "converted", "is_converted", "conversion",
        "purchased", "purchase", "is_purchased", "accepted", "clicked", "click", "is_clicked",
        "won", "is_won", "closed_won", "deal_won", "enrolled", "activated", "upsold",
        "cross_sell", "renewed", "deposit", "y",
    }
    if tc in pos_exact or any(tc.startswith(p + "_") or tc.endswith("_" + p) for p in ("response", "subscribed", "converted", "conversion", "purchased", "accepted", "clicked", "won", "enrolled", "cross_sell")):
        return "POSITIVE_CONVERSION"
    # Boolean conversion flags named 'Revenue' (e.g., UCI Online Shoppers Intention: Revenue == True / == 1)
    if tc == "revenue" and ("== true" in td or "== 1" in td or "conversion" in td):
        return "POSITIVE_CONVERSION"

    # 3. Explicit adverse domain/failure column names (returns ADVERSE_FAILURE cleanly)
    tc_tokens = set(tc.split("_"))
    adverse_tokens = {
        "churn", "churned", "is_churn", "is_churned", "exited", "exit", "attrition",
        "default", "defaulted", "is_default", "fraud", "is_fraud", "cancel", "canceled",
        "cancelled", "is_canceled", "is_cancelled", "booking_status", "delay", "delayed",
        "is_delayed", "dep_delay", "arr_delay", "late", "rto", "is_rto", "returned",
        "return", "refund", "refunded", "defect", "defective", "is_defect", "fail",
        "failed", "failure", "broken", "fault", "faulty", "downtime", "scrap", "spoiled",
        "spoilage", "error", "incident", "breach", "violation", "complain", "complaint",
        "dissatisfied", "dissatisfaction", "satisfaction", "csat", "rating", "quality",
        "grade", "cut", "profit", "loss", "margin", "ebitda", "net_income", "death",
        "death_event", "mortality", "fatal", "fatality", "survived", "survival",
        "stroke", "diabetes", "readmit", "readmitted", "claim", "smoker", "overdue",
        "delinquent", "npa", "dpd", "not_fully_paid", "unpaid", "charged_off",
        "units", "mpg", "house_value", "median_house_value", "property_value",
        "asset_value", "risk", "severity", "harm", "adverse", "burnout", "absent",
        "no_show", "dropout", "chargeback", "dispute", "escalated", "ticket",
        "heart_disease", "disease", "cancer", "diagnosis", "malfunction", "recall",
        "quantity", "order_status", "delivery_status", "payment_status", "loan_status",
        "is_bad", "bad", "problem", "issue", "reject", "rejected", "denied", "bounce",
        "unsubscribe", "unsubscribed", "reached_on_time_y_n", "machine_failure",
        "passenger_satisfied",
    }
    adverse_substrings = (
        "churn", "default", "fraud", "cancel", "attrition", "delay", "defect",
        "fail", "rto", "refund", "complain", "dissatisf", "satisf", "death",
        "mortal", "surviv", "stroke", "diabet", "readmit", "overdue", "delinq",
        "unpaid", "not_fully_paid", "chargeback", "downtime", "malfunction",
        "profit", "loss", "smoker", "rating", "quality", "csat", "nps", "mpg",
        "house_value", "property_value", "asset_value", "reached_on_time",
    )
    if (tc in adverse_tokens) or bool(tc_tokens & adverse_tokens) or any(sub in tc for sub in adverse_substrings):
        return "ADVERSE_FAILURE"

    # 4. Unknown / ambiguous targets (e.g., flag_x, label, class_code, target_bin, status_bit, outcome)
    return "UNRESOLVED"
