"""
=============================================================================
ENTERPRISE INTELLIGENT DATE & TEMPORAL NORMALIZER
=============================================================================
Defeats Weakness #2: Mixed Date Chaos & US vs UK Ambiguity.
Solves:
- US format (02/05/2024 = Feb 5) vs UK/India format (02/05/2024 = May 2)
- Excel 5-digit serial dates (e.g. 45413 -> 2024-05-01)
- Mixed formats within the same column
Algorithm:
1. Unmasks numeric Excel serial dates.
2. Performs holistic column inspection to determine dayfirst orientation
   (detects whether first or second component exceeds 12).
3. Standardizes dates to ISO YYYY-MM-DD and extracts calendar dimensions.
=============================================================================
"""

import re
import sys
from typing import Tuple
import pandas as pd
import numpy as np

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

def detect_dayfirst_orientation(series: pd.Series) -> bool:
    """
    Examines slash/dash date strings across the entire column to determine
    whether day comes first (DD/MM/YYYY) or month comes first (MM/DD/YYYY).
    """
    sample = series.dropna().astype(str).head(500)
    
    dmy_proof = 0
    mdy_proof = 0
    
    date_regex = re.compile(r'^(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{2,4})')
    
    for val in sample:
        m = date_regex.match(val.strip())
        if m:
            p1 = int(m.group(1))
            p2 = int(m.group(2))
            if p1 > 12 and p2 <= 12:
                dmy_proof += 1
            elif p2 > 12 and p1 <= 12:
                mdy_proof += 1
                
    if dmy_proof > mdy_proof:
        return True
    if mdy_proof > dmy_proof:
        return False
        
    # Default fallback: US format unless international locale hint is present
    return False


_BLOCKED_DATE_COL_TOKENS = {
    'id', 'uid', 'uuid', 'pk', 'code', 'status', 'type', 'name', 'charge',
    'charges', 'cost', 'price', 'state', 'amount', 'amt', 'qty', 'quantity',
    'count', 'days', 'duration', 'age', 'year', 'month', 'hour', 'minute',
    'second', 'delay', 'score', 'rate', 'pct', 'salary', 'income', 'revenue',
    'sales', 'loan', 'zip', 'postal',
}

_BLOCKED_DATE_SUBSTRS = (
    'code', 'status', 'type', 'name', 'charge', 'cost', 'price', 'state',
    'amount', 'salary', 'income', 'revenue', 'sales', 'loan', 'zip',
    'postal', 'delay', 'duration', 'qty', 'score', 'rate', 'pct',
)


def _is_eligible_date_column(col_name: str) -> bool:
    c_raw = str(col_name or "").strip()
    c_low = c_raw.lower()
    if not c_low:
        return False
    has_date_intent = (
        any(k in c_low for k in ('date', 'created', 'timestamp'))
        or c_low in ('dt', 'inv_dt', 'bill_dt', 'ord_dt', 'order_dt', 'ts')
        or c_low.endswith(('_dt', '_ts'))
    )
    if not has_date_intent:
        return False

    c_snake = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', c_raw).lower()
    tokens = {t for t in re.split(r'[^a-z0-9]+', c_snake) if t}
    if tokens & _BLOCKED_DATE_COL_TOKENS:
        return False
    if any(k in c_low for k in _BLOCKED_DATE_SUBSTRS) or c_low.endswith('_id'):
        return False
    return True


def normalize_dataframe_date_column(series: pd.Series, col_name: str) -> Tuple[pd.Series, bool]:
    """
    Safely normalizes date columns inside ingestion DataFrames without mutating
    non-date or monetary columns:
      - Numeric Excel serial dates (25,000..75,000 on date-named columns) -> ISO string
      - Mixed ISO + DD/MM/YYYY or MM/DD/YYYY strings -> empirical dayfirst proof -> ISO
    Preserves time-of-day (`%Y-%m-%d %H:%M:%S`) when present. Returns (series, did_normalize).
    """
    if series is None or len(series) == 0 or not _is_eligible_date_column(col_name):
        return series, False

    if pd.api.types.is_datetime64_any_dtype(series) or pd.api.types.is_bool_dtype(series):
        return series, False

    # Case A: Numeric Excel serial dates (e.g. 45413 -> 2024-05-01)
    if pd.api.types.is_numeric_dtype(series):
        s_num = pd.to_numeric(series, errors='coerce')
        valid_num = s_num.dropna()
        if len(valid_num) == 0:
            return series, False
        serial_mask = valid_num.between(25000, 75000)
        if float(serial_mask.mean()) < 0.80:
            return series, False

        full_mask = s_num.between(25000, 75000)
        dt_ser = pd.to_datetime(s_num.where(full_mask), unit='D', origin='1899-12-30', errors='coerce')
        valid_dt = dt_ser.dropna()
        if len(valid_dt) == 0:
            return series, False

        has_time = bool(((valid_dt.dt.hour != 0) | (valid_dt.dt.minute != 0) | (valid_dt.dt.second != 0)).any())
        fmt = '%Y-%m-%d %H:%M:%S' if has_time else '%Y-%m-%d'
        out = pd.Series(np.nan, index=series.index, dtype=object)
        out.loc[valid_dt.index] = valid_dt.dt.strftime(fmt)
        return out, True

    # Case B: String/Object date columns (Mixed ISO + slash/dash + string Excel serials)
    if not (pd.api.types.is_object_dtype(series) or pd.api.types.is_string_dtype(series)):
        return series, False

    s_str = series.dropna().astype(str).str.strip()
    s_str = s_str[s_str != ""]
    if s_str.empty:
        return series, False

    iso_mask = s_str.str.match(r'^(?:19|20)\d{2}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$', na=False)
    non_iso_mask = s_str.str.match(
        r'^\d{1,2}[/-]\d{1,2}[/-](?:(?:19|20)\d{2}|\d{2})(?:\s+\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?)?$',
        na=False,
    )
    serial_str_mask = s_str.str.match(r'^[2-7]\d{4}(?:\.0+)?$', na=False)

    if float((iso_mask | non_iso_mask | serial_str_mask).mean()) < 0.80:
        return series, False
    if not (bool(non_iso_mask.any()) or bool(serial_str_mask.any())):
        return series, False

    out = series.astype(object).copy()
    changed = False

    if bool(serial_str_mask.any()):
        s_ser_num = pd.to_numeric(s_str.loc[serial_str_mask], errors='coerce')
        s_ser_num = s_ser_num[s_ser_num.between(25000, 75000)]
        if not s_ser_num.empty:
            dt_ser = pd.to_datetime(s_ser_num, unit='D', origin='1899-12-30', errors='coerce').dropna()
            if not dt_ser.empty:
                out.loc[dt_ser.index] = dt_ser.dt.strftime('%Y-%m-%d')
                changed = True

    if bool(non_iso_mask.any()):
        s_non_iso = s_str.loc[non_iso_mask]
        parts = s_non_iso.str.extract(r'^(\d{1,2})[/-](\d{1,2})[/-]')
        p1 = pd.to_numeric(parts[0], errors='coerce')
        p2 = pd.to_numeric(parts[1], errors='coerce')
        dmy_proof = int(((p1 > 12) & (p2 <= 12)).sum())
        mdy_proof = int(((p2 > 12) & (p1 <= 12)).sum())

        if mdy_proof > dmy_proof:
            s_dt = pd.to_datetime(s_non_iso, dayfirst=False, format='mixed', errors='coerce')
        elif dmy_proof > mdy_proof:
            s_dt = pd.to_datetime(s_non_iso, dayfirst=True, format='mixed', errors='coerce')
        else:
            dt_dmy = pd.to_datetime(s_non_iso, dayfirst=True, format='mixed', errors='coerce')
            dt_mdy = pd.to_datetime(s_non_iso, dayfirst=False, format='mixed', errors='coerce')
            if dt_dmy.notna().mean() > dt_mdy.notna().mean():
                s_dt = dt_dmy
            elif dt_mdy.notna().mean() > dt_dmy.notna().mean():
                s_dt = dt_mdy
            elif dt_dmy.notna().any() and dt_mdy.notna().any():
                span_dmy = (dt_dmy.max() - dt_dmy.min()).days
                span_mdy = (dt_mdy.max() - dt_mdy.min()).days
                s_dt = dt_dmy if span_dmy <= span_mdy else dt_mdy
            else:
                s_dt = dt_dmy

        if float(s_dt.notna().mean()) >= 0.80:
            has_time = bool(((s_dt.dt.hour != 0) | (s_dt.dt.minute != 0) | (s_dt.dt.second != 0)).any())
            valid_dt = s_dt.dropna()
            out.loc[valid_dt.index] = valid_dt.dt.strftime('%Y-%m-%d %H:%M:%S' if has_time else '%Y-%m-%d')
            changed = True

    return out, changed

def normalize_date_series(series: pd.Series, col_name: str = "date") -> Tuple[pd.Series, pd.DataFrame]:
    """
    Standardizes a mixed date series into clean datetime and ISO string.
    Generates rich calendar dimension features (year, month, quarter, day_of_week).
    """
    s = series.copy()
    
    s_numeric = pd.to_numeric(s, errors='coerce')
    # Valid Excel serial mask: numbers between 25000 and 75000 (roughly 1968 to 2105)
    serial_mask = s_numeric.between(25000, 75000)
    
    parsed_dt = pd.Series(pd.NaT, index=s.index, dtype='datetime64[ns]')
    
    # Ensure serial dates are parsed only if column exhibits temporal intent or has significant serial density
    has_date_intent = any(k in col_name.lower() for k in ['date', 'time', 'dt', 'day', 'birth', 'created', 'updated', 'stamp', 'period'])
    serial_density = serial_mask.sum() / max(len(s.dropna()), 1)
    is_valid_serial = has_date_intent or (serial_density >= 0.30)
    
    # 1. Parse Excel serial numbers
    if is_valid_serial and serial_mask.any():
        parsed_dt.loc[serial_mask] = pd.to_datetime(
            s_numeric[serial_mask], unit='D', origin='1899-12-30', errors='coerce'
        )
        
    # 2. Parse text/string dates
    text_mask = ~serial_mask & s.notna()
    if text_mask.any():
        dayfirst = detect_dayfirst_orientation(s[text_mask])
        dt_parsed = pd.to_datetime(
            s[text_mask], dayfirst=dayfirst, errors='coerce', format='mixed', utc=True
        )
        parsed_dt.loc[text_mask] = dt_parsed.dt.tz_localize(None)

    clean_iso = parsed_dt.dt.strftime('%Y-%m-%d')
    
    # Calendar dimension features
    calendar_df = pd.DataFrame({
        f"{col_name}_iso": clean_iso,
        f"{col_name}_year": parsed_dt.dt.year,
        f"{col_name}_month": parsed_dt.dt.month,
        f"{col_name}_quarter": parsed_dt.dt.quarter,
        f"{col_name}_dayofweek": parsed_dt.dt.day_name()
    })
    
    return clean_iso, calendar_df

if __name__ == "__main__":
    # Test 1: Indian/UK DD/MM/YYYY with day > 12 (e.g. 15/02/2024 and 02/05/2024)
    uk_dates = pd.Series(["15/02/2024", "02/05/2024", "28/11/2024"])
    print("[*] Testing UK/India DD/MM/YYYY detection...")
    iso, cal = normalize_date_series(uk_dates, "order_date")
    print(iso.tolist()) # Should parse 02/05 as May 2, NOT Feb 5
    
    # Test 2: Excel serial dates (e.g. 45413 = 2024-05-01)
    excel_dates = pd.Series([45413, 45414, 45415])
    print("\n[*] Testing Excel Serial Date unmasking...")
    iso_ex, _ = normalize_date_series(excel_dates, "excel_date")
    print(iso_ex.tolist())
