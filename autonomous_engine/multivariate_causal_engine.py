"""
=============================================================================
LAYER 3: MULTIVARIATE CAUSAL ENGINE & DOMAIN FEATURE SYNTHESIS (DataX-Ray V9.0)
=============================================================================
Elevates the engine from 1D univariate slicing to Principal Data Scientist depth:
  1. Automatic zero-leakage domain feature synthesis (Time -> time_of_day_wave,
     Origin/Dest -> route_pair & origin_hub_traffic_tier)
  2. Joint Multivariate Regularized Logistic Model controlling for ALL
     top dimensions & numeric drivers simultaneously -> Adjusted Odds Ratios
     vs Unadjusted Risk (separates TRUE independent drivers from proxy mirrors)
  3. Big-Data Effect Size Metrics (Cramér's V + Practical Significance Tiering)
     so p=0.0000 trivial effects are NEVER mislabeled as "random variation"
  4. Capacity-Aware Precision@K Triage Frontier (Top 5% / 10% / 20% focus queues)
  5. Connected Causal Chain Builder (Driver -> Mechanism -> Hotspot -> Outcome)
=============================================================================
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

try:
    from .column_semantic_profiler import (
        detect_time_encoding,
        format_semantic_value,
        is_controllable_for_advice,
        is_identifier_column,
        is_immutable_or_geo_column,
    )
except ImportError:
    from column_semantic_profiler import (
        detect_time_encoding,
        format_semantic_value,
        is_controllable_for_advice,
        is_identifier_column,
        is_immutable_or_geo_column,
    )


def synthesize_domain_features(
    df: pd.DataFrame,
    target_col: Optional[str] = None,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """
    Safely synthesizes high-signal, interpretable domain features without
    mutating row count or introducing target leakage.
    """
    out = df
    added_meta: List[Dict[str, Any]] = []
    copied = False

    def _ensure_copy() -> None:
        nonlocal out, copied
        if not copied:
            out = df.copy()
            copied = True

    cols = list(df.columns)
    col_low_map = {c.lower().strip(): c for c in cols}

    # 1. Decode minutes-after-midnight clock columns (e.g. Airlines `Time` 0..1439)
    for c in cols:
        if c == target_col:
            continue
        enc = detect_time_encoding(c, df[c])
        if enc == "minutes_since_midnight" and "time_of_day_wave" not in df.columns:
            _ensure_copy()
            s_min = pd.to_numeric(out[c], errors="coerce")
            hr = (s_min // 60).clip(0, 23)
            out["departure_hour"] = hr
            bins = [-1, 5, 10, 15, 20, 24]
            labels = [
                "Early Morning (00:00–06:00)",
                "Morning Wave (06:00–11:00)",
                "Midday (11:00–16:00)",
                "Evening Peak (16:00–21:00)",
                "Late Night (21:00–24:00)",
            ]
            out["time_of_day_wave"] = pd.cut(hr, bins=bins, labels=labels).astype(object)
            added_meta.append({
                "feature": "time_of_day_wave",
                "source": c,
                "reason": "Decoded minutes-after-midnight schedule into operational time-of-day waves",
            })
            break

    # 2. Origin-Destination Route Pair & Hub Traffic Congestion Tier
    orig_col = next((col_low_map[k] for k in ("airportfrom", "origin", "origin_hub", "pickup_borough") if k in col_low_map), None)
    dest_col = next((col_low_map[k] for k in ("airportto", "dest", "destination", "destination_hub", "dropoff_borough") if k in col_low_map), None)
    if orig_col and dest_col and orig_col != target_col and dest_col != target_col:
        if "route_pair" not in out.columns:
            _ensure_copy()
            out["route_pair"] = (
                out[orig_col].astype(str).str.strip() + " → " + out[dest_col].astype(str).str.strip()
            )
            added_meta.append({
                "feature": "route_pair",
                "source": f"{orig_col} + {dest_col}",
                "reason": "Synthesized origin-to-destination corridor to detect congested point-to-point routes",
            })
        if "origin_hub_traffic_tier" not in out.columns and len(out) >= 200:
            _ensure_copy()
            vc = out[orig_col].value_counts()
            if len(vc) >= 6:
                q75 = float(vc.quantile(0.75))
                q40 = float(vc.quantile(0.40))
                freq_s = out[orig_col].map(vc)
                out["origin_hub_traffic_tier"] = np.where(
                    freq_s >= q75,
                    "Major High-Traffic Hub",
                    np.where(freq_s >= q40, "Mid-Volume Hub", "Regional / Spoke Node"),
                )
                added_meta.append({
                    "feature": "origin_hub_traffic_tier",
                    "source": orig_col,
                    "reason": "Quantifies origin hub traffic congestion tier from flight/shipment density",
                })

    return out, added_meta


def _sanitize_segment_label(raw: Any, max_len: int = 80) -> str:
    """Zero-Trust sanitizer for untrusted CSV cell labels (blocks XSS, HTML tags & prompt injection)."""
    s = str(raw if raw is not None else "Unknown").strip()
    s = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?[^.;\n]*", "[REDACTED_INJECTION]", s)
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", s).strip()
    if len(s) > max_len:
        s = s[:max_len].rstrip() + "..."
    return s or "Unknown"


def compute_cramers_v(df: pd.DataFrame, dim_col: str, binary_target: pd.Series) -> Tuple[float, float]:
    """Computes (cramers_v, chi2_p) safely for a categorical dimension vs binary target."""
    try:
        ct = pd.crosstab(df[dim_col].fillna("Unknown").astype(str), binary_target.astype(int))
        if ct.shape[0] < 2 or ct.shape[1] < 2:
            return 0.0, 1.0
        chi2, p_val, _, _ = scipy_stats.chi2_contingency(ct.values)
        n = float(ct.values.sum())
        k = min(ct.shape[0] - 1, ct.shape[1] - 1)
        v = math.sqrt(max(0.0, float(chi2)) / max(n * max(k, 1), 1.0))
        return round(v, 4), float(p_val)
    except Exception:
        return 0.0, 1.0


def run_multivariate_causal_analysis(
    df: pd.DataFrame,
    binary_target: pd.Series,
    candidate_dims: Sequence[str],
    candidate_nums: Optional[Sequence[str]] = None,
    cost_col: Optional[str] = None,
    max_sample: int = 80000,
    target_polarity: str = "ADVERSE_FAILURE",
    target_col: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Runs a joint regularized multivariate logistic regression controlling for
    all top controllable dimensions + continuous drivers simultaneously.

    Returns:
      - independent_drivers: ranked list of segments with Unadjusted Rate/Lift
        vs Multivariate Adjusted Odds Ratio & Confounder Verdict
      - effect_sizes: Cramér's V and big-data practical significance tiering
      - capacity_triage_curve: Precision@K / Recall@K / Lift for Top 5%, 10%, 20%
      - causal_chain: connected system-level narrative linking primary independent
        driver -> operational mechanism -> compounding hotspot
    """
    n_total = len(df)
    if n_total < 50:
        return {
            "status": "INSUFFICIENT_ROWS",
            "independent_drivers": [],
            "confounded_proxies": [],
            "effect_sizes": {},
            "capacity_triage_curve": [],
            "causal_chain": None,
        }

    y_all = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int)
    if len(y_all) == len(df) and not y_all.index.equals(df.index):
        y_all = pd.Series(y_all.values, index=df.index)
    base_rate = float(y_all.mean())
    if base_rate <= 0.001 or base_rate >= 0.999:
        return {
            "status": "DEGENERATE_TARGET",
            "independent_drivers": [],
            "confounded_proxies": [],
            "effect_sizes": {},
            "capacity_triage_curve": [],
            "causal_chain": None,
        }

    # Filter to controllable, clean, non-constant, non-leakage dimensions (<55% NULL)
    try:
        try:
            from .target_resolver import is_deterministic_target_leakage as _mv_is_leak
        except ImportError:
            from target_resolver import is_deterministic_target_leakage as _mv_is_leak
    except Exception:
        _mv_is_leak = lambda *a, **kw: False

    # Step 1: Identify low-cardinality discrete non-currency integer columns (e.g. NumOfProducts={1,2,3,4}, StockOptionLevel)
    # Promoting them to categorical factors catches U-shaped / J-shaped non-linear cliffs!
    expanded_dims: List[str] = list(candidate_dims)
    promoted_discrete_cols: set = set()
    _currency_hints = ("price", "cost", "amount", "salary", "income", "charge", "sales", "revenue", "adr", "fare", "balance", "profit")
    for col in df.columns:
        if col in expanded_dims or str(col).startswith("_"):
            continue
        if is_identifier_column(col, df[col]) or is_immutable_or_geo_column(col):
            continue
        if any(h in col.lower() for h in _currency_hints):
            continue
        if pd.api.types.is_numeric_dtype(df[col]) and not pd.api.types.is_bool_dtype(df[col]):
            s_nonnull = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(s_nonnull) < 50:
                continue
            nunq = int(s_nonnull.nunique())
            if 2 <= nunq <= 8:
                # Confirm values are genuinely integer-valued discrete levels (e.g. 1, 2, 3, 4)
                if bool(np.all(np.isclose(s_nonnull.values, np.round(s_nonnull.values), atol=1e-6))):
                    # Strictly exclude target column / target mirrors (|corr| >= 0.85)
                    try:
                        _al = pd.to_numeric(df[col], errors="coerce").fillna(0.0).values
                        if float(np.std(_al)) > 1e-6:
                            _rc = abs(float(np.corrcoef(_al, y_all.values)[0, 1]))
                            if math.isfinite(_rc) and _rc >= 0.85:
                                continue
                    except Exception:
                        pass
                    if not _mv_is_leak(col, df[col], y_all, target_col):
                        expanded_dims.append(col)
                        promoted_discrete_cols.add(col)

    clean_dims: List[str] = []
    effect_sizes: Dict[str, Dict[str, Any]] = {}
    total_pos_all = max(int(y_all.sum()), 1)
    # Post-event sibling status shield: block tautological status mirrors (e.g. Courier Status vs Status, reservation_status)
    _post_event_status_tokens = (
        "courier_status", "shipping_status", "delivery_status", "order_status",
        "reservation_status", "fulfillment_status", "shipment_status", "dispatch_status",
    )
    for d in expanded_dims:
        if d not in df.columns:
            continue
        _d_norm = re.sub(r"[^a-z0-9]+", "_", str(d).lower()).strip("_")
        if _d_norm == "status" or any(st in _d_norm for st in _post_event_status_tokens):
            continue
        # Exclude raw calendar date strings from categorical causal drivers (handled by Temporal Engine)
        if _d_norm in ("date", "order_date", "invoice_date", "ship_date", "timestamp", "datetime") or _d_norm.endswith("_date"):
            continue
        if is_identifier_column(d, df[d]) or is_immutable_or_geo_column(d):
            continue
        if float(df[d].isna().mean()) > 0.55:
            continue
        if _mv_is_leak(d, df[d], y_all, target_col):
            continue
        # Block zero-quantity post-cancellation artifact (e.g. Qty==0 on cancelled Amazon orders)
        if _d_norm in ("qty", "quantity", "shipped_qty", "delivered_qty"):
            try:
                _s_q = pd.to_numeric(df[d], errors="coerce")
                _z_m = (_s_q <= 0)
                if int(_z_m.sum()) >= 20 and float(y_all[_z_m].mean()) >= 0.85:
                    continue
            except Exception:
                pass
        # Guard against post-event status columns ONLY when >=98% buckets explain >=60% of ALL positives
        # (blocks reservation_status='Canceled' while preserving genuine rare cliffs like NumOfProducts=4!)
        try:
            _g_chk = y_all.groupby(df[d].fillna("Unknown").astype(str)).agg(["count", "mean", "sum"])
            _near_det = _g_chk[(_g_chk["count"] >= 20) & (_g_chk["mean"] >= 0.98)]
            if len(_near_det) > 0 and (float(_near_det["sum"].sum()) / float(total_pos_all)) >= 0.60:
                continue
        except Exception:
            pass
        nunq = int(df[d].nunique(dropna=True))
        if nunq < 2:
            continue
        cv, p_val = compute_cramers_v(df, d, y_all)
        effect_sizes[d] = {
            "cramers_v": cv,
            "chi2_p": p_val,
            "is_promoted_discrete": d in promoted_discrete_cols,
            "effect_tier": (
                "UNIFORM_NOISE" if p_val >= 0.05
                else ("LOW_PRACTICAL_LEVERAGE" if cv < 0.03 else ("MODERATE_SIGNAL" if cv < 0.10 else "STRONG_DRIVER"))
            ),
        }
        # Prioritize dimensions with meaningful signal & manageable cardinality
        if nunq <= 400:
            clean_dims.append(d)

    # Sort dims by Cramér's V descending and take up to top 8 distinct dimensions
    # Deduplicate 1:1 mirrors before fitting multivariate model so collinearity doesn't split coefficients!
    clean_dims.sort(key=lambda c: effect_sizes.get(c, {}).get("cramers_v", 0.0), reverse=True)
    model_dims: List[str] = []
    seen_top_masks: List[Tuple[str, pd.Series]] = []
    sample_idx = np.random.RandomState(42).choice(n_total, size=min(n_total, max_sample), replace=False)
    df_samp = df.iloc[sample_idx].copy()
    y_samp = y_all.iloc[sample_idx].values

    for d in clean_dims:
        if len(model_dims) >= 8:
            break
        s_str = df_samp[d].fillna("Unknown").astype(str)
        top_val = s_str.value_counts().index[0]
        top_mask = (s_str == top_val)
        is_mirror = False
        for _, prev_mask in seen_top_masks:
            inter = int((top_mask & prev_mask).sum())
            union = int((top_mask | prev_mask).sum())
            if union > 0 and (inter / union) >= 0.95:
                is_mirror = True
                break
        if not is_mirror:
            model_dims.append(d)
            seen_top_masks.append((d, top_mask))

    # Select clean continuous drivers (excluding promoted discrete factors & post-event qty==0 artifacts!)
    num_scored: List[Tuple[float, str]] = []
    for nc in (candidate_nums or []):
        if nc in df_samp.columns and nc not in model_dims and nc not in promoted_discrete_cols and pd.api.types.is_numeric_dtype(df_samp[nc]):
            if not is_identifier_column(nc, df_samp[nc]) and not is_immutable_or_geo_column(nc):
                if float(df_samp[nc].isna().mean()) <= 0.40 and df_samp[nc].nunique(dropna=True) >= 4:
                    _nc_norm = re.sub(r"[^a-z0-9]+", "_", str(nc).lower()).strip("_")
                    if _nc_norm in ("qty", "quantity", "shipped_qty", "delivered_qty"):
                        try:
                            _sq = pd.to_numeric(df_samp[nc], errors="coerce").values
                            _zm = (~np.isnan(_sq)) & (_sq <= 0)
                            if int(_zm.sum()) >= 15 and float(y_samp[_zm].mean()) >= 0.80:
                                continue
                        except Exception:
                            pass
                    if not _mv_is_leak(nc, df_samp[nc], pd.Series(y_samp, index=df_samp.index), target_col):
                        try:
                            _sv = pd.to_numeric(df_samp[nc], errors="coerce")
                            _ok_m = _sv.notna().values
                            if _ok_m.sum() >= 30 and float(np.std(_sv.values[_ok_m])) > 1e-6:
                                _r = abs(float(np.corrcoef(_sv.values[_ok_m], y_samp[_ok_m])[0, 1]))
                                if math.isfinite(_r):
                                    num_scored.append((_r, nc))
                        except Exception:
                            num_scored.append((0.0, nc))
    num_scored.sort(key=lambda t: t[0], reverse=True)
    model_nums: List[str] = [nc for _, nc in num_scored[:6]]

    # Build sparse design matrix: top-K most frequent categories per dim (grouped 'OTHER' as reference)
    feature_cols: List[np.ndarray] = []
    feature_meta: List[Dict[str, Any]] = []
    for d in model_dims:
        s_str = df_samp[d].fillna("Unknown").astype(str)
        vc = s_str.value_counts()
        min_cnt = max(15, int(len(df_samp) * 0.003)) if d in promoted_discrete_cols else max(30, int(len(df_samp) * 0.005))
        top_cats = [cat for cat, cnt in vc.head(12).items() if cnt >= min_cnt]
        if len(top_cats) < 2:
            continue
        # Use overall median-rate category as implicit baseline (leave out lowest-risk or largest typical baseline)
        cat_rates = []
        for cat in top_cats:
            m = (s_str == cat).values
            cat_rates.append((cat, float(y_samp[m].mean()), int(m.sum())))
        # Pick reference category:
        # - For binary (2-value) dims, ALWAYS drop the LOWER-RISK level as reference so the higher-risk
        #   level is ALWAYS evaluated for Independent Driver vs Simpson's Paradox Confounded Proxy!
        # - For multi-category dims (>=3), pick closest to base_rate EXCLUDING the highest-risk level!
        if len(cat_rates) == 2:
            ref_cat = min(cat_rates, key=lambda x: x[1])[0]
        else:
            max_rate_cat = max(cat_rates, key=lambda x: x[1])[0]
            non_max = [x for x in cat_rates if x[0] != max_rate_cat] or cat_rates
            ref_cat = min(non_max, key=lambda x: abs(x[1] - base_rate))[0]
        for cat, crate, ccnt in cat_rates:
            if cat == ref_cat:
                continue
            m = (s_str == cat).values.astype(np.float32)
            rest_rate = float(y_samp[m == 0].mean()) if (m == 0).sum() > 0 else base_rate
            unadj_lift = round((crate * 100.0) / max(rest_rate * 100.0, 0.01), 2)
            feature_cols.append(m)
            feature_meta.append({
                "type": "categorical",
                "is_promoted_discrete": d in promoted_discrete_cols,
                "dimension": d,
                "segment": _sanitize_segment_label(cat),
                "raw_segment": cat,
                "reference_segment": _sanitize_segment_label(ref_cat),
                "sample_volume": ccnt,
                "unadjusted_rate_pct": round(crate * 100.0, 2),
                "rest_rate_pct": round(rest_rate * 100.0, 2),
                "unadjusted_lift": unadj_lift,
                "excess_events_est": round(max(0.0, (crate - rest_rate) * ccnt * (n_total / float(len(df_samp)))), 1),
            })

    for nc in model_nums:
        s_num = pd.to_numeric(df_samp[nc], errors="coerce")
        med = float(s_num.median()) if s_num.notna().any() else 0.0
        vals = s_num.fillna(med).values.astype(np.float32)
        std = float(np.std(vals))
        if std > 1e-6:
            zvals = (vals - float(np.mean(vals))) / std
            feature_cols.append(zvals)
            feature_meta.append({
                "type": "numeric_z",
                "dimension": nc,
                "segment": "+1 SD increase",
                "mean": round(float(np.mean(vals)), 3),
                "std": round(std, 3),
            })

    independent_drivers: List[Dict[str, Any]] = []
    independent_numeric_drivers: List[Dict[str, Any]] = []
    protective_benchmarks: List[Dict[str, Any]] = []
    nonlinear_paradoxes: List[Dict[str, Any]] = []
    confounded_proxies: List[Dict[str, Any]] = []
    capacity_triage_curve: List[Dict[str, Any]] = []
    model_auc: Optional[float] = None

    if feature_cols:
        try:
            from sklearn.linear_model import LogisticRegression
            from sklearn.metrics import roc_auc_score

            X = np.column_stack(feature_cols)
            clf = LogisticRegression(C=0.5, max_iter=300, solver="lbfgs")
            clf.fit(X, y_samp)
            coefs = clf.coef_[0]
            probs = clf.predict_proba(X)[:, 1]
            try:
                model_auc = round(float(roc_auc_score(y_samp, probs)), 4)
            except Exception:
                model_auc = None

            # Capacity-Aware Precision@K Triage Frontier (Top 5%, 10%, 20% highest joint-risk records)
            order_desc = np.argsort(-probs)
            y_sorted = y_samp[order_desc]
            total_pos_samp = max(int(y_samp.sum()), 1)
            scale_factor = n_total / float(len(df_samp))
            for k_pct in (5, 10, 20):
                k_n = max(1, int(len(df_samp) * (k_pct / 100.0)))
                caught = int(y_sorted[:k_n].sum())
                prec = round(caught / float(k_n) * 100.0, 2)
                rec = round(caught / float(total_pos_samp) * 100.0, 2)
                lift_k = round(prec / max(base_rate * 100.0, 0.01), 2)
                capacity_triage_curve.append({
                    "top_pct_capacity": k_pct,
                    "flagged_records_est": int(round(k_n * scale_factor)),
                    "precision_pct": prec,
                    "recall_pct": rec,
                    "lift_vs_baseline": lift_k,
                    "adverse_caught_est": int(round(caught * scale_factor)),
                })

            # Separate TRUE independent drivers (categorical + continuous cliffs),
            # CONFOUNDED proxies, and PROTECTIVE benchmarks (positive deviance!)
            for meta, beta in zip(feature_meta, coefs):
                if meta["type"] == "numeric_z":
                    beta_f = float(beta)
                    adj_or_sd = round(float(math.exp(max(-6.0, min(6.0, beta_f)))), 2)
                    if abs(beta_f) < 0.20:
                        continue
                    nc = meta["dimension"]
                    s_full = pd.to_numeric(df[nc], errors="coerce")
                    valid_m = s_full.notna().values
                    if int(valid_m.sum()) < 50:
                        continue
                    vals_v = s_full.values[valid_m]
                    y_v = y_all.values[valid_m]
                    direction = "HIGH_VALUE_RISK" if beta_f > 0 else "LOW_VALUE_RISK"
                    # Empirical decision-stump cliff finder across quantile grid
                    # CQ4 Guard: A genuine operational danger cliff MUST be focused (3%..55% of rows),
                    # NEVER 85-93% of the entire company (e.g. `tenure <= 69` or `YearsWithCurrManager <= 9`)!
                    q_grid = sorted(set(float(np.quantile(vals_v, q)) for q in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.60, 0.67, 0.75, 0.80, 0.85, 0.90)))
                    best_split = None
                    min_side = max(25, int(len(vals_v) * 0.03))
                    max_risk_side = max(min_side + 1, int(len(vals_v) * 0.55))
                    for th in q_grid:
                        if direction == "HIGH_VALUE_RISK":
                            m_hi = vals_v > th
                        else:
                            m_hi = vals_v <= th
                        n_hi = int(m_hi.sum())
                        n_lo = int((~m_hi).sum())
                        if n_hi < min_side or n_lo < min_side or n_hi > max_risk_side:
                            continue
                        r_hi = float(y_v[m_hi].mean())
                        r_lo = float(y_v[~m_hi].mean())
                        delta = r_hi - r_lo
                        if delta <= 0.04:
                            continue
                        excess_ev = max(0.0, delta * n_hi)
                        # Balance sharpness (delta) and practical impact (excess_ev) without favoring 90% slices
                        score_s = (delta ** 1.35) * math.sqrt(max(n_hi, 1))
                        if best_split is None or score_s > best_split["score"]:
                            best_split = {
                                "threshold": th,
                                "op": ">" if direction == "HIGH_VALUE_RISK" else "<=",
                                "n_risk": n_hi,
                                "rate_risk": r_hi,
                                "rate_safe": r_lo,
                                "excess_events": excess_ev,
                                "score": score_s,
                            }
                    if best_split is None:
                        continue
                    th_val = best_split["threshold"]
                    th_fmt = f"{th_val:.0f}" if abs(th_val - round(th_val)) < 1e-4 and abs(th_val) >= 2 else f"{th_val:.2f}".rstrip("0").rstrip(".")
                    seg_label = f"{best_split['op']} {th_fmt}"
                    r_hi_pct = round(best_split["rate_risk"] * 100.0, 2)
                    r_lo_pct = round(best_split["rate_safe"] * 100.0, 2)
                    unadj_lift_n = round(r_hi_pct / max(r_lo_pct, 0.01), 2)
                    eff_or = adj_or_sd if beta_f > 0 else round(1.0 / max(adj_or_sd, 0.01), 2)
                    num_entry = {
                        "feature_type": "numeric_cliff",
                        "dimension": nc,
                        "segment": seg_label,
                        "threshold_op": best_split["op"],
                        "threshold_value": round(float(th_val), 4),
                        "direction": direction,
                        "unadjusted_rate_pct": r_hi_pct,
                        "rest_rate_pct": r_lo_pct,
                        "unadjusted_lift": unadj_lift_n,
                        "unadjusted_odds_ratio": round(
                            (max(0.001, min(0.999, best_split["rate_risk"])) / (1.0 - max(0.001, min(0.999, best_split["rate_risk"]))))
                            / (max(0.001, min(0.999, best_split["rate_safe"])) / (1.0 - max(0.001, min(0.999, best_split["rate_safe"])))),
                            2,
                        ),
                        "adjusted_odds_ratio": eff_or,
                        "adjusted_or_per_plus_1sd": adj_or_sd,
                        "excess_events_est": round(best_split["excess_events"], 1),
                        "sample_volume": best_split["n_risk"],
                        "causal_status": "INDEPENDENT_NUMERIC_CLIFF",
                        "explanation_en": (
                            f"Continuous driver `{nc} {seg_label}` triggers a sharp cliff: {r_hi_pct:.1f}% vs {r_lo_pct:.1f}% below threshold "
                            f"({unadj_lift_n:.2f}× lift; controlled Adjusted OR {eff_or:.2f}× per 1 SD, {best_split['excess_events']:,.0f} excess events)."
                        ),
                    }
                    independent_numeric_drivers.append(num_entry)
                    # Promote major continuous cliffs into unified independent_drivers so Strategist & Causal Chain ALWAYS see them!
                    if abs(beta_f) >= 0.30 and unadj_lift_n >= 1.35 and best_split["excess_events"] >= 15.0:
                        independent_drivers.append(num_entry)
                    continue

                if meta["type"] != "categorical":
                    continue
                adj_or = round(float(math.exp(max(-6.0, min(6.0, float(beta))))), 2)
                unadj_lift = float(meta["unadjusted_lift"])
                unadj_rate = float(meta["unadjusted_rate_pct"])
                rest_rate = float(meta["rest_rate_pct"])
                # Approximate unadjusted OR for fair comparison
                p1 = max(0.001, min(0.999, unadj_rate / 100.0))
                p0 = max(0.001, min(0.999, rest_rate / 100.0))
                unadj_or = round((p1 / (1.0 - p1)) / (p0 / (1.0 - p0)), 2)

                entry = {
                    "feature_type": "promoted_discrete" if meta.get("is_promoted_discrete") else "categorical",
                    "dimension": meta["dimension"],
                    "segment": meta["segment"],
                    "raw_segment": meta.get("raw_segment", meta["segment"]),
                    "unadjusted_rate_pct": unadj_rate,
                    "rest_rate_pct": rest_rate,
                    "unadjusted_lift": unadj_lift,
                    "unadjusted_odds_ratio": unadj_or,
                    "adjusted_odds_ratio": adj_or,
                    "excess_events_est": meta["excess_events_est"],
                    "sample_volume": meta["sample_volume"],
                    "cramers_v": effect_sizes.get(meta["dimension"], {}).get("cramers_v", 0.0),
                }

                # Verdict: Does risk survive multivariate control for all other dimensions?
                # Compute log-odds attenuation: if >= 65% of apparent log-odds vanishes under control, it is a confounded proxy!
                _log_unadj = math.log(max(unadj_or, 1.001))
                _log_adj = math.log(max(adj_or, 0.001))
                _attenuation = 1.0 - (_log_adj / max(_log_unadj, 1e-6)) if _log_unadj > 0.15 else 0.0

                if unadj_lift >= 1.15 and (adj_or < 1.15 or (_attenuation >= 0.65 and adj_or < 1.35)):
                    entry["causal_status"] = "CONFOUNDED_PROXY"
                    entry["attenuation_pct"] = round(max(0.0, min(100.0, _attenuation * 100.0)), 1)
                    entry["explanation_en"] = (
                        f"'{meta['segment']}' ({meta['dimension']}) looks risky unadjusted ({unadj_rate:.1f}% vs {rest_rate:.1f}%, {unadj_lift:.2f}×), "
                        f"but its independent Adjusted Odds Ratio drops to {adj_or:.2f}× once other factors are controlled — "
                        f"meaning most of its apparent risk is inherited from overlapping drivers rather than caused by '{meta['segment']}' alone."
                    )
                    confounded_proxies.append(entry)
                elif unadj_lift >= 1.15 and adj_or >= 1.15:
                    entry["causal_status"] = "INDEPENDENT_DRIVER"
                    entry["explanation_en"] = (
                        f"'{meta['segment']}' ({meta['dimension']}) remains a strong independent driver "
                        f"(Adjusted Odds Ratio: {adj_or:.2f}× even after controlling for {', '.join(d for d in model_dims if d != meta['dimension'])[:80]})."
                    )
                    independent_drivers.append(entry)
                elif adj_or <= 0.72 and unadj_rate < rest_rate - 2.0 and int(meta.get("sample_volume", 0)) >= max(30, int(len(df_samp) * 0.02)):
                    # Skip 0="Not Applicable" sentinel on 0..5 Likert survey rating scales!
                    _is_likert_zero_na = False
                    if str(meta["segment"]).strip() in ("0", "0.0"):
                        try:
                            _u_vals = set(pd.to_numeric(df[meta["dimension"]].dropna(), errors="coerce").dropna().unique().tolist())
                            if _u_vals.issubset({0, 1, 2, 3, 4, 5}) and {1, 2, 3, 4, 5}.issubset(_u_vals):
                                _is_likert_zero_na = True
                        except Exception:
                            pass
                    if not _is_likert_zero_na:
                        entry["causal_status"] = "PROTECTIVE_BENCHMARK"
                        entry["explanation_en"] = (
                            f"Positive Deviance Benchmark: `{meta['dimension']} = {meta['segment']}` achieves only {unadj_rate:.1f}% adverse rate "
                            f"(vs {rest_rate:.1f}% rest; protective Adjusted OR {adj_or:.2f}×) — study & replicate its mechanics."
                        )
                        protective_benchmarks.append(entry)

            # Detect non-linear (U-shaped / J-shaped) paradoxes on promoted discrete ordered factors (e.g. NumOfProducts={1,2,3,4})
            for d_ord in promoted_discrete_cols:
                if d_ord not in model_dims:
                    continue
                try:
                    s_ord = pd.to_numeric(df[d_ord], errors="coerce")
                    g_ord = pd.DataFrame({"lvl": s_ord, "y": y_all}).dropna().groupby("lvl")["y"].agg(["count", "mean"]).sort_index()
                    g_ord = g_ord[g_ord["count"] >= max(15, int(n_total * 0.003))]
                    if len(g_ord) >= 3:
                        rates = [float(r) * 100.0 for r in g_ord["mean"].values]
                        lvls = [int(v) if float(v).is_integer() else round(float(v), 2) for v in g_ord.index.values]
                        min_idx = int(np.argmin(rates))
                        max_idx = int(np.argmax(rates))
                        # True interior minimum (U-shape) OR sharp jump >= 25pp between adjacent levels
                        is_u_shape = (0 < min_idx < len(rates) - 1) and (rates[0] - rates[min_idx] >= 8.0) and (rates[-1] - rates[min_idx] >= 15.0)
                        max_step = max(abs(rates[i + 1] - rates[i]) for i in range(len(rates) - 1))
                        if is_u_shape or (max_step >= 25.0 and (rates[max_idx] - rates[min_idx]) >= 30.0):
                            curve_str = ", ".join(f"{lv} -> {rt:.1f}%" for lv, rt in zip(lvls, rates))
                            nonlinear_paradoxes.append({
                                "dimension": d_ord,
                                "shape": "U_SHAPED_PARADOX" if is_u_shape else "NONLINEAR_STEP_CLIFF",
                                "safest_level": str(lvls[min_idx]),
                                "safest_rate_pct": round(rates[min_idx], 2),
                                "worst_level": str(lvls[max_idx]),
                                "worst_rate_pct": round(rates[max_idx], 2),
                                "curve_summary": curve_str,
                                "explanation_en": (
                                    f"Non-linear {'U-shaped paradox' if is_u_shape else 'cliff'} in `{d_ord}`: "
                                    f"level `{lvls[min_idx]}` is safest ({rates[min_idx]:.1f}%), whereas level `{lvls[max_idx]}` spikes to {rates[max_idx]:.1f}% ({curve_str})."
                                ),
                            })
                except Exception:
                    pass

            independent_numeric_drivers.sort(
                key=lambda x: (x["adjusted_odds_ratio"] >= 1.5, x["excess_events_est"], x["adjusted_odds_ratio"]),
                reverse=True,
            )
            independent_drivers.sort(
                key=lambda x: (x["adjusted_odds_ratio"] >= 1.25, x["excess_events_est"], x["adjusted_odds_ratio"]),
                reverse=True,
            )
            protective_benchmarks.sort(
                key=lambda x: (x["adjusted_odds_ratio"], -int(x.get("sample_volume", 0))),
            )
            confounded_proxies.sort(key=lambda x: x["excess_events_est"], reverse=True)
        except Exception:
            pass

    def _eval_driver_mask(frame: pd.DataFrame, drv: Dict[str, Any]) -> pd.Series:
        dim_k = drv["dimension"]
        if drv.get("feature_type") == "numeric_cliff" and drv.get("threshold_value") is not None:
            s_v = pd.to_numeric(frame[dim_k], errors="coerce")
            th_v = float(drv["threshold_value"])
            return (s_v > th_v) if drv.get("threshold_op") == ">" else (s_v <= th_v)
        return frame[dim_k].fillna("Unknown").astype(str) == str(drv.get("raw_segment", drv["segment"]))

    # Build Connected Causal Chain linking top independent driver + top secondary/cliff mechanism
    is_pos_conv = (str(target_polarity).upper() == "POSITIVE_CONVERSION")
    causal_chain = None
    if independent_drivers:
        top_ind = independent_drivers[0]
        # Find best distinct dimension independent driver (preferring a complementary mechanism/cliff)
        sec_ind = next((d for d in independent_drivers[1:] if d["dimension"] != top_ind["dimension"]), None)
        _top_op = "" if top_ind.get("feature_type") == "numeric_cliff" else "= "
        _rate_lbl_en = "conversion/win rate" if is_pos_conv else "rate"
        _drv1_lbl_en = "Primary High-Conversion Driver" if is_pos_conv else "Primary Independent Driver"
        _drv1_lbl_hi = "मुख्य हाई-कन्वर्ज़न कारण" if is_pos_conv else "मुख्य स्वतंत्र कारण"
        chain_steps_en = [
            f"1. {_drv1_lbl_en}: `{top_ind['dimension']} {_top_op}{top_ind['segment']}` ({top_ind['unadjusted_rate_pct']:.1f}% {_rate_lbl_en} vs {top_ind['rest_rate_pct']:.1f}% rest; Adjusted OR {top_ind['adjusted_odds_ratio']:.2f}×)"
        ]
        chain_steps_hi = [
            f"1. {_drv1_lbl_hi}: `{top_ind['dimension']} {_top_op}{top_ind['segment']}` ({top_ind['unadjusted_rate_pct']:.1f}% vs बाकी {top_ind['rest_rate_pct']:.1f}%; Adjusted OR {top_ind['adjusted_odds_ratio']:.2f}×)"
        ]
        compound_hotspot = None
        if sec_ind:
            # Measure exact compound rate when BOTH occur together (supports categorical AND numeric cliffs!)
            try:
                m1 = _eval_driver_mask(df, top_ind).values
                m2 = _eval_driver_mask(df, sec_ind).values
                both_mask = m1 & m2
                both_n = int(both_mask.sum())
                _sec_op = "" if sec_ind.get("feature_type") == "numeric_cliff" else "= "
                if both_n >= 20:
                    both_rate = round(float(y_all.values[both_mask].mean() * 100.0), 2)
                    compound_hotspot = {
                        "driver_1": f"{top_ind['dimension']} {_top_op}{top_ind['segment']}".strip(),
                        "driver_2": f"{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}".strip(),
                        "volume": both_n,
                        "compound_rate_pct": both_rate,
                        "lift_vs_baseline": round(both_rate / max(base_rate * 100.0, 0.01), 2),
                    }
                    if is_pos_conv:
                        chain_steps_en.append(
                            f"2. Complementary Buying Signal: `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` (Adjusted OR {sec_ind['adjusted_odds_ratio']:.2f}×)"
                        )
                        chain_steps_en.append(
                            f"3. Peak Conversion Sweet-Spot: When `{top_ind['dimension']} {_top_op}{top_ind['segment']}` + `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` combine ({both_n:,} records), conversion jumps to **{both_rate:.1f}%** (vs {base_rate*100:.1f}% overall average)."
                        )
                        chain_steps_hi.append(
                            f"2. सहायक कन्वर्ज़न संकेत: `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` (Adjusted OR {sec_ind['adjusted_odds_ratio']:.2f}×)"
                        )
                        chain_steps_hi.append(
                            f"3. सबसे ज़्यादा मुनाफ़े वाला हॉटस्पॉट: जब `{top_ind['dimension']} {_top_op}{top_ind['segment']}` और `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` साथ मिलते हैं ({both_n:,} रिकॉर्ड), तो कन्वर्ज़न **{both_rate:.1f}%** पहुँच जाता है (सामान्य औसत {base_rate*100:.1f}%)।"
                        )
                    else:
                        chain_steps_en.append(
                            f"2. Amplifying Mechanism: `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` (Adjusted OR {sec_ind['adjusted_odds_ratio']:.2f}×)"
                        )
                        chain_steps_en.append(
                            f"3. Compounding Failure Hotspot: When `{top_ind['dimension']} {_top_op}{top_ind['segment']}` + `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` combine ({both_n:,} records), adverse rate spikes to **{both_rate:.1f}%** (vs {base_rate*100:.1f}% overall baseline)."
                        )
                        chain_steps_hi.append(
                            f"2. बढ़ावा देने वाला कारण: `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` (Adjusted OR {sec_ind['adjusted_odds_ratio']:.2f}×)"
                        )
                        chain_steps_hi.append(
                            f"3. संयुक्त हॉटस्पॉट: जब `{top_ind['dimension']} {_top_op}{top_ind['segment']}` और `{sec_ind['dimension']} {_sec_op}{sec_ind['segment']}` एक साथ आते हैं ({both_n:,} रिकॉर्ड), तो समस्या दर बढ़कर **{both_rate:.1f}%** हो जाती है (सामान्य औसत {base_rate*100:.1f}%)।"
                        )
            except Exception:
                pass
        if confounded_proxies:
            cp0 = confounded_proxies[0]
            chain_steps_en.append(
                f"4. False-Alarm Shield (Confounder Defense): `{cp0['dimension']} = {cp0['segment']}` looks high unadjusted ({cp0['unadjusted_rate_pct']:.1f}%), but multivariate control reveals Adjusted OR = {cp0['adjusted_odds_ratio']:.2f}× — do not over-react to it in isolation."
            )
            chain_steps_hi.append(
                f"4. गलत अलार्म से बचाव: `{cp0['dimension']} = {cp0['segment']}` ऊपर से ज़्यादा ({cp0['unadjusted_rate_pct']:.1f}%) दिखता है, लेकिन अन्य कारक कंट्रोल करने पर इसका स्वतंत्र असर सिर्फ़ {cp0['adjusted_odds_ratio']:.2f}× रह जाता है — इसे अकेले ब्लॉक न करें।"
            )
        if protective_benchmarks:
            pb0 = protective_benchmarks[0]
            if is_pos_conv:
                chain_steps_en.append(
                    f"5. Dead / Non-Converting Cohort Alert (Avoid Wasted Spend): `{pb0['dimension']} = {pb0['segment']}` converts at only **{pb0['unadjusted_rate_pct']:.1f}%** (vs {pb0['rest_rate_pct']:.1f}% rest; Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×) — stop costly outreach here."
                )
                chain_steps_hi.append(
                    f"5. सबसे कमज़ोर / घाटे वाला सेगमेंट (फालतू खर्च रोकें): `{pb0['dimension']} = {pb0['segment']}` में कन्वर्ज़न सिर्फ़ **{pb0['unadjusted_rate_pct']:.1f}%** है (बाकी {pb0['rest_rate_pct']:.1f}%; Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×) — यहाँ बजट बर्बाद न करें।"
                )
            else:
                chain_steps_en.append(
                    f"5. Positive Deviance Benchmark (What WORKS): `{pb0['dimension']} = {pb0['segment']}` achieves only **{pb0['unadjusted_rate_pct']:.1f}%** adverse rate (vs {pb0['rest_rate_pct']:.1f}% rest; protective Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×) — replicate this blueprint."
                )
                chain_steps_hi.append(
                    f"5. सफल मॉडल (क्या काम कर रहा है): `{pb0['dimension']} = {pb0['segment']}` में समस्या सिर्फ़ **{pb0['unadjusted_rate_pct']:.1f}%** है (बाकी {pb0['rest_rate_pct']:.1f}%; सुरक्षात्मक Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×) — इसी मॉडल को फैलाएँ।"
                )

        causal_chain = {
            "primary_independent_driver": top_ind,
            "secondary_mechanism": sec_ind,
            "compound_hotspot": compound_hotspot,
            "top_confounded_proxy": confounded_proxies[0] if confounded_proxies else None,
            "top_protective_benchmark": protective_benchmarks[0] if protective_benchmarks else None,
            "steps_en": chain_steps_en,
            "steps_hi": chain_steps_hi,
        }

    return {
        "status": "COMPLETED",
        "model_auc": model_auc,
        "controlled_dimensions": model_dims,
        "controlled_numeric_drivers": model_nums,
        "promoted_discrete_factors": sorted(promoted_discrete_cols),
        "independent_drivers": independent_drivers[:12],
        "independent_numeric_drivers": independent_numeric_drivers[:6],
        "protective_benchmarks": protective_benchmarks[:5],
        "nonlinear_paradoxes": nonlinear_paradoxes[:4],
        "confounded_proxies": confounded_proxies[:8],
        "effect_sizes": effect_sizes,
        "capacity_triage_curve": capacity_triage_curve,
        "causal_chain": causal_chain,
    }
