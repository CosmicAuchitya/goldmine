"""
=============================================================================
ENTERPRISE SENTINEL & BI-DIRECTIONAL OUTLIER DEFENSE (HARDENED)
=============================================================================
Hardened against:
1. Negative sentinels (-1, -99, -999, -9999, -99999)
2. Negative physical/financial impossible values (negative length, negative cost, negative price)
3. Extreme positive spikes (capped at 99.5th percentile)
=============================================================================
"""

import sys
import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

UNAMBIGUOUS_EXTREME_SENTINELS = {-999, -9999, -99999, 9999, 99999, 999999, 9999999}
CONTEXTUAL_SENTINELS = {-99, 99, 999}

def cleanse_sentinel_values(series: pd.Series, col_name: str = "") -> Tuple[pd.Series, int]:
    """
    Identifies known negative and positive sentinel placeholders and converts them to NaN.
    Distribution-aware: Protects legitimate percentages (99%), exam scores, and ages.
    """
    s = pd.to_numeric(series, errors='coerce').copy()
    initial_valid = s.dropna()
    if initial_valid.empty:
        return s, 0
        
    # Unambiguous extreme placeholders
    mask_sentinels = s.isin(UNAMBIGUOUS_EXTREME_SENTINELS)
    
    # Contextual check: only mask 99 / 999 if series is NOT a natural 0-100 distribution (e.g. percentages, rates, ages)
    col_lower = col_name.lower()
    is_bounded_pct = (initial_valid.min() >= 0 and initial_valid.max() <= 100) or any(
        k in col_lower for k in ['pct', 'percent', 'rate', 'score', 'age', 'grade', 'ratio']
    )
    
    if not is_bounded_pct:
        mask_sentinels = mask_sentinels | s.isin(CONTEXTUAL_SENTINELS)
        
    sentinel_count = int(mask_sentinels.sum())
    
    if sentinel_count > 0:
        s.loc[mask_sentinels] = np.nan
        
    return s, sentinel_count

def cap_bi_directional_outliers(
    series: pd.Series,
    allow_negatives: bool = False,
    upper_percentile: float = 99.5,
    lower_percentile: float = 0.5
) -> Tuple[pd.Series, float, float]:
    """
    Clamps both upper and lower extreme outliers.
    Enforces a strict zero floor (>= 0.0) if allow_negatives is False.
    """
    s = pd.to_numeric(series, errors='coerce').copy()
    valid = s.dropna()
    if len(valid) < 100:
        if not allow_negatives:
            s = s.clip(lower=0.0)
        return s, 0.0, float('inf')
        
    upper_cap = float(np.percentile(valid, upper_percentile))
    lower_cap = 0.0 if not allow_negatives else float(np.percentile(valid, lower_percentile))
    
    clamped = s.clip(lower=lower_cap)
    
    # Check if max value is more than 3x the 99.5th percentile
    if valid.max() > upper_cap * 3.0:
        clamped = clamped.clip(upper=upper_cap)
        
    return clamped, lower_cap, upper_cap

def sanitize_metric_series(series: pd.Series, col_name: str = "", allow_negatives: bool = False) -> pd.Series:
    """
    Full pipeline: cleanses sentinels and clamps bi-directional outliers.
    """
    s_clean, sentinels_found = cleanse_sentinel_values(series, col_name=col_name)
    s_capped, lower_cap, upper_cap = cap_bi_directional_outliers(s_clean, allow_negatives=allow_negatives)
    
    if sentinels_found > 0:
        print(f"[*] Cleansed {sentinels_found} sentinel values from '{col_name}'.")
    if not allow_negatives and (s_clean < 0).any():
        print(f"[*] Enforced zero-floor on '{col_name}' (eliminated negative physical values).")
        
    return s_capped


NEGATIVE_EXTREME_SENTINELS = {-999.0, -9999.0, -99999.0, -999999.0}
POSITIVE_EXTREME_SENTINELS = {999999.0, 9999999.0}

_AUDIT_ID_GEO_TOKENS = {
    "id", "uid", "uuid", "pk", "code", "zip", "zipcode", "postal", "postalcode",
    "pincode", "lat", "lon", "lng", "latitude", "longitude", "year", "surrogate",
    "unnamed", "index", "row_num", "row_id", "phone", "ssn", "account", "card",
    "invoice", "order_no",
}

_AUDIT_SIGNED_METRIC_TOKENS = {
    "profit", "margin", "pnl", "net_income", "ebitda", "balance", "change",
    "delta", "diff", "variance", "delay", "temp", "temperature", "altitude",
    "elevation", "return", "refund", "qty", "quantity", "units", "gain",
    "loss", "spread", "skew", "z_score", "score_diff",
}

_AUDIT_MONETARY_LARGE_TOKENS = {
    "salary", "income", "revenue", "sales", "price", "amount", "loan", "value",
    "valuation", "house", "spend", "cost", "budget", "total", "charges", "fare",
    "payment", "billing", "turnover", "principal", "mrp", "population", "views",
    "impressions", "bytes",
}


def audit_sentinel_values(
    df: pd.DataFrame,
    excluded_cols: Optional[set] = None,
) -> List[Dict[str, Any]]:
    """
    Non-destructive, P&L-aware sentinel placeholder audit.
    Detects unambiguous extreme negative/positive placeholders (e.g. -999, -9999, 999999)
    WITHOUT mutating DataFrames or false-flagging genuine negative P&L/ERP/delay columns.
    """
    if df is None or len(df) == 0:
        return []

    excluded_norm = {str(c).strip().lower() for c in (excluded_cols or set())}
    findings: List[Dict[str, Any]] = []

    for col in df.columns:
        col_str = str(col)
        if col_str.startswith("_"):
            continue
        cl_norm = re.sub(r"[^a-z0-9]+", "_", col_str.strip().lower()).strip("_")
        if col_str.strip().lower() in excluded_norm or cl_norm in excluded_norm:
            continue

        ser = df[col]
        if pd.api.types.is_bool_dtype(ser) or not pd.api.types.is_numeric_dtype(ser):
            continue

        tokens = set(t for t in cl_norm.split("_") if t)
        if (
            cl_norm in _AUDIT_ID_GEO_TOKENS
            or bool(tokens & _AUDIT_ID_GEO_TOKENS)
            or any(compound in cl_norm for compound in ("row_num", "row_id", "order_no", "surrogate", "unnamed", "latitude", "longitude", "zipcode", "postal"))
            or cl_norm.endswith(("_id", "_code", "_no", "_num", "_key", "_zip"))
        ):
            continue

        s_num = pd.to_numeric(ser, errors="coerce").dropna()
        if len(s_num) < 5 or int(s_num.nunique()) <= 2:
            continue

        is_signed_metric = bool(tokens & _AUDIT_SIGNED_METRIC_TOKENS) or any(
            compound in cl_norm for compound in ("net_income", "z_score", "score_diff")
        )
        is_monetary_or_large = bool(tokens & _AUDIT_MONETARY_LARGE_TOKENS)

        detected_mask = pd.Series(False, index=s_num.index)
        detected_vals_set = set()

        if not is_signed_metric:
            neg_mask = s_num.isin(NEGATIVE_EXTREME_SENTINELS)
            if bool(neg_mask.any()):
                detected_mask = detected_mask | neg_mask
                detected_vals_set.update(float(v) for v in s_num[neg_mask].unique())

        if not is_monetary_or_large:
            med = float(s_num.median())
            q75 = float(s_num.quantile(0.75))
            if abs(med) < 10_000.0 and abs(q75) < 50_000.0:
                pos_mask = s_num.isin(POSITIVE_EXTREME_SENTINELS)
                pos_cnt = int(pos_mask.sum())
                if pos_cnt > 0 and (pos_cnt / float(len(s_num))) < 0.20:
                    detected_mask = detected_mask | pos_mask
                    detected_vals_set.update(float(v) for v in s_num[pos_mask].unique())

        sentinel_count = int(detected_mask.sum())
        if sentinel_count > 0:
            formatted_vals = sorted(
                int(v) if float(v).is_integer() else v
                for v in detected_vals_set
            )
            vals_str = ", ".join(str(v) for v in formatted_vals)
            findings.append({
                "type": "SENTINEL_PLACEHOLDER_VALUES",
                "column": col_str,
                "severity": "HIGH",
                "count": sentinel_count,
                "sentinel_values": formatted_vals,
                "detail_en": (
                    f"`{col_str}` contains **{sentinel_count:,} sentinel placeholder value(s)** ({vals_str}) "
                    f"— treat as missing (`NaN`) during modeling instead of real measurements."
                ),
                "detail_hi": (
                    f"`{col_str}` में **{sentinel_count:,} नकली/सेंटिनल वैल्यू (Sentinel Placeholders)** ({vals_str}) मिले हैं "
                    f"— इन्हें असली आंकड़ा मानने के बजाय खाली (`NaN`) मानकर विश्लेषण करें।"
                ),
            })

    findings.sort(key=lambda item: -int(item.get("count", 0)))
    return findings

if __name__ == "__main__":
    # Test with negative sentinels, negative values, and extreme upper outliers
    test_data = pd.Series([-999, -1, -50, 10, 20, 30, 40, 50, 99999, 1000000] + [25]*500)
    print("[*] Testing Hardened Bi-directional Outlier Guard...")
    clean = sanitize_metric_series(test_data, "Test_Metric", allow_negatives=False)
    print(f"Original: min={test_data.min()}, max={test_data.max()}")
    print(f"Cleaned : min={clean.min()}, max={clean.max()}")
