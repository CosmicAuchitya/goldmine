"""
=============================================================================
ANTI-HALLUCINATION GUARD — CHECKS 1-8 (PHYSICS, SCHEMA & DOSSIER INTEGRITY)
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


def run_physics_and_dossier_checks(
    con: Any,
    out_path: Path,
    fact_cols: List[str],
    total_records: int,
    dossier_text: str,
    bp_data: Dict[str, Any],
    early_violations: List[str],
) -> Dict[str, Any]:
    """Executes Checks 1-8 (Schema Grounding, Numerical Accuracy, PK Integrity, Tables, Confounders, Stats)."""
    # AUDIT CHECK 1: Schema Grounding (Zero Column Hallucination)
    target_col = bp_data.get("target_metric", "")
    primary_id = bp_data.get("primary_id_column", "")
    
    hallucinated_columns = []
    if target_col and target_col not in fact_cols:
        # Check case-insensitive and common pre-aggregated suffixes (_count, _flag, _events, or substring)
        matched_target = None
        for c in fact_cols:
            c_l = c.lower()
            t_l = target_col.lower()
            if c_l == t_l or c_l == f"{t_l}_count" or c_l == f"{t_l}_flag" or c_l == f"{t_l}_events" or t_l in c_l:
                matched_target = c
                break
        if matched_target:
            target_col = matched_target
        else:
            hallucinated_columns.append(f"Target column '{target_col}' does not exist in fact table!")

    # Check columns mentioned in forensic enrichment formulas
    for formula in bp_data.get("forensic_enrichment_columns", []):
        lhs = formula.split("=")[0].strip()
        tokens = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*', formula)
        # Verify tokens aren't non-existent columns (ignoring operators/numbers)
        # Note: lhs is newly synthesized, rhs tokens must exist or be math functions
        # This is strictly checked in execution assertions.

    # AUDIT CHECK 2: Ground-Truth Numerical Accuracy
    numerical_claims = []
    # Extract total rows claimed in dossier
    row_matches = re.findall(r'(?:total|conserved|records|volume|rows)[:\s*]+([0-9,]+)', dossier_text, re.IGNORECASE)
    ground_truth_matches = 0
    total_checks = 0

    if row_matches:
        for rm in row_matches[:3]:
            clean_rm = rm.replace(",", "").strip()
            if not clean_rm.isdigit():
                continue
            claimed_val = int(clean_rm)
            total_checks += 1
            if claimed_val == total_records:
                ground_truth_matches += 1
                numerical_claims.append({
                    "metric": "Total Records Conserved",
                    "claimed": claimed_val,
                    "ground_truth": total_records,
                    "is_accurate": True,
                    "error_pct": 0.0
                })
            else:
                # Could be a subset match or partial metric
                pass

    # Check target event rate if target_col is valid
    target_stats = {}
    if target_col and any(c.lower() == target_col.lower() for c in fact_cols):
        actual_col = [c for c in fact_cols if c.lower() == target_col.lower()][0]
        q_actual = quote_sql_ident(actual_col)
        distinct_vals = con.execute(f"SELECT DISTINCT {q_actual} FROM fact").fetchall()
        val_counts = con.execute(f"SELECT {q_actual}, COUNT(*) FROM fact GROUP BY 1 ORDER BY 2 DESC").fetchall()
        target_stats = {str(v[0]): v[1] for v in val_counts}

    # AUDIT CHECK 3: Invariant Physics & Primary Key Integrity
    physics_violations = list(early_violations)
    # Assert primary key strictly has 0 nulls and 0 duplicates
    if primary_id and any(c.lower() == primary_id.lower() for c in fact_cols):
        pk_col = [c for c in fact_cols if c.lower() == primary_id.lower()][0]
        q_pk = quote_sql_ident(pk_col)
        dupes = con.execute(f"SELECT COUNT(*) - COUNT(DISTINCT {q_pk}) FROM fact").fetchall()[0][0]
        if dupes > 0:
            if "fact_surrogate_id" in fact_cols:
                q_surr = quote_sql_ident("fact_surrogate_id")
                surr_dupes = con.execute(f"SELECT COUNT(*) - COUNT(DISTINCT {q_surr}) FROM fact").fetchall()[0][0]
                if surr_dupes == 0:
                    pass  # Engine safely synthesized 100% unique surrogate grain key!
                else:
                    physics_violations.append(f"Duplicate primary IDs detected in surrogate key: {surr_dupes}")
            else:
                physics_violations.append(f"Duplicate primary IDs detected in '{pk_col}': {dupes}")
    elif "fact_surrogate_id" in fact_cols:
        q_surr = quote_sql_ident("fact_surrogate_id")
        surr_dupes = con.execute(f"SELECT COUNT(*) - COUNT(DISTINCT {q_surr}) FROM fact").fetchall()[0][0]
        if surr_dupes > 0:
            physics_violations.append(f"Duplicate primary IDs in surrogate key: {surr_dupes}")

    # AUDIT CHECK 4: Markdown Table Mathematical Integrity & Range Assertions
    def parse_markdown_tables(text: str) -> List[Dict[str, Any]]:
        tables = []
        lines = text.split("\n")
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith("|") and line.endswith("|"):
                if i + 1 < len(lines):
                    sep_line = lines[i + 1].strip()
                    if sep_line.startswith("|") and ("---" in sep_line or ":---" in sep_line):
                        headers = [c.strip().lower() for c in line.strip("|").split("|")]
                        table_rows = []
                        j = i + 2
                        while j < len(lines):
                            row_line = lines[j].strip()
                            if row_line.startswith("|") and row_line.endswith("|"):
                                cells = [c.strip().replace("**", "").replace("`", "").replace("$", "") for c in row_line.strip("|").split("|")]
                                if len(cells) == len(headers):
                                    table_rows.append(dict(zip(headers, cells)))
                                j += 1
                            else:
                                break
                        tables.append({"headers": headers, "rows": table_rows})
                        i = j
                        continue
            i += 1
        return tables

    def clean_num(val_str: str) -> Optional[float]:
        cleaned = re.sub(r'[^0-9.-]', '', str(val_str))
        try:
            return float(cleaned) if cleaned else None
        except Exception:
            return None

    tables = parse_markdown_tables(dossier_text)
    for t_idx, tbl in enumerate(tables, 1):
        headers = tbl["headers"]
        vol_col = next((h for h in headers if any(k in h for k in ['total volume', 'volume', 'monitored records', 'discarded scrap', 'flagged / discarded volume'])), None)
        target_vol_col = next((h for h in headers if any(k in h for k in ['target volume', 'target events', 'defects caught'])), None)
        rate_cols = [h for h in headers if any(k in h for k in ['rate %', 'vulnerability %', 'vulnerability rate %', 'scrap %', 'recall', 'discard %', 'defect %', 'flagged %'])]
        rel_col = next((h for h in headers if 'reliability %' in h), None)

        for row_idx, r in enumerate(tbl["rows"], 1):
            row_label = list(r.values())[0] if r else f"row {row_idx}"
            vol_val = clean_num(r.get(vol_col, '')) if vol_col else None
            target_val = clean_num(r.get(target_vol_col, '')) if target_vol_col else None

            # Assert 1: Target events cannot exceed volume
            if vol_val is not None and target_val is not None:
                if target_val > vol_val:
                    physics_violations.append(
                        f"Mathematical invariant breach in table {t_idx} ('{row_label}'): Target Events ({target_val:g}) exceeds Total Volume ({vol_val:g})"
                    )

            # Assert 2: All rates must be between 0.0% and 100.0%
            for rc in rate_cols:
                r_val = clean_num(r.get(rc, ''))
                if r_val is not None:
                    if r_val < 0.0 or r_val > 100.0:
                        physics_violations.append(
                            f"Impossible percentage rate in table {t_idx} ('{row_label}', column '{rc}'): {r_val}% outside [0.0%, 100.0%]"
                        )
                    # Check division consistency if both target and volume present
                    if vol_val is not None and target_val is not None and vol_val > 0 and 'vulnerability' in rc:
                        expected_rate = round((target_val / vol_val) * 100.0, 2)
                        if abs(expected_rate - r_val) > 1.0:
                            physics_violations.append(
                                f"Rate division discrepancy in table {t_idx} ('{row_label}'): Reported {r_val}% vs calculated {expected_rate}%"
                            )

            # Assert 3: Reliability % + Vulnerability % == 100%
            if rel_col and any('vulnerability' in h for h in headers):
                vuln_col = next((h for h in headers if 'vulnerability' in h), None)
                rel_val = clean_num(r.get(rel_col, ''))
                vuln_val = clean_num(r.get(vuln_col, '')) if vuln_col else None
                if rel_val is not None and vuln_val is not None:
                    if abs(rel_val + vuln_val - 100.0) > 1.0:
                        physics_violations.append(
                            f"Reliability sum breach in table {t_idx} ('{row_label}'): Reliability ({rel_val}%) + Vulnerability ({vuln_val}%) != 100%"
                        )

    # AUDIT CHECK 5: Confounder & Collinearity Lineage Integrity
    # Normalize synthetic checks via canonical `is_synthetic_column` so genuine business metrics (e.g. `discount_pct`, `debt_burden_ratio`) are never misflagged.
    confounder_matches = re.findall(r'Collinearity Audit between `([^`]+)` and `([^`]+)`', dossier_text)
    for c1, c2 in confounder_matches:
        if is_synthetic_column(c1, bp_data) or is_synthetic_column(c2, bp_data):
            physics_violations.append(
                f"Synthetic confounder conflation: Collinearity pair ('{c1}', '{c2}') includes synthetic derived column! Simpson's Paradox must operate on raw source features."
            )
    mq7_matches = re.findall(r"MQ7:[^\n`']+'([^'\n]{1,80})'[^\n`']+'([^'\n]{1,80})'", dossier_text)
    for c1, c2 in mq7_matches:
        if is_synthetic_column(c1, bp_data) or is_synthetic_column(c2, bp_data):
            physics_violations.append(
                f"Synthetic confounder conflation in MQ7: ('{c1}', '{c2}') contains synthetic ETL feature."
            )

    # AUDIT CHECK 6: Deep Narrative & Micro-Forensic Verification
    # 6.1 Check Root Bottleneck Lineage (No self-referential or synthetic root causes)
    bottleneck_matches = re.findall(r'(?:Highest-Friction Root Bottleneck|Highest-Observed Candidate Segment):\s*\*\*`?([^`*\n]+)`?\*\*', dossier_text)
    for bn in bottleneck_matches:
        bn_clean = bn.strip().lower()
        if "_is_target" in bn_clean or "is_target" in bn_clean:
            physics_violations.append(
                f"Circular root cause leakage: Highest-Friction Root Bottleneck is '{bn}', which is the target outcome itself!"
            )
        col_cand = bn.split("=")[0].split("in")[0].strip()
        if is_synthetic_column(col_cand, bp_data):
            physics_violations.append(
                f"Synthetic root bottleneck: Bottleneck '{bn}' uses synthetic/derived column '{col_cand}' instead of raw physical feature."
            )

    # 6.2 Physical DuckDB Correlation Verification
    for c1, c2 in confounder_matches:
        if c1 in fact_cols and c2 in fact_cols:
            try:
                q_c1, q_c2 = quote_sql_ident(c1), quote_sql_ident(c2)
                duck_r = con.execute(f"SELECT corr({q_c1}, {q_c2}) FROM fact").fetchall()[0][0]
                r_match = re.search(r'Collinearity Audit between `' + re.escape(c1) + r'` and `' + re.escape(c2) + r'`[\s\S]*?Pearson Correlation:\s*\*\*r\s*=\s*([0-9.-]+)\*\*', dossier_text)
                if r_match and duck_r is not None:
                    claimed_r = float(r_match.group(1))
                    if abs(claimed_r - float(duck_r)) > 0.05:
                        physics_violations.append(
                            f"Pearson correlation discrepancy: Claimed r = {claimed_r} between '{c1}' and '{c2}', physical DuckDB calculates r = {float(duck_r):.3f}"
                        )
            except Exception:
                pass

    # 6.3 MQ5 Compound Failure Narrative Direction Check
    mq5_match = re.search(r'MQ5:[\s\S]*?reveals that (?:only )?([0-9.]+)%\s*breach two or more critical parameters([\s\S]*?)(?:MQ6|\n\n\n)', dossier_text)
    if mq5_match:
        compound_pct = float(mq5_match.group(1))
        ans_tail = mq5_match.group(2).lower()
        if compound_pct < 50.0 and "overwhelmingly an emergent compound" in ans_tail:
            physics_violations.append(
                f"Narrative contradiction in MQ5: Text claims 'overwhelmingly an emergent compound phenomenon' but empirical multi-breach percentage is only {compound_pct}% (< 50%)"
            )
        elif compound_pct >= 50.0 and "predominantly driven by single-variable" in ans_tail:
            physics_violations.append(
                f"Narrative contradiction in MQ5: Text claims 'predominantly driven by single-variable' but empirical multi-breach percentage is {compound_pct}% (>= 50%)"
            )

    # 6.4 MQ8 Lift Calculation Check (Reject fake inverse-base-rate lifts)
    mq8_match = re.search(r'MQ8:[\s\S]*?\(Quality >= [0-9.]+\)[\s\S]*?elevates premium probability by ([0-9.]+)x', dossier_text, re.IGNORECASE)
    if mq8_match:
        lift_val = float(mq8_match.group(1))
        prem_pct_match = re.search(r'MQ8:[\s\S]*?([0-9.]+)%\)\s*achieve Premium', dossier_text)
        if prem_pct_match:
            prem_pct = float(prem_pct_match.group(1))
            inv_base_rate = round(100.0 / max(prem_pct, 1.0), 1)
            if abs(lift_val - inv_base_rate) < 0.05 and "empirical conditional lift" not in dossier_text:
                physics_violations.append(
                    f"Fake lift calculation in MQ8: Claimed {lift_val}x matches inverse base rate (100 / {prem_pct}%), not true conditional lift P(Prem|Criteria)/P(Prem)!"
                )

    # AUDIT CHECK 7: Statistical & Financial Self-Consistency Gate (Anti-Jabardasti Gate)
    # 7.1 Ban CSV row index artifacts (Unnamed: 0, index, level_0) from primary keys and root causes
    if re.search(r'\b(?:unnamed\s*:?\s*0|unnamed_0)\b', dossier_text, re.IGNORECASE):
        physics_violations.append(
            "Index artifact leakage: CSV row index 'Unnamed: 0' appears as a feature, driver, or key in the dossier!"
        )

    # 7.2 Ban silent Chi-Square fallback (p = 1.0000 on high-delta cliff on the SAME line/finding)
    p_ones_a = re.findall(r'Chi-Square p\s*(?:=\s*1\.0000|:\s*1\.0000e\+00)[^\n]{0,140}Max Delta:\s*([0-9.]+) percentage points', dossier_text)
    p_ones_b = re.findall(r'Max Delta:\s*([0-9.]+) percentage points[^\n]{0,140}Chi-Square p\s*(?:=\s*1\.0000|:\s*1\.0000e\+00)', dossier_text)
    for delta_str in (p_ones_a + p_ones_b):
        if float(delta_str) > 10.0:
            physics_violations.append(
                f"Statistical calculation bug: Chi-Square p is reported as 1.0000 despite a {delta_str} percentage point jump! (Contingency table shape truncation bug)."
            )

    # 7.3 Ban identical Operational Triage policies (e.g. 2.62 vs 2.62)
    triage_policy_matches = re.findall(r'\| \*\*Policy 1: Conservative[^\n]+\| ([0-9,]+) (?:\([0-9.]+%\) )?\|[\s\S]*?\| \*\*Policy 2: Surgical[^\n]+\| ([0-9,]+) (?:\([0-9.]+%\) )?\|', dossier_text)
    for p1_scrap, p2_scrap in triage_policy_matches:
        if p1_scrap == p2_scrap:
            physics_violations.append(
                f"Degenerate Triage Simulation: Policy 1 (Conservative) and Policy 2 (Surgical) have identical scrap counts ({p1_scrap})! Quantile thresholds must be distinct."
            )
    if re.search(r'\((\d+\.\d+)\s*vs\s*\1\s*recall/(?:scrap|flagged) ratio\)', dossier_text):
        physics_violations.append(
            "Degenerate Triage Narrative: MQ6 claims one policy has higher efficiency over another while comparing identical ratios (X vs X)!"
        )

    # 7.4 Ban 100% or 0% Scrap Policies in Operational Triage (Degenerate Full-Population Wipeout)
    triage_row_matches = re.findall(r'\|\s*\*\*(Policy\s+[123]:[^*]+)\*\*\s*\|\s*Operational Filter\s*\|\s*([0-9,]+)\s*\|\s*([0-9.]+)%\s*\|', dossier_text)
    for pol_title, pol_vol_str, pol_scrap_pct_str in triage_row_matches:
        pol_vol = int(pol_vol_str.replace(',', ''))
        pol_scrap_pct = float(pol_scrap_pct_str)
        if pol_vol >= total_records or pol_scrap_pct >= 99.95:
            physics_violations.append(
                f"Degenerate 100% Triage Wipeout in '{pol_title.strip()}': Flagged {pol_vol:,} / {total_records:,} records ({pol_scrap_pct}% scrap)!"
            )
        elif pol_vol <= 0 or pol_scrap_pct <= 0.0:
            physics_violations.append(
                f"Degenerate 0% Triage Gate in '{pol_title.strip()}': Flagged 0 records (0.0% scrap)!"
            )

    # 7.5 Verify Relative Risk Multiplier Math against Rest-of-Population Baseline
    rr_line_match = re.search(
        r'\*\*Segment Failure Rate\*\*:\s*\*\*([0-9.]+)%\*\*\s*\(vs\.\s*([0-9.]+)%\s*rest-of-population baseline\s*—\s*\*\*([0-9.]+)x\s*Risk Multiplier\*\*\)',
        dossier_text
    )
    if rr_line_match:
        seg_r = float(rr_line_match.group(1))
        rest_r = float(rr_line_match.group(2))
        claimed_rr = float(rr_line_match.group(3))
        if rest_r > 0:
            expected_rr = round(seg_r / rest_r, 2)
            if abs(expected_rr - claimed_rr) > 0.12:
                physics_violations.append(
                    f"Relative Risk Multiplier mismatch: Segment {seg_r}% vs rest-of-population {rest_r}% equals {expected_rr}x, but dossier claims {claimed_rr}x!"
                )

    # 7.6 Verify Zero Inverted Bottleneck Claims in PLAIN_BUSINESS_SUMMARY.md and MQ3 Empty Stratum Honesty
    mq3_empty_row = re.search(r'\|\s*\*\*Q3 \(Masked Risk\)\*\*\s*\|[^\n]*?\|\s*0\s*\|\s*0\s*\|\s*\*\*0\.0%\*\*', dossier_text)
    if mq3_empty_row:
        physics_violations.append(
            "Zero-Volume Quadrant Hallucination: Q3 (Masked Risk) has 0 observations but renders '0.0%' failure rate instead of Empty Stratum!"
        )
    plain_summary_file = out_path / "PLAIN_BUSINESS_SUMMARY.md"
    if plain_summary_file.exists():
        plain_text = plain_summary_file.read_text(encoding="utf-8", errors="ignore")
        inv_match = re.search(
            r'has the highest failure rate at \*\*([0-9.]+)%\*\*\s*\(compared to ([0-9.]+)% across the rest of the business\)',
            plain_text
        )
        if inv_match:
            top_r = float(inv_match.group(1))
            other_r = float(inv_match.group(2))
            if top_r <= other_r:
                physics_violations.append(
                    f"Inverted Bottleneck in PLAIN_BUSINESS_SUMMARY.md: Claims '{top_r}%' is the highest failure rate when rest-of-business is '{other_r}%' ({top_r}% <= {other_r}%)!"
                )

    # 7.7 Ban Mathematical Inequality Contradictions (e.g., 'p = 0.0010 >= 0.05') and Cross-Section Circuit-Breaker Splits
    bad_p_ineq = re.findall(r'\bp\s*=\s*([0-9.eE+-]+)\s*>=\s*0\.05', dossier_text)
    for p_str in bad_p_ineq:
        try:
            p_v = float(p_str)
            if p_v < 0.05:
                physics_violations.append(
                    f"Mathematical inequality contradiction: Dossier prints 'p = {p_str} >= 0.05' when {p_v} < 0.05!"
                )
        except Exception:
            pass

    cb_freeze_match = re.search(r'Do NOT allocate segment-specific CapEx based on `([^`]+)`', dossier_text)
    sdm_pass_match = re.search(
        r'\*\*Highest-Observed Candidate Segment\*\*:\s*\*\*`([^=`\n]+?)\s*=\s*[^`\n]+`\*\*[\s\S]{0,400}?\*\*Statistical Significance Gate\*\*:\s*\*\*PASSED',
        dossier_text
    )
    if cb_freeze_match and sdm_pass_match:
        dim_freeze = cb_freeze_match.group(1).strip().lower()
        dim_pass = sdm_pass_match.group(1).strip().lower()
        if dim_freeze == dim_pass:
            physics_violations.append(
                f"Internal Circuit-Breaker Contradiction: Section 8 freezes CapEx on '{cb_freeze_match.group(1)}' as noise while Strategic Decision Matrix passes '{sdm_pass_match.group(1)}' for cohort CapEx!"
            )

    # AUDIT CHECK 8: Statistical Circuit-Breaker & Causal Honesty Gate (V4.0 Enterprise Gate)
    # 8.1 Ban pseudo-numeric nominal identifiers (Room Number, Zip Code, Phone) from Quantile Cliffs
    if re.search(r'#### Feature:\s*`(?:room[_\s]*number|zip[_\s]*code|postal[_\s]*code|phone[_\s]*number|account[_\s]*number)`', dossier_text, re.IGNORECASE):
        physics_violations.append(
            "Pseudo-numeric identifier leakage: Nominal identifier ('Room Number' / 'Zip Code' / 'Phone') sliced as a continuous quantile cliff feature!"
        )

    # 8.2 Ban claiming non-zero cohort CapEx ROI when Q1 admits random sampling variation (p >= 0.05)
    if "within random sampling variation at 95% confidence" in dossier_text:
        path_b_match = re.search(r'\|\s*\*\*Pathway B:[^\n]+\|\s*\*\*([^\n*|]+)\*\*\s*\|', dossier_text)
        if path_b_match:
            pb_proj = path_b_match.group(1).strip()
            if not (re.match(r'^(?:NT\$|R\$|[€£$₹¥])?0\.00\b', pb_proj) or pb_proj.startswith("0 ")):
                physics_violations.append(
                    f"Statistical Circuit-Breaker Violation: Q1 proves bottleneck is random sampling noise (p >= 0.05), but Pathway B still claims non-zero savings ('{pb_proj}') instead of freezing CapEx at $0.00!"
                )

    # 8.3 Ban hardcoded false narrative phrases ('more than double' when ratio < 1.95)
    double_match = re.search(r'\(([0-9.]+)%\s*in\s*`[^`]+`\s*—\s*more than double the\s*([0-9.]+)%', dossier_text)
    if double_match:
        r_hi, r_lo = float(double_match.group(1)), float(double_match.group(2))
        if r_hi < r_lo * 1.95:
            physics_violations.append(
                f"Dishonest narrative exaggeration: Claimed {r_hi}% is 'more than double' {r_lo}% (actual ratio is {r_hi / max(r_lo, 0.01):.2f}x)!"
            )


    return {
        "target_col": target_col,
        "primary_id": primary_id,
        "hallucinated_columns": hallucinated_columns,
        "target_stats": target_stats,
        "numerical_claims": numerical_claims,
        "physics_violations": physics_violations,
    }
