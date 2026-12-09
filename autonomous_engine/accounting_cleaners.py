"""
=============================================================================
LEAF ACCOUNTING CLEANERS (ZERO INTERNAL PACKAGE DEPENDENCIES)
=============================================================================
Provides shared, zero-cycle primitives for cleaning Indian/global accounting
strings and stripping Tally/Marg/SAP summary footer rows across Excel, CSV,
and PDF ingestion modules.

Never imports any other `autonomous_engine` module so circular dependencies
between `robust_excel_scanner.py`, `tally_pdf_ingestion.py`, and
`excel_multisheet_cleaner.py` are structurally impossible.
=============================================================================
"""

from __future__ import annotations

import re
import numpy as np
import pandas as pd


def clean_accounting_series(s: pd.Series) -> pd.Series:
    """
    Cleans accounting-formatted strings into standard floats:
    - Indian numbering with commas: '12,34,567.50' -> 1234567.50
    - Parentheses for negatives: '(1,250.00)' -> -1250.00
    - Debit/Credit suffixes: '5,000.00 Dr' -> 5000.00, '5,000.00 Cr' -> -5000.00
    - Currency symbols: '₹ 45,000.00' / '£1,200.00' / '$500'
    """
    if pd.api.types.is_numeric_dtype(s):
        return s

    if not pd.api.types.is_object_dtype(s) and not pd.api.types.is_string_dtype(s):
        return s

    def _convert_val(val):
        if pd.isna(val):
            return np.nan
        v_str = str(val).strip()
        if not v_str or v_str.lower() in ('nan', 'none', 'null', '-', '--'):
            return np.nan

        # Check debit / credit suffix
        is_cr = v_str.lower().endswith(' cr') or v_str.lower().endswith('cr')
        # Check parenthesized negative: (1,234.50)
        is_paren_neg = v_str.startswith('(') and v_str.endswith(')')

        # Detect European decimal-comma format (e.g. '1.250,50', '125,50 €', '€ 980,75')
        eu_match = re.match(
            r'^\s*\(?[+-]?\s*(?:€|EUR)?\s*(\d{1,3}(?:\.\d{3})+|\d+),(\d{1,2})\s*(?:€|EUR|dr|cr)?\)?\s*$',
            v_str,
            re.IGNORECASE,
        )
        if eu_match:
            int_part = eu_match.group(1).replace('.', '')
            dec_part = eu_match.group(2)
            cleaned = f"{int_part}.{dec_part}"
        else:
            # Remove outer parentheses (already tracked in is_paren_neg), global currency symbols, Indian Rs./- markers, ISO codes, commas, Dr/Cr
            cleaned = v_str.strip()
            if is_paren_neg:
                cleaned = cleaned[1:-1].strip()
            cleaned = re.sub(r'(?i)R\$', '', cleaned)
            cleaned = re.sub(r'/\-\s*$', '', cleaned)
            cleaned = re.sub(r'(?i)^\s*(?:rs\.?|inr|usd|eur|gbp|jpy|cny|rmb|cad|aud|sgd|chf|aed|sar|krw|brl|mxn|zar|hkd|nzd)\b\.?\s*', '', cleaned)
            cleaned = re.sub(r'[₹\$£€¥￥₩₽₺₪₫฿\s,]', '', cleaned)
            cleaned = re.sub(r'/\-$', '', cleaned)
            cleaned = re.sub(r'(?i)^(rs\.?|eur|usd|gbp|inr|jpy|cny|rmb|cad|aud|sgd|chf|aed|sar|krw|brl|mxn|zar|hkd|nzd)', '', cleaned)
            cleaned = re.sub(r'(?i)(dr|cr|rs\.?|eur|usd|gbp|inr|jpy|cny|rmb|cad|aud|sgd|chf|aed|sar|krw|brl|mxn|zar|hkd|nzd)$', '', cleaned).strip('()')

        try:
            num = float(cleaned)
            if is_cr or is_paren_neg:
                return -abs(num)
            return num
        except (ValueError, TypeError):
            return val

    # Test sample conversion rate to ensure we only convert if >=75% non-null values parse as numbers
    sample = s.dropna().head(50)
    if len(sample) == 0:
        return s

    converted_sample = [isinstance(_convert_val(x), (float, int)) and not isinstance(_convert_val(x), bool) for x in sample]
    if sum(converted_sample) / float(len(converted_sample)) >= 0.75:
        return pd.to_numeric(s.apply(_convert_val), errors="coerce")
    return s


def strip_accounting_summary_rows(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detects and removes summary/aggregate footer rows (Total, Grand Total, Closing Balance)
    common in Tally, Marg, SAP, and Indian accounting exports to avoid double-counting.
    """
    if len(df) == 0:
        return df

    explicit_summary_pattern = re.compile(
        r'^(?:grand\s*total|sub[\s-]*total|net\s*total|closing\s*balance|opening\s*balance|'
        r'balance\s*[cb]/f|total\s+(?:amount|value|sales|revenue|qty|quantity|sum|inr|usd|eur|gbp|payable|receivable|outstanding|due|balance|cost|price|count))\b',
        re.IGNORECASE,
    )
    standalone_total_pattern = re.compile(r'^total\s*:?\s*$', re.IGNORECASE)

    # Check bottom 10 rows without falsely dropping real entity names like "Total Energies" or "Total Logistics"
    rows_to_drop = []
    tail_len = min(10, len(df))
    tail_indices = df.index[-tail_len:]

    for idx in tail_indices:
        row_str_vals = [str(x).strip() for x in df.loc[idx] if pd.notna(x) and str(x).strip() != "" and str(x).strip().lower() not in ("nan", "none")]
        if not row_str_vals:
            rows_to_drop.append(idx)
            continue
        head_cells = row_str_vals[:4]
        if any(explicit_summary_pattern.match(v) or standalone_total_pattern.match(v) for v in head_cells):
            rows_to_drop.append(idx)

    if rows_to_drop:
        return df.drop(index=rows_to_drop).reset_index(drop=True)
    return df


__all__ = ["clean_accounting_series", "strip_accounting_summary_rows"]
