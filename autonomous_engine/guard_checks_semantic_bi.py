"""
=============================================================================
ANTI-HALLUCINATION GUARD — CHECKS 9-20 (SEMANTIC MANIFEST, BI & CRITIC GATE)
=============================================================================
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json
import math
import re

import pandas as pd

try:
    from .common_utils import quote_sql_ident
    from .pii_scrubber import is_sensitive_column_name
    from .target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute,
    )
    from .semantic_contract import load_semantic_contract, resolve_canonical_with_contract
except ImportError:
    try:
        from common_utils import quote_sql_ident
        from pii_scrubber import is_sensitive_column_name
        from target_resolver import (
            resolve_canonical_target_and_cost,
            is_index_artifact,
            is_pseudo_numeric_identifier,
            is_synthetic_column,
            is_demographic_attribute,
        )
        from semantic_contract import load_semantic_contract, resolve_canonical_with_contract
    except ImportError:
        def quote_sql_ident(ident: str) -> str:
            return '"' + str(ident or "").replace('"', '""') + '"'
        def is_sensitive_column_name(col: str) -> bool:
            return False
        def is_index_artifact(col: str, series=None) -> bool:
            return False
        def is_pseudo_numeric_identifier(col: str, series=None) -> bool:
            return False
        def is_synthetic_column(col: str, blueprint=None) -> bool:
            return False
        def is_demographic_attribute(col: str) -> bool:
            return False
        def resolve_canonical_target_and_cost(df, blueprint=None):
            return {}
        def load_semantic_contract(*args, **kwargs):
            return None
        def resolve_canonical_with_contract(df, output_dir=None, blueprint=None, **kwargs):
            return resolve_canonical_target_and_cost(df, blueprint=blueprint)


def run_semantic_and_bi_checks(
    con: Any,
    out_path: Path,
    fact_parquet: Path,
    fact_cols: List[str],
    total_records: int,
    dossier_file: Path,
    dossier_text: str,
    bp_data: Dict[str, Any],
    target_col: str,
    target_stats: Dict[str, Any],
    physics_violations: List[str],
    *,
    evidence_profiles: Dict[str, tuple],
    require_complete_evidence: bool = False,
    evidence_profile: Optional[str] = None,
    expected_run_id: Optional[str] = None,
    expected_dataset_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Executes Checks 9-20 (Manifest, Worklist, Summary, Stage 7, V6/V7/V8, Principal Critic Checks 15-20)."""
    EVIDENCE_PROFILES = evidence_profiles
    _dom_chk: Dict[str, Any] = {}
    _omni_cost: Any = None
    # AUDIT CHECK 9: Enterprise Semantic Manifest, Live SQL Execution & Governance Checklist Gate
    active_profile = str(evidence_profile).strip().lower() if evidence_profile is not None else ("production" if require_complete_evidence else "minimal")
    if require_complete_evidence or evidence_profile is not None:
        if active_profile not in EVIDENCE_PROFILES:
            physics_violations.append(
                f"Check 9.0 Invalid Evidence Profile: '{active_profile}' is not in {sorted(EVIDENCE_PROFILES.keys())}!"
            )
        else:
            for req_artifact in EVIDENCE_PROFILES[active_profile]:
                art_path = out_path / req_artifact
                if not art_path.exists():
                    physics_violations.append(
                        f"Check 9.0 Missing Mandatory Evidence Artifact ({active_profile}): '{req_artifact}' not found in output directory!"
                    )
                elif art_path.stat().st_size == 0:
                    physics_violations.append(
                        f"Check 9.0 Empty Mandatory Evidence Artifact ({active_profile}): '{req_artifact}' is 0 bytes!"
                    )

    manifest_file = out_path / "semantic_metrics_manifest.json"
    m_data_loaded: Dict[str, Any] = {}
    if manifest_file.exists():
        try:
            with open(manifest_file, "r", encoding="utf-8") as mf:
                m_data = json.load(mf)
            if not isinstance(m_data, dict):
                raise ValueError("Manifest root must be a JSON object")
            m_data_loaded = m_data
            gov = m_data.get("governance", {})
            if gov.get("audited_fact_records") != total_records:
                physics_violations.append(
                    f"Semantic Manifest row count mismatch: manifest says {gov.get('audited_fact_records')} but DuckDB physical fact has {total_records} rows!"
                )
            if gov.get("cartesian_multiplicity_drift") != 0:
                physics_violations.append(
                    f"Semantic Manifest reports non-zero Cartesian drift: {gov.get('cartesian_multiplicity_drift')} rows!"
                )

            # 9.1 Verify non-zero target resolution when physical target column has variation
            t_out = m_data.get("target_outcome", {})
            m_target_col = t_out.get("column_name", "")
            m_adv_events = int(t_out.get("total_adverse_events", 0) or 0)
            m_polarity = str(t_out.get("target_polarity") or "").upper()
            if m_target_col and m_target_col in fact_cols:
                q_mt = quote_sql_ident(m_target_col)
                n_distinct_t = int(con.execute(f"SELECT COUNT(DISTINCT {q_mt}) FROM fact WHERE {q_mt} IS NOT NULL").fetchall()[0][0])
                if n_distinct_t >= 2 and m_adv_events == 0:
                    physics_violations.append(
                        f"Zero-Event Target Collapse in Semantic Manifest: '{m_target_col}' has {n_distinct_t} distinct values in Parquet, but total_adverse_events is 0!"
                    )

            # 9.1b UNRESOLVED polarity MUST NEVER assert maximize/minimize objective direction
            if m_polarity == "UNRESOLVED":
                for _ms in (m_data.get("certified_metrics") or []):
                    _mdir = str(_ms.get("direction") or "").lower()
                    if _mdir in ("maximize", "minimize"):
                        physics_violations.append(
                            f"Check 9.1b Unresolved Polarity Direction Violation ({_ms.get('id')}): target_polarity is UNRESOLVED, so direction MUST NOT be '{_mdir}'!"
                        )

            # 9.2 Physically execute every certified SQL formula in DuckDB and verify audited_value
            verified_ids = {
                "m_total_volume",
                "m_target_events",
                "m_adverse_capital_drag",
                "m_portfolio_volume",
                "m_actual_negative_profit",
                "m_gross_booking_value_exposure",
            }
            for metric_spec in m_data.get("certified_metrics", []):
                m_id = metric_spec.get("id", "")
                if m_id not in verified_ids:
                    continue
                sql_expr = metric_spec.get("sql_formula", "")
                audited_val = float(metric_spec.get("audited_value", 0.0) or 0.0)
                try:
                    phys_val_raw = con.execute(f"SELECT {sql_expr} FROM fact").fetchall()[0][0]
                    phys_val = float(phys_val_raw or 0.0)
                    tol = max(0.05, abs(audited_val) * 1e-6)
                    if abs(phys_val - audited_val) > tol:
                        physics_violations.append(
                            f"Manifest SQL Formula Mismatch ({m_id}): SQL '{sql_expr}' evaluated to {phys_val:,.2f} in DuckDB vs manifest audited_value {audited_val:,.2f}!"
                        )
                except Exception as sql_err:
                    physics_violations.append(
                        f"Manifest SQL Formula Execution Error ({m_id}): SQL '{sql_expr}' failed in DuckDB: {sql_err}"
                    )

            # 9.2b Direct Financial Exposure Cross-Verification against Physical DuckDB Fact Table
            f_exp = m_data.get("financial_exposure") or {}
            m_cost_col = str(f_exp.get("monetary_column") or f_exp.get("cost_column") or "").strip()
            if m_cost_col and m_cost_col in fact_cols:
                q_mc = quote_sql_ident(m_cost_col)
                if f_exp.get("total_portfolio_volume") is not None:
                    rep_vol = float(f_exp.get("total_portfolio_volume") or 0.0)
                    phys_sums = con.execute(
                        f"SELECT COALESCE(SUM(TRY_CAST({q_mc} AS DOUBLE)), 0), "
                        f"COALESCE(SUM(GREATEST(TRY_CAST({q_mc} AS DOUBLE), 0)), 0), "
                        f"COALESCE(SUM(ABS(TRY_CAST({q_mc} AS DOUBLE))), 0) FROM fact"
                    ).fetchall()[0]
                    valid_vol_refs = [float(x or 0.0) for x in phys_sums]
                    if not any(abs(rep_vol - ref) <= max(1.0, abs(ref) * 1e-4) for ref in valid_vol_refs):
                        physics_violations.append(
                            f"Check 9.2b Tampered Financial Portfolio Volume: manifest claims {rep_vol:,.2f} vs DuckDB physical sum {valid_vol_refs[0]:,.2f}!"
                        )
                if f_exp.get("total_adverse_capital_drag") is not None:
                    rep_drag = float(f_exp.get("total_adverse_capital_drag") or 0.0)
                    if rep_drag < -1e-6:
                        physics_violations.append(
                            f"Check 9.2b Negative Financial Exposure Violation: total_adverse_capital_drag={rep_drag:,.2f}!"
                        )
                    elif m_target_col and m_target_col in fact_cols:
                        q_mt2 = quote_sql_ident(m_target_col)
                        t_vals = {
                            str(r[0]).strip().lower()
                            for r in con.execute(f"SELECT DISTINCT CAST({q_mt2} AS VARCHAR) FROM fact WHERE {q_mt2} IS NOT NULL LIMIT 10").fetchall()
                        }
                        if t_vals and t_vals.issubset({"0", "1", "0.0", "1.0", "true", "false"}):
                            adv_sums = con.execute(
                                f"SELECT "
                                f"COALESCE(SUM(CASE WHEN LOWER(CAST({q_mt2} AS VARCHAR)) IN ('1','1.0','true') THEN TRY_CAST({q_mc} AS DOUBLE) ELSE 0 END), 0), "
                                f"COALESCE(SUM(CASE WHEN LOWER(CAST({q_mt2} AS VARCHAR)) IN ('1','1.0','true') THEN ABS(TRY_CAST({q_mc} AS DOUBLE)) ELSE 0 END), 0), "
                                f"COALESCE(SUM(CASE WHEN LOWER(CAST({q_mt2} AS VARCHAR)) IN ('1','1.0','true') THEN GREATEST(TRY_CAST({q_mc} AS DOUBLE), 0) ELSE 0 END), 0), "
                                f"COALESCE(SUM(CASE WHEN LOWER(CAST({q_mt2} AS VARCHAR)) IN ('1','1.0','true') THEN ABS(LEAST(TRY_CAST({q_mc} AS DOUBLE), 0)) ELSE 0 END), 0) "
                                f"FROM fact"
                            ).fetchall()[0]
                            valid_drag_refs = [float(x or 0.0) for x in adv_sums]
                            if not any(abs(rep_drag - ref) <= max(1.0, abs(ref) * 1e-4) for ref in valid_drag_refs):
                                physics_violations.append(
                                    f"Check 9.2b Tampered Financial Exposure / Capital Drag: manifest claims {rep_drag:,.2f} vs DuckDB physical adverse exposure {valid_drag_refs[1]:,.2f}!"
                                )
        except Exception as me:
            physics_violations.append(f"Semantic Manifest corrupted or invalid JSON: {me}")

    # 9.5 Run & Dataset Identity Consistency Gate
    obs_run_ids: Dict[str, str] = {}
    obs_ds_names: Dict[str, str] = {}
    if isinstance(bp_data, dict):
        if bp_data.get("run_id"):
            obs_run_ids["blueprint"] = str(bp_data["run_id"]).strip()
        if bp_data.get("dataset_name") or bp_data.get("fact_table"):
            obs_ds_names["blueprint"] = str(bp_data.get("dataset_name") or bp_data.get("fact_table")).strip()
    if m_data_loaded:
        _mg = m_data_loaded.get("governance") or {}
        if m_data_loaded.get("run_id") or _mg.get("run_id"):
            obs_run_ids["manifest"] = str(m_data_loaded.get("run_id") or _mg.get("run_id")).strip()
        if m_data_loaded.get("dataset_name") or _mg.get("dataset_name") or m_data_loaded.get("dataset_audited"):
            obs_ds_names["manifest"] = str(
                m_data_loaded.get("dataset_name") or _mg.get("dataset_name") or m_data_loaded.get("dataset_audited")
            ).strip()
    _ceg_id_p = out_path / "canonical_evidence_graph.json"
    if _ceg_id_p.exists():
        try:
            _ceg_id_j = json.loads(_ceg_id_p.read_text(encoding="utf-8"))
            if isinstance(_ceg_id_j, dict):
                _cs = _ceg_id_j.get("dataset_scope") or {}
                if _ceg_id_j.get("run_id") or _cs.get("run_id"):
                    obs_run_ids["canonical_evidence_graph"] = str(_ceg_id_j.get("run_id") or _cs.get("run_id")).strip()
                if _ceg_id_j.get("dataset_name") or _cs.get("dataset_name"):
                    obs_ds_names["canonical_evidence_graph"] = str(
                        _ceg_id_j.get("dataset_name") or _cs.get("dataset_name")
                    ).strip()
        except Exception:
            pass
    if len(set(obs_run_ids.values())) > 1:
        physics_violations.append(
            f"Check 9.5 Cross-Artifact Run Identity Conflict: conflicting run_id across artifacts {obs_run_ids}!"
        )
    if expected_run_id:
        exp_r = str(expected_run_id).strip()
        if not obs_run_ids or any(v != exp_r for v in obs_run_ids.values()):
            physics_violations.append(
                f"Check 9.5 Run Identity Mismatch: expected run_id='{exp_r}', observed={obs_run_ids}!"
            )
    if expected_dataset_name:
        exp_d = Path(str(expected_dataset_name).strip()).stem.lower()
        norm_ds = {k: Path(v).stem.lower() for k, v in obs_ds_names.items()}
        if not norm_ds or any(v != exp_d for v in norm_ds.values()):
            physics_violations.append(
                f"Check 9.5 Dataset Identity Mismatch: expected dataset='{expected_dataset_name}', observed={obs_ds_names}!"
            )

    # 9.3 Governance Checklist Physical Consistency Audit
    checklist_file = out_path / "CERTIFICATION_AUDIT_CHECKLIST.md"
    if checklist_file.exists():
        checklist_text = checklist_file.read_text(encoding="utf-8")
        col_claim = re.search(r'All\s+([0-9,]+)\s+columns physically exist', checklist_text)
        if col_claim:
            claimed_cols = int(col_claim.group(1).replace(",", ""))
            if claimed_cols != len(fact_cols):
                physics_violations.append(
                    f"Certification Checklist column mismatch: Checklist claims {claimed_cols} columns, physical Parquet has {len(fact_cols)} columns!"
                )
        drift_claim = re.search(r'`([0-9,]+)`\s*input rows\s*(?:&rarr;|->|→)\s*`([0-9,]+)`\s*fact rows', checklist_text)
        if drift_claim:
            in_r = int(drift_claim.group(1).replace(",", ""))
            out_r = int(drift_claim.group(2).replace(",", ""))
            if in_r != total_records or out_r != total_records:
                physics_violations.append(
                    f"Certification Checklist row count mismatch: Checklist claims {in_r:,} -> {out_r:,} rows, physical Parquet has {total_records:,} rows!"
                )

    # 9.4 Interactive HTML Dashboard Script-Breakout / XSS Integrity Check
    html_file = out_path / "enterprise_interactive_dashboard.html"
    if html_file.exists():
        html_text = html_file.read_text(encoding="utf-8")
        n_open_script = len(re.findall(r'<script\b', html_text, re.IGNORECASE))
        n_close_script = len(re.findall(r'</script>', html_text, re.IGNORECASE))
        if n_open_script != n_close_script:
            physics_violations.append(
                f"Dashboard HTML Script Tag Imbalance (Potential XSS breakout): {n_open_script} <script> tags vs {n_close_script} </script> tags!"
            )

    # -------------------------------------------------------------------------
    # 10. Business Product Deliverables Audit (Check 10)
    # -------------------------------------------------------------------------
    # 10.1 Actionable Priority Worklist Audit
    worklist_file = out_path / "actionable_priority_worklist.csv"
    if worklist_file.exists():
        try:
            df_worklist = pd.read_csv(worklist_file)
            if len(df_worklist) > 0:
                # Find physical primary key column
                meta_cols = {
                    "priority_rank", "action_queue", "_is_target_event",
                    "empirical_cohort_risk_pct", "monetary_exposure",
                    "exposure_column_source", "primary_risk_reason", "recommended_next_step"
                }
                pk_candidates = [c for c in df_worklist.columns if c not in meta_cols and c in fact_cols]
                if pk_candidates:
                    wl_pk = pk_candidates[0]
                    q_pk = quote_sql_ident(wl_pk)
                    con.register("df_worklist_temp", df_worklist)
                    # Allow exact physical match OR exact OWASP CWE-1236 leading apostrophe neutralization
                    # on formula-prefixed primary keys (=, +, -, @, tab, CR) exported safely to Excel CSV.
                    unmatched_keys = int(con.execute(f"""
                        SELECT COUNT(*) FROM df_worklist_temp w
                        LEFT JOIN fact f ON (
                            CAST(w.{q_pk} AS VARCHAR) = CAST(f.{q_pk} AS VARCHAR)
                            OR (
                                LEFT(CAST(w.{q_pk} AS VARCHAR), 1) = ''''
                                AND SUBSTR(CAST(w.{q_pk} AS VARCHAR), 2) = CAST(f.{q_pk} AS VARCHAR)
                                AND SUBSTR(CAST(w.{q_pk} AS VARCHAR), 2, 1) IN ('=', '+', '-', '@', CHR(9), CHR(13))
                            )
                        )
                        WHERE w.{q_pk} IS NOT NULL AND f.{q_pk} IS NULL
                    """).fetchall()[0][0])
                    if unmatched_keys > 0:
                        physics_violations.append(
                            f"Worklist Physical Lineage Breach: {unmatched_keys} rows in actionable_priority_worklist.csv have primary keys not found in bi_ready_fact.parquet!"
                        )

                # Verify queue separation
                if "action_queue" in df_worklist.columns and "_is_target_event" in df_worklist.columns:
                    prev_bad = df_worklist[
                        (df_worklist["action_queue"] == "PREVENTIVE_RETENTION_WATCH") &
                        (df_worklist["_is_target_event"] == 1)
                    ]
                    if len(prev_bad) > 0:
                        physics_violations.append(
                            f"Worklist Queue Contamination: {len(prev_bad)} rows in PREVENTIVE_RETENTION_WATCH have _is_target_event == 1!"
                        )
                    rec_bad = df_worklist[
                        (df_worklist["action_queue"] == "REALIZED_LOSS_RECOVERY_AUDIT") &
                        (df_worklist["_is_target_event"] == 0)
                    ]
                    if len(rec_bad) > 0:
                        physics_violations.append(
                            f"Worklist Queue Contamination: {len(rec_bad)} rows in REALIZED_LOSS_RECOVERY_AUDIT have _is_target_event == 0!"
                        )

                # Verify zero sensitive PII columns leaked in worklist
                for c in df_worklist.columns:
                    if is_sensitive_column_name(c):
                        physics_violations.append(
                            f"Worklist PII Leak: Column '{c}' in actionable_priority_worklist.csv matches sensitive PII pattern!"
                        )

                # Verify monetary exposure validity when cost_col is None
                df_fact_audit = pd.read_parquet(fact_parquet)
                canonical_audit = resolve_canonical_with_contract(df_fact_audit, output_dir=out_path, blueprint=bp_data)
                if not canonical_audit.get("cost_col"):
                    if "monetary_exposure" in df_worklist.columns:
                        fake_nums = df_worklist["monetary_exposure"].dropna()
                        if len(fake_nums) > 0:
                            physics_violations.append(
                                f"Worklist Fabricated Currency: Dataset has no physical monetary column, but {len(fake_nums)} rows in actionable_priority_worklist.csv have monetary_exposure values!"
                            )

                # Verify Demographic Bias: if operational categorical columns exist, primary_risk_reason must not cite gender/sex
                demographic_tokens = {'sex', 'gender', 'genero', 'race', 'ethnicity', 'marital_status', 'religion', 'nationality'}
                op_cats = [
                    c for c in df_fact_audit.columns
                    if 2 <= df_fact_audit[c].nunique() <= 40
                    and c.lower().strip() not in demographic_tokens
                    and not is_index_artifact(c, df_fact_audit[c])
                    and not is_pseudo_numeric_identifier(c, df_fact_audit[c])
                    and not is_synthetic_column(c)
                    and c not in (canonical_audit.get("target_col"), canonical_audit.get("cost_col"), "_is_target_event")
                ]
                if len(op_cats) > 0 and "primary_risk_reason" in df_worklist.columns:
                    reasons_sample = " ".join(df_worklist["primary_risk_reason"].dropna().head(50)).lower()
                    for dtok in ("genero=", "gender=", "sex="):
                        if f"cohort {dtok}" in reasons_sample:
                            physics_violations.append(
                                f"Worklist Demographic Bias Violation: Dataset has operational categorical dimensions ({op_cats[:3]}), but actionable_priority_worklist.csv used protected demographic attribute '{dtok}' in primary_risk_reason!"
                            )
                            break
        except Exception as we:
            physics_violations.append(f"Actionable Worklist Audit Error: {we}")

    # 10.2 Plain Business Summary Audit
    plain_summary_file = out_path / "PLAIN_BUSINESS_SUMMARY.md"
    if plain_summary_file.exists():
        try:
            sum_text = plain_summary_file.read_text(encoding="utf-8")
            if len(sum_text.strip()) < 50:
                physics_violations.append("Plain Business Summary is empty or too short!")
            if "Executive Business Summary" not in sum_text:
                physics_violations.append("Plain Business Summary missing English section!")
            if "Business X-Ray Summary" not in sum_text and "बिज़नेस एक्स-रे सारांश" not in sum_text:
                physics_violations.append("Plain Business Summary missing Hinglish section!")

            # Fail on ungrounded 'N/A' or 0.00% rate in bottleneck identification
            if "= 'N/A'" in sum_text or '= "N/A"' in sum_text:
                physics_violations.append("Plain Business Summary Hallucination: Contains ungrounded bottleneck '= 'N/A'' placeholder!")
            if "highest failure rate at **0.00%**" in sum_text or "highest failure rate at 0.00%" in sum_text:
                adv_cnt = int(target_stats.get("adverse_count", 0))
                if adv_cnt > 0:
                    physics_violations.append(f"Plain Business Summary Hallucination: Reports 0.00% highest failure rate when dataset has {adv_cnt} adverse events!")

            # Verify physical numerical grounding: total_records and adverse count must appear
            total_rec_str = f"{total_records:,}"
            if total_rec_str not in sum_text:
                physics_violations.append(f"Plain Business Summary Grounding Breach: Audited total physical record count '{total_rec_str}' not found in PLAIN_BUSINESS_SUMMARY.md!")

            if target_col and "adverse_count" in target_stats:
                adv_cnt = int(target_stats["adverse_count"])
                if adv_cnt > 0 and f"{adv_cnt:,}" not in sum_text:
                    physics_violations.append(f"Plain Business Summary Grounding Breach: Audited adverse event count '{adv_cnt:,}' not found in PLAIN_BUSINESS_SUMMARY.md!")

            # Verify zero scientific p-value notation leaked into plain non-coder summary
            if re.search(r'p\s*=\s*\d+\.\d+e[+-]\d+', sum_text, re.IGNORECASE):
                physics_violations.append("Plain Business Summary Jargon Leak: Raw scientific notation p-value ('p = ...e+...') leaked into non-coder summary!")

            # Verify Block 2 bottleneck rate AND rest-of-business rate against physical Parquet data
            df_fact_sum_audit = pd.read_parquet(fact_parquet)
            canon_sum = resolve_canonical_with_contract(df_fact_sum_audit, output_dir=out_path, blueprint=bp_data)
            s_bin_sum = canon_sum["binary_target"]
            phys_op_cols = [
                c for c in df_fact_sum_audit.columns
                if 2 <= df_fact_sum_audit[c].nunique(dropna=True) <= 25
                and not is_synthetic_column(c, bp_data)
                and not is_index_artifact(c, df_fact_sum_audit[c])
                and not is_pseudo_numeric_identifier(c, df_fact_sum_audit[c])
                and c not in (canon_sum.get("target_col"), canon_sum.get("cost_col"), "_is_target_event")
            ]

            b_match = re.search(
                r"Group\s+`([^`]+)`\s*=\s*\*\*'([^']+)'\*\*\s+has the highest failure rate at\s+\*\*([0-9.]+)%\*\*\s+\(compared to\s+([0-9.]+)%\s+across the rest of the business\)",
                sum_text
            )
            if b_match:
                b_col, b_seg = b_match.group(1), b_match.group(2)
                claimed_seg_r = float(b_match.group(3))
                claimed_rest_r = float(b_match.group(4))
                is_valid_tier = b_col.endswith('_tier') and b_col[:-5] in fact_cols
                if b_col not in fact_cols and not is_valid_tier:
                    physics_violations.append(f"Plain Business Summary Column Hallucination: Bottleneck column '{b_col}' does not exist in physical Parquet!")
                else:
                    if is_synthetic_column(b_col, bp_data) and len(phys_op_cols) > 0 and not is_valid_tier:
                        physics_violations.append(f"Plain Business Summary Synthetic Leak: Bottleneck used synthetic column '{b_col}' when physical columns exist!")
                    
                    if b_col in df_fact_sum_audit.columns:
                        seg_series = df_fact_sum_audit[b_col]
                    elif (out_path / "bi_enriched_fact.parquet").exists():
                        try:
                            df_enrich = pd.read_parquet(out_path / "bi_enriched_fact.parquet")
                            seg_series = df_enrich[b_col] if b_col in df_enrich.columns else pd.Series(dtype=str)
                        except Exception:
                            seg_series = pd.Series(dtype=str)
                    else:
                        seg_series = pd.Series(dtype=str)

                    if len(seg_series) > 0:
                        seg_m = (seg_series.astype(str) == b_seg)
                        n_s = int(seg_m.sum())
                        k_s = int(s_bin_sum[seg_m].sum())
                        phys_seg_r = round((k_s / max(1, n_s)) * 100.0, 2)
                        n_o = max(1, len(df_fact_sum_audit) - n_s)
                        k_o = max(0, int(s_bin_sum.sum()) - k_s)
                        phys_rest_r = round((k_o / n_o) * 100.0, 2)
                        if abs(claimed_seg_r - phys_seg_r) > 0.25 or abs(claimed_rest_r - phys_rest_r) > 0.25:
                            physics_violations.append(
                                f"Plain Business Summary Cross-Wired Rate Mismatch on '{b_col}={b_seg}': Claimed {claimed_seg_r:.2f}% vs {claimed_rest_r:.2f}% rest, physical truth is {phys_seg_r:.2f}% vs {phys_rest_r:.2f}% rest!"
                            )

            # Verify Circuit-Breaker honesty & Dossier Non-Synthetic Bottleneck:
            dossier_file = out_path / "DATA_XRAY_EXECUTIVE_DOSSIER.md"
            if dossier_file.exists():
                dos_text = dossier_file.read_text(encoding="utf-8")
                dos_cand = re.search(r"Highest-Observed Candidate Segment\*\*:\s*\*\*`([^`=]+?)\s*(?:=|\bin\b)", dos_text)
                if dos_cand and len(phys_op_cols) > 0:
                    cand_col_dos = dos_cand.group(1).strip()
                    if is_synthetic_column(cand_col_dos, bp_data):
                        physics_violations.append(
                            f"Dossier Synthetic Bottleneck Leak: Strategic Decision Matrix selected Stage 3 synthetic column '{cand_col_dos}' instead of raw physical dimensions ({phys_op_cols[:3]})!"
                        )
                if "Statistical Circuit-Breaker ACTIVE" in dos_text or "CIRCUIT-BREAKER TRIPPED" in dos_text or "CapEx Frozen" in dos_text:
                    if not re.search(r'(?:NT\$|R\$|[€£$₹¥])0\b', sum_text):
                        physics_violations.append("Plain Business Summary Circuit-Breaker Contradiction: Dossier tripped Circuit-Breaker but PLAIN_BUSINESS_SUMMARY.md lacks $0 Spend Warning!")
                    for prohibited in ("15% reduction", "35% reduction", "65% failure reduction"):
                        if prohibited in sum_text:
                            physics_violations.append(f"Plain Business Summary Circuit-Breaker Contradiction: Promised '{prohibited}' when Statistical Circuit-Breaker froze CapEx!")
                redline_m = re.search(r"Key Operational Red-Line\*\*:\s*In metric\s*`([^`]+)`", sum_text)
                if redline_m:
                    rl_col = redline_m.group(1).strip()
                    noise_pat = r"#### Feature:\s*`" + re.escape(rl_col) + r"`[\s\S]{0,300}?Uniform Noise\s*—\s*Not Significant"
                    if re.search(noise_pat, dos_text):
                        physics_violations.append(
                            f"Plain Business Summary Red-Line Noise Contradiction: Reported `{rl_col}` as a Key Operational Red-Line when Dossier proves `{rl_col}` is Uniform Noise (p >= 0.05)!"
                        )
        except Exception as se:
            physics_violations.append(f"Plain Business Summary Audit Error: {se}")

    # 10.3 Temporal Trend Summary Audit
    temporal_file = out_path / "temporal_trend_summary.json"
    if temporal_file.exists():
        try:
            temp_data = json.loads(temporal_file.read_text(encoding="utf-8"))
            if temp_data.get("is_temporal_dataset"):
                date_col = temp_data.get("date_column")
                if date_col and date_col not in fact_cols:
                    physics_violations.append(
                        f"Temporal Trend Column Mismatch: date_column '{date_col}' not found in physical Parquet columns!"
                    )
                periods = temp_data.get("periods", [])
                sum_records = sum(int(p.get("total_records", 0)) for p in periods)
                if sum_records > total_records:
                    physics_violations.append(
                        f"Temporal Trend Record Overflow: Sum of period records ({sum_records:,}) exceeds total physical records ({total_records:,})!"
                    )
        except Exception as te:
            physics_violations.append(f"Temporal Trend Summary Audit Error: {te}")

    # -------------------------------------------------------------------------
    # 11. Stage 7 Bespoke Dashboard & Design Blueprint Audit (Check 11)
    # -------------------------------------------------------------------------
    bespoke_html_file = out_path / "bespoke_executive_dashboard.html"
    design_bp_file = out_path / "dashboard_design_blueprint.json"

    if bespoke_html_file.exists() or design_bp_file.exists():
        try:
            if not bespoke_html_file.exists():
                physics_violations.append("Stage 7 Audit Failure: dashboard_design_blueprint.json exists but bespoke_executive_dashboard.html is missing!")
            elif not design_bp_file.exists():
                physics_violations.append("Stage 7 Audit Failure: bespoke_executive_dashboard.html exists but dashboard_design_blueprint.json is missing!")
            else:
                b_html = bespoke_html_file.read_text(encoding="utf-8")
                bp_data_7 = json.loads(design_bp_file.read_text(encoding="utf-8"))

                # 11.1 XSS & Zero-CDN Gate
                n_open_s = len(re.findall(r'<script\b', b_html, re.IGNORECASE))
                n_close_s = len(re.findall(r'</script>', b_html, re.IGNORECASE))
                if n_open_s != n_close_s:
                    physics_violations.append(
                        f"Bespoke Dashboard Script Imbalance: {n_open_s} <script> vs {n_close_s} </script> tags (Potential XSS breakout)!"
                    )

                if re.search(r'<script\b[^>]*\bsrc\s*=\s*[\'"]https?://', b_html, re.IGNORECASE):
                    physics_violations.append("Bespoke Dashboard Zero-CDN Breach: External <script src='http...'> detected! Stage 7 HTML must be 100% self-contained.")
                if re.search(r'<link\b[^>]*\bhref\s*=\s*[\'"]https?://', b_html, re.IGNORECASE):
                    physics_violations.append("Bespoke Dashboard Zero-CDN Breach: External <link href='http...'> detected! Stage 7 HTML must be 100% self-contained.")
                if re.search(r'@import\s+(?:url\s*\(\s*)?[\'"]?https?://', b_html, re.IGNORECASE):
                    physics_violations.append("Bespoke Dashboard Zero-CDN Breach: External CSS @import url('http...') detected! Stage 7 HTML must be 100% self-contained.")
                if float(bp_data_7.get("dfii_score", 0)) < 11.0:
                    physics_violations.append(f"Bespoke Dashboard DFII Below Threshold: dfii_score={bp_data_7.get('dfii_score')} (< 11.0)!")

                # 11.2 Mathematical Grounding & Micro-Cube Invariants
                payload_match = re.search(r'const\s+DASHBOARD_PAYLOAD\s*=\s*/\*__DXR_PAYLOAD_START__\*/([\s\S]*?)/\*__DXR_PAYLOAD_END__\*/\s*;', b_html)
                if not payload_match:
                    physics_violations.append("Bespoke Dashboard Payload Missing: /*__DXR_PAYLOAD_START__*/ delimiter not found in HTML!")
                else:
                    payload_7 = json.loads(payload_match.group(1))
                    g_kpis = payload_7.get("global_kpis", {})

                    df_fact_audit_7 = pd.read_parquet(fact_parquet)
                    canon_audit_7 = resolve_canonical_with_contract(df_fact_audit_7, output_dir=out_path, blueprint=bp_data)
                    phys_target_cnt = int(canon_audit_7["binary_target"].sum())

                    # Verify total records & adverse count
                    if g_kpis.get("total_records") != total_records:
                        physics_violations.append(
                            f"Bespoke Dashboard Total Records Mismatch: Claimed {g_kpis.get('total_records')}, physical Parquet has {total_records}!"
                        )

                    if g_kpis.get("adverse_events") != phys_target_cnt:
                        physics_violations.append(
                            f"Bespoke Dashboard Adverse Events Mismatch: Claimed {g_kpis.get('adverse_events')}, physical truth is {phys_target_cnt}!"
                        )

                    phys_adv_rate = round((phys_target_cnt / max(1, total_records)) * 100.0, 2)
                    if abs(float(g_kpis.get("adverse_rate_pct", 0.0)) - phys_adv_rate) > 0.05:
                        physics_violations.append(
                            f"Bespoke Dashboard Failure Rate Mismatch: Claimed {g_kpis.get('adverse_rate_pct')}%, physical truth is {phys_adv_rate}%!"
                        )

                    # Micro-Cube Multiplicity Drift Assertion
                    cube_slices = payload_7.get("cube_slices", [])
                    if not cube_slices:
                        physics_violations.append("Bespoke Dashboard Micro-Cube Empty: cube_slices is empty!")
                    else:
                        cube_vol = sum(int(s.get("volume", 0)) for s in cube_slices)
                        cube_ev = sum(int(s.get("adverse_events", 0)) for s in cube_slices)
                        if cube_vol != total_records:
                            physics_violations.append(
                                f"Bespoke Dashboard Micro-Cube Multiplicity Drift: Sum of cube volume ({cube_vol}) != total physical records ({total_records})!"
                            )
                        if cube_ev != phys_target_cnt:
                            physics_violations.append(
                                f"Bespoke Dashboard Micro-Cube Event Drift: Sum of cube adverse events ({cube_ev}) != physical adverse events ({phys_target_cnt})!"
                            )

                    # Monetary exposure check
                    real_cost_col_7 = canon_audit_7.get("cost_col")
                    sel_panels = set(payload_7.get("selected_panels", []))

                    if real_cost_col_7:
                        phys_adv_drag = float(df_fact_audit_7.loc[canon_audit_7["binary_target"] == 1, real_cost_col_7].sum())
                        claimed_drag = float(g_kpis.get("adverse_capital_drag", 0.0))
                        if abs(claimed_drag - phys_adv_drag) > 0.05:
                            physics_violations.append(
                                f"Bespoke Dashboard Adverse Drag Mismatch: Claimed ${claimed_drag:,.2f}, physical truth is ${phys_adv_drag:,.2f}!"
                            )
                    else:
                        if g_kpis.get("has_monetary_ledger") is True:
                            physics_violations.append("Bespoke Dashboard Fake Monetary Ledger: Dataset has no physical monetary column, but has_monetary_ledger is True!")
                        if "pareto_loss_waterfall" in sel_panels:
                            physics_violations.append("Bespoke Dashboard Fake Waterfall: pareto_loss_waterfall was selected on non-monetary dataset!")

                    # 11.3 Panel Selection & Governance Honesty
                    temp_f_7 = out_path / "temporal_trend_summary.json"
                    is_temporal_7 = False
                    if temp_f_7.exists():
                        try:
                            t_info = json.loads(temp_f_7.read_text(encoding="utf-8"))
                            is_temporal_7 = bool(t_info.get("is_temporal_dataset") and len(t_info.get("periods", [])) >= 2)
                        except Exception:
                            pass
                    if not is_temporal_7 and "temporal_momentum_ribbon" in sel_panels:
                        physics_violations.append("Bespoke Dashboard Panel Hallucination: temporal_momentum_ribbon was selected on non-temporal dataset!")

                    # Verify every selected panel has an active renderer in HTML (no dropped panels)
                    renderer_map_7 = {
                        "temporal_momentum_ribbon": "renderTemporalChart",
                        "pareto_loss_waterfall": "renderParetoChart",
                        "segment_vulnerability_lollipop": "renderLollipopChart",
                        "secondary_cross_tab_heatmap": "renderCrossTabHeatmap",
                        "exposure_vs_risk_bubble": "renderExposureBubbleChart",
                        "nonlinear_cliff_step_area": "renderCliffChart",
                        "orthogonal_2x2_quadrant": "render2x2Quadrant",
                        "triage_efficiency_frontier": "renderTriageYieldChart",
                        "what_if_counterfactual_simulator": "initWhatIfSimulator",
                        "actionable_worklist_explorer": "initWorklistExplorer",
                    }
                    for sp_id in sel_panels:
                        req_fn = renderer_map_7.get(sp_id)
                        if req_fn and req_fn not in b_html:
                            physics_violations.append(f"Bespoke Dashboard Dropped Panel: '{sp_id}' selected in blueprint/payload but renderer '{req_fn}' is missing in HTML!")

                    # Verify What-If ROI model physical grounding (no $0.00 bug on monetary & no fake $ on non-monetary)
                    wm_7 = payload_7.get("what_if_model", {})
                    cb_7 = payload_7.get("circuit_breaker", {})
                    if real_cost_col_7 and not cb_7.get("active", False) and phys_target_cnt > 0:
                        if float(wm_7.get("avg_cost_per_event", 0.0)) <= 0.0 and float(g_kpis.get("adverse_capital_drag", 0.0)) > 0.0:
                            physics_violations.append("Bespoke Dashboard Broken What-If Simulator: Monetary dataset has positive adverse drag, yet what_if_model.avg_cost_per_event <= 0.0!")
                    elif not real_cost_col_7 and float(wm_7.get("avg_cost_per_event", 0.0)) != 0.0:
                        physics_violations.append("Bespoke Dashboard Fake What-If Currency: Non-monetary dataset has non-zero avg_cost_per_event!")

                    # Primary & Secondary slicer dimension validation
                    sec_dim_7 = payload_7.get("sec_dim_name")
                    if sec_dim_7 and sec_dim_7 in df_fact_audit_7.columns:
                        if is_synthetic_column(sec_dim_7, bp_data):
                            physics_violations.append(f"Bespoke Dashboard Synthetic Dimension Leak: Secondary slicer used synthetic column '{sec_dim_7}'!")
                        if is_demographic_attribute(sec_dim_7):
                            physics_violations.append(f"Bespoke Dashboard Demographic Bias: Secondary slicer used demographic attribute '{sec_dim_7}'!")

                    # Primary slicer dimension validation
                    prim_dim_7 = payload_7.get("prim_dim_name")
                    if prim_dim_7 and prim_dim_7 in df_fact_audit_7.columns:
                        if is_synthetic_column(prim_dim_7, bp_data):
                            physics_violations.append(f"Bespoke Dashboard Synthetic Dimension Leak: Primary slicer used synthetic column '{prim_dim_7}'!")
                        if is_demographic_attribute(prim_dim_7):
                            demographic_tokens = {'sex', 'gender', 'genero', 'race', 'ethnicity', 'marital_status', 'religion', 'nationality'}
                            op_cats_7 = [
                                c for c in df_fact_audit_7.columns
                                if 2 <= df_fact_audit_7[c].nunique() <= 40
                                and c.lower().strip() not in demographic_tokens
                                and not is_index_artifact(c, df_fact_audit_7[c])
                                and not is_pseudo_numeric_identifier(c, df_fact_audit_7[c])
                                and not is_synthetic_column(c)
                                and c not in (canon_audit_7.get("target_col"), canon_audit_7.get("cost_col"), "_is_target_event")
                            ]
                            if len(op_cats_7) > 0:
                                physics_violations.append(f"Bespoke Dashboard Demographic Bias: Primary slicer used demographic attribute '{prim_dim_7}' when operational dimensions ({op_cats_7[:2]}) exist!")
        except Exception as dbe:
            physics_violations.append(f"Bespoke Dashboard Audit Error: {dbe}")

    # -------------------------------------------------------------------------
    # 12. V6.0 Category Intelligence Physical Truth & Zero Fake Currency Audit (Check 12)
    # -------------------------------------------------------------------------
    cat_intel_file = out_path / "category_intelligence_report.json"
    if cat_intel_file.exists():
        try:
            cat_j = json.loads(cat_intel_file.read_text(encoding="utf-8"))
            cat_rows = int(cat_j.get("audited_fact_records", -1))
            if cat_rows >= 0 and cat_rows != total_records:
                physics_violations.append(
                    f"Category Intelligence Row Drift: audited_fact_records={cat_rows:,} != physical Parquet rows={total_records:,}!"
                )
            cat_is_fin = bool(cat_j.get("is_financial", False))
            if not cat_is_fin:
                for ck in cat_j.get("computed_kpis", []):
                    fv = str(ck.get("formatted_value") or "")
                    if any(sym_ch in fv for sym_ch in ("$", "₹", "€", "£")):
                        physics_violations.append(
                            f"Category Intelligence Fake Currency Leak: Non-monetary dataset emitted currency in KPI '{ck.get('id')}': '{fv}'!"
                        )
            for ck in cat_j.get("computed_kpis", []):
                val_k = ck.get("value")
                if val_k is None or not isinstance(val_k, (int, float)) or not math.isfinite(float(val_k)):
                    physics_violations.append(
                        f"Category Intelligence Non-Finite KPI: KPI '{ck.get('id')}' has invalid value '{val_k}'!"
                    )
        except Exception as cie_err:
            physics_violations.append(f"Category Intelligence Audit Error: {cie_err}")

    # -------------------------------------------------------------------------
    # 13. V7.0 Proactive Anomaly Radar & Voice Brief Truth Audit (Check 13)
    # -------------------------------------------------------------------------
    radar_file = out_path / "proactive_anomaly_report.json"
    if radar_file.exists():
        try:
            rad_j = json.loads(radar_file.read_text(encoding="utf-8"))
            rad_rows = int(rad_j.get("audited_fact_records", -1))
            if rad_rows >= 0 and rad_rows != total_records:
                physics_violations.append(
                    f"Proactive Anomaly Radar Row Drift: audited_fact_records={rad_rows:,} != physical Parquet rows={total_records:,}!"
                )
            rad_is_fin = bool(rad_j.get("is_financial", False))
            if not rad_is_fin:
                proj_r = rad_j.get("forward_risk_projection") or {}
                for txt_fld in (rad_j.get("headline_en"), rad_j.get("headline_hi"), proj_r.get("formatted_range"), proj_r.get("note_en")):
                    if txt_fld and any(sc in str(txt_fld) for sc in ("$", "₹", "€", "£")):
                        physics_violations.append(
                            f"Proactive Anomaly Radar Fake Currency Leak: Non-monetary dataset emitted currency in '{txt_fld}'!"
                        )
            for p_it in rad_j.get("period_series", []):
                if not math.isfinite(float(p_it.get("modified_z", 0.0))) or not math.isfinite(float(p_it.get("adverse_rate_pct", 0.0))):
                    physics_violations.append(
                        f"Proactive Anomaly Radar Non-Finite Metric in period '{p_it.get('period')}'!"
                    )
            for c_it in rad_j.get("accelerating_cohorts", []):
                if not math.isfinite(float(c_it.get("delta_pp", 0.0))) or not math.isfinite(float(c_it.get("fdr_q_value", 0.0))):
                    physics_violations.append(
                        f"Proactive Anomaly Radar Non-Finite Cohort Metric for '{c_it.get('segment')}'!"
                    )
        except Exception as rad_err:
            physics_violations.append(f"Proactive Anomaly Radar Audit Error: {rad_err}")

    vb_file = out_path / "voice_brief_script.json"
    if vb_file.exists():
        try:
            vb_j = json.loads(vb_file.read_text(encoding="utf-8"))
            vb_rows = int(vb_j.get("audited_fact_records", -1))
            if vb_rows >= 0 and vb_rows != total_records:
                physics_violations.append(
                    f"Voice Brief Row Drift: audited_fact_records={vb_rows:,} != physical Parquet rows={total_records:,}!"
                )
            if not bool(vb_j.get("pii_scrubbed", False)):
                physics_violations.append("Voice Brief PII Guard Breach: pii_scrubbed flag is not True!")
            if not bool(vb_j.get("is_financial", False)):
                for fld in ("full_script_en", "full_script_hi", "whatsapp_share_en", "whatsapp_share_hi"):
                    val_s = str(vb_j.get(fld) or "")
                    if any(sc in val_s for sc in ("$", "₹", "€", "£")):
                        physics_violations.append(
                            f"Voice Brief Fake Currency Leak: Non-monetary dataset emitted currency in '{fld}'!"
                        )
        except Exception as vb_err:
            physics_violations.append(f"Voice Brief Audit Error: {vb_err}")

    # -------------------------------------------------------------------------
    # 14. V8.0 Udhaar / Cashflow Recovery Physical Truth Audit (Check 14)
    # -------------------------------------------------------------------------
    cf_file = out_path / "cashflow_udhaar_report.json"
    if cf_file.exists():
        try:
            cf_j = json.loads(cf_file.read_text(encoding="utf-8"))
            cf_rows = int(cf_j.get("audited_fact_records", -1))
            if cf_rows >= 0 and cf_rows != total_records:
                physics_violations.append(
                    f"Cashflow Udhaar Row Drift: audited_fact_records={cf_rows:,} != physical Parquet rows={total_records:,}!"
                )
            cf_is_fin = bool(cf_j.get("is_financial", False))
            if not cf_is_fin and bool(cf_j.get("is_applicable", False)):
                physics_violations.append("Cashflow Udhaar Fake Currency Violation: Non-monetary dataset marked applicable!")
            b_sum = sum(int(b.get("count", 0)) for b in cf_j.get("aging_buckets", []))
            if b_sum > total_records:
                physics_violations.append(
                    f"Cashflow Udhaar Aging Sum Breach: aging bucket count sum={b_sum:,} > total_records={total_records:,}!"
                )
            for b in cf_j.get("aging_buckets", []):
                if not math.isfinite(float(b.get("amount", 0.0))):
                    physics_violations.append(f"Cashflow Udhaar Non-Finite Bucket Amount in '{b.get('id')}'!")
        except Exception as cf_err:
            physics_violations.append(f"Cashflow Udhaar Audit Error: {cf_err}")

    # -------------------------------------------------------------------------
    # 15-20. V9.0 PRINCIPAL REVIEWER CRITIC GATE (Semantic, Join, Ratio, Actionability & Honesty)
    # -------------------------------------------------------------------------
    try:
        try:
            from .column_semantic_profiler import (
                is_valid_monetary_column,
                is_immutable_or_geo_column,
                resolve_unified_domain,
            )
        except ImportError:
            from column_semantic_profiler import (
                is_valid_monetary_column,
                is_immutable_or_geo_column,
                resolve_unified_domain,
            )

        # Check 15: Semantic Money Gate (Blocks Flight numbers, IDs, Time, Coordinates masquerading as $)
        omni_p = out_path / "omni_leak_report.json"
        omni_j = {}
        if omni_p.exists():
            try:
                omni_j = json.loads(omni_p.read_text(encoding="utf-8"))
            except Exception:
                omni_j = {}
        _omni_cost = omni_j.get("cost_col")
        if _omni_cost and not is_valid_monetary_column(str(_omni_cost)):
            physics_violations.append(
                f"Check 15 Semantic Money Violation: Non-monetary column '{_omni_cost}' treated as currency ledger!"
            )

        # Check 16: Join Coverage & Garbage-Join Gate
        ja_p = out_path / "join_audit_report.json"
        if ja_p.exists():
            try:
                ja_j = json.loads(ja_p.read_text(encoding="utf-8"))
                for jrec in (ja_j.get("joins") or []):
                    if jrec.get("status") == "VERIFIED" and float(jrec.get("match_rate_pct", 0.0)) < 20.0:
                        physics_violations.append(
                            f"Check 16 Garbage Join Violation: Table '{jrec.get('table')}' marked VERIFIED with only {jrec.get('match_rate_pct')}% match!"
                        )
            except Exception as ja_err:
                physics_violations.append(f"Check 16 Join Audit Parse Error: {ja_err}")

        # Check 17: Risk Multiplier Arithmetic Sanity Gate (Kills tuple-swap bugs like 433,027,548x forever!)
        for lk in (omni_j.get("confirmed_leak_dimensions") or []):
            wr = float(lk.get("worst_rate_pct", 0.0))
            rr = float(lk.get("rest_rate_pct", 0.0))
            rep_mult = float(lk.get("risk_multiplier", 1.0))
            if rr >= 0.5:
                exp_mult = round(wr / max(rr, 0.01), 2)
                if abs(rep_mult - exp_mult) > max(0.20, exp_mult * 0.15):
                    physics_violations.append(
                        f"Check 17 Multiplier Arithmetic Violation on '{lk.get('dimension')}': reported {rep_mult}x != expected {exp_mult}x ({wr}% / {rr}%)!"
                    )

        # Check 18: Controllability & Domain Actionability Gate
        rl_p = out_path / "ranked_leaks_report.json"
        if rl_p.exists():
            try:
                rl_j = json.loads(rl_p.read_text(encoding="utf-8"))
                for item in (rl_j.get("abnormal_deviations") or []):
                    fx_en = str(item.get("fix_action_en") or "").lower()
                    if any(bad_geo in fx_en for bad_geo in ("longitude", "latitude", "heading deg", "displaced threshold", "airport ref")):
                        physics_violations.append(
                            f"Check 18 Uncontrollable Advice Violation in '{item.get('leak_id')}': recommends altering immutable geo/physical attribute!"
                        )
                    if str(item.get("leak_id", "")).startswith("LEAK_DIM_"):
                        rm_v = float(item.get("risk_multiplier") or 1.0)
                        nr_v = float(item.get("normal_rate_pct") or 0.0)
                        hr_v = float(item.get("here_rate_pct") or 0.0)
                        if nr_v >= 1.0:
                            exp_m2 = round(hr_v / max(nr_v, 0.01), 2)
                            if abs(rm_v - exp_m2) > max(0.35, exp_m2 * 0.25):
                                physics_violations.append(
                                    f"Check 17 Ranked Leak Multiplier Violation in '{item.get('leak_id')}': {rm_v}x != expected ~{exp_m2}x!"
                                )
            except Exception:
                pass

        _dom_chk = resolve_unified_domain(columns=list(fact_cols), target_col=target_col)
        _wl_p = out_path / "actionable_priority_worklist.csv"
        if _wl_p.exists() and _dom_chk.get("domain_key") not in ("d2c_ecommerce", "general_operations"):
            try:
                _wl_head = _wl_p.read_text(encoding="utf-8", errors="ignore")[:3000].lower()
                if "whatsapp customer now to confirm order" in _wl_head:
                    physics_violations.append(
                        f"Check 18 Wrong-Domain Worklist Copy: Hardcoded D2C WhatsApp order copy leaked onto '{_dom_chk.get('domain_key')}' dataset!"
                    )
            except Exception:
                pass

        # Check 19: Cross-Artifact Single-Truth Consistency Gate
        ceg_p = out_path / "canonical_evidence_graph.json"
        if ceg_p.exists():
            try:
                ceg_j = json.loads(ceg_p.read_text(encoding="utf-8"))
                ceg_rows = int((ceg_j.get("dataset_scope") or {}).get("total_rows", -1))
                if ceg_rows >= 0 and ceg_rows != total_records:
                    physics_violations.append(
                        f"Check 19 Canonical Evidence Graph Row Drift: {ceg_rows:,} != {total_records:,}!"
                    )
            except Exception as ceg_err:
                physics_violations.append(f"Check 19 Canonical Evidence Graph Parse Error: {ceg_err}")

        bp_s7_p = out_path / "dashboard_design_blueprint.json"
        if bp_s7_p.exists() and _dom_chk.get("domain_key") == "aviation":
            try:
                bp_s7 = json.loads(bp_s7_p.read_text(encoding="utf-8"))
                ont_k = str((bp_s7.get("matched_ontology") or {}).get("ontology_key", ""))
                if ont_k == "b2d_developer_tools":
                    physics_violations.append(
                        "Check 19 Domain Split-Brain Violation: Aviation dataset misclassified as 'b2d_developer_tools' in Stage 7!"
                    )
            except Exception:
                pass

        # Check 20: Big-Data Statistical Honesty Gate (Never call p = 0.0000 "within random variation"!)
        if dossier_file.exists():
            _d_txt = dossier_file.read_text(encoding="utf-8", errors="ignore")
            if "within random variation (`Chi-Square p = 0.0000`)" in _d_txt:
                physics_violations.append(
                    "Check 20 Statistical Honesty Violation: Dossier falsely labeled Chi-Square p = 0.0000 as 'within random variation'!"
                )

    except Exception as prc_err:
        physics_violations.append(f"Principal Reviewer Critic Gate Error: {prc_err}")

    return {
        "active_profile": active_profile,
        "m_data_loaded": m_data_loaded,
        "dom_chk": _dom_chk,
        "omni_cost": _omni_cost,
    }
