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
    from .common_utils import locate_primary_fact_parquet
    from .certification_status import resolve_certification_status
    from .guard_checks_physics import run_physics_and_dossier_checks
    from .guard_checks_semantic_bi import run_semantic_and_bi_checks
    from .guard_checks_cognitive_closure import run_cognitive_and_closure_checks
except ImportError:
    from guard_checks_physics import run_physics_and_dossier_checks
    from guard_checks_semantic_bi import run_semantic_and_bi_checks
    from guard_checks_cognitive_closure import run_cognitive_and_closure_checks
    try:
        from common_utils import locate_primary_fact_parquet
        from certification_status import resolve_certification_status
    except ImportError:
        def locate_primary_fact_parquet(out_dir, allow_legacy: bool = True):
            out_p = Path(out_dir)
            p = out_p / "bi_ready_fact.parquet"
            return p if p.exists() else None
        def resolve_certification_status(*, layer1_status: str, layer2_status: str, requires_human_confirmation: bool = False, is_persisted_legacy: bool = False):
            return {"layer1_status": layer1_status, "layer2_status": layer2_status, "certification_status": "STILL_INCORRECT"}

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
    fact_parquet = locate_primary_fact_parquet(out_path, allow_legacy=True)

    if fact_parquet is None:
        cert_fail = resolve_certification_status(layer1_status="FAIL", layer2_status="NOT_TESTED")
        return {
            "status": "FAILED",
            "grounding_confidence": "FAILED - CRITICAL INVARIANT VIOLATION",
            "evidence_profile": evidence_profile or ("production" if require_complete_evidence else "minimal"),
            "reason": "No fact Parquet table found to audit",
            "physics_invariant_violations": ["Check 9.0 Missing Mandatory Evidence Artifact: No fact Parquet table found!"],
            **cert_fail,
        }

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

    phys_res = run_physics_and_dossier_checks(
        con=con,
        out_path=out_path,
        fact_cols=fact_cols,
        total_records=total_records,
        dossier_text=dossier_text,
        bp_data=bp_data,
        early_violations=early_violations,
    )
    target_col = phys_res["target_col"]
    hallucinated_columns = phys_res["hallucinated_columns"]
    target_stats = phys_res["target_stats"]
    numerical_claims = phys_res["numerical_claims"]
    physics_violations = phys_res["physics_violations"]

    sem_res = run_semantic_and_bi_checks(
        con=con,
        out_path=out_path,
        fact_parquet=fact_parquet,
        fact_cols=fact_cols,
        total_records=total_records,
        dossier_file=dossier_file,
        dossier_text=dossier_text,
        bp_data=bp_data,
        target_col=target_col,
        target_stats=target_stats,
        physics_violations=physics_violations,
        evidence_profiles=EVIDENCE_PROFILES,
        require_complete_evidence=require_complete_evidence,
        evidence_profile=evidence_profile,
        expected_run_id=expected_run_id,
        expected_dataset_name=expected_dataset_name,
    )
    active_profile = sem_res["active_profile"]
    m_data_loaded = sem_res["m_data_loaded"]

    cog_res = run_cognitive_and_closure_checks(
        out_path=out_path,
        fact_parquet=fact_parquet,
        dossier_text=dossier_text,
        bp_data=bp_data,
        m_data_loaded=m_data_loaded,
        dom_chk=sem_res["dom_chk"],
        omni_cost=sem_res["omni_cost"],
        total_records=total_records,
        physics_violations=physics_violations,
    )
    cross_artifact_currency_audit = cog_res["cross_artifact_currency_audit"]
    forbidden_feature_audit = cog_res["forbidden_feature_audit"]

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
    _has_layer1_fail = len(hallucinated_columns) > 0 or any(
        not str(v).startswith(("Check 24", "Check 25", "Check 26")) for v in physics_violations
    )
    _has_layer2_fail = any(
        str(v).startswith(("Check 24", "Check 25", "Check 26")) for v in physics_violations
    )
    _layer1_status = "FAIL" if _has_layer1_fail else "PASS"
    _layer2_status = (
        "FAIL"
        if _has_layer2_fail
        else ("NEEDS_HUMAN_CONFIRMATION" if _polarity_unresolved else "PASS")
    )
    _cert_meta = resolve_certification_status(
        layer1_status=_layer1_status,
        layer2_status=_layer2_status,
        requires_human_confirmation=_polarity_unresolved,
        is_persisted_legacy=False,
    )

    audit_report = {
        "dataset_audited": fact_parquet.name,
        "evidence_profile": active_profile,
        "total_ground_truth_records": total_records,
        "total_columns_verified": len(fact_cols),
        "target_metric": target_col,
        "target_polarity": _audited_polarity,
        "polarity_audit_status": "UNRESOLVED" if _polarity_unresolved else "RESOLVED",
        "requires_human_confirmation": _polarity_unresolved,
        "layer1_status": _cert_meta["layer1_status"],
        "layer2_status": _cert_meta["layer2_status"],
        "certification_status": _cert_meta["certification_status"],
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
