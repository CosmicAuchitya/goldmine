"""
=============================================================================
ENTERPRISE BUSINESS ACTION EXPORTER & TEMPORAL TREND FORENSIC ENGINE
=============================================================================
Translates deep statistical and machine learning artifacts into concrete,
actionable business deliverables for non-technical stakeholders:
1. Two-Queue Actionable Priority Worklist (`actionable_priority_worklist.csv`):
   - PREVENTIVE_RETENTION_WATCH: Active at-risk records to retain before failure.
   - REALIZED_LOSS_RECOVERY_AUDIT: Realized failure records for collections/QA.
   - Zero `* 1000` currency fabrication; preserves 100% physical primary key lineage.
   - 100% vectorized scoring (zero `iterrows()` loops); zero demographic bias.
2. Temporal Trend & Seasonality Engine (`temporal_trend_summary.json`):
   - Genuine timestamp discovery (excludes Age, Tenure, IDs, and index artifacts).
   - Period-over-Period (MoM/Weekly) volume, defect rate, and drag tracking.
3. Plain-Language Bilingual Executive Brief (`PLAIN_BUSINESS_SUMMARY.md`):
   - Side-by-side Simple Business English and Simple Business Hinglish (Roman script) briefs.
   - Honest statistical circuit-breaker warning ($0 spend freeze on noise across all blocks).
   - Real bottleneck segment and failure rate (never 'N/A' or 0.00%).
   - Real continuous threshold cliff metrics and exact Strategic Decision pathways.
=============================================================================
"""

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Set

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

try:
    from .common_utils import quote_sql_ident
    from .pii_scrubber import is_sensitive_column_name
    from .target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute,
        is_categorical_or_string_series,
        is_deterministic_target_leakage
    )
    from .strategic_decision_matrix import (
        calculate_wilson_ci,
        calculate_excess_risk_metrics,
        StrategicDecisionEngine
    )
    from .semantic_contract import (
        resolve_canonical_with_contract,
        resolve_financial_ledger_with_contract,
    )
except ImportError:
    from common_utils import quote_sql_ident
    from pii_scrubber import is_sensitive_column_name
    from target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute,
        is_categorical_or_string_series,
        is_deterministic_target_leakage
    )
    from strategic_decision_matrix import (
        calculate_wilson_ci,
        calculate_excess_risk_metrics,
        StrategicDecisionEngine
    )
    from semantic_contract import (
        resolve_canonical_with_contract,
        resolve_financial_ledger_with_contract,
    )


def detect_primary_key_column(df: pd.DataFrame, blueprint: Optional[Dict[str, Any]] = None) -> str:
    """Discovers the physical primary key column in df_fact with 100% physical ground-truth."""
    cols = list(df.columns)
    if blueprint:
        for k in ("primary_id_column", "primary_key", "fact_pk"):
            cand = blueprint.get(k)
            if cand and cand in cols:
                return cand

    # Candidate identification
    id_candidates = []
    for c in cols:
        if is_index_artifact(c, df[c]):
            continue
        c_low = c.lower()
        if c_low.startswith(('id_', 'id', 'pk_')) or c_low.endswith(('_id', ' id', '_key', ' key', '_uuid', ' uuid', '_code', ' code', '_number', ' number', '_no', ' no', '_no.', ' no.', '_num', ' num')):
            id_candidates.append(c)
        elif c_low in ('id', 'key', 'uuid', 'pk', 'code', 'surrogate_key', 'fact_surrogate_id', 'customerid'):
            id_candidates.append(c)

    if id_candidates:
        domain_ids = [c for c in id_candidates if c != "fact_surrogate_id"]
        if domain_ids:
            domain_ids.sort(key=lambda c: -df[c].nunique())
            return domain_ids[0]
        id_candidates.sort(key=lambda c: -df[c].nunique())
        return id_candidates[0]

    if "fact_surrogate_id" in cols:
        return "fact_surrogate_id"

    # Default to first non-target column
    for c in cols:
        if not is_index_artifact(c, df[c]) and not is_synthetic_column(c):
            return c
    return cols[0]


def generate_actionable_priority_worklist(
    df_fact: pd.DataFrame,
    out_path: Path | str,
    blueprint: Optional[Dict[str, Any]] = None,
    max_rows_per_queue: int = 250
) -> Path:
    """
    Generates `actionable_priority_worklist.csv` strictly separating:
    1. PREVENTIVE_RETENTION_WATCH: Rows where _is_target_event == 0 (preventable active accounts).
    2. REALIZED_LOSS_RECOVERY_AUDIT: Rows where _is_target_event == 1 (realized failures).
    Zero fake multipliers; physical monetary exposure only.
    Vectorized computation; zero demographic bias.
    """
    out_dir = Path(out_path).resolve()
    canonical = resolve_canonical_with_contract(df_fact, output_dir=out_dir, blueprint=blueprint)
    target_col = canonical.get("target_col")
    cost_col = canonical.get("cost_col")
    s_bin = canonical.get("binary_target")
    _pol_str = str(canonical.get("target_polarity") or "UNRESOLVED").upper()
    is_pos_conv = (_pol_str == "POSITIVE_CONVERSION")
    is_unresolved_pol = (_pol_str == "UNRESOLVED")

    df_work = df_fact.copy()
    if "_is_target_event" not in df_work.columns:
        df_work["_is_target_event"] = s_bin.astype(int)

    pk_col = detect_primary_key_column(df_work, blueprint)

    if is_unresolved_pol:
        worklist_csv_path = out_dir / "actionable_priority_worklist.csv"
        empty_cols = [
            pk_col, "priority_rank", "action_queue", "_is_target_event",
            "empirical_cohort_risk_pct", "monetary_exposure", "exposure_column_source",
            "primary_risk_reason", "recommended_next_step", "human_confirmation_status",
        ]
        pd.DataFrame(columns=empty_cols).to_csv(worklist_csv_path, index=False)
        print(f"[!] UNRESOLVED target polarity for '{target_col}' — halted worklist actions (0 rows emitted pending human confirmation): {worklist_csv_path}")
        return worklist_csv_path

    synthetic_from_bp = set()
    if blueprint:
        for f in blueprint.get("forensic_enrichment_columns", []):
            if "=" in f:
                synthetic_from_bp.add(f.split("=")[0].strip().lower())
            else:
                synthetic_from_bp.add(f.strip().lower())

    def is_synth(c: str) -> bool:
        cl = str(c).strip().lower()
        if cl in synthetic_from_bp or cl.replace(" ", "_") in [x.replace(" ", "_") for x in synthetic_from_bp]:
            return True
        return is_synthetic_column(c, blueprint)

    # Detect top categorical segment for cohort risk mapping
    cat_candidates = []
    for c in df_work.columns:
        if c in (target_col, cost_col, "_is_target_event", pk_col):
            continue
        if is_index_artifact(c, df_work[c]) or is_pseudo_numeric_identifier(c, df_work[c]):
            continue
        if is_synth(c) or is_sensitive_column_name(c):
            continue
        if is_deterministic_target_leakage(c, df_work[c], df_work["_is_target_event"], target_col):
            continue
        _is_num_c = pd.api.types.is_numeric_dtype(df_work[c])
        if _is_num_c and any(tk in c.lower() for tk in ("limit", "amount", "price", "cost", "_inr", "_usd", "_eur", "_gbp", "lease", "rent", "capacity", "tons", "salary", "revenue", "billing", "fee", "budget", "spend")):
            continue
        _max_card = 25 if _is_num_c else 80
        if 2 <= df_work[c].nunique() <= _max_card:
            cat_candidates.append(c)

    operational_cats = [c for c in cat_candidates if not is_demographic_attribute(c)]
    usable_cats = operational_cats if operational_cats else cat_candidates

    def evaluate_cat_candidate(col_name: str) -> Tuple[float, float]:
        min_c = max(5, int(len(df_work) * 0.02))
        grp = df_work.groupby(col_name)["_is_target_event"].agg(["count", "mean"])
        valid_grp = grp[grp["count"] >= min_c]
        if len(valid_grp) < 2:
            return (0.0, 0.0)
        spread = float(valid_grp["mean"].max() - valid_grp["mean"].min())
        cont = pd.crosstab(df_work[col_name], df_work["_is_target_event"])
        chi2 = 0.0
        if cont.shape[0] >= 2 and cont.shape[1] == 2:
            try:
                chi2, _, _, _ = scipy_stats.chi2_contingency(cont)
            except Exception:
                chi2 = 0.0
        return (spread, float(chi2))

    if usable_cats:
        usable_cats.sort(key=lambda c: evaluate_cat_candidate(c), reverse=True)
        primary_dim = usable_cats[0]
    else:
        primary_dim = None

    cohort_risk_map: Dict[Any, float] = {}
    if primary_dim:
        rates = df_work.groupby(primary_dim)["_is_target_event"].mean()
        cohort_risk_map = (rates * 100.0).round(2).to_dict()

    # Detect top numeric continuous cliff for risk inflection (prioritizing raw physical columns)
    num_candidates = [
        c for c in df_work.columns
        if pd.api.types.is_numeric_dtype(df_work[c])
        and c not in (target_col, cost_col, "_is_target_event", pk_col)
        and not is_index_artifact(c, df_work[c])
        and not is_pseudo_numeric_identifier(c, df_work[c])
        and not is_synth(c)
        and not is_sensitive_column_name(c)
        and not is_deterministic_target_leakage(c, df_work[c], df_work["_is_target_event"], target_col)
        and df_work[c].nunique() >= 5
    ]

    if not num_candidates:
        num_candidates = [
            c for c in df_work.columns
            if pd.api.types.is_numeric_dtype(df_work[c])
            and c not in (target_col, cost_col, "_is_target_event", pk_col)
            and not is_index_artifact(c, df_work[c])
            and not is_pseudo_numeric_identifier(c, df_work[c])
            and not is_sensitive_column_name(c)
            and not is_deterministic_target_leakage(c, df_work[c], df_work["_is_target_event"], target_col)
            and df_work[c].nunique() >= 5
        ]

    cliff_col = None
    cliff_thresh = None
    cliff_op = ">="
    best_diff = -1.0

    bookkeeping_cols = {'order_year', 'order_month', 'cogs_inr', 'gross_order_value_inr', 'return_reverse_shipping_inr'}
    op_num_candidates = [c for c in num_candidates if c.lower() not in bookkeeping_cols]
    scan_num_cols = op_num_candidates if op_num_candidates else num_candidates

    for nc in scan_num_cols[:20]:
        s_col = pd.to_numeric(df_work[nc], errors='coerce').dropna()
        if len(s_col) < 20:
            continue
        q75 = float(s_col.quantile(0.75))
        q25 = float(s_col.quantile(0.25))

        # Check upper tail
        if not pd.isna(q75):
            mask_up = (s_col >= q75)
            if 0 < mask_up.sum() < len(s_col):
                r_sub = float(df_work.loc[s_col[mask_up].index, "_is_target_event"].mean())
                r_oth = float(df_work.loc[s_col[~mask_up].index, "_is_target_event"].mean())
                diff_up = r_sub - r_oth
                if diff_up > best_diff and diff_up > 0.05:
                    best_diff = diff_up
                    cliff_col = nc
                    cliff_thresh = q75
                    cliff_op = ">="

        # Check lower tail
        if not pd.isna(q25):
            mask_lo = (s_col <= q25)
            if 0 < mask_lo.sum() < len(s_col):
                r_sub = float(df_work.loc[s_col[mask_lo].index, "_is_target_event"].mean())
                r_oth = float(df_work.loc[s_col[~mask_lo].index, "_is_target_event"].mean())
                diff_lo = r_sub - r_oth
                if diff_lo > best_diff and diff_lo > 0.05:
                    best_diff = diff_lo
                    cliff_col = nc
                    cliff_thresh = q25
                    cliff_op = "<="

    # 100% Vectorized scoring (Zero Python row iteration loops!)
    baseline_rate = float(df_work["_is_target_event"].mean() * 100.0)
    if primary_dim:
        cohort_series = df_work[primary_dim].map(cohort_risk_map).fillna(baseline_rate)
        seg_str = df_work[primary_dim].astype(str)
        p_lbl = str(primary_dim).replace("_", " ").title()
        cohort_reasons = p_lbl + ": " + seg_str + " (" + cohort_series.round(0).astype(int).astype(str) + "% risk)"
    else:
        cohort_series = pd.Series(baseline_rate, index=df_work.index)
        cohort_reasons = pd.Series(f"Overall Business Risk ({baseline_rate:.0f}%)", index=df_work.index)

    # Multi-Factor Enrichment: add secondary & tertiary high-risk categorical drivers per row
    for extra_dim in usable_cats[1:4]:
        if extra_dim in df_work.columns and extra_dim != primary_dim:
            ex_rates = (df_work.groupby(extra_dim)["_is_target_event"].mean() * 100.0).round(1).to_dict()
            ex_series = df_work[extra_dim].map(ex_rates).fillna(baseline_rate)
            ex_high_mask = ex_series >= max(12.0, baseline_rate * 1.25)
            if ex_high_mask.any():
                ex_lbl = str(extra_dim).replace("_", " ").title()
                ex_label = ex_lbl + ": " + df_work[extra_dim].astype(str) + " (" + ex_series.round(0).astype(int).astype(str) + "% risk)"
                cohort_reasons = pd.Series(
                    np.where(ex_high_mask, cohort_reasons + " • " + ex_label, cohort_reasons),
                    index=df_work.index,
                )
                cohort_series = pd.Series(
                    np.where(ex_high_mask, np.minimum(100.0, cohort_series + 6.0), cohort_series),
                    index=df_work.index,
                )

    if cliff_col and cliff_thresh is not None:
        s_num = pd.to_numeric(df_work[cliff_col], errors='coerce')
        c_lbl = str(cliff_col).replace("_", " ").title()
        th_str = str(int(cliff_thresh)) if float(cliff_thresh).is_integer() else f"{cliff_thresh:.1f}"
        if cliff_op == ">=":
            cliff_mask = (s_num >= cliff_thresh).fillna(False)
            cliff_reason = f"{c_lbl} crossed safe limit ({th_str}+)"
        else:
            cliff_mask = (s_num <= cliff_thresh).fillna(False)
            cliff_reason = f"{c_lbl} below safe limit ({th_str})"

        final_risk = np.where(cliff_mask, np.minimum(100.0, cohort_series + 15.0), cohort_series)
        final_reasons = np.where(cliff_mask, cohort_reasons + " • " + cliff_reason, cohort_reasons)
    else:
        final_risk = cohort_series.values
        final_reasons = cohort_reasons.values

    df_work["empirical_cohort_risk_pct"] = np.round(final_risk, 2)
    df_work["primary_risk_reason"] = final_reasons

    # Monetary exposure
    if cost_col:
        df_work["monetary_exposure"] = pd.to_numeric(df_work[cost_col], errors="coerce").round(2)
        df_work["exposure_column_source"] = str(cost_col)
    else:
        df_work["monetary_exposure"] = np.nan
        df_work["exposure_column_source"] = "NONE_PHYSICAL_UNITS"

    # Context columns (pick up to 3 informative non-PII, non-synthetic columns + human-readable business order ID if pk_col is surrogate)
    context_cols = []
    if pk_col == "fact_surrogate_id":
        for c in df_work.columns:
            c_low = c.lower()
            if c != pk_col and not is_sensitive_column_name(c) and (
                c_low.endswith(('_id', ' id', '_no', ' no', '_no.', ' no.', '_number', ' number', '_code', ' code'))
                or c_low in ('order_id', 'order no.', 'order no', 'invoice_no', 'invoice no.', 'bill_no', 'awb_no')
            ):
                context_cols.append(c)
                break
    if primary_dim and primary_dim in df_work.columns and primary_dim not in context_cols:
        context_cols.append(primary_dim)
    for ed in usable_cats[1:3]:
        if ed not in context_cols and ed in df_work.columns and not is_sensitive_column_name(ed):
            context_cols.append(ed)
            if len(context_cols) >= 4:
                break
    for nc in scan_num_cols[:2]:
        if len(context_cols) < 4 and nc not in context_cols and nc != cost_col and not is_sensitive_column_name(nc):
            context_cols.append(nc)

    # 1. Queue A: PREVENTIVE_RETENTION_WATCH (_is_target_event == 0)
    # Prioritize in-flight/open records ('In Transit', 'Pending', 'Shipped', 'Dispatched', 'Processing') over already-'Delivered'/'Completed' records!
    df_prev = df_work[df_work["_is_target_event"] == 0].copy()
    if target_col and target_col in df_prev.columns and not pd.api.types.is_numeric_dtype(df_prev[target_col]):
        s_t_low = df_prev[target_col].astype(str).str.lower().str.strip()
        in_flight_mask = s_t_low.str.contains(
            r'\b(?:in\s*transit|transit|pending|processing|shipped|dispatched|out\s*for\s*delivery|open|unpaid|booked|active)\b',
            regex=True,
            na=False,
        )
        df_prev["_is_in_flight"] = in_flight_mask.astype(int)
    else:
        df_prev["_is_in_flight"] = 0

    recency_col = None
    for rc_cand in ("order_year", "year", "order_date", "Order Date", "transaction_date"):
        if rc_cand in df_prev.columns:
            recency_col = rc_cand
            break
    if recency_col and cost_col:
        df_prev = df_prev.sort_values(
            by=["_is_in_flight", "empirical_cohort_risk_pct", recency_col, "monetary_exposure"],
            ascending=[False, False, False, False],
        )
    elif cost_col:
        df_prev = df_prev.sort_values(by=["_is_in_flight", "empirical_cohort_risk_pct", "monetary_exposure"], ascending=[False, False, False])
    else:
        df_prev = df_prev.sort_values(by=["_is_in_flight", "empirical_cohort_risk_pct"], ascending=[False, False])
    df_prev = df_prev.drop(columns=["_is_in_flight"], errors="ignore")

    # Layer 1 Unified Domain Worklist Actions (zero hardcoded D2C WhatsApp copy on Aviation/Healthcare/Banking!)
    try:
        try:
            from .column_semantic_profiler import resolve_unified_domain
        except ImportError:
            from column_semantic_profiler import resolve_unified_domain
        _dom_wl = resolve_unified_domain(
            columns=list(df_fact.columns),
            filename=str(blueprint.get("project_title", "")) if isinstance(blueprint, dict) else "",
            target_col=target_col,
            is_financial=bool(cost_col),
        )
        _wl_prev_action = _dom_wl["worklist_actions"]["preventive_en"]
        _wl_rec_action = _dom_wl["worklist_actions"]["recovery_en"]
    except Exception:
        _wl_prev_action = "Inspect flagged high-risk record and apply preventive operational guardrail before breach"
        _wl_rec_action = "Audit root cause on breached record to eliminate recurring systemic friction"

    df_prev = df_prev.head(max_rows_per_queue)
    df_prev["priority_rank"] = range(1, len(df_prev) + 1)
    df_prev["action_queue"] = "PREVENTIVE_RETENTION_WATCH"
    df_prev["recommended_next_step"] = _wl_prev_action

    # 2. Queue B: REALIZED_LOSS_RECOVERY_AUDIT (_is_target_event == 1)
    df_rec = df_work[df_work["_is_target_event"] == 1].copy()
    if cost_col:
        df_rec = df_rec.sort_values(by=["monetary_exposure", "empirical_cohort_risk_pct"], ascending=[False, False])
    else:
        df_rec = df_rec.sort_values(by=["empirical_cohort_risk_pct"], ascending=[False])

    df_rec = df_rec.head(max_rows_per_queue)
    df_rec["priority_rank"] = range(1, len(df_rec) + 1)
    df_rec["action_queue"] = "REALIZED_LOSS_RECOVERY_AUDIT"
    df_rec["recommended_next_step"] = _wl_rec_action

    # Combine Queues
    combined_df = pd.concat([df_prev, df_rec], ignore_index=True)

    ordered_cols = [
        pk_col, "priority_rank", "action_queue", "_is_target_event",
        "empirical_cohort_risk_pct", "monetary_exposure", "exposure_column_source",
        "primary_risk_reason", "recommended_next_step"
    ] + [c for c in context_cols if c not in [pk_col, "_is_target_event"]]

    worklist_csv_path = out_dir / "actionable_priority_worklist.csv"
    # OWASP CWE-1236 Defense: Neutralize CSV Formula Injection (=, +, -, @, \t, \r) on exported string cells
    # while preserving authentic negative numeric values (e.g. -250.0) in numeric columns.
    export_df = combined_df[ordered_cols].copy()
    _formula_prefixes = ("=", "+", "-", "@", "\t", "\r")
    for _col in export_df.columns:
        if not pd.api.types.is_numeric_dtype(export_df[_col]):
            def _guard_csv_cell(v: Any) -> Any:
                if pd.isna(v):
                    return v
                s = str(v)
                s_l = s.lstrip(" ")
                if s_l and s_l[0] in _formula_prefixes:
                    # Allow authentic signed numbers (e.g., '-250.00', '+15.5')
                    try:
                        float(s_l.replace(",", ""))
                        return s
                    except ValueError:
                        return "'" + s
                return s
            export_df[_col] = export_df[_col].apply(_guard_csv_cell)
    export_df.to_csv(worklist_csv_path, index=False)
    print(f"[+] Actionable Priority Worklist written to: {worklist_csv_path} ({len(combined_df)} rows)")
    return worklist_csv_path


def analyze_temporal_trends(
    df_fact: pd.DataFrame,
    out_path: Path | str,
    blueprint: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Analyzes true temporal trends across verified calendar date columns.
    Excludes non-temporal numeric sequences (Age, Tenure, Duration, IDs).
    Writes `temporal_trend_summary.json`.
    """
    out_dir = Path(out_path).resolve()
    canonical = resolve_canonical_with_contract(df_fact, output_dir=out_dir, blueprint=blueprint)
    cost_col = canonical.get("cost_col")
    s_bin = canonical.get("binary_target")

    df_work = df_fact.copy()
    if "_is_target_event" not in df_work.columns:
        df_work["_is_target_event"] = s_bin.astype(int)

    # Calendar Date Column Discovery
    date_col = None
    disqualified_tokens = {
        'age', 'tenure', 'duration', 'birth', 'dob', 'months_on_book',
        'credit_history_age', 'days_since', 'days_until', 'zip', 'year_birth'
    }

    for c in df_work.columns:
        if is_index_artifact(c, df_work[c]) or is_pseudo_numeric_identifier(c, df_work[c]):
            continue
        c_low = c.lower()
        if any(dtok in c_low for dtok in disqualified_tokens):
            continue

        is_explicit_dt_name = any(k in c_low for k in [
            'date', 'timestamp', 'created_at', 'order_date', 'signup_date',
            'transaction_date', 'invoice_date', 'claim_date', 'datetime', 'month_year'
        ])
        is_dt_dtype = pd.api.types.is_datetime64_any_dtype(df_work[c])

        if is_dt_dtype or is_explicit_dt_name:
            try:
                s_non_null = df_work[c].dropna()
                if len(s_non_null) > 10:
                    parsed = pd.to_datetime(s_non_null.head(100), errors="coerce")
                    valid_ratio = parsed.notna().mean()
                    if valid_ratio >= 0.80:
                        # Verify year range [1990, 2100]
                        years = parsed.dropna().dt.year
                        if years.min() >= 1990 and years.max() <= 2100:
                            date_col = c
                            break
            except Exception:
                continue

    summary_json_path = out_dir / "temporal_trend_summary.json"

    if not date_col:
        result = {
            "is_temporal_dataset": False,
            "date_column": None,
            "granularity": None,
            "period_count": 0,
            "summary_note": "Cross-sectional snapshot dataset — no physical event timestamp column present.",
            "periods": []
        }
        with open(summary_json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        return result

    # Convert full column to datetime
    dt_series = pd.to_datetime(df_work[date_col], errors="coerce")
    valid_mask = dt_series.notna()
    df_valid = df_work[valid_mask].copy()
    dt_valid = dt_series[valid_mask]

    span_days = (dt_valid.max() - dt_valid.min()).days
    n_distinct_months = dt_valid.dt.to_period("M").nunique()

    if span_days >= 45 and n_distinct_months >= 2:
        granularity = "monthly"
        df_valid["_period"] = dt_valid.dt.to_period("M").astype(str)
    elif span_days >= 14:
        granularity = "weekly"
        df_valid["_period"] = dt_valid.dt.strftime("%Y-W%U")
    else:
        granularity = "daily"
        df_valid["_period"] = dt_valid.dt.strftime("%Y-%m-%d")

    grouped = df_valid.groupby("_period", sort=True)
    periods_data = []

    for period_str, grp in grouped:
        vol = len(grp)
        events = int(grp["_is_target_event"].sum())
        rate = round(events / max(vol, 1) * 100.0, 2)
        drag = float(grp.loc[grp["_is_target_event"] == 1, cost_col].sum()) if cost_col else 0.0

        periods_data.append({
            "period": period_str,
            "total_records": vol,
            "adverse_events": events,
            "adverse_rate_pct": rate,
            "adverse_capital_drag": round(drag, 2),
            "has_monetary_column": bool(cost_col)
        })

    # Limit to latest 60 periods to prevent spec explosion
    periods_data = periods_data[-60:]

    if len(periods_data) >= 2:
        first_rate = periods_data[0]["adverse_rate_pct"]
        latest_rate = periods_data[-1]["adverse_rate_pct"]
        prev_rate = periods_data[-2]["adverse_rate_pct"]
        pop_delta = round(latest_rate - prev_rate, 2)
        first_last_delta = round(latest_rate - first_rate, 2)
        peak_period = max(periods_data, key=lambda x: x["adverse_rate_pct"])["period"]

        if pop_delta > 1.0:
            trend_dir = "WORSENING"
        elif pop_delta < -1.0:
            trend_dir = "IMPROVING"
        else:
            trend_dir = "STABLE"
    else:
        pop_delta = 0.0
        first_last_delta = 0.0
        peak_period = periods_data[0]["period"] if periods_data else "N/A"
        trend_dir = "STABLE"

    result = {
        "is_temporal_dataset": True,
        "date_column": date_col,
        "granularity": granularity,
        "period_count": len(periods_data),
        "period_over_period_rate_delta_pp": pop_delta,
        "first_to_last_rate_delta_pp": first_last_delta,
        "peak_risk_period": peak_period,
        "trend_direction": trend_dir,
        "summary_note": f"Temporal series audited across {len(periods_data)} {granularity} periods via '{date_col}'.",
        "periods": periods_data
    }

    with open(summary_json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    print(f"[+] Temporal Trend Summary written to: {summary_json_path} ({len(periods_data)} periods)")
    return result


def generate_plain_business_summary(
    df_fact: pd.DataFrame,
    out_path: Path | str,
    blueprint: Optional[Dict[str, Any]] = None,
    prim_dim_info: Optional[Dict[str, Any]] = None,
    temporal_summary: Optional[Dict[str, Any]] = None,
    worklist_path: Optional[Path | str] = None,
    strat_dossier: Optional[Dict[str, Any]] = None,
    cliffs: Optional[List[Dict[str, Any]]] = None,
    omni_report: Optional[Dict[str, Any]] = None,
) -> Path:
    """
    Generates `PLAIN_BUSINESS_SUMMARY.md` in both Simple Business English
    and Simple Conversational Roman-Script Hinglish.
    100% grounded in DuckDB fact records and StrategicDecisionEngine findings.
    Zero academic jargon, zero 'N/A' 0.00% artifacts, and zero Circuit-Breaker contradictions.
    """
    out_dir = Path(out_path).resolve()
    canonical = resolve_canonical_with_contract(df_fact, output_dir=out_dir, blueprint=blueprint)
    target_col = canonical.get("target_col")
    cost_col = canonical.get("cost_col")
    s_bin = canonical.get("binary_target")
    _pol_str = str(canonical.get("target_polarity") or "UNRESOLVED").upper()
    is_pos_conv = (_pol_str == "POSITIVE_CONVERSION")
    is_unresolved_pol = (_pol_str == "UNRESOLVED")

    total_records = len(df_fact)
    target_count = int(s_bin.sum())
    target_rate_pct = round(target_count / max(total_records, 1) * 100.0, 2)

    # Instantiate StrategicDecisionEngine if called standalone
    if strat_dossier is None or cliffs is None:
        try:
            strat_engine = StrategicDecisionEngine(df_fact, blueprint=blueprint)
            if strat_dossier is None:
                strat_dossier = strat_engine.generate_strategic_decision_dossier()
            if cliffs is None:
                cliffs = strat_engine.micro_engine.analyze_quantile_cliffs()
        except Exception:
            pass

    # Circuit-Breaker Status Resolution across all inputs
    is_cb_active = False
    if prim_dim_info and prim_dim_info.get("is_prim_significant") is False:
        is_cb_active = True
    elif strat_dossier and strat_dossier.get("is_statistically_significant") is False:
        is_cb_active = True

    # Financial Exposure vs Defect / Conversion Event Volume (with Customer-Income & Campaign-Economics Guard!)
    has_cost = (cost_col is not None)
    unit_sym = canonical.get("unit_symbol") or "$"
    multi_curr_warn_en = ""
    multi_curr_warn_hi = ""

    # Detect Campaign Unit Economics (`Z_CostContact` / `Z_Revenue`) and Customer Personal Income (`Income`/`EstimatedSalary`)
    _camp_econ_sum: Dict[str, Any] = {}
    _is_cust_income_col = False
    try:
        try:
            from .campaign_unit_economics import detect_campaign_unit_economics
        except ImportError:
            from campaign_unit_economics import detect_campaign_unit_economics
        if is_pos_conv:
            _camp_econ_sum = detect_campaign_unit_economics(df_fact, s_bin, target_col=target_col) or {}
    except Exception:
        _camp_econ_sum = {}
    if cost_col:
        _cc_norm = re.sub(r"[^a-z0-9]+", "_", str(cost_col).lower()).strip("_")
        # In customer/marketing/banking tables (non-HR), customer `Income` / `EstimatedSalary` is NOT company cash liability!
        _has_hr_cols = any(k in " ".join(c.lower() for c in df_fact.columns) for k in ("attrition", "jobrole", "overtime", "department", "yearscompanies"))
        if _cc_norm in ("income", "annual_income", "customer_income", "estimatedsalary", "estimated_salary", "household_income") and not _has_hr_cols:
            _is_cust_income_col = True

    try:
        _fin_ledger = resolve_financial_ledger_with_contract(
            df_fact=df_fact,
            binary_target=s_bin,
            target_col=target_col,
            cost_col=cost_col,
            canonical=canonical,
            output_dir=out_dir,
            target_polarity=_pol_str,
        )
    except Exception:
        _fin_ledger = {"ledger_role": "GROSS_LEDGER_EXPOSURE" if has_cost else "NON_MONETARY", "currency_verified": bool(canonical.get("currency_verified", False))}

    _l_role = str(_fin_ledger.get("ledger_role") or "")
    _ce_sym = str(_fin_ledger.get("currency_unit") or "MU ")
    if _ce_sym == "MU":
        _ce_sym = "MU "
    elif _ce_sym.lower() in ("events", "units", "none", ""):
        _ce_sym = "$" if _fin_ledger.get("currency_verified") else "MU "

    if is_unresolved_pol:
        cost_drag_en = (
            f"**{target_count:,} flagged `{target_col}` records ({target_rate_pct}%)** — "
            f"**Target Polarity UNRESOLVED**: human confirmation required before interpreting `{target_col}` as gain or loss."
        )
        cost_drag_hi = (
            f"कुल **{target_count:,} `{target_col}` रिकॉर्ड ({target_rate_pct}%)** — "
            f"**पोलैरिटी अपुष्ट (UNRESOLVED)**: `{target_col}` अच्छा परिणाम है या समस्या, इसकी मानवीय पुष्टि ज़रूरी है।"
        )
    elif is_pos_conv and _camp_econ_sum.get("has_unit_economics"):
        _p_net = float(_camp_econ_sum.get("pilot_net_profit", 0.0))
        _p_cost = float(_camp_econ_sum.get("pilot_total_cost", 0.0))
        _p_rev = float(_camp_econ_sum.get("pilot_total_revenue", 0.0))
        _be_pct = float(_camp_econ_sum.get("breakeven_conversion_rate_pct", 0.0))
        _best_p = _camp_econ_sum.get("best_propensity_policy") or {}
        _opt_net = float(_best_p.get("net_profit", 0.0))
        cost_drag_en = (
            f"**{_ce_sym}{_p_net:,.2f} pilot campaign net P&L** ({_ce_sym}{_p_rev:,.2f} conversion revenue vs "
            f"{_ce_sym}{_p_cost:,.2f} outreach cost; exact break-even conversion: **{_be_pct:.2f}%**; "
            f"propensity targeting unlocks **+{_ce_sym}{_opt_net:,.2f}** net profit — *unit-economics model assuming declared per-contact/conversion rates*)"
        )
        cost_drag_hi = (
            f"**{_ce_sym}{_p_net:,.2f} पायलट कैंपेन शुद्ध P&L** ({_ce_sym}{_p_rev:,.2f} कमाई बनाम "
            f"{_ce_sym}{_p_cost:,.2f} संपर्क खर्च; सटीक ब्रेक-ईवन: **{_be_pct:.2f}%**; "
            f"सही टारगेटिंग से **+{_ce_sym}{_opt_net:,.2f}** शुद्ध मुनाफ़ा संभव)"
        )
    elif is_pos_conv:
        cost_drag_en = f"**{target_count:,} positive conversions** ({target_rate_pct}% conversion rate)"
        cost_drag_hi = f"कुल **{target_count:,} सफल कन्वर्ज़न** ({target_rate_pct}% कन्वर्ज़न दर)"
    elif has_cost and _is_cust_income_col:
        adverse_cost = float(pd.to_numeric(df_fact.loc[s_bin == 1, cost_col], errors='coerce').fillna(0.0).sum())
        total_portfolio = float(pd.to_numeric(df_fact[cost_col], errors='coerce').fillna(0.0).sum())
        cost_drag_en = (
            f"**{target_count:,} affected accounts** ({target_rate_pct}% rate; note: `{cost_col}` totals {unit_sym}{adverse_cost:,.2f} "
            f"of customer personal income out of {unit_sym}{total_portfolio:,.2f} — NOT company cash loss)"
        )
        cost_drag_hi = (
            f"कुल **{target_count:,} प्रभावित खाते** ({target_rate_pct}% दर; ध्यान दें: `{cost_col}` ग्राहकों की निजी आय "
            f"{unit_sym}{adverse_cost:,.2f} है, कंपनी का सीधा नकद घाटा नहीं)"
        )
    elif has_cost and _l_role == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS":
        _gs_loss = float(_fin_ledger.get("gross_sales_on_loss_orders", 0.0))
        _tot_sales = float(_fin_ledger.get("total_portfolio_sales", 0.0))
        _act_loss = float(_fin_ledger.get("actual_loss_amount", 0.0))
        _net_prof = float(_fin_ledger.get("net_portfolio_profit", 0.0))
        cost_drag_en = (
            f"**-{unit_sym}{_act_loss:,.2f}** in actual negative profit (realized loss) across "
            f"**{unit_sym}{_gs_loss:,.2f}** in gross sales on loss-making orders "
            f"(out of {unit_sym}{_tot_sales:,.2f} total sales; overall net profit: {unit_sym}{_net_prof:,.2f} — "
            f"Gross Sales on loss orders is NOT realized loss)"
        )
        cost_drag_hi = (
            f"वास्तविक शुद्ध घाटा (Actual Negative Profit) **-{unit_sym}{_act_loss:,.2f}** है, जो घाटे वाले ऑर्डर्स की "
            f"**{unit_sym}{_gs_loss:,.2f}** कुल बिक्री (Gross Sales) से जुड़ा है (कुल बिक्री {unit_sym}{_tot_sales:,.2f}, शुद्ध लाभ {unit_sym}{_net_prof:,.2f})"
        )
    elif has_cost and _l_role == "HOTEL_ADR_AND_UNADJUSTED_GBV":
        _adr_adv = float(_fin_ledger.get("adr_sum_adverse", 0.0))
        _adr_tot = float(_fin_ledger.get("adr_sum_total", 0.0))
        _gbv_adv = float(_fin_ledger.get("gross_booking_value_adverse", 0.0))
        _gbv_tot = float(_fin_ledger.get("gross_booking_value_total", 0.0))
        cost_drag_en = (
            f"**{unit_sym}{_gbv_adv:,.2f}** in **Unadjusted Gross Booking Value Exposure** (`ADR × Nights`; "
            f"out of {unit_sym}{_gbv_tot:,.2f} total GBV; separate 1-night ADR sum = {unit_sym}{_adr_adv:,.2f} / {unit_sym}{_adr_tot:,.2f} — "
            f"NOT Net Lost Revenue, as resold rooms, cancellation fees & commissions are unadjusted)"
        )
        cost_drag_hi = (
            f"**{unit_sym}{_gbv_adv:,.2f}** की **Unadjusted Gross Booking Value (ADR × Nights)** (कुल GBV {unit_sym}{_gbv_tot:,.2f}; "
            f"1-नाइट ADR योग {unit_sym}{_adr_adv:,.2f} अलग है — यह Net Lost Revenue नहीं है)"
        )
    elif has_cost and _l_role == "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS":
        _pv_adv = float(_fin_ledger.get("associated_product_value_adverse", 0.0))
        _pv_tot = float(_fin_ledger.get("total_product_value", 0.0))
        cost_drag_en = (
            f"**{unit_sym}{_pv_adv:,.2f}** in **Associated Product Value (`{cost_col}`)** across flagged orders "
            f"(out of {unit_sym}{_pv_tot:,.2f} catalog product value — NOT verified shipping cost or direct cash loss)"
        )
        cost_drag_hi = (
            f"फ्लैग किए गए ऑर्डर्स से जुड़ा **Product Value (`{cost_col}`)** **{unit_sym}{_pv_adv:,.2f}** है "
            f"(कुल {unit_sym}{_pv_tot:,.2f} में से — यह सीधा शिपिंग घाटा नहीं है)"
        )
    elif has_cost:
        adverse_cost = float(pd.to_numeric(df_fact.loc[s_bin == 1, cost_col], errors='coerce').fillna(0.0).sum())
        total_portfolio = float(pd.to_numeric(df_fact[cost_col], errors='coerce').fillna(0.0).sum())
        cost_drag_en = f"**{unit_sym}{adverse_cost:,.2f}** in direct financial liability / capital at risk (out of {unit_sym}{total_portfolio:,.2f} total monitored portfolio volume)"
        cost_drag_hi = f"kul **{unit_sym}{adverse_cost:,.2f}** ka seedha financial nuksan / risk ({unit_sym}{total_portfolio:,.2f} ke kul portfolio volume mein se)"
        if canonical.get("is_multi_currency"):
            cb = canonical.get("currency_breakdown") or {}
            curr_col = canonical.get("currency_col") or "currency"
            split_parts = [
                f"**{code_c}**: {info_c.get('symbol', '')}{float(info_c.get('total_volume', 0.0)):,.2f} ({int(info_c.get('count', 0)):,} rows)"
                for code_c, info_c in cb.items()
            ]
            split_txt = " | ".join(split_parts)
            multi_curr_warn_en = (
                f"\n- **⚠️ Multi-Currency FX Notice (`{curr_col}`)**: Your ledger mixes {len(cb)} currencies ({split_txt}). "
                f"Unconverted raw totals above sum nominal numbers 1:1 — always filter by `{curr_col}` or apply FX rates before consolidated CFO reporting."
            )
            multi_curr_warn_hi = (
                f"\n- **⚠️ Multi-Currency FX Chetavni (`{curr_col}`)**: Is file mein {len(cb)} alag currency mix hain ({split_txt}). "
                f"Upar diya gaya total bina FX rate ke nominal sum hai — pakke CFO hisaab ke liye `{curr_col}` ke hisaab se alag-alag dekhein ya exchange rate lagayein."
            )
    else:
        cost_drag_en = f"**{target_count:,} critical quality/failure events** ({target_rate_pct}% defect rate)"
        cost_drag_hi = f"kul **{target_count:,} critical failure/defect events** ({target_rate_pct}% defect rate)"

    # Resolve Primary Dimension & Bottleneck Cohort
    prim_dim = prim_dim_info.get("prim_dim") if prim_dim_info else None
    if prim_dim and prim_dim in df_fact.columns and is_deterministic_target_leakage(prim_dim, df_fact[prim_dim], s_bin, target_col):
        prim_dim = None
        prim_dim_info = None

    if not prim_dim and strat_dossier:
        hr_seg = strat_dossier.get("high_risk_segment", "")
        if " = " in hr_seg:
            prim_dim = hr_seg.split(" = ")[0].strip()

    top_leak_seg = prim_dim_info.get("top_leak_segment") if prim_dim_info else None
    top_leak_rate = float(prim_dim_info.get("top_leak_rate", 0.0)) if prim_dim_info else 0.0
    baseline_rate = float(prim_dim_info.get("baseline_rate", target_rate_pct)) if prim_dim_info else target_rate_pct
    rest_rate = baseline_rate

    # If top_leak_seg is invalid or missing, recover from strat_dossier or df_fact
    if (not top_leak_seg or top_leak_seg == "N/A" or top_leak_rate == 0.0) and strat_dossier and not is_cb_active:
        hr_seg = strat_dossier.get("high_risk_segment", "")
        if " = " in hr_seg:
            parts = hr_seg.split(" = ", 1)
            if not prim_dim:
                prim_dim = parts[0].strip()
            if prim_dim == parts[0].strip():
                top_leak_seg = parts[1].strip().strip("'\"")
                top_leak_rate = float(strat_dossier.get("high_risk_rate", target_rate_pct))
                rest_rate = float(strat_dossier.get("rest_rate", baseline_rate))

    if (not top_leak_seg or top_leak_seg == "N/A" or top_leak_rate == 0.0) and prim_dim and prim_dim in df_fact.columns:
        min_c = max(5, int(total_records * 0.02))
        temp_bin = df_fact["_is_target_event"] if "_is_target_event" in df_fact.columns else s_bin
        rates = temp_bin.groupby(df_fact[prim_dim]).agg(["count", "mean"])
        valid_rates = rates[rates["count"] >= min_c]
        if len(valid_rates) > 0:
            worst_idx = valid_rates["mean"].idxmax()
            top_leak_seg = str(worst_idx)

    def _compute_seg_vs_rest(col_n: str, seg_val: str) -> Tuple[int, float, float]:
        seg_m = (df_fact[col_n].astype(str) == str(seg_val))
        n_s = int(seg_m.sum())
        if n_s <= 0:
            return 0, 0.0, baseline_rate
        k_s = int(s_bin[seg_m].sum())
        r_s = round((k_s / n_s) * 100.0, 2)
        n_o = max(1, total_records - n_s)
        k_o = max(0, target_count - k_s)
        r_o = round((k_o / n_o) * 100.0, 2)
        return n_s, r_s, r_o

    # Physical Ground-Truth Enforcement: ALWAYS compute exact cohort & rest-of-business rates on (prim_dim == top_leak_seg)
    if prim_dim and prim_dim in df_fact.columns and top_leak_seg and top_leak_seg != "N/A":
        n_seg, top_leak_rate, rest_rate = _compute_seg_vs_rest(prim_dim, top_leak_seg)
        # Guard against Inverted Bottlenecks (where selected segment actually has a LOWER rate than rest-of-business)
        if n_seg == 0 or top_leak_rate <= rest_rate:
            recovered = False
            if strat_dossier and not is_cb_active:
                hr_seg = strat_dossier.get("high_risk_segment", "")
                if " = " in hr_seg:
                    cand_col, cand_val = [p.strip() for p in hr_seg.split(" = ", 1)]
                    cand_val = cand_val.strip("'\"")
                    if cand_col in df_fact.columns and not is_deterministic_target_leakage(cand_col, df_fact[cand_col], s_bin, target_col):
                        n_c, r_c, ro_c = _compute_seg_vs_rest(cand_col, cand_val)
                        if n_c > 0 and r_c > ro_c:
                            prim_dim = cand_col
                            top_leak_seg = cand_val
                            top_leak_rate = r_c
                            rest_rate = ro_c
                            recovered = True
            if not recovered:
                top_leak_seg = None
                top_leak_rate = 0.0

    # Worklist summary counts
    n_prev_watch = 0
    n_loss_audit = 0
    wl_file = Path(worklist_path).resolve() if worklist_path else (out_dir / "actionable_priority_worklist.csv")
    if wl_file.exists():
        try:
            wl_df = pd.read_csv(wl_file)
            n_prev_watch = int((wl_df["action_queue"] == "PREVENTIVE_RETENTION_WATCH").sum())
            n_loss_audit = int((wl_df["action_queue"] == "REALIZED_LOSS_RECOVERY_AUDIT").sum())
        except Exception:
            pass

    # Temporal Trend Note
    temp_note_en = ""
    temp_note_hi = ""
    if temporal_summary and temporal_summary.get("is_temporal_dataset"):
        t_dir = temporal_summary.get("trend_direction", "STABLE")
        p_count = temporal_summary.get("period_count", 0)
        pop_delta = temporal_summary.get("period_over_period_rate_delta_pp", 0.0)
        temp_note_en = f"\n- **Time Trend ({p_count} periods)**: The defect rate is currently **{t_dir}** (recent period shift: {pop_delta:+.2f} percentage points)."
        temp_note_hi = f"\n- **Time Trend ({p_count} periods)**: Defect rate abhi **{t_dir}** trend mein hai (recent period change: {pop_delta:+.2f} percentage points)."

    # Domain-aware human analyst vocabulary (so Dairy sees 'milk batches', Restaurants see 'outlets', etc.)
    try:
        try:
            from .human_analyst_narrator import (
                clean_column_label,
                diagnose_segment_root_reasons,
                humanize_interval,
                humanize_segment,
                infer_domain_vocab,
                rate_out_of_ten_phrase,
            )
        except ImportError:
            from human_analyst_narrator import (
                clean_column_label,
                diagnose_segment_root_reasons,
                humanize_interval,
                humanize_segment,
                infer_domain_vocab,
                rate_out_of_ten_phrase,
            )
        vocab = infer_domain_vocab(
            list(df_fact.columns),
            target_col=target_col,
            is_financial=has_cost,
            target_desc=canonical.get("target_desc"),
        )
    except Exception:
        vocab = {
            "domain": "general", "entity_en": "cases", "entity_hi": "केस",
            "fail_en": "run into problems", "fail_hi": "समस्या में आ रहे हैं",
            "action_owner_en": "operations team", "action_owner_hi": "ऑपरेशंस टीम",
        }
        clean_column_label = lambda c, l="en": str(c)
        humanize_segment = lambda d, s, l="en", v=None: str(s)
        humanize_interval = lambda s, l="en": str(s)
        rate_out_of_ten_phrase = lambda r, l="en": f"{r:.1f}%"
        diagnose_segment_root_reasons = lambda *a, **kw: {"reasons_en": [], "reasons_hi": []}

    ent_en = vocab.get("entity_en", "cases")
    ent_hi = vocab.get("entity_hi", "केस")
    fail_en = vocab.get("fail_en", "run into problems")
    fail_hi = vocab.get("fail_hi", "समस्या में आ रहे हैं")

    # =========================================================================
    # BLOCK 2: Bottleneck Identification (Confounder-First Single-Truth Alignment!)
    # =========================================================================
    # If omni_report proves `prim_dim == top_leak_seg` is a confounded proxy (e.g. Uttar Pradesh safe at 7% without COD),
    # promote the TRUE root-cause driver (e.g. payment_gateway = COD) so Section 2, Section 4 & Section 6 NEVER contradict!
    _confounder_note_en = ""
    _confounder_note_hi = ""
    if omni_report and not is_cb_active and prim_dim and top_leak_seg:
        for _cf in (omni_report.get("confounder_insights") or []):
            _app_d = str(_cf.get("apparent_dim") or "")
            _app_s = str(_cf.get("apparent_segment") or _cf.get("apparent_seg") or "")
            if _app_d == str(prim_dim) and _app_s == str(top_leak_seg):
                _true_d = str(_cf.get("confounder_dim") or _cf.get("true_driver_dim") or "")
                _true_s = str(_cf.get("confounder_segment") or _cf.get("true_driver_seg") or "")
                if _true_d and _true_s and _true_d in df_fact.columns:
                    _n_td, _r_td, _ro_td = _compute_seg_vs_rest(_true_d, _true_s)
                    if _n_td > 0 and _r_td > _ro_td:
                        _orig_app_seg = top_leak_seg
                        _safe_abs = float(_cf.get("rate_when_confounder_absent_pct") or _cf.get("safe_baseline_rate_pct") or 0.0)
                        _confounder_note_en = (
                            f"\n- **Confounder Shield (Simpson's Paradox Resolved)**: At surface level `{prim_dim} = '{_orig_app_seg}'` looked risky, "
                            f"but isolating `{_true_d} = '{_true_s}'` proves `{_orig_app_seg}` without `{_true_s}` fails at just **{_safe_abs:.2f}%** (safe!) — fix **`{_true_s}`** directly instead of blocking `{_orig_app_seg}`."
                        )
                        _confounder_note_hi = (
                            f"\n- **असली जड़ (Confounder Shield)**: ऊपर से `{prim_dim} = '{_orig_app_seg}'` खराब दिख रहा था, लेकिन बिना `{_true_s}` के `{_orig_app_seg}` में फेलियर सिर्फ़ **{_safe_abs:.2f}%** (बिल्कुल सुरक्षित) है — इसलिए `{_orig_app_seg}` को बंद करने के बजाय सीधे **`{_true_s}`** को सुधारें।"
                        )
                        prim_dim = _true_d
                        top_leak_seg = _true_s
                        top_leak_rate = _r_td
                        rest_rate = _ro_td
                break

    if is_unresolved_pol:
        _unres_scope_en = (
            f"Observed segment patterns across `{prim_dim}` are withheld"
            if (prim_dim and top_leak_seg and str(top_leak_seg) != "N/A")
            else "Directional bottleneck prescriptions are withheld"
        )
        bottleneck_en = (
            f"- **⏸️ Human Confirmation Required (Target Polarity UNRESOLVED)**: Target `{target_col}` polarity (`POSITIVE_CONVERSION` vs `ADVERSE_FAILURE`) could not be unambiguously verified.\n"
            f"- **Prescriptive Advice Halted**: {_unres_scope_en} from directional optimization until a human confirms whether `1` is a positive win or an adverse event."
        )
        bottleneck_hi = (
            f"- **⏸️ मानवीय पुष्टि ज़रूरी (Target Polarity UNRESOLVED)**: टारगेट `{target_col}` अच्छा परिणाम (`POSITIVE_CONVERSION`) है या समस्या (`ADVERSE_FAILURE`), यह स्पष्ट नहीं है।\n"
            f"- **सलाह अस्थायी रूप से रोकी गई**: गलत दिशा में निर्णय से बचने के लिए मानवीय पुष्टि के बाद ही सुधारात्मक या ग्रोथ सलाह जारी होगी।"
        )
    elif not is_cb_active and prim_dim and top_leak_seg and top_leak_seg != "N/A" and top_leak_rate > 0.0 and top_leak_rate > rest_rate:
        _bn_seg_en = humanize_segment(prim_dim, top_leak_seg, "en", vocab)
        _bn_seg_hi = humanize_segment(prim_dim, top_leak_seg, "hi", vocab)
        _bn_10_en = rate_out_of_ten_phrase(top_leak_rate, "en")
        _bn_rest_10_en = rate_out_of_ten_phrase(rest_rate, "en")
        _bn_10_hi = rate_out_of_ten_phrase(top_leak_rate, "hi")
        _bn_rest_10_hi = rate_out_of_ten_phrase(rest_rate, "hi")
        _diag_bn = diagnose_segment_root_reasons(df_fact, prim_dim, top_leak_seg, s_bin, target_col=target_col, blueprint=blueprint)
        _why_bn_en = f" Why this is happening: {'; and '.join(_diag_bn.get('reasons_en', [])[:2])}." if _diag_bn.get("reasons_en") else ""
        _why_bn_hi = f" Asli kaaran: {' aur '.join(_diag_bn.get('reasons_hi', [])[:2])}." if _diag_bn.get("reasons_hi") else ""
        if is_pos_conv:
            bottleneck_en = (
                f"- **Top Converting Segment Identified**: Group `{prim_dim}` = **'{top_leak_seg}'** delivers the highest conversion rate at **{top_leak_rate:.2f}%** (compared to {rest_rate:.2f}% across the rest of the database).\n"
                f"- **In Plain Words**: In **{_bn_seg_en}**, **{_bn_10_en}** {ent_en} convert — vs only **{_bn_rest_10_en}** across remaining segments.\n"
                f"- **What to Focus On First**: Prioritize **{_bn_seg_en}** and top-propensity leads first while cutting wasted blasts on low-intent segments.{_confounder_note_en}"
            )
            bottleneck_hi = (
                f"- **सबसे ज़्यादा कन्वर्ज़न वाला सेगमेंट**: **{_bn_seg_hi}** (`{prim_dim}` = **'{top_leak_seg}'**) में **{top_leak_rate:.2f}%** कन्वर्ज़न मिल रहा है (जबकि बाकी डेटाबेस में सिर्फ़ {rest_rate:.2f}% है)।\n"
                f"- **टीम का फ़ोकस**: सबसे पहले **{_bn_seg_hi}** और हाई-प्रॉपेंसिटी ग्राहकों को टारगेट करें।{_confounder_note_hi}"
            )
        else:
            bottleneck_en = (
                f"- **Main Bottleneck Identified**: Group `{prim_dim}` = **'{top_leak_seg}'** has the highest failure rate at **{top_leak_rate:.2f}%** (compared to {rest_rate:.2f}% across the rest of the business).\n"
                f"- **In Plain Words**: In **{_bn_seg_en}**, **{_bn_10_en}** {ent_en} {fail_en} — vs only **{_bn_rest_10_en}** in the rest of your business.{_why_bn_en}\n"
                f"- **What to Focus On First**: Fix **{_bn_seg_en}** first — this single change delivers the fastest improvement for your {vocab.get('action_owner_en', 'team')}.{_confounder_note_en}"
            )
            bottleneck_hi = (
                f"- **Sabse Bada Problem Kahan Hai?**: **{_bn_seg_hi}** (`{prim_dim}` = **'{top_leak_seg}'**) mein **{_bn_10_hi}** {ent_hi} {fail_hi} ({top_leak_rate:.2f}% vs baaki business mein sirf {rest_rate:.2f}% · {_bn_rest_10_hi}).{_why_bn_hi}\n"
                f"- **Team Ka Focus**: Sabse pehle **{_bn_seg_hi}** par dhyan dein — yahin se sabse tez sudhar milega.{_confounder_note_hi}"
            )
    else:
        dim_name_str = f"`{prim_dim}`" if prim_dim else "sub-segment"
        bottleneck_en = (
            f"- **🛑 $0 Spend Advisory (Insufficient Statistical Evidence · $0 CapEx on Unproven Sub-Segments)**: Statistical testing shows differences across {dim_name_str} do not pass significance thresholds (indistinguishable from random sampling variation — this does NOT imply $0 total business exposure).\n"
            f"- **Action**: Do NOT allocate targeted cohort spend within {dim_name_str} without stronger causal evidence. Maintain baseline quality monitoring across all {ent_en}."
        )
        bottleneck_hi = (
            f"- **🛑 $0 Spend Advisory (Paisa Bachao — अपर्याप्त सांख्यिकीय प्रमाण)**: {dim_name_str} के समूहों में अंतर सांख्यिकीय रूप से सार्थक (statistically significant) नहीं पाया गया (इसका अर्थ यह नहीं कि पूरे बिज़नेस में कोई आर्थिक जोखिम नहीं है)।\n"
            f"- **Sahi Action**: कमजोर साक्ष्य के आधार पर किसी एक उप-समूह पर अतिरिक्त बजट न लगाएं।"
        )

    # =========================================================================
    # BLOCK 3: Danger Threshold (Physical Continuous Cliff / Red-Line)
    # =========================================================================
    coord_cols = {'longitude', 'latitude', 'lat', 'lon', 'alt', 'tz', 'tzone'}
    valid_cliffs = []
    if cliffs:
        for c in cliffs:
            col_name = c.get("column", "")
            if not c.get("is_significant", False):
                continue
            if col_name == cost_col or col_name.lower().strip() in coord_cols or any(k in col_name.lower() for k in ['longitude', 'latitude']):
                continue
            if is_synthetic_column(col_name, blueprint) or is_index_artifact(col_name) or is_pseudo_numeric_identifier(col_name):
                continue
            if col_name in df_fact.columns and is_deterministic_target_leakage(col_name, df_fact[col_name], s_bin, target_col):
                continue
            if c.get("bins"):
                valid_cliffs.append(c)

    if valid_cliffs:
        top_c = valid_cliffs[0]
        col_n = top_c.get("column")
        bins = top_c.get("bins", [])
        worst_b = max(bins, key=lambda b: b.get("rate_pct", 0.0))
        best_b = min(bins, key=lambda b: b.get("rate_pct", 0.0))
        w_range = worst_b.get("range", "")
        b_range = best_b.get("range", "")
        w_rate = worst_b.get("rate_pct", 0.0)
        b_rate = best_b.get("rate_pct", 0.0)
        _col_lbl_en = clean_column_label(col_n, "en")
        _col_lbl_hi = clean_column_label(col_n, "hi")
        _w_rng_en = humanize_interval(w_range, "en")
        _b_rng_en = humanize_interval(b_range, "en")
        _w_rng_hi = humanize_interval(w_range, "hi")
        _b_rng_hi = humanize_interval(b_range, "hi")
        try:
            try:
                from .column_semantic_profiler import detect_time_encoding, format_semantic_range
            except ImportError:
                from column_semantic_profiler import detect_time_encoding, format_semantic_range
            if col_n in df_fact.columns and detect_time_encoding(col_n, df_fact[col_n]):
                _sem_w = format_semantic_range(col_n, w_range, df_fact[col_n])
                _sem_b = format_semantic_range(col_n, b_range, df_fact[col_n])
                _w_rng_en = f"{_sem_w} ({w_range})"
                _b_rng_en = f"{_sem_b} ({b_range})"
                _w_rng_hi = f"{_sem_w} ({w_range})"
                _b_rng_hi = f"{_sem_b} ({b_range})"
        except Exception:
            pass

        _b_rate_phrase_en = rate_out_of_ten_phrase(b_rate, 'en')
        _vs_prefix_en = "vs" if str(_b_rate_phrase_en).lower().startswith("only ") else "vs only"
        if is_pos_conv:
            _in_sess_cols = {"pagevalues", "page_values", "exitrates", "exit_rates", "bouncerates", "bounce_rates", "productrelated_duration", "product_related_duration"}
            _in_sess_note_en = (
                f" *(Causal Timeline Guard: `{col_n}` is an in-session behavioral signal — use it for live on-site cart/exit triggers, NOT pre-click paid ad targeting.)*"
                if str(col_n).lower().strip() in _in_sess_cols else ""
            )
            _in_sess_note_hi = (
                f" *(ध्यान दें: `{col_n}` लाइव वेबसाइट सेशन के दौरान बनता है — इसे लाइव कार्ट/एग्ज़िट पॉपअप में इस्तेमाल करें, प्री-क्लिक विज्ञापन टारगेटिंग में नहीं।)*"
                if str(col_n).lower().strip() in _in_sess_cols else ""
            )
            cliff_text_en = (
                f"- **Key Conversion Sweet-Spot**: In metric `{col_n}`, when values reach **{w_range}**, conversion rate surges to **{w_rate:.2f}%** (compared to **{b_rate:.2f}%** in range {b_range}).\n"
                f"- **In Plain Words**: Once **{_col_lbl_en}** reaches **{_w_rng_en}**, **{rate_out_of_ten_phrase(w_rate, 'en')}** {ent_en} convert — {_vs_prefix_en} **{_b_rate_phrase_en}** in **{_b_rng_en}**. Prioritize high-intent triggers in this zone.{_in_sess_note_en}"
            )
            cliff_text_hi = (
                f"- **खरीदारी का गोल्डन ज़ोन (Conversion Sweet-Spot)**: जैसे ही **{_col_lbl_hi}** (`{col_n}`) **{_w_rng_hi}** पहुँचता है, कन्वर्ज़न उछलकर **{w_rate:.2f}%** (**{rate_out_of_ten_phrase(w_rate, 'hi')}**) हो जाता है (जबकि **{_b_rng_hi}** में सिर्फ़ **{b_rate:.2f}%** रहता है)।\n"
                f"- **सही एक्शन**: इस **{_col_lbl_hi}** ज़ोन में आने वाले हाई-इंटेंट {ent_hi} को तुरंत कन्वर्ज़न ऑफ़र/प्राथमिकता दें।{_in_sess_note_hi}"
            )
        else:
            cliff_text_en = (
                f"- **Key Operational Red-Line**: In metric `{col_n}`, when values reach **{w_range}**, failure risk surges abruptly to **{w_rate:.2f}%** (compared to **{b_rate:.2f}%** in range {b_range}).\n"
                f"- **In Plain Words**: Once **{_col_lbl_en}** crosses **{_w_rng_en}**, **{rate_out_of_ten_phrase(w_rate, 'en')}** {ent_en} {fail_en} — {_vs_prefix_en} **{_b_rate_phrase_en}** when kept at **{_b_rng_en}**. Set an early alert before {ent_en} cross this line."
            )
            cliff_text_hi = (
                f"- **Khatre Ki Laal Rekha (Danger Limit)**: Jaise hi **{_col_lbl_hi}** (`{col_n}`) **{_w_rng_hi}** pahunchta hai, **{rate_out_of_ten_phrase(w_rate, 'hi')}** {ent_hi} {fail_hi} ({w_rate:.2f}% — jabki **{_b_rng_hi}** mein yeh sirf **{b_rate:.2f}%** rehta hai).\n"
                f"- **Bachav Ka Tarika**: {ent_hi} ko is **{_col_lbl_hi}** seema se upar jaane se pehle hi alert lagayein."
            )
    else:
        cliff_text_en = "- **No Sudden Threshold Cliff**: Rates shift smoothly across numeric ranges — focus on multivariate propensity scoring." if is_pos_conv else "- **No Sudden Danger Limit**: No single numeric reading breaks abruptly at one cliff — keep steady daily monitoring."
        cliff_text_hi = "- **कोई अचानक उछाल सीमा नहीं**: संख्या के साथ कन्वर्ज़न धीरे-धीरे बदलता है — संयुक्त प्रॉपेंसिटी स्कोर का उपयोग करें।" if is_pos_conv else "- **Koi Achanak Khatre Ki Seema Nahi**: Kisi ek number par achanak nuksan nahi badhta — rozana nigrani rakhein."

    # =========================================================================
    # BLOCK 4: 3 Strategic Choices (Pathways A, B, C)
    # =========================================================================
    if is_unresolved_pol:
        pathways_en = (
            f"- **Pathway A (Paused — Target Polarity UNRESOLVED)**: Confirm whether `{target_col}` denotes a desirable outcome (`POSITIVE_CONVERSION`) or an adverse risk (`ADVERSE_FAILURE`) before taking action.\n"
            f"- **Pathway B (Do Not Optimize Unverified Direction)**: Directional maximize/minimize actions are blocked to prevent inverted recommendations.\n"
            f"- **Pathway C (Re-Run with Explicit Polarity)**: Supply `target_polarity` after domain owner verification."
        )
        pathways_hi = (
            f"- **Pathway A (अस्थायी रोक — Polarity UNRESOLVED)**: कोई भी कदम उठाने से पहले पुष्टि करें कि `{target_col}` सफलता है या समस्या।\n"
            f"- **Pathway B (गलत दिशा से बचाव)**: अपुष्ट टारगेट पर maximize/minimize सलाह रोक दी गई है।\n"
            f"- **Pathway C (स्पष्ट पोलैरिटी के साथ दोबारा चलाएँ)**: डोमेन विशेषज्ञ की पुष्टि के बाद `target_polarity` दर्ज कर पुनः चलाएँ।"
        )
    elif is_cb_active:
        pathways_en = (
            "- **Pathway A (Capital Preservation — Insufficient Statistical Evidence / $0 Targeted Cohort Spend)**: Statistical evidence does not justify targeted cohort spend; rates across checked segments are indistinguishable from random variation (this does NOT mean $0 total business exposure).\n"
            "- **Pathway B (Data & Telemetry Audit)**: $0 cohort spend. Audit upstream operational data collection to capture missing operational drivers that truly separate outcomes.\n"
            "- **Pathway C (Global System Hygiene)**: Implement global standard operating procedure upgrades across all accounts equally, rather than cherry-picking statistically unsupported cohorts."
        )
        pathways_hi = (
            "- **Pathway A (पूंजी संरक्षण — अपर्याप्त सांख्यिकीय प्रमाण)**: लक्षित कोहोर्ट खर्च के लिए पर्याप्त सांख्यिकीय साक्ष्य नहीं हैं (इसका अर्थ पूरे बिज़नेस में शून्य जोखिम नहीं है)।\n"
            "- **Pathway B (Data Telemetry Audit)**: $0 cohort kharch. Apne data collection system ko audit karein taaki missing operational variables capture ho sakein.\n"
            "- **Pathway C (Global Process Sudhar)**: Kisi ek group ko target karne ke bajay poori company ke basic process ko ek sath sudharein."
        )
    elif is_pos_conv:
        _win_lbl = f"{prim_dim} = {top_leak_seg}" if (prim_dim and top_leak_seg) else "high-propensity buyers"
        if _camp_econ_sum.get("has_unit_economics"):
            _ce_sym_p = _ce_sym
            _pols = {p.get("policy", ""): p for p in (_camp_econ_sum.get("all_propensity_policies") or [])}
            _t10p = next((v for k, v in _pols.items() if "Top-10%" in k), _camp_econ_sum.get("best_propensity_policy") or {})
            _optp = _camp_econ_sum.get("best_propensity_policy") or _t10p
            _t30p = next((v for k, v in _pols.items() if "Top-30%" in k), _optp)
            _be_r = float(_camp_econ_sum.get("breakeven_conversion_rate_pct", 27.27))
            pathways_en = (
                f"- **Pathway A (Conservative Cherry-Pick — Top-10% Queue)**: **+{_ce_sym_p}{float(_t10p.get('net_profit', 0.0)):,.2f} net profit** ({int(_t10p.get('contacts_sent', 0)):,} contacts, {float(_t10p.get('conversion_rate_pct', 0.0)):.1f}% conversion, 3-fold OOF validated). Timeline: 1 - 2 Weeks. *Advantage*: Lowest outreach spend ({_ce_sym_p}{float(_t10p.get('campaign_cost', 0.0)):,.2f}) with highest per-contact ROI. *2nd-Order Reaction Trade-Off*: Captures {float(_t10p.get('capture_recall_pct', 0.0)):.1f}% of buyers while leaving mid-propensity buyers untouched.\n"
                f"- **Pathway B (Profit-Maximizing Break-Even Cutoff `p >= {_be_r:.1f}%` — Recommended)**: **+{_ce_sym_p}{float(_optp.get('net_profit', 0.0)):,.2f} net profit** (+{_ce_sym_p}{float(_optp.get('net_profit_swing_vs_pilot', 0.0)):,.2f} swing vs pilot loss across {int(_optp.get('contacts_sent', 0)):,} contacts at {float(_optp.get('conversion_rate_pct', 0.0)):.1f}% conversion, 3-fold OOF validated). Timeline: 14 - 30 Days. *Advantage*: Mathematically maximizes net cash by contacting every cohort above `{_be_r:.2f}%` break-even and halting sub-break-even burn. *2nd-Order Reaction Trade-Off*: Reduces gross reach by {100.0 - float(_optp.get('contacts_pct', 0.0)):.1f}% to protect bottom-line profit.\n"
                f"- **Pathway C (Expanded Reach + Funnel Conversion Lift — Top-30% + CRM Nurture)**: **+{_ce_sym_p}{float(_t30p.get('net_profit', 0.0)):,.2f} net profit** ({int(_t30p.get('contacts_sent', 0)):,} contacts, capturing **{float(_t30p.get('capture_recall_pct', 0.0)):.1f}%** of all responders, 3-fold OOF validated). Timeline: 60 - 90 Days. *Advantage*: Preserves brand reach while staying cash-positive, pairing paid outreach on `{_win_lbl}` with zero-cost digital nurture on cold segments. *2nd-Order Reaction Trade-Off*: Lower marginal ROI on the 20%–30% tier."
            )
            pathways_hi = (
                f"- **Pathway A (सुरक्षित शुरुआत — केवल Top-10% हाई-प्रॉपेंसिटी ग्राहक)**: **+{_ce_sym_p}{float(_t10p.get('net_profit', 0.0)):,.2f} शुद्ध मुनाफ़ा** ({int(_t10p.get('contacts_sent', 0)):,} संपर्क, {float(_t10p.get('conversion_rate_pct', 0.0)):.1f}% कन्वर्ज़न)। समय: 1 - 2 हफ़्ते। *फ़ायदा*: सबसे कम खर्च में सबसे ऊँचा ROI। *रिएक्शन ट्रेड-ऑफ़*: बाकी संभावित खरीदारों तक पहुँच सीमित रहती है।\n"
                f"- **Pathway B (अधिकतम मुनाफ़ा — ब्रेक-ईवन कटऑफ़ `p >= {_be_r:.1f}%` — सर्वोत्तम)**: **+{_ce_sym_p}{float(_optp.get('net_profit', 0.0)):,.2f} शुद्ध मुनाफ़ा** (पायलट घाटे के मुकाबले +{_ce_sym_p}{float(_optp.get('net_profit_swing_vs_pilot', 0.0)):,.2f} का सुधार, {int(_optp.get('contacts_sent', 0)):,} संपर्क)। समय: 14 - 30 दिन। *फ़ायदा*: `{_be_r:.2f}%` ब्रेक-ईवन से नीचे का सारा फालतू खर्च रोककर अधिकतम नेट कैश देता है। *रिएक्शन ट्रेड-ऑफ़*: कुल रीच {100.0 - float(_optp.get('contacts_pct', 0.0)):.1f}% कम होती है लेकिन हर संपर्क मुनाफ़ा देता है।\n"
                f"- **Pathway C (विस्तारित रीच + डिजिटल नर्चर — Top-30%)**: **+{_ce_sym_p}{float(_t30p.get('net_profit', 0.0)):,.2f} शुद्ध मुनाफ़ा** ({int(_t30p.get('contacts_sent', 0)):,} संपर्क, कुल खरीदारों का **{float(_t30p.get('capture_recall_pct', 0.0)):.1f}%** कैप्चर)। समय: 60 - 90 दिन। *फ़ायदा*: ज़्यादा मार्केट रीच के साथ मुनाफ़ा बरकरार रखता है। *रिएक्शन ट्रेड-ऑफ़*: निचले टियर पर मार्जिन थोड़ा कम मिलता है।"
            )
        else:
            _t10_n = max(1, int(round(total_records * 0.10)))
            pathways_en = (
                f"- **Pathway A (Focused Top-10% Conversion Queue)**: Prioritize top **{_t10_n:,} high-intent {ent_en}** first (1 - 2 Weeks, Low Ops Effort). *Advantage*: Concentrates conversion incentives and UX nudges strictly where purchase intent is multi-fold above the {target_rate_pct:.2f}% baseline, avoiding blanket discount dilution. *2nd-Order Reaction Trade-Off*: Avoid giving coupons to users already at >70% organic intent — gate incentives on exit/hesitation signals to prevent margin cannibalization.\n"
                f"- **Pathway B (Scale Winning Segment `{_win_lbl}` & Cut Dead Spend)**: Reallocate acquisition/retargeting budget toward `{_win_lbl}` (**{top_leak_rate:.2f}%** conversion vs {rest_rate:.2f}% rest) over 30 - 45 Days. *Advantage*: Shifts spend out of sub-baseline cohorts without raising total budget. *2nd-Order Reaction Trade-Off*: Monitor CPA inflation and saturation if bid intensity rises too fast in one segment.\n"
                f"- **Pathway C (Full-Funnel UX & Friction Removal)**: Lift mid-funnel visitors across key engagement thresholds over 90 - 180 Days (Product & CRO Engineering). *Advantage*: Compounds baseline {target_rate_pct:.2f}% conversion structurally without recurring promo giveaways. *2nd-Order Reaction Trade-Off*: Requires A/B holdout testing and instrumentation."
            )
            pathways_hi = (
                f"- **Pathway A (Top-10% हाई-इंटेंट फोकस)**: सबसे ज़्यादा खरीदारी संभावना वाले **{_t10_n:,} {ent_hi}** को प्राथमिकता दें (1 - 2 हफ़्ते)। *फ़ायदा*: पूरे ट्रैफ़िक पर अंधाधुंध छूट बाँटने से बचाव। *रिएक्शन ट्रेड-ऑफ़*: जो ग्राहक पहले से खरीदने को तैयार हैं उन्हें बेवजह कूपन न दें, वरना मार्जिन घटेगा।\n"
                f"- **Pathway B (`{_win_lbl}` पर बजट शिफ़्ट और कमज़ोर सेगमेंट में कटौती)**: 30 - 45 दिनों में कम कन्वर्ज़न वाले हिस्सों से बजट हटाकर `{_win_lbl}` (**{top_leak_rate:.2f}%** कन्वर्ज़न बनाम बाकी {rest_rate:.2f}%) में लगाएँ। *फ़ायदा*: बिना अतिरिक्त खर्च के ज़्यादा बिक्री। *रिएक्शन ट्रेड-ऑफ़*: एक ही सेगमेंट में अचानक बोली बढ़ाने से एड कॉस्ट (CPA) पर नज़र रखें।\n"
                f"- **Pathway C (फनल व वेबसाइट अनुभव सुधार)**: 90 - 180 दिनों में चेकआउट और नेविगेशन की रुकावटें हटाकर कुल {target_rate_pct:.2f}% बेसलाइन कन्वर्ज़न को स्थायी रूप से बढ़ाएँ। *रिएक्शन ट्रेड-ऑफ़*: इसके लिए प्रोडक्ट/UX बदलाव और A/B टेस्टिंग ज़रूरी है।"
            )
    else:
        pathways = strat_dossier.get("pathways", []) if strat_dossier else []
        p_a = pathways[0] if len(pathways) > 0 else {}
        p_b = pathways[1] if len(pathways) > 1 else {}
        p_c = pathways[2] if len(pathways) > 2 else {}

        proj_a = p_a.get("projected_friction_reduction", "25% Excess-Risk Compression")
        proj_b = p_b.get("projected_friction_reduction", "60% Excess-Risk Compression")
        proj_c = p_c.get("projected_friction_reduction", "100% Baseline Parity")

        # Never display fabricated hardcoded SMB rupee/dollar CapEx figures on enterprise portfolios;
        # state transparent internal effort scope so Finance/CFO validates actual budget internally.
        cost_a = "Low / Internal Ops Workflow (Budget TBD by Finance)"
        cost_b = "Moderate / Targeted Process & SLA Upgrade (Budget TBD by Finance)"
        cost_c = "Structural Program / CapEx (CFO Budget Sign-Off Required)"

        time_a = p_a.get("time_to_impact", "1 - 2 Weeks")
        time_b = p_b.get("time_to_impact", "30 - 45 Days")
        time_c = p_c.get("time_to_impact", "90 - 180 Days")

        hr_seg_label = strat_dossier.get("high_risk_segment") if strat_dossier else None
        if not hr_seg_label and prim_dim and top_leak_seg:
            hr_seg_label = f"{prim_dim} = {top_leak_seg}"
        hr_seg_label = hr_seg_label or "high-risk bottleneck group"
        hr_rate_val = float(strat_dossier.get("high_risk_rate", top_leak_rate)) if strat_dossier else top_leak_rate
        hr_rest_val = float(strat_dossier.get("rest_rate", rest_rate)) if strat_dossier else rest_rate
        excess_total = int(round(float(strat_dossier.get("excess_events", 0.0)))) if strat_dossier else 0

        adv_a_en = (
            f"Zero disruption to daily operations; uses simple early-warning queue alerts on `{hr_seg_label}` to stop the first 25% of avoidable excess failures. "
            f"*Trade-Off*: Leaves 75% of excess losses in `{hr_seg_label}` unaddressed."
        )
        adv_b_en = (
            f"Highest return on operational effort; directly fixes the `{hr_seg_label}` bottleneck ({hr_rate_val:.2f}% failure rate vs {hr_rest_val:.2f}% across the rest of the business). "
            f"*Trade-Off*: Requires frontline team training on targeted outreach protocols."
        )
        adv_c_en = (
            f"Brings `{hr_seg_label}` down from {hr_rate_val:.2f}% to normal rest-of-business parity ({hr_rest_val:.2f}%), eliminating all {excess_total:,} avoidable excess failures. "
            f"*Trade-Off*: Higher upfront investment and 90 to 180 days payback timeline."
        )

        fayda_a_hi = (
            f"Daily kaam mein bina kisi rukawat ke `{hr_seg_label}` par simple early-warning alerts lagakar shuruati 25% avoidable nuksan turant roka ja sakta hai. "
            f"*Nuksan*: Is group ka baaki 75% extra risk abhi bhi bacha rahega."
        )
        fayda_b_hi = (
            f"Mehnat aur paise par sabse behtar return (Best ROI); seedha `{hr_seg_label}` bottleneck ({hr_rate_val:.2f}% failure rate vs baaki business mein {hr_rest_val:.2f}%) ko theek karke 60% extra nuksan kam karta hai. "
            f"*Nuksan*: Frontline team ko naye targeted follow-up process ki training deni hogi."
        )
        fayda_c_hi = (
            f"`{hr_seg_label}` ke {hr_rate_val:.2f}% failure rate ko ghata kar baaki business ke normal {hr_rest_val:.2f}% level par le aata hai, jisse poore {excess_total:,} avoidable excess failures khatam ho jate hain. "
            f"*Nuksan*: Shuruati kharcha zyada hai aur poora asar aane mein 90 se 180 din lagenge."
        )

        def _format_proj_bold(proj_str: str) -> str:
            if " (" in proj_str:
                metric_part, detail_part = proj_str.split(" (", 1)
                return f"**{metric_part}** ({detail_part}"
            return f"**{proj_str}**"

        p_a_fmt = _format_proj_bold(proj_a)
        p_b_fmt = _format_proj_bold(proj_b)
        p_c_fmt = _format_proj_bold(proj_c)

        pathways_en = (
            f"- **Pathway A (Low-Risk Pilot)**: {p_a_fmt}. Est. Cost: {cost_a}, Timeline: {time_a}. *Advantage*: {adv_a_en}\n"
            f"- **Pathway B (Focused Operational Fix)**: {p_b_fmt}. Est. Cost: {cost_b}, Timeline: {time_b}. *Advantage*: {adv_b_en}\n"
            f"- **Pathway C (Deep Structural Overhaul)**: {p_c_fmt}. Est. Cost: {cost_c}, Timeline: {time_c}. *Advantage*: {adv_c_en}"
        )
        pathways_hi = (
            f"- **Pathway A (Chhota / Low-Risk Trial)**: {p_a_fmt}. Kharcha: {cost_a}, Samay: {time_a}. *Fayda*: {fayda_a_hi}\n"
            f"- **Pathway B (Focused / Targeted Fix)**: {p_b_fmt}. Kharcha: {cost_b}, Samay: {time_b}. *Fayda*: {fayda_b_hi}\n"
            f"- **Pathway C (Bada / Structural Badlav)**: {p_c_fmt}. Kharcha: {cost_c}, Samay: {time_c}. *Fayda*: {fayda_c_hi}"
        )

    # =========================================================================
    # BLOCK 6: 360-Degree Omni-Dimensional A-to-Z Hidden Leakage & Profit Audit
    # =========================================================================
    omni_sec_en = ""
    omni_sec_hi = ""
    if not is_cb_active:
        try:
            try:
                from .omni_leak_scanner import OmniDimensionalLeakScanner, render_plain_omni_sections
            except ImportError:
                from omni_leak_scanner import OmniDimensionalLeakScanner, render_plain_omni_sections
            if omni_report is None:
                omni_report = OmniDimensionalLeakScanner(df_fact, blueprint=blueprint).run_full_scan(out_dir)
            sec_en, sec_hi = render_plain_omni_sections(omni_report)
            if sec_en:
                omni_sec_en = "\n\n" + sec_en
            if sec_hi:
                omni_sec_hi = "\n\n" + sec_hi
        except Exception:
            pass

    # =========================================================================
    # BLOCK 7 & 8: Layer 4 Canonical Evidence Graph + V10.0 Universal Strategist Playbook + V14 Hygiene Alerts
    # =========================================================================
    causal_sec_en = ""
    causal_sec_hi = ""
    hygiene_sec_en = ""
    hygiene_sec_hi = ""
    try:
        ceg_path = out_dir / "canonical_evidence_graph.json"
        if ceg_path.exists():
            _ceg = json.loads(ceg_path.read_text(encoding="utf-8"))
            if _ceg.get("causal_narrative_md_en"):
                causal_sec_en += "\n" + str(_ceg["causal_narrative_md_en"])
            if _ceg.get("causal_narrative_md_hi"):
                causal_sec_hi += "\n" + str(_ceg["causal_narrative_md_hi"])
            _hyg = _ceg.get("recommendation_safe_hygiene_anomalies")
            if _hyg is None:
                _hyg = _ceg.get("data_hygiene_anomalies") or {}
                _fg_bae_cols = list((_ceg.get("feature_governance") or {}).get("forbidden_column_names") or [])
                if _fg_bae_cols:
                    try:
                        try:
                            from .feature_governance import sanitize_hygiene_anomalies_for_recommendations
                        except ImportError:
                            from feature_governance import sanitize_hygiene_anomalies_for_recommendations
                        _hyg = sanitize_hygiene_anomalies_for_recommendations(_hyg, _fg_bae_cols) or {}
                    except Exception:
                        pass
            _high_med = [a for a in ((_hyg or {}).get("anomalies") or []) if a.get("severity") in ("HIGH", "MEDIUM")]
            if _high_med:
                hygiene_sec_en = "\n### Data Hygiene & Outlier Radar (Clean Before Campaign / Model Scoring)\n" + "\n".join(
                    f"- {a['detail_en']}" for a in _high_med[:4]
                )
                hygiene_sec_hi = "\n### डेटा सफ़ाई व आउटलायर अलर्ट (इस्तेमाल से पहले ध्यान दें)\n" + "\n".join(
                    f"- {a['detail_hi']}" for a in _high_med[:4]
                )
        v10_path = out_dir / "universal_strategy_playbook.json"
        if v10_path.exists():
            _v10 = json.loads(v10_path.read_text(encoding="utf-8"))
            if _v10.get("strategy_markdown_en"):
                causal_sec_en += "\n" + str(_v10["strategy_markdown_en"])
            if _v10.get("strategy_markdown_hi"):
                causal_sec_hi += "\n" + str(_v10["strategy_markdown_hi"])
    except Exception:
        pass

    # =========================================================================
    # Full Document Assembly
    # =========================================================================
    _snap_en = (
        f"Across **{total_records:,} {ent_en}** audited in your dataset, our system recorded **{target_count:,} conversions / positive responses ({rate_out_of_ten_phrase(target_rate_pct, 'en')})**, representing {cost_drag_en}.{temp_note_en}{multi_curr_warn_en}"
        if is_pos_conv
        else f"Across **{total_records:,} {ent_en}** audited in your dataset, our system found **{target_count:,} problem {ent_en} ({rate_out_of_ten_phrase(target_rate_pct, 'en')})**, generating {cost_drag_en}.{temp_note_en}{multi_curr_warn_en}"
    )
    _snap_hi = (
        f"आपके डेटा के कुल **{total_records:,} {ent_hi}** में से **{target_count:,} सफल कन्वर्ज़न / खरीदारी ({rate_out_of_ten_phrase(target_rate_pct, 'hi')})** दर्ज हुए — {cost_drag_hi}।{temp_note_hi}{multi_curr_warn_hi}"
        if is_pos_conv
        else f"Aapke check kiye gaye **{total_records:,} {ent_hi}** mein se, system ne **{target_count:,} samasya wale {ent_hi} ({rate_out_of_ten_phrase(target_rate_pct, 'hi')})** pakde hain, jisse {cost_drag_hi} ho raha hai.{temp_note_hi}{multi_curr_warn_hi}"
    )

    brief_en = f"""## 🇬🇧 Executive Business Summary (Plain English — Zero Jargon)

### 1. Business Health Snapshot
{_snap_en}

### 2. {"Where Are Conversions Concentrated?" if is_pos_conv else "Where Is the Bottleneck?"}
{bottleneck_en}

### 3. {"Key Propensity Threshold (Sweet-Spot Cutoff)" if is_pos_conv else "Danger Threshold (Red-Line)"}
{cliff_text_en}

### 4. Your 3 Strategic Choices (You Decide — We Don't Force Dictates)
{pathways_en}

### 5. Immediate Team Action Worklist (`actionable_priority_worklist.csv`)
- **Preventive Watch ({n_prev_watch:,} {"priority" if is_pos_conv else "high-risk"} {ent_en})**: Active {ent_en} queued for immediate outreach/review by your {vocab.get('action_owner_en', 'team')}.
- **Root-Cause & Recovery Audit ({n_loss_audit:,} {ent_en})**: Audited {ent_en} ranked by impact so your team moves fast.{hygiene_sec_en}{omni_sec_en}{causal_sec_en}
"""

    brief_hi = f"""## 🇮🇳 Business X-Ray Summary (Simple Hinglish — Seedhi Bhasha Mein)

### 1. Aaj Business Ki Asli Halat (Health Snapshot)
{_snap_hi}

### 2. {"Sabse Zyada Conversion Kahan Ho Raha Hai?" if is_pos_conv else "Sabse Bada Nuksan Kahan Ho Raha Hai?"}
{bottleneck_hi}

### 3. {"Kharidari / Safalta Ki Seema (Propensity Limit)" if is_pos_conv else "Khatre Ki Laal Rekha (Danger Limit)"}
{cliff_text_hi}

### 4. Aapke Paas 3 Imandar Raste Hain (Faisla Aapka — Koi Jabardasti Nahi)
{pathways_hi}

### 5. Aaj Subah Team Ko Kya Kaam Dein? (`actionable_priority_worklist.csv`)
- **{"Priority Queue" if is_pos_conv else "Bachav Soochi - Preventive Watch"} ({n_prev_watch:,} {ent_hi})**: आप की {vocab.get('action_owner_hi', 'team')} के लिए तुरंत कार्रवाई/रिव्यू सूची।
- **Root-Cause Audit ({n_loss_audit:,} {ent_hi})**: असर के हिसाब से चुने गए केस जिन पर टीम तुरंत काम कर सकती है।{hygiene_sec_hi}{omni_sec_hi}{causal_sec_hi}
"""

    full_brief_md = brief_en.strip() + "\n\n---\n\n" + brief_hi.strip() + "\n"
    summary_path = out_dir / "PLAIN_BUSINESS_SUMMARY.md"
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write(full_brief_md)

    print(f"[+] Plain Business Summary written to: {summary_path}")
    return summary_path
