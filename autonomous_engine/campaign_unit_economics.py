"""
=============================================================================
V14.0 CAMPAIGN UNIT-ECONOMICS & EXECUTIVE DATA-HYGIENE RADAR
=============================================================================
Closes two critical gaps exposed during 1-vs-1 human analyst matches:
  1. Campaign Unit-Economics Break-Even Engine (`detect_campaign_unit_economics`):
     - Detects per-contact cost & per-conversion revenue columns (e.g. `Z_CostContact=3`,
       `Z_Revenue=11` in iFood, or variable CPA / payout columns).
     - Computes exact Pilot Cost, Pilot Revenue, Pilot Net P&L, and exact Break-Even
       Conversion Threshold (`C / R = 27.27%`).
     - Runs honest 3-fold Out-of-Fold propensity targeting to find the exact Top-K% /
       threshold policy that flips net campaign loss into maximum verified net profit.
     - Ranks genuinely Profitable Segments (> break-even) vs Bleeding Wasted-Spend
       Segments (< break-even).
  2. Executive Data-Hygiene & Outlier Radar (`scan_data_hygiene_anomalies`):
     - Surfaces impossible ages/birth-years (`Year_Birth=1893`), extreme numeric
       outliers (`Income=666,666` vs median `51,381`), missing predictive fields
       (`Income: 24 missing`), and micro-count garbage categories (`YOLO`, `Absurd`)
       in plain business English & Hinglish.
=============================================================================
"""

from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    from .target_resolver import (
        is_categorical_or_string_series,
        is_deterministic_target_leakage,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_temporal_column,
    )
    from .sentinel_and_outlier_guard import audit_sentinel_values
except ImportError:
    from target_resolver import (
        is_categorical_or_string_series,
        is_deterministic_target_leakage,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_temporal_column,
    )
    try:
        from sentinel_and_outlier_guard import audit_sentinel_values
    except ImportError:
        def audit_sentinel_values(df: pd.DataFrame, excluded_cols=None) -> List[Dict[str, Any]]:
            return []


def _match_unit_param_col(df: pd.DataFrame, patterns: Tuple[str, ...]) -> Optional[str]:
    for c in df.columns:
        cl = re.sub(r"[^a-z0-9]+", "_", str(c).lower()).strip("_")
        cl_c = cl.replace("_", "")
        if any(p == cl or p == cl_c or p in cl for p in patterns):
            if pd.api.types.is_numeric_dtype(df[c]):
                s_nn = pd.to_numeric(df[c], errors="coerce").dropna()
                if len(s_nn) > 0 and float(s_nn.median()) > 0:
                    return str(c)
    return None


def _compute_oof_propensity_scores(
    df: pd.DataFrame,
    y: np.ndarray,
    exclude_cols: set,
) -> Optional[np.ndarray]:
    """Computes clean 3-fold stratified out-of-fold P(y==1) using LogisticRegression (zero leakage)."""
    n = len(df)
    if n < 60 or int(y.sum()) < 12 or int((1 - y).sum()) < 12:
        return None
    try:
        from sklearn.compose import ColumnTransformer
        from sklearn.impute import SimpleImputer
        from sklearn.linear_model import LogisticRegression
        from sklearn.model_selection import StratifiedKFold
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder, StandardScaler

        num_cols: List[str] = []
        cat_cols: List[str] = []
        y_s = pd.Series(y, index=df.index)

        for c in df.columns:
            if c in exclude_cols:
                continue
            if is_index_artifact(c, df[c]) or is_pseudo_numeric_identifier(c, df[c]) or is_synthetic_column(c) or is_temporal_column(df[c], c):
                continue
            if df[c].dropna().nunique() <= 1:
                continue
            if is_deterministic_target_leakage(c, df[c], y_s):
                continue
            if pd.api.types.is_numeric_dtype(df[c]):
                num_cols.append(c)
            elif df[c].nunique(dropna=True) <= 20:
                cat_cols.append(c)

        if not num_cols and not cat_cols:
            return None

        transformers = []
        if num_cols:
            transformers.append((
                "num",
                Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]),
                num_cols[:25],
            ))
        if cat_cols:
            transformers.append((
                "cat",
                Pipeline([("imp", SimpleImputer(strategy="most_frequent")), ("ohe", OneHotEncoder(handle_unknown="ignore", max_categories=12))]),
                cat_cols[:10],
            ))

        X = df[num_cols[:25] + cat_cols[:10]].copy()
        skf = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)
        oof_probs = np.zeros(n, dtype=float)
        for tr_idx, va_idx in skf.split(X, y):
            pipe = Pipeline([
                ("prep", ColumnTransformer(transformers, remainder="drop")),
                ("clf", LogisticRegression(max_iter=600, C=0.5, solver="lbfgs")),
            ])
            pipe.fit(X.iloc[tr_idx], y[tr_idx])
            oof_probs[va_idx] = pipe.predict_proba(X.iloc[va_idx])[:, 1]
        return oof_probs
    except Exception:
        return None


def detect_campaign_unit_economics(
    df: pd.DataFrame,
    binary_target: pd.Series,
    target_col: Optional[str] = None,
    target_polarity: str = "ADVERSE_FAILURE",
    sym: str = "$",
) -> Optional[Dict[str, Any]]:
    """
    Detects per-contact cost & per-conversion revenue pairs (e.g. `Z_CostContact=3`, `Z_Revenue=11`)
    and computes exact break-even threshold, pilot P&L, segment P&L, and OOF propensity targeting P&L.
    """
    if df is None or len(df) < 30:
        return None
    y = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int).values
    n_total = len(df)
    n_pos = int(y.sum())
    base_rate_pct = round(n_pos / max(n_total, 1) * 100.0, 2)

    cost_c = _match_unit_param_col(df, ("z_costcontact", "cost_per_contact", "contact_cost", "outreach_cost", "costcontact", "cpa", "cost_per_lead", "cpl"))
    rev_c = _match_unit_param_col(df, ("z_revenue", "revenue_per_conversion", "conversion_revenue", "value_per_conversion", "zrevenue"))

    has_paired_unit_econ = bool(cost_c and rev_c)
    if not has_paired_unit_econ and target_polarity != "POSITIVE_CONVERSION":
        return None

    exclude_cols = {target_col, "_is_target_event", cost_c, rev_c} - {None}
    oof_probs = _compute_oof_propensity_scores(df, y, exclude_cols)

    # Evaluate Top-K / Threshold propensity policies cleanly
    top10_stats = None
    if oof_probs is not None:
        order = np.argsort(-oof_probs)
        k10 = max(1, int(round(n_total * 0.10)))
        idx10 = order[:k10]
        wins10 = int(y[idx10].sum())
        top10_stats = {
            "contacts": k10,
            "conversions": wins10,
            "conversion_rate_pct": round(wins10 / max(k10, 1) * 100.0, 2),
            "recall_pct": round(wins10 / max(n_pos, 1) * 100.0, 2),
        }

    # Evaluate discrete & binned numeric segments on conversion performance
    profitable_cohorts: List[Dict[str, Any]] = []
    bleeding_cohorts: List[Dict[str, Any]] = []

    if has_paired_unit_econ:
        unit_c = float(pd.to_numeric(df[cost_c], errors="coerce").median())
        unit_r = float(pd.to_numeric(df[rev_c], errors="coerce").median())
        if unit_c <= 0 or unit_r <= unit_c:
            has_paired_unit_econ = False

    if has_paired_unit_econ:
        pilot_cost = round(n_total * unit_c, 2)
        pilot_rev = round(n_pos * unit_r, 2)
        pilot_net = round(pilot_rev - pilot_cost, 2)
        be_rate_pct = round((unit_c / unit_r) * 100.0, 2)

        # Evaluate targeting strategies: Break-even threshold (p >= C/R), Top 10%, Top 20%, Top 30%
        best_policy = None
        policy_candidates: List[Dict[str, Any]] = []
        if oof_probs is not None:
            order = np.argsort(-oof_probs)
            be_prob = unit_c / unit_r
            policies = [
                ("Optimal Break-Even Propensity Cutoff (p >= {:.1f}%)".format(be_rate_pct), oof_probs >= be_prob),
                ("Top-10% Highest-Propensity Cohort", np.isin(np.arange(n_total), order[: max(1, int(round(n_total * 0.10)))])),
                ("Top-20% High-Propensity Cohort", np.isin(np.arange(n_total), order[: max(1, int(round(n_total * 0.20)))])),
                ("Top-30% Expanded Propensity Cohort", np.isin(np.arange(n_total), order[: max(1, int(round(n_total * 0.30)))])),
            ]
            for label, mask in policies:
                n_sent = int(mask.sum())
                if n_sent < 10:
                    continue
                wins = int(y[mask].sum())
                c_sent = round(n_sent * unit_c, 2)
                r_sent = round(wins * unit_r, 2)
                net_sent = round(r_sent - c_sent, 2)
                # Remainder that would have been blasted under blanket targeting:
                n_skip = n_total - n_sent
                wins_skip = n_pos - wins
                net_skip = round(wins_skip * unit_r - n_skip * unit_c, 2)
                policy_candidates.append({
                    "policy": label,
                    "contacts_sent": n_sent,
                    "contacts_pct": round(n_sent / n_total * 100.0, 1),
                    "conversions": wins,
                    "conversion_rate_pct": round(wins / max(n_sent, 1) * 100.0, 2),
                    "capture_recall_pct": round(wins / max(n_pos, 1) * 100.0, 2),
                    "campaign_cost": c_sent,
                    "campaign_revenue": r_sent,
                    "net_profit": net_sent,
                    "skipped_contacts": n_skip,
                    "skipped_wasted_net_loss": round(abs(min(0.0, net_skip)), 2),
                    "net_profit_swing_vs_pilot": round(net_sent - pilot_net, 2),
                })
            if policy_candidates:
                best_policy = max(policy_candidates, key=lambda x: x["net_profit"])

        # Scan categorical & binary segments for profitable (> break-even) vs bleeding (< break-even) cohorts
        min_seg_n = max(25, int(n_total * 0.02))
        for col in df.columns:
            if col in exclude_cols or is_index_artifact(col, df[col]) or is_pseudo_numeric_identifier(col, df[col]) or is_synthetic_column(col) or is_temporal_column(df[col], col):
                continue
            nunq = df[col].nunique(dropna=True)
            if nunq < 2 or nunq > 12:
                continue
            if is_deterministic_target_leakage(col, df[col], pd.Series(y, index=df.index), target_col=target_col):
                continue
            tmp = pd.DataFrame({"seg": df[col].fillna("Unknown").astype(str), "y": y})
            grp = tmp.groupby("seg")["y"].agg(["count", "sum", "mean"])
            for seg_v, r in grp.iterrows():
                cnt = int(r["count"])
                if cnt < min_seg_n or cnt >= n_total:
                    continue
                wins_s = int(r["sum"])
                rate_s = round(float(r["mean"]) * 100.0, 2)
                net_s = round(wins_s * unit_r - cnt * unit_c, 2)
                row_obj = {
                    "dimension": str(col),
                    "segment": str(seg_v),
                    "label": f"{col} = {seg_v}",
                    "contacts": cnt,
                    "conversions": wins_s,
                    "conversion_rate_pct": rate_s,
                    "net_profit": net_s,
                    "above_breakeven": bool(rate_s > be_rate_pct),
                }
                if net_s > 0 and rate_s > be_rate_pct:
                    profitable_cohorts.append(row_obj)
                elif net_s < 0 and rate_s < base_rate_pct * 0.85:
                    bleeding_cohorts.append(row_obj)

        profitable_cohorts.sort(key=lambda x: (x["net_profit"], x["conversion_rate_pct"]), reverse=True)
        bleeding_cohorts.sort(key=lambda x: (x["conversion_rate_pct"], x["net_profit"]))

        return {
            "has_unit_economics": True,
            "cost_per_contact_col": cost_c,
            "revenue_per_conversion_col": rev_c,
            "unit_contact_cost": round(unit_c, 4),
            "unit_conversion_revenue": round(unit_r, 4),
            "net_margin_per_conversion": round(unit_r - unit_c, 4),
            "total_contacts": n_total,
            "total_conversions": n_pos,
            "overall_conversion_rate_pct": base_rate_pct,
            "pilot_total_cost": pilot_cost,
            "pilot_total_revenue": pilot_rev,
            "pilot_net_profit": pilot_net,
            "breakeven_conversion_rate_pct": be_rate_pct,
            "best_propensity_policy": best_policy,
            "all_propensity_policies": policy_candidates,
            "top10_stats": top10_stats,
            "profitable_cohorts_above_breakeven": profitable_cohorts[:6],
            "bleeding_cohorts_below_breakeven": bleeding_cohorts[:6],
            "currency_symbol": sym,
        }

    return {
        "has_unit_economics": False,
        "total_contacts": n_total,
        "total_conversions": n_pos,
        "overall_conversion_rate_pct": base_rate_pct,
        "top10_stats": top10_stats,
    }


def scan_data_hygiene_anomalies(df: pd.DataFrame) -> Dict[str, Any]:
    """
    V14.0 Executive Data-Hygiene & Outlier Radar:
    Surfaces impossible birth years/ages, extreme >5x median outliers, missing key
    features, micro-count junk enums (e.g. YOLO/Absurd), and constant metadata columns.
    """
    if df is None or len(df) == 0:
        return {"anomaly_count": 0, "anomalies": []}

    n_rows = len(df)
    anomalies: List[Dict[str, Any]] = []
    suspicious_enum_tokens = {"yolo", "absurd", "test", "dummy", "xxx", "n/a", "invalid", "tbd"}

    for col in df.columns:
        if str(col).startswith("_"):
            continue
        cl = str(col).strip().lower()
        ser = df[col]

        # 1. Missing values in important features (between 0.1% and 40%)
        n_miss = int(ser.isna().sum())
        if n_miss > 0 and not is_index_artifact(col, ser):
            miss_pct = round(n_miss / max(n_rows, 1) * 100.0, 2)
            anomalies.append({
                "type": "MISSING_VALUES",
                "column": str(col),
                "severity": "MEDIUM" if miss_pct < 5.0 else "HIGH",
                "count": n_miss,
                "detail_en": f"`{col}` has **{n_miss:,} missing values ({miss_pct:.2f}%)** — requires median/group imputation before scoring.",
                "detail_hi": f"`{col}` में **{n_miss:,} वैल्यू खाली (Missing — {miss_pct:.2f}%)** हैं — स्कोरिंग से पहले इन्हें साफ़ करना ज़रूरी है।",
            })

        # 2. Numeric hygiene: impossible birth years / ages + >5x median extreme outliers + zero variance
        if pd.api.types.is_numeric_dtype(ser):
            s_num = pd.to_numeric(ser, errors="coerce").dropna()
            if len(s_num) < 10:
                continue
            nunq = int(s_num.nunique())
            if nunq <= 1:
                const_val = float(s_num.iloc[0])
                is_param = any(k in cl for k in ("z_cost", "z_revenue", "costcontact", "zrevenue"))
                anomalies.append({
                    "type": "CAMPAIGN_UNIT_CONSTANT" if is_param else "ZERO_VARIANCE_CONSTANT",
                    "column": str(col),
                    "severity": "INFO",
                    "count": n_rows,
                    "detail_en": (
                        f"`{col}` is a fixed unit parameter (`{const_val:g}` across all rows — used for campaign P&L math, excluded as predictive feature)."
                        if is_param
                        else f"`{col}` has zero variance (constant `{const_val:g}`) — drops cleanly from predictive models."
                    ),
                    "detail_hi": (
                        f"`{col}` एक फिक्स्ड यूनिट पैरामीटर (`{const_val:g}`) है — इसे कैंपेन P&L गणित में इस्तेमाल किया गया।"
                        if is_param
                        else f"`{col}` में कोई बदलाव नहीं है (सभी में `{const_val:g}`) — मॉडल से हटाया गया।"
                    ),
                })
                continue

            if "birth" in cl and s_num.median() >= 1900:
                bad_b = s_num[(s_num < 1920) | (s_num > 2018)]
                if len(bad_b) > 0:
                    anomalies.append({
                        "type": "IMPOSSIBLE_BIRTH_YEAR",
                        "column": str(col),
                        "severity": "HIGH",
                        "count": int(len(bad_b)),
                        "detail_en": f"`{col}` contains **{len(bad_b)} impossible birth-year record(s)** down to **{int(bad_b.min())}** (age > 105 years) — winsorize/clean demographic noise.",
                        "detail_hi": f"`{col}` में **{len(bad_b)} असंभव जन्म-वर्ष रिकॉर्ड** (जैसे **{int(bad_b.min())}**, उम्र > 105 साल) मिले हैं — डेटा साफ़ करें।",
                    })
                    continue

            if not is_index_artifact(col, ser) and not is_pseudo_numeric_identifier(col, ser) and nunq >= 15:
                med = float(s_num.median())
                q25, q75 = float(s_num.quantile(0.25)), float(s_num.quantile(0.75))
                iqr = max(q75 - q25, 1e-9)
                mx = float(s_num.max())
                if med > 0 and mx > max(5.0 * med, q75 + 8.0 * iqr):
                    n_ext = int((s_num > max(5.0 * med, q75 + 5.0 * iqr)).sum())
                    if 1 <= n_ext <= max(10, int(n_rows * 0.01)):
                        anomalies.append({
                            "type": "EXTREME_NUMERIC_OUTLIER",
                            "column": str(col),
                            "severity": "HIGH",
                            "count": n_ext,
                            "detail_en": f"`{col}` has **{n_ext} extreme outlier(s)** spiking to **{mx:,.0f}** vs typical median **{med:,.0f}** ({mx/med:.1f}× median) — cap/winsorize before mean budgeting.",
                            "detail_hi": f"`{col}` में **{n_ext} अत्यधिक आउटलायर** हैं जो सामान्य औसत **{med:,.0f}** के मुकाबले **{mx:,.0f}** ({mx/med:.1f}× गुना) तक जाते हैं — इन्हें कैप करें।",
                        })

        # 3. Categorical garbage / micro-count junk enums (count <= 4 & >=200 total rows)
        elif is_categorical_or_string_series(ser) and n_rows >= 200:
            vc = ser.dropna().astype(str).str.strip().value_counts()
            if 2 <= len(vc) <= 25:
                micro_vals = [
                    f"'{k}' ({int(v)})"
                    for k, v in vc.items()
                    if (int(v) <= 3 or str(k).strip().lower() in suspicious_enum_tokens) and int(v) <= 5
                ]
                if micro_vals:
                    anomalies.append({
                        "type": "MICRO_COUNT_JUNK_CATEGORY",
                        "column": str(col),
                        "severity": "MEDIUM",
                        "count": len(micro_vals),
                        "detail_en": f"`{col}` contains noisy micro-count / junk categories ({', '.join(micro_vals[:4])}) — exclude tiny-sample noise when ranking segments.",
                        "detail_hi": f"`{col}` में बेहद छोटे या अजीब लेबल ({', '.join(micro_vals[:4])}) मौजूद हैं — सेगमेंट रैंकिंग में इन्हें अलग रखें।",
                    })

    # 4. Non-destructive P&L-aware Sentinel Placeholder audit
    try:
        sentinel_findings = audit_sentinel_values(df)
        seen_keys = {(str(a.get("type", "")), str(a.get("column", ""))) for a in anomalies}
        for sf in sentinel_findings:
            key = (str(sf.get("type", "")), str(sf.get("column", "")))
            if key not in seen_keys:
                anomalies.append(sf)
                seen_keys.add(key)
    except Exception:
        pass

    # Prioritize HIGH anomalies first
    sev_order = {"HIGH": 0, "MEDIUM": 1, "INFO": 2}
    anomalies.sort(key=lambda a: (sev_order.get(a.get("severity", "INFO"), 9), -int(a.get("count", 0))))
    top_a = anomalies[:6]
    return {
        "anomaly_count": len(anomalies),
        "anomalies": top_a,
        "summary_en": " | ".join(a["detail_en"] for a in top_a[:4]) if top_a else "",
        "summary_hi": " | ".join(a["detail_hi"] for a in top_a[:4]) if top_a else "",
    }
