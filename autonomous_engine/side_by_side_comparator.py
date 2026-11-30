"""
=============================================================================
DATAX-RAY V8.0: SIDE-BY-SIDE COMPARATOR (PERIOD A vs B & BRANCH/SEGMENT A vs B)
=============================================================================
Lets founders & ops leads compare any two periods (e.g., Oct vs Nov, 2024 vs
2025) OR any two operational segments (e.g., BlueDart vs Delhivery, COD vs
Prepaid, City Hotel vs Resort Hotel) with exact physical metrics, deltas, and
two-proportion z-test statistical significance (zero fake wins on noise!).
=============================================================================
"""

from __future__ import annotations

import math
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    from .proactive_anomaly_radar import _detect_primary_date_series, _two_prop_z_test
    from .cashflow_udhaar_engine import _fmt_money_in
    from .target_resolver import (
        is_demographic_attribute,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
    )
    from .pii_scrubber import is_sensitive_column_name
except ImportError:
    from proactive_anomaly_radar import _detect_primary_date_series, _two_prop_z_test
    from cashflow_udhaar_engine import _fmt_money_in
    try:
        from target_resolver import (
            is_demographic_attribute,
            is_index_artifact,
            is_pseudo_numeric_identifier,
            is_synthetic_column,
        )
    except ImportError:
        def is_demographic_attribute(c): return False
        def is_index_artifact(c, s=None): return False
        def is_pseudo_numeric_identifier(c, s=None): return False
        def is_synthetic_column(c, bp=None): return False
    try:
        from pii_scrubber import is_sensitive_column_name
    except ImportError:
        def is_sensitive_column_name(c): return False


def _resolve_binary_and_cost(
    df: pd.DataFrame,
    canonical_target: Optional[Dict[str, Any]],
    is_financial: bool,
) -> Tuple[pd.Series, Optional[pd.Series], bool]:
    ct = canonical_target or {}
    n = len(df)
    s_bin: Optional[pd.Series] = None
    if isinstance(ct, dict) and ct.get("binary_target") is not None and len(ct["binary_target"]) == n:
        s_bin = pd.to_numeric(pd.Series(ct["binary_target"], index=df.index), errors="coerce").fillna(0).astype(int)
    elif "_is_target_event" in df.columns:
        s_bin = pd.to_numeric(df["_is_target_event"], errors="coerce").fillna(0).astype(int)
    elif isinstance(ct, dict) and ct.get("target_col") and ct["target_col"] in df.columns:
        raw_t = pd.to_numeric(df[ct["target_col"]], errors="coerce")
        if set(raw_t.dropna().unique().tolist()).issubset({0, 1, 0.0, 1.0}):
            s_bin = raw_t.fillna(0).astype(int)
    if s_bin is None:
        s_bin = pd.Series(0, index=df.index, dtype=int)

    cost_col = ct.get("cost_col") if isinstance(ct, dict) else None
    phys_fin = bool(is_financial and cost_col and cost_col in df.columns)
    s_cost = pd.to_numeric(df[cost_col], errors="coerce").fillna(0.0).clip(lower=0.0) if phys_fin else None
    return s_bin, s_cost, phys_fin


def _build_period_labels(dt_series: pd.Series) -> Tuple[str, pd.Series]:
    valid = dt_series.dropna()
    if len(valid) < 10:
        return "none", pd.Series("", index=dt_series.index)
    span_days = int((valid.max() - valid.min()).days)
    if span_days >= 120:
        return "month", dt_series.dt.strftime("%Y-%m").fillna("")
    if span_days >= 28:
        iso = dt_series.dt.isocalendar()
        lbl = iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2)
        return "week", lbl.where(dt_series.notna(), "")
    return "day", dt_series.dt.strftime("%Y-%m-%d").fillna("")


def list_compare_options(
    df: pd.DataFrame,
    canonical_target: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Lists available Time Periods and clean Operational Dimensions/Segments for 1-click A-vs-B comparison."""
    if df is None or df.empty:
        return {"has_periods": False, "periods": [], "dimensions": []}

    ct = canonical_target or {}
    skip = {ct.get("target_col"), ct.get("cost_col"), "_is_target_event"}

    date_col, dt_s = _detect_primary_date_series(df)
    periods: List[str] = []
    granularity = "none"
    if date_col and dt_s is not None and dt_s.notna().sum() >= 20:
        granularity, p_s = _build_period_labels(dt_s)
        vc = p_s[p_s != ""].value_counts()
        periods = sorted([str(k) for k, cnt in vc.items() if int(cnt) >= 10])

    dimensions: List[Dict[str, Any]] = []
    for col in df.columns:
        if col in skip or col == date_col:
            continue
        low = str(col).lower().strip()
        if any(tok in low for tok in ("date", "time", "id", "uuid", "phone", "email", "name")):
            continue
        if is_sensitive_column_name(col) or is_demographic_attribute(col) or is_synthetic_column(col):
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            continue
        nunq = int(df[col].nunique(dropna=True))
        if 2 <= nunq <= 25 and not is_index_artifact(col, df[col]) and not is_pseudo_numeric_identifier(col, df[col]):
            vc = df[col].dropna().astype(str).value_counts()
            top_vals = [str(k) for k, cnt in vc.items() if int(cnt) >= 10][:15]
            if len(top_vals) >= 2:
                dimensions.append({
                    "column": col,
                    "label": re.sub(r"[_]+", " ", col).strip().title(),
                    "values": top_vals,
                })
        if len(dimensions) >= 8:
            break

    default_period_pair = [periods[-2], periods[-1]] if len(periods) >= 2 else []
    default_segment = (
        {"column": dimensions[0]["column"], "a": dimensions[0]["values"][0], "b": dimensions[0]["values"][1]}
        if dimensions else None
    )

    return {
        "has_periods": len(periods) >= 2,
        "date_column": date_col,
        "period_granularity": granularity,
        "periods": periods[-24:],
        "default_period_pair": default_period_pair,
        "dimensions": dimensions,
        "default_segment": default_segment,
    }


def run_side_by_side_comparison(
    df: pd.DataFrame,
    *,
    mode: str = "segment",
    dimension: Optional[str] = None,
    value_a: str = "",
    value_b: str = "",
    canonical_target: Optional[Dict[str, Any]] = None,
    currency_symbol: str = "₹",
    is_financial: bool = True,
) -> Dict[str, Any]:
    """
    Executes instant vectorized Side-by-Side A-vs-B comparison with exact
    volume, adverse rate, exposure, avg ticket, deltas, and pooled z-test p-value.
    """
    t0 = time.perf_counter()
    if df is None or df.empty:
        raise ValueError("Dataset is empty.")

    s_bin, s_cost, phys_fin = _resolve_binary_and_cost(df, canonical_target, is_financial)
    sym = currency_symbol if phys_fin else ""

    eff_mode = str(mode or "segment").strip().lower()
    if eff_mode == "period":
        date_col, dt_s = _detect_primary_date_series(df)
        if not date_col or dt_s is None:
            raise ValueError("No valid date column available for period comparison.")
        _, p_series = _build_period_labels(dt_s)
        mask_a = p_series == str(value_a)
        mask_b = p_series == str(value_b)
        dim_label = f"Period ({date_col})"
    else:
        if not dimension or dimension not in df.columns:
            raise ValueError(f"Dimension '{dimension}' not found in dataset.")
        col_str = df[dimension].fillna("Unknown").astype(str)
        mask_a = col_str == str(value_a)
        mask_b = col_str == str(value_b)
        dim_label = re.sub(r"[_]+", " ", dimension).strip().title()

    def _slice_stats(mask: pd.Series, label: str) -> Dict[str, Any]:
        n = int(mask.sum())
        k = int(s_bin[mask].sum()) if n > 0 else 0
        rate = (k / n * 100.0) if n > 0 else 0.0
        rel = 100.0 - rate
        tot_v = float(s_cost[mask].sum()) if (phys_fin and s_cost is not None and n > 0) else 0.0
        drag_v = float(s_cost[mask & (s_bin == 1)].sum()) if (phys_fin and s_cost is not None and n > 0) else 0.0
        avg_v = (tot_v / n) if (phys_fin and n > 0) else 0.0
        return {
            "label": label,
            "records": n,
            "adverse_events": k,
            "adverse_rate_pct": round(rate, 2),
            "reliability_pct": round(rel, 2),
            "total_volume": round(tot_v, 2) if phys_fin else 0.0,
            "formatted_volume": _fmt_money_in(tot_v, sym) if phys_fin else f"{n:,} rows",
            "at_risk_drag": round(drag_v, 2) if phys_fin else 0.0,
            "formatted_drag": _fmt_money_in(drag_v, sym) if phys_fin else f"{k:,} cases",
            "avg_ticket": round(avg_v, 2) if phys_fin else 0.0,
            "formatted_avg_ticket": _fmt_money_in(avg_v, sym) if phys_fin else "—",
        }

    stats_a = _slice_stats(mask_a, str(value_a))
    stats_b = _slice_stats(mask_b, str(value_b))
    if stats_a["records"] == 0 or stats_b["records"] == 0:
        raise ValueError(f"Both sides must have at least 1 matching row (got {stats_a['records']} vs {stats_b['records']}).")

    z_stat, p_val = _two_prop_z_test(
        stats_b["adverse_events"], stats_b["records"],
        stats_a["adverse_events"], stats_a["records"],
    )
    rate_delta_pp = round(stats_b["adverse_rate_pct"] - stats_a["adverse_rate_pct"], 2)
    vol_delta_pct = round(((stats_b["records"] - stats_a["records"]) / max(stats_a["records"], 1)) * 100.0, 1)
    drag_delta = round(stats_b["at_risk_drag"] - stats_a["at_risk_drag"], 2) if phys_fin else 0.0
    is_significant = bool(p_val < 0.05 and abs(rate_delta_pp) >= 1.0)

    if is_significant and rate_delta_pp < 0:
        winner = str(value_b)
        verdict_code = "B_BETTER"
        verdict_en = (
            f"Statistically proven: '{value_b}' outperforms '{value_a}' with {abs(rate_delta_pp):.1f} pp lower problem rate "
            f"({stats_b['adverse_rate_pct']:.1f}% vs {stats_a['adverse_rate_pct']:.1f}%, p={p_val:.4f})."
        )
        verdict_hi = (
            f"सांख्यिकीय रूप से सिद्ध: '{value_b}', '{value_a}' से {abs(rate_delta_pp):.1f} pp बेहतर है "
            f"(समस्या दर {stats_b['adverse_rate_pct']:.1f}% बनाम {stats_a['adverse_rate_pct']:.1f}%, p={p_val:.4f})।"
        )
    elif is_significant and rate_delta_pp > 0:
        winner = str(value_a)
        verdict_code = "A_BETTER"
        verdict_en = (
            f"Statistically proven: '{value_a}' outperforms '{value_b}' — '{value_b}' has +{rate_delta_pp:.1f} pp higher problem rate "
            f"({stats_b['adverse_rate_pct']:.1f}% vs {stats_a['adverse_rate_pct']:.1f}%, p={p_val:.4f})."
        )
        verdict_hi = (
            f"सांख्यिकीय रूप से सिद्ध: '{value_a}' बेहतर है — '{value_b}' में समस्या दर +{rate_delta_pp:.1f} pp ज़्यादा है "
            f"({stats_b['adverse_rate_pct']:.1f}% बनाम {stats_a['adverse_rate_pct']:.1f}%, p={p_val:.4f})।"
        )
    else:
        winner = "TIE"
        verdict_code = "NO_SIGNIFICANT_DIFF"
        verdict_en = (
            f"No statistically meaningful difference between '{value_a}' ({stats_a['adverse_rate_pct']:.1f}%) and "
            f"'{value_b}' ({stats_b['adverse_rate_pct']:.1f}%, p={p_val:.3f}) — observed gap is normal noise."
        )
        verdict_hi = (
            f"'{value_a}' ({stats_a['adverse_rate_pct']:.1f}%) और '{value_b}' ({stats_b['adverse_rate_pct']:.1f}%) के बीच "
            f"कोई बड़ा असली अंतर नहीं है (p={p_val:.3f}) — यह सामान्य उतार-चढ़ाव है।"
        )

    rows = [
        {
            "metric_en": "Total Records / Orders",
            "metric_hi": "कुल ऑर्डर / रिकॉर्ड",
            "val_a": f"{stats_a['records']:,}",
            "val_b": f"{stats_b['records']:,}",
            "delta": f"{'+' if vol_delta_pct > 0 else ''}{vol_delta_pct:.1f}%",
            "tone": "neutral",
        },
        {
            "metric_en": "Problem / Failure Rate",
            "metric_hi": "समस्या दर (%)",
            "val_a": f"{stats_a['adverse_rate_pct']:.2f}%",
            "val_b": f"{stats_b['adverse_rate_pct']:.2f}%",
            "delta": f"{'+' if rate_delta_pp > 0 else ''}{rate_delta_pp:.2f} pp",
            "tone": "good" if (is_significant and rate_delta_pp < 0) else ("danger" if (is_significant and rate_delta_pp > 0) else "neutral"),
        },
        {
            "metric_en": "Smooth / Healthy Rate",
            "metric_hi": "सुचारू / सुरक्षित दर",
            "val_a": f"{stats_a['reliability_pct']:.2f}%",
            "val_b": f"{stats_b['reliability_pct']:.2f}%",
            "delta": f"{'+' if -rate_delta_pp > 0 else ''}{-rate_delta_pp:.2f} pp",
            "tone": "good" if (is_significant and rate_delta_pp < 0) else ("danger" if (is_significant and rate_delta_pp > 0) else "neutral"),
        },
    ]
    if phys_fin:
        rev_delta_pct = round(((stats_b["total_volume"] - stats_a["total_volume"]) / max(stats_a["total_volume"], 1e-9)) * 100.0, 1)
        rows.extend([
            {
                "metric_en": "Total Value / Sales",
                "metric_hi": "कुल बिक्री / रकम",
                "val_a": stats_a["formatted_volume"],
                "val_b": stats_b["formatted_volume"],
                "delta": f"{'+' if rev_delta_pct > 0 else ''}{rev_delta_pct:.1f}%",
                "tone": "good" if rev_delta_pct >= 5 else ("warn" if rev_delta_pct <= -5 else "neutral"),
            },
            {
                "metric_en": "Money at Risk (Drag)",
                "metric_hi": "खतरे में पैसा",
                "val_a": stats_a["formatted_drag"],
                "val_b": stats_b["formatted_drag"],
                "delta": f"{'+' if drag_delta > 0 else '-'}{_fmt_money_in(abs(drag_delta), sym)}",
                "tone": "danger" if drag_delta > 0 else "good",
            },
            {
                "metric_en": "Average Value / Ticket",
                "metric_hi": "औसत बिल / टिकट",
                "val_a": stats_a["formatted_avg_ticket"],
                "val_b": stats_b["formatted_avg_ticket"],
                "delta": f"{'+' if (stats_b['avg_ticket'] - stats_a['avg_ticket']) >= 0 else '-'}{_fmt_money_in(abs(stats_b['avg_ticket'] - stats_a['avg_ticket']), sym)}",
                "tone": "neutral",
            },
        ])

    return {
        "version": "8.0",
        "mode": eff_mode,
        "dimension_label": dim_label,
        "is_financial": phys_fin,
        "currency_symbol": sym,
        "side_a": stats_a,
        "side_b": stats_b,
        "deltas": {
            "rate_delta_pp": rate_delta_pp,
            "volume_delta_pct": vol_delta_pct,
            "drag_delta": drag_delta,
            "z_stat": round(z_stat, 3),
            "p_value": round(p_val, 6),
            "is_statistically_significant": is_significant,
        },
        "winner": winner,
        "verdict_code": verdict_code,
        "verdict_en": verdict_en,
        "verdict_hi": verdict_hi,
        "comparison_rows": rows,
        "runtime_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


__all__ = ["list_compare_options", "run_side_by_side_comparison"]
