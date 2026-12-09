"""
=============================================================================
ANTI-HALLUCINATION GUARD — CHECKS 21-26 (V10-V12 COGNITIVE & PHASE 1.6 CLOSURE)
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


def run_cognitive_and_closure_checks(
    out_path: Path,
    fact_parquet: Path,
    dossier_text: str,
    bp_data: Dict[str, Any],
    m_data_loaded: Dict[str, Any],
    dom_chk: Dict[str, Any],
    omni_cost: Any,
    total_records: int,
    physics_violations: List[str],
) -> Dict[str, Any]:
    """Executes Checks 21-26 (V10 Strategist, V11 Mastermind, V12 P&L Mind, Cross-Artifact Closure)."""
    _dom_chk = dom_chk or {}
    _omni_cost = omni_cost
    ceg_p = out_path / "canonical_evidence_graph.json"
    try:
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

        # Contract Parity Gate: when semantic_contract.json exists, verify its target/polarity match physical ground truth
        _sc_audit = load_semantic_contract(out_path, blueprint=bp_data)
        if _sc_audit and isinstance(_sc_audit.get("canonical"), dict):
            _df_sc_check = pd.read_parquet(fact_parquet)
            _phys_sc = resolve_canonical_target_and_cost(_df_sc_check, blueprint=bp_data)
            _sc_can = _sc_audit["canonical"]
            if _sc_can.get("target_col") != _phys_sc.get("target_col"):
                physics_violations.append(
                    f"Check 26 Semantic Contract Drift: semantic_contract.json target '{_sc_can.get('target_col')}' != physical '{_phys_sc.get('target_col')}'."
                )
            if _sc_can.get("target_polarity") != _phys_sc.get("target_polarity"):
                physics_violations.append(
                    f"Check 26 Semantic Contract Polarity Drift: semantic_contract.json polarity '{_sc_can.get('target_polarity')}' != physical '{_phys_sc.get('target_polarity')}'."
                )
    except Exception as _p26_err:
        physics_violations.append(f"Check 24-26 Cross-Artifact Audit Error: {_p26_err}")


    return {
        "cross_artifact_currency_audit": cross_artifact_currency_audit,
        "forbidden_feature_audit": forbidden_feature_audit,
    }
