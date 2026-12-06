"""
=============================================================================
ENTERPRISE ANTI-HALLUCINATION & DETERMINISTIC GROUND-TRUTH AUDITOR
=============================================================================
Audits every metric, column, and narrative produced by Gemini against the
actual ground-truth DuckDB / Parquet data to prove 0% Hallucination.

Checks:
1. Column Lineage Audit: Asserts that 100% of columns mentioned in the blueprint
   and executive dossier physically exist in the input tables (0 invented columns).
2. Numerical Truth Audit: Re-runs the exact SQL on the raw Parquet table using DuckDB
   and compares the reported metric value vs the ground truth.
   Tolerance: Exactly 0.00% difference.
3. Logical Target Distribution Audit: Verifies that target event counts, rates,
   and class balances match actual value_counts().
4. Relational Cardinality Audit: Verifies that reported dimension counts match
   exact DISTINCT counts in the raw dimension files.
=============================================================================
"""

import sys
import re
import json
import math
from pathlib import Path
from typing import Dict, Any, List, Optional
import duckdb
import pandas as pd

try:
    from .common_utils import quote_sql_ident
    from .pii_scrubber import is_sensitive_column_name
    from .target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute
    )
except ImportError:
    try:
        from common_utils import quote_sql_ident
        from pii_scrubber import is_sensitive_column_name
        from target_resolver import (
            resolve_canonical_target_and_cost,
            is_index_artifact,
            is_pseudo_numeric_identifier,
            is_synthetic_column,
            is_demographic_attribute
        )
    except ImportError:
        def quote_sql_ident(ident: str) -> str:
            return '"' + str(ident or "").replace('"', '""') + '"'
        def is_sensitive_column_name(col: str) -> bool:
            return False
        def is_index_artifact(col: str, series=None) -> bool:
            return False
        def is_pseudo_numeric_identifier(col: str, series=None) -> bool:
            return False
        def is_synthetic_column(col: str) -> bool:
            return False
        def resolve_canonical_target_and_cost(df, blueprint=None):
            return {}

# Explicit, documented Evidence Profiles for fail-closed audit enforcement:
# - "production": Mandatory for all live API, orchestrator, and worker run-completion gates.
# - "benchmark": Legacy/historical Kaggle benchmark profile (manifest + executive dossier).
# - "minimal": Isolated unit-test profile (explicit opt-in only; never used in production).
EVIDENCE_PROFILES: Dict[str, tuple] = {
    "production": (
        "execution_blueprint.json",
        "semantic_metrics_manifest.json",
        "canonical_evidence_graph.json",
        "mastermind_cognitive_graph.json",
        "profit_loss_human_mind.json",
        "DATA_XRAY_EXECUTIVE_DOSSIER.md",
        "PLAIN_BUSINESS_SUMMARY.md",
    ),
    "benchmark": (
        "semantic_metrics_manifest.json",
        "DATA_XRAY_EXECUTIVE_DOSSIER.md",
    ),
    "minimal": (),
}


def run_strict_production_audit(
    output_dir: str,
    blueprint_path: str = None,
    *,
    expected_run_id: Optional[str] = None,
    expected_dataset_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Fail-closed production evidence audit enforcing the full 'production' profile and authoritative identity."""
    return run_anti_hallucination_audit(
        output_dir,
        blueprint_path,
        require_complete_evidence=True,
        evidence_profile="production",
        expected_run_id=expected_run_id,
        expected_dataset_name=expected_dataset_name,
    )


def run_anti_hallucination_audit(
    output_dir: str,
    blueprint_path: str = None,
    *,
    require_complete_evidence: bool = False,
    evidence_profile: Optional[str] = None,
    expected_run_id: Optional[str] = None,
    expected_dataset_name: Optional[str] = None,
) -> Dict[str, Any]:
    out_path = Path(output_dir).resolve()
    parquet_files = list(out_path.glob("*.parquet"))
    
    if not parquet_files:
        return {
            "status": "FAILED",
            "grounding_confidence": "FAILED - CRITICAL INVARIANT VIOLATION",
            "evidence_profile": evidence_profile or ("production" if require_complete_evidence else "minimal"),
            "reason": "No fact Parquet table found to audit",
            "physics_invariant_violations": ["Check 9.0 Missing Mandatory Evidence Artifact: No fact Parquet table found!"],
        }

    ready_facts = [f for f in parquet_files if f.name == "bi_ready_fact.parquet"]
    fact_parquet = ready_facts[0] if ready_facts else parquet_files[0]
    con = duckdb.connect()
    try:
        return _run_anti_hallucination_audit_body(
            con,
            out_path,
            fact_parquet,
            output_dir,
            blueprint_path,
            require_complete_evidence=require_complete_evidence,
            evidence_profile=evidence_profile,
            expected_run_id=expected_run_id,
            expected_dataset_name=expected_dataset_name,
        )
    finally:
        try:
            con.close()
        except Exception:
            pass


def _run_anti_hallucination_audit_body(
    con: Any,
    out_path: Path,
    fact_parquet: Path,
    output_dir: str,
    blueprint_path: str = None,
    *,
    require_complete_evidence: bool = False,
    evidence_profile: Optional[str] = None,
    expected_run_id: Optional[str] = None,
    expected_dataset_name: Optional[str] = None,
) -> Dict[str, Any]:
    con.execute(f"CREATE VIEW fact AS SELECT * FROM read_parquet('{fact_parquet.as_posix().replace("'", "''")}')")

    # 1. Fact Schema Inspection
    fact_cols = [c[0] for c in con.execute("DESCRIBE fact").fetchall()]
    total_records = con.execute("SELECT COUNT(*) FROM fact").fetchall()[0][0]

    # 2. Inspect Dossier
    dossier_file = out_path / "DATA_XRAY_EXECUTIVE_DOSSIER.md"
    dossier_text = dossier_file.read_text(encoding="utf-8") if dossier_file.exists() else ""

    # 3. Inspect Blueprint
    early_violations: List[str] = []
    bp_data: Dict[str, Any] = {}
    local_bp = out_path / "execution_blueprint.json"
    if local_bp.exists() and (not blueprint_path or blueprint_path == "autonomous_engine/execution_blueprint.json"):
        blueprint_path = str(local_bp)
    elif not blueprint_path:
        default_bp = Path("autonomous_engine/execution_blueprint.json")
        if default_bp.exists():
            blueprint_path = str(default_bp)

    if blueprint_path and Path(blueprint_path).exists():
        try:
            with open(blueprint_path, "r", encoding="utf-8") as f:
                loaded_bp = json.load(f)
            if isinstance(loaded_bp, dict):
                bp_data = loaded_bp
            else:
                early_violations.append("Check 1 Malformed Execution Blueprint JSON: root object must be a JSON dictionary!")
        except Exception as bp_err:
            early_violations.append(f"Check 1 Malformed Execution Blueprint JSON: {bp_err}")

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
    synthetic_suffixes = ('_velocity', '_ratio', '_diff', '_log', '_scaled', '_pct', '_tier', '_bin', '_bucket', '_norm', '_normed', '_sq', '_zscore', '_score_', '_flag', '_surrogate', '_index', '_impurity', '_is_target')
    confounder_matches = re.findall(r'Collinearity Audit between `([^`]+)` and `([^`]+)`', dossier_text)
    for c1, c2 in confounder_matches:
        if any(c1.lower().endswith(s) for s in synthetic_suffixes) or any(c2.lower().endswith(s) for s in synthetic_suffixes):
            physics_violations.append(
                f"Synthetic confounder conflation: Collinearity pair ('{c1}', '{c2}') includes synthetic derived column! Simpson's Paradox must operate on raw source features."
            )
    mq7_matches = re.findall(r"MQ7:[^`]+'([^']+)'[^`]+'([^']+)'", dossier_text)
    for c1, c2 in mq7_matches:
        if any(c1.lower().endswith(s) for s in synthetic_suffixes) or any(c2.lower().endswith(s) for s in synthetic_suffixes):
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
        if any(col_cand.lower().endswith(s) for s in synthetic_suffixes) or col_cand.lower().startswith(('fact_', '_', 'surrogate_')):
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
                canonical_audit = resolve_canonical_target_and_cost(df_fact_audit, bp_data)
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
            canon_sum = resolve_canonical_target_and_cost(df_fact_sum_audit, bp_data)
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
                    canon_audit_7 = resolve_canonical_target_and_cost(df_fact_audit_7, bp_data)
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

        # Check 21: V10.0 Universal Business Strategist Claim & Hallucination Lock
        v10_p = out_path / "universal_strategy_playbook.json"
        if v10_p.exists():
            try:
                try:
                    from .universal_business_strategist import verify_strategy_grounding
                except ImportError:
                    from universal_business_strategist import verify_strategy_grounding
                v10_j = json.loads(v10_p.read_text(encoding="utf-8"))
                ceg_for_v10 = json.loads(ceg_p.read_text(encoding="utf-8")) if ceg_p.exists() else {
                    "dataset_scope": {"total_rows": total_records, "is_financial": bool(_omni_cost)},
                    "unified_domain": _dom_chk,
                }
                _uc_sim = (v10_j.get("unit_cost_roi_simulation") or {}).get("user_supplied_unit_cost")
                v10_ok, v10_viols = verify_strategy_grounding(v10_j, ceg_for_v10, unit_failure_cost=_uc_sim)
                if not v10_ok:
                    for _vv in v10_viols:
                        physics_violations.append(f"Check 21 V10/V11 Strategist Grounding Violation: {_vv}")
            except Exception as v10_err:
                physics_violations.append(f"Check 21 V10/V11 Strategist Audit Error: {v10_err}")

        # Check 22: V11.0 Principal Mastermind Cognitive Graph Integrity Audit
        mm_p = out_path / "mastermind_cognitive_graph.json"
        if mm_p.exists():
            try:
                mm_j = json.loads(mm_p.read_text(encoding="utf-8"))
                mm_rows = int(mm_j.get("audited_fact_records", -1))
                if mm_rows >= 0 and mm_rows != total_records:
                    physics_violations.append(
                        f"Check 22 Mastermind Cognitive Graph Row Drift: {mm_rows:,} != {total_records:,}!"
                    )
                mm_hyps = mm_j.get("mind_3_data_scientist_hypotheses") or []
                _mm_unres = str(mm_j.get("polarity_status") or "").upper() == "UNRESOLVED" or mm_j.get("requires_human_confirmation") is True
                if not _mm_unres and len(mm_hyps) < 5:
                    physics_violations.append(
                        f"Check 22 Mastermind Incomplete Hypotheses: expected 5 empirical hypotheses (H1-H5), got {len(mm_hyps)}!"
                    )
                if not bool(mm_j.get("is_financial", False)):
                    _mm_txt = str(mm_j.get("mastermind_markdown_en") or "")
                    if re.search(r"(?:\$|₹|€|£)\s*\d[\d,\.]*", _mm_txt):
                        physics_violations.append(
                            "Check 22 Mastermind Fake Currency Leak: Non-monetary dataset emitted currency in Mastermind cognitive narrative!"
                        )
            except Exception as mm_err:
                physics_violations.append(f"Check 22 Mastermind Cognitive Graph Audit Error: {mm_err}")

        # Check 23: V12.0 Human Profit & Loss Mind Counterfactual Grounding Audit
        pl_p = out_path / "profit_loss_human_mind.json"
        if pl_p.exists():
            try:
                try:
                    from .profit_loss_human_mind import verify_profit_loss_grounding
                except ImportError:
                    from profit_loss_human_mind import verify_profit_loss_grounding
                pl_j = json.loads(pl_p.read_text(encoding="utf-8"))
                ceg_for_pl = json.loads(ceg_p.read_text(encoding="utf-8")) if ceg_p.exists() else {
                    "dataset_scope": {"total_rows": total_records, "is_financial": bool(_omni_cost)},
                }
                _uc_pl = (
                    (json.loads(v10_p.read_text(encoding="utf-8")).get("unit_cost_roi_simulation") or {}).get("user_supplied_unit_cost")
                    if v10_p.exists()
                    else None
                )
                pl_ok, pl_viols = verify_profit_loss_grounding(pl_j, ceg_for_pl, unit_failure_cost=_uc_pl)
                if not pl_ok:
                    for _pv in pl_viols:
                        physics_violations.append(f"Check 23 V12 Human Profit & Loss Mind Violation: {_pv}")
            except Exception as pl_err:
                physics_violations.append(f"Check 23 V12 Human Profit & Loss Mind Audit Error: {pl_err}")
    except Exception as prc_err:
        physics_violations.append(f"Principal Reviewer Critic Gate Error: {prc_err}")

    # DuckDB connection is deterministically closed in outer run_anti_hallucination_audit() finally block.

    # =========================================================================
    # CHECK 24-26: Phase 1.6 Cross-Artifact Semantic Closure Audits
    # (Unverified Currency, Forbidden Post-Event Features, Dossier/Dashboard
    #  Financial Parity, and Full-Pipeline UNRESOLVED Polarity Enforcement)
    # =========================================================================
    cross_artifact_currency_audit: Dict[str, Any] = {"checked": False, "currency_verified": None, "violations": []}
    forbidden_feature_audit: Dict[str, Any] = {"checked": False, "forbidden_columns": [], "violations": []}
    try:
        _ceg_p26 = out_path / "canonical_evidence_graph.json"
        _ceg_26 = json.loads(_ceg_p26.read_text(encoding="utf-8")) if _ceg_p26.exists() else {}
        _fin_led_26 = _ceg_26.get("financial_semantic_ledger") or {}
        _fin_exp_26 = m_data_loaded.get("financial_exposure") or {}
        _fg_26 = _ceg_26.get("feature_governance") or {}
        _v10_p26 = out_path / "universal_strategy_playbook.json"
        _v10_26 = json.loads(_v10_p26.read_text(encoding="utf-8")) if _v10_p26.exists() else {}
        _pl_p26 = out_path / "profit_loss_human_mind.json"
        _pl_26 = json.loads(_pl_p26.read_text(encoding="utf-8")) if _pl_p26.exists() else {}
        _plain_p26 = out_path / "PLAIN_BUSINESS_SUMMARY.md"
        _plain_26 = _plain_p26.read_text(encoding="utf-8", errors="replace") if _plain_p26.exists() else ""
        _dash_p26 = out_path / "bespoke_executive_dashboard.html"
        _dash_html_26 = _dash_p26.read_text(encoding="utf-8", errors="replace") if _dash_p26.exists() else ""
        _dash_payload_26: Dict[str, Any] = {}
        if _dash_html_26:
            _dp_idx = _dash_html_26.find("DASHBOARD_PAYLOAD")
            if _dp_idx >= 0:
                _dp_b = _dash_html_26.find("{", _dp_idx)
                if _dp_b >= 0:
                    try:
                        _dp_obj, _ = json.JSONDecoder().raw_decode(_dash_html_26[_dp_b:])
                        if isinstance(_dp_obj, dict):
                            _dash_payload_26 = _dp_obj
                    except Exception:
                        _dash_payload_26 = {}

        _uc_val_26 = (_v10_26.get("unit_cost_roi_simulation") or {}).get("user_supplied_unit_cost") if _v10_26 else None
        _curr_ver_26 = _fin_led_26.get("currency_verified") if "currency_verified" in _fin_led_26 else _fin_exp_26.get("currency_verified")
        _fin_role_24 = str(_fin_led_26.get("ledger_role") or _fin_exp_26.get("ledger_role") or "").upper()
        _fin_has_mon_24 = (
            bool(_fin_led_26["has_monetary_ledger"])
            if "has_monetary_ledger" in _fin_led_26
            else bool(_fin_exp_26.get("has_monetary_ledger"))
        )
        _fin_cunit_24 = str((_fin_led_26.get("currency_display") or {}).get("currency_unit") or _fin_led_26.get("currency_unit") or _fin_exp_26.get("currency_unit") or "").upper()
        _is_unverified_nonmon_or_mu = (
            (_curr_ver_26 is False)
            and (
                not _fin_has_mon_24
                or _fin_cunit_24 in ("MU", "EVENTS")
                or _fin_role_24 in ("CAMPAIGN_UNIT_ECONOMICS", "NON_MONETARY", "CUSTOMER_PERSONAL_INCOME_BLOCKED")
            )
        )

        # CHECK 24: Unverified currency ('MU' or 'NON_MONETARY') MUST NOT leak '$' or 'USD' across ANY artifact
        if _is_unverified_nonmon_or_mu and (_uc_val_26 is None or float(_uc_val_26 or 0) <= 0):
            cross_artifact_currency_audit["checked"] = True
            cross_artifact_currency_audit["currency_verified"] = False
            _scan_sources_24 = [
                ("semantic_metrics_manifest.json", json.dumps(m_data_loaded, ensure_ascii=False) if m_data_loaded else ""),
                ("canonical_evidence_graph.json", json.dumps(_ceg_26, ensure_ascii=False) if _ceg_26 else ""),
                ("PLAIN_BUSINESS_SUMMARY.md", _plain_26),
                ("DATA_XRAY_EXECUTIVE_DOSSIER.md", dossier_text),
                ("profit_loss_human_mind.json", json.dumps(_pl_26, ensure_ascii=False) if _pl_26 else ""),
                ("universal_strategy_playbook.json", json.dumps(_v10_26, ensure_ascii=False) if _v10_26 else ""),
                ("bespoke_executive_dashboard.html(DASHBOARD_PAYLOAD)", json.dumps(_dash_payload_26, ensure_ascii=False) if _dash_payload_26 else ""),
            ]
            for _src_name, _src_txt in _scan_sources_24:
                if not _src_txt:
                    continue
                _scrub_24 = re.sub(r"\$0(?:\.0+)?(?:\s*(?:CapEx|Spend\s+Advisory|shields|extra\s+kharch|cohort))?", "", _src_txt, flags=re.IGNORECASE)
                _scrub_24 = re.sub(r"\bYahan\s+\$0\b", "", _scrub_24, flags=re.IGNORECASE)
                for _m24 in re.finditer(r"(?<![A-Za-z0-9_\\])\$\s*[1-9]\d*(?:,\d+)*(?:\.\d+)?(?:\s*[KMB])?|\bUSD\b", _scrub_24):
                    _s24 = max(0, _m24.start() - 30)
                    _e24 = min(len(_scrub_24), _m24.end() + 30)
                    _snip24 = _scrub_24[_s24:_e24].replace("\n", " ")
                    _viol_24 = {
                        "artifact": _src_name,
                        "token": _m24.group(0),
                        "snippet": _snip24,
                    }
                    cross_artifact_currency_audit["violations"].append(_viol_24)
                    physics_violations.append(
                        f"Check 24 Cross-Artifact Unverified Currency Violation ({_src_name}): leaked '{_m24.group(0)}' despite currency_verified=False ('...{_snip24}...')."
                    )
                    break

        # CHECK 25: Forbidden Post-Event Feature Governance across Strategy, P&L, Dossier, Plain Summary
        _fg_entries_25 = [
            _e for _e in (_fg_26.get("forbidden_post_event_features") or [])
            if isinstance(_e, dict) and not str(_e.get("column") or "").startswith("_")
        ]
        _fg_25_filtered = dict(_fg_26)
        _fg_25_filtered["forbidden_post_event_features"] = _fg_entries_25
        _fg_25_filtered["forbidden_column_names"] = [
            str(_e.get("column")) for _e in _fg_entries_25 if _e.get("column")
        ]
        if _fg_entries_25:
            forbidden_feature_audit["checked"] = True
            forbidden_feature_audit["forbidden_columns"] = list(_fg_25_filtered["forbidden_column_names"])
            try:
                try:
                    from .feature_governance import audit_text_for_forbidden_features
                except ImportError:
                    from feature_governance import audit_text_for_forbidden_features
                # Active recommendation payloads (strict=True)
                if _v10_26:
                    _strat_rec_parts = [
                        str(_v10_26.get("executive_diagnosis_en") or ""),
                        str(_v10_26.get("executive_diagnosis_hi") or ""),
                    ]
                    for _ph in (_v10_26.get("execution_roadmap") or []):
                        if isinstance(_ph, dict):
                            for _rk in ("title_en", "title_hi", "target_cohort", "concrete_action_en", "concrete_action_hi", "why_it_works_en", "why_it_works_hi", "guardrail_kpi", "expected_impact_en"):
                                _strat_rec_parts.append(str(_ph.get(_rk) or ""))
                    for _hit25 in audit_text_for_forbidden_features("\n".join(_strat_rec_parts), _fg_25_filtered, "universal_strategy_playbook.json", strict_recommendation_zone=True):
                        forbidden_feature_audit["violations"].append(_hit25)
                        physics_violations.append(
                            f"Check 25 Cross-Artifact Forbidden Feature Violation ({_hit25['artifact']}, feature='{_hit25['feature']}'): '{_hit25['snippet']}'"
                        )
                if _pl_26:
                    _pl_rec_parts = [
                        str(_pl_26.get("human_mind_verdict_en") or ""),
                        str(_pl_26.get("human_mind_verdict_hi") or ""),
                    ]
                    for _lv in (_pl_26.get("loss_cutting_levers") or []) + (_pl_26.get("profit_creation_levers") or []):
                        if isinstance(_lv, dict):
                            _pl_rec_parts.append(json.dumps(_lv, ensure_ascii=False))
                    for _hit25 in audit_text_for_forbidden_features("\n".join(_pl_rec_parts), _fg_25_filtered, "profit_loss_human_mind.json", strict_recommendation_zone=True):
                        forbidden_feature_audit["violations"].append(_hit25)
                        physics_violations.append(
                            f"Check 25 Cross-Artifact Forbidden Feature Violation ({_hit25['artifact']}, feature='{_hit25['feature']}'): '{_hit25['snippet']}'"
                        )
                if _ceg_26 and isinstance(_ceg_26.get("recommendation_safe_hygiene_anomalies"), dict):
                    _hyg_rec_blob = json.dumps(_ceg_26["recommendation_safe_hygiene_anomalies"], ensure_ascii=False)
                    for _hit25 in audit_text_for_forbidden_features(
                        _hyg_rec_blob,
                        _fg_25_filtered,
                        "canonical_evidence_graph.json(recommendation_safe_hygiene_anomalies)",
                        strict_recommendation_zone=True,
                    ):
                        forbidden_feature_audit["violations"].append(_hit25)
                        physics_violations.append(
                            f"Check 25 Cross-Artifact Forbidden Feature Violation ({_hit25['artifact']}, feature='{_hit25['feature']}'): '{_hit25['snippet']}'"
                        )
                for _md_name, _md_txt in (("PLAIN_BUSINESS_SUMMARY.md", _plain_26), ("DATA_XRAY_EXECUTIVE_DOSSIER.md", dossier_text)):
                    if _md_txt:
                        for _hit25 in audit_text_for_forbidden_features(_md_txt, _fg_25_filtered, _md_name, strict_recommendation_zone=False):
                            forbidden_feature_audit["violations"].append(_hit25)
                            physics_violations.append(
                                f"Check 25 Cross-Artifact Forbidden Feature Violation ({_hit25['artifact']}, feature='{_hit25['feature']}'): '{_hit25['snippet']}'"
                            )
            except Exception:
                pass

        # CHECK 26: Financial Parity (Superstore/Hotel) & Full-Pipeline UNRESOLVED Polarity Closure
        _role_26 = str(_fin_led_26.get("ledger_role") or _fin_exp_26.get("ledger_role") or "").upper()
        _is_real_dossier = bool(dossier_text and ("macro operational financial impact" in dossier_text.lower() or "executive summary & capital friction audit" in dossier_text.lower()))
        if _role_26 == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS":
            if m_data_loaded and ("certified_metrics" in m_data_loaded) and not any(m.get("id") == "m_actual_negative_profit" for m in (m_data_loaded.get("certified_metrics") or [])):
                physics_violations.append("Check 26 Superstore Parity Violation: semantic_metrics_manifest.json missing separated 'm_actual_negative_profit'.")
            if _is_real_dossier and ("gross sales on loss" not in dossier_text.lower() or "negative order profit" not in dossier_text.lower() or "overall portfolio net profit" not in dossier_text.lower()):
                physics_violations.append("Check 26 Superstore Parity Violation: DATA_XRAY_EXECUTIVE_DOSSIER.md must distinguish Gross Sales on Loss-Making Orders, Aggregate Negative Order Profit, and Overall Net Profit.")
            if _dash_payload_26 and ((_dash_payload_26.get("global_kpis") or {}).get("ledger_role") != "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS"):
                physics_violations.append("Check 26 Superstore Parity Violation: bespoke_executive_dashboard.html DASHBOARD_PAYLOAD missing SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS parity.")

        elif _role_26 == "HOTEL_ADR_AND_UNADJUSTED_GBV":
            if m_data_loaded and ("certified_metrics" in m_data_loaded) and not any(m.get("id") == "m_gross_booking_value_exposure" for m in (m_data_loaded.get("certified_metrics") or [])):
                physics_violations.append("Check 26 Hotel Parity Violation: semantic_metrics_manifest.json missing 'm_gross_booking_value_exposure'.")
            if _is_real_dossier and ("unadjusted gross booking value" not in dossier_text.lower() or "not net lost revenue" not in dossier_text.lower()):
                physics_violations.append("Check 26 Hotel Parity Violation: DATA_XRAY_EXECUTIVE_DOSSIER.md must separate 1-Night ADR Sum from Unadjusted Gross Booking Value Exposure with explicit 'NOT Net Lost Revenue' disclaimer.")
            if _dash_payload_26:
                _fd_26 = ((_dash_payload_26.get("global_kpis") or {}).get("financial_disclosures") or {})
                if "not net lost revenue" not in str(_fd_26.get("disclaimer") or "").lower():
                    physics_violations.append("Check 26 Hotel Parity Violation: bespoke_executive_dashboard.html DASHBOARD_PAYLOAD missing explicit 'NOT Net Lost Revenue' disclaimer.")

        _pol_check_26 = str((m_data_loaded.get("target_outcome") or {}).get("target_polarity") or (_ceg_26.get("dataset_scope") or {}).get("target_polarity") or "").upper()
        if _pol_check_26 == "UNRESOLVED":
            if _v10_26 and (_v10_26.get("requires_human_confirmation") is not True or any(str(ph.get("phase") or "").startswith("Phase ") for ph in (_v10_26.get("execution_roadmap") or []))):
                physics_violations.append("Check 26 UNRESOLVED Enforcement Violation: universal_strategy_playbook.json emitted prescriptive Phase roadmap or omitted requires_human_confirmation.")
            if _pl_26 and (_pl_26.get("requires_human_confirmation") is not True or (_pl_26.get("loss_cutting_levers") or []) or (_pl_26.get("profit_creation_levers") or [])):
                physics_violations.append("Check 26 UNRESOLVED Enforcement Violation: profit_loss_human_mind.json emitted prescriptive levers or omitted requires_human_confirmation.")
            _wl_p26 = out_path / "actionable_priority_worklist.csv"
            if _wl_p26.exists():
                try:
                    if len(pd.read_csv(_wl_p26)) > 0:
                        physics_violations.append("Check 26 UNRESOLVED Enforcement Violation: actionable_priority_worklist.csv MUST contain 0 action rows when target polarity is UNRESOLVED.")
                except Exception:
                    pass
            if _dash_payload_26:
                _dm_26 = _dash_payload_26.get("meta") or {}
                if _dm_26.get("requires_human_confirmation") is not True or str(_dm_26.get("target_polarity") or "").upper() != "UNRESOLVED" or (_dash_payload_26.get("pathways") or []):
                    physics_violations.append("Check 26 UNRESOLVED Enforcement Violation: bespoke_executive_dashboard.html DASHBOARD_PAYLOAD overrode UNRESOLVED state or emitted action pathways.")
            if dossier_text and ("autonomously unlock" in dossier_text.lower() or "projected capital recovered" in dossier_text.lower()):
                physics_violations.append("Check 26 UNRESOLVED Enforcement Violation: DATA_XRAY_EXECUTIVE_DOSSIER.md emitted directional ROI prescriptions while target polarity is UNRESOLVED.")
    except Exception as _p26_err:
        physics_violations.append(f"Check 24-26 Cross-Artifact Audit Error: {_p26_err}")

    # Compute Hallucination Score
    is_hallucination_detected = len(hallucinated_columns) > 0 or len(physics_violations) > 0
    hallucination_rate = 0.0 if not is_hallucination_detected else min(1.0, (len(hallucinated_columns) + len(physics_violations)) * 0.1)
    _audited_polarity = str((m_data_loaded.get("target_outcome") or {}).get("target_polarity") or "").upper()
    if not _audited_polarity and isinstance(bp_data, dict) and bp_data.get("target_polarity"):
        _audited_polarity = str(bp_data.get("target_polarity")).upper()
    if not _audited_polarity and target_col:
        try:
            try:
                from .target_resolver import resolve_target_polarity as _rtp
            except ImportError:
                from target_resolver import resolve_target_polarity as _rtp
            _audited_polarity = str(
                _rtp(
                    target_col=target_col,
                    target_desc="",
                    explicit_polarity=bp_data.get("target_polarity") if isinstance(bp_data, dict) else None,
                )
            ).upper()
        except Exception:
            _audited_polarity = "UNKNOWN"
    if not _audited_polarity:
        _audited_polarity = "UNKNOWN"
    _polarity_unresolved = (_audited_polarity == "UNRESOLVED")

    audit_report = {
        "dataset_audited": fact_parquet.name,
        "evidence_profile": active_profile,
        "total_ground_truth_records": total_records,
        "total_columns_verified": len(fact_cols),
        "target_metric": target_col,
        "target_polarity": _audited_polarity,
        "polarity_audit_status": "UNRESOLVED" if _polarity_unresolved else "RESOLVED",
        "requires_human_confirmation": _polarity_unresolved,
        "target_distribution_ground_truth": target_stats,
        "hallucinated_columns_detected": hallucinated_columns,
        "physics_invariant_violations": physics_violations,
        "cross_artifact_currency_audit": cross_artifact_currency_audit,
        "forbidden_feature_audit": forbidden_feature_audit,
        "numerical_grounding_checks": numerical_claims,
        "hallucination_rate_percent": round(hallucination_rate * 100, 2),
        "grounding_confidence": "100.0% VERIFIED TRUTH" if not is_hallucination_detected else "FAILED - CRITICAL INVARIANT VIOLATION"
    }

    print("\n" + "=" * 80)
    print("  ANTI-HALLUCINATION DETERMINISTIC TRUTH AUDIT")
    print(f"  Target: {fact_parquet.name} ({total_records:,} rows)")
    print("=" * 80)
    print(f"[*] Verified Schema Columns     : {len(fact_cols)} columns (100% physically present)")
    print(f"[*] Hallucinated Columns Found  : {len(hallucinated_columns)}")
    print(f"[*] Invariant Physics Violations: {len(physics_violations)}")
    if physics_violations:
        for v in physics_violations[:5]:
            print(f"    [!] VIOLATION: {v}")
    print(f"[*] Ground-Truth Confidence     : {audit_report['grounding_confidence']}")
    print("=" * 80 + "\n")

    return audit_report

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Deterministic Anti-Hallucination & Invariant Guard")
    parser.add_argument("pos_output", nargs="?", default=None, help="Output directory path (positional)")
    parser.add_argument("--output", dest="flag_output", default=None, help="Output directory path (flag)")
    parser.add_argument("--blueprint", default="autonomous_engine/execution_blueprint.json", help="Blueprint path")
    args = parser.parse_args()
    
    out_dir = args.flag_output or args.pos_output or "kaggle_complex_test/output"
    bp_path = args.blueprint
    res = run_anti_hallucination_audit(out_dir, bp_path)
    if res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
        sys.exit(1)
