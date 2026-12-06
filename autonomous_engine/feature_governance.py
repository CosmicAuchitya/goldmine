"""
=============================================================================
FEATURE GOVERNANCE & TIMING REGISTRY (DataX-Ray 360 — Phase 1.6 Closure)
=============================================================================
Single canonical source of truth for feature timing availability and post-event
leakage restrictions across Stage 5, Canonical Evidence Graph, LLM Prompts,
Strategy Playbook, Profit & Loss Mind, Plain Summary, and Anti-Hallucination Guard.

Enforces two independent gates:
  1. Upstream sanitization of LLM strategy/P&L recommendation contexts (never
     mutating the original raw dataset).
  2. Deterministic post-generation regex/phrase auditing rejecting both direct
     and indirect references to forbidden post-event features inside actions
     and recommendations (never trusting prompt instructions alone).
=============================================================================
"""

from __future__ import annotations

import copy
import re
from typing import Any, Dict, List, Optional, Sequence

import pandas as pd

try:
    from .target_resolver import is_deterministic_target_leakage
except ImportError:
    from target_resolver import is_deterministic_target_leakage


_INDIRECT_PATTERN_MAP: Dict[str, Dict[str, Any]] = {
    "duration": {
        "targets": {"y", "deposit", "subscribed", "response"},
        "reason": "Call duration is recorded strictly AFTER the telemarketing call ends; unusable for pre-call targeting, scoring, or winsorization.",
        "patterns": [
            r"\bduration\b",
            r"\bcall\s+duration\b",
            r"\btalk\s+time\b",
            r"\bcall\s+length\b",
            r"\blonger\s+call(?:s)?\b",
            r"\bcall\s+(?:minutes|seconds|mins)\b",
            r"\bduration[\s_-]*winsoriz\w*\b",
            r"\bwinsoriz\w*[^.\n]{0,50}\bduration\b",
            r"\bduration[\s_-]*outlier\w*\b",
            r"\bduration[\s_-]*based\b",
            r"\bduration[\s_-]*threshold\w*\b",
        ],
    },
    "reservation_status": {
        "targets": {"is_canceled", "booking_status", "canceled"},
        "reason": "Reservation status is a post-outcome booking ledger state leaking cancellation directly.",
        "patterns": [r"\breservation_status\b", r"\breservation status\b"],
    },
    "reservation_status_date": {
        "targets": {"is_canceled", "booking_status", "canceled"},
        "reason": "Reservation status date encodes post-outcome cancellation settlement.",
        "patterns": [r"\breservation_status_date\b", r"\breservation status date\b"],
    },
    "arr_delay": {
        "targets": {"dep_delay"},
        "reason": "Arrival delay occurs downstream after departure delay.",
        "patterns": [r"\barr_delay\b", r"\barrival delay\b"],
    },
    "dep_time": {
        "targets": {"dep_delay"},
        "reason": "Actual departure timestamp embeds departure delay after the fact.",
        "patterns": [r"\bdep_time\b"],
    },
    "arr_time": {
        "targets": {"dep_delay"},
        "reason": "Actual arrival timestamp occurs after flight completion.",
        "patterns": [r"\barr_time\b"],
    },
    "air_time": {
        "targets": {"dep_delay"},
        "reason": "Actual air time occurs after departure.",
        "patterns": [r"\bair_time\b"],
    },
    "tip": {
        "targets": {"payment"},
        "reason": "Recorded meter tip leaks NYC taxi credit-card vs cash payment type after trip settlement.",
        "patterns": [r"\btip\b"],
    },
}

_STATIC_FAILURE_SUBFLAGS = {"twf", "hdf", "pwf", "osf", "rnf"}


def _norm(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name or "").strip()).lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def _scoped_patterns_for_generic_col(col: str) -> List[str]:
    """
    For single alphabetic English words (e.g., `VISITS`, `SPEND`) discovered dynamically,
    avoid bare `\\bword\\b` matches that false-trigger on prose (`Zero Targeted Spend Advised`).
    Match explicit column references, logical expressions, or recommendation actions instead.
    """
    cl = col.lower().strip()
    esc = re.escape(cl)
    if re.fullmatch(r"[a-z]+", cl):
        return [
            rf"(?:`|'|\"|\[)\s*{esc}\s*(?:`|'|\"|\])",
            rf"\b{esc}\s*(?:=|==|>|<|>=|<=|\bin\s*\()",
            rf"\b(?:winsoriz\w*|target(?:ing)?|filter(?:ing)?\s+(?:on|by)|segment(?:ing)?\s+by|prioritiz\w*|cap(?:ping)?|threshold\s+on)\s+[`'\"]?{esc}\b",
        ]
    return [rf"\b{esc}\b"]


def build_feature_governance_registry(
    df: pd.DataFrame,
    target_col: Optional[str],
    binary_target: Optional[pd.Series] = None,
    cost_col: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Constructs a machine-readable feature availability & leakage governance registry.
    Never modifies `df`.
    """
    t_norm = _norm(target_col or "")
    cols = [str(c) for c in df.columns]

    forbidden_entries: List[Dict[str, Any]] = []
    seen_cols: set[str] = set()

    def _add_forbidden(col: str, reason: str, patterns: Optional[List[str]] = None) -> None:
        if col in seen_cols:
            return
        seen_cols.add(col)
        pats = list(patterns or _scoped_patterns_for_generic_col(col))
        forbidden_entries.append({
            "column": col,
            "timing_class": "POST_EVENT_FORBIDDEN",
            "reason": reason,
            "forbidden_patterns": pats,
        })

    # 1. Explicit domain post-event rules
    for col in cols:
        if col == target_col or (cost_col and col == cost_col) or str(col).startswith("_"):
            continue
        cl = col.lower().strip()
        cn = _norm(col)
        if cn in _INDIRECT_PATTERN_MAP:
            spec = _INDIRECT_PATTERN_MAP[cn]
            if not spec["targets"] or t_norm in spec["targets"]:
                _add_forbidden(col, spec["reason"], spec["patterns"])
                continue
        if t_norm in ("machine_failure", "failure") and cl in _STATIC_FAILURE_SUBFLAGS:
            _add_forbidden(col, f"`{col}` is a post-event failure mode sub-flag leaking Machine failure directly.")
            continue

    # 2. Reuse deterministic target-leakage detector from target_resolver
    if binary_target is not None:
        for col in cols:
            if col == target_col or (cost_col and col == cost_col) or col in seen_cols or str(col).startswith("_"):
                continue
            try:
                if is_deterministic_target_leakage(col, df[col], binary_target, target_col):
                    spec = _INDIRECT_PATTERN_MAP.get(_norm(col))
                    _add_forbidden(
                        col,
                        spec["reason"] if spec else f"`{col}` deterministically leaks target `{target_col}` or post-event state.",
                        spec["patterns"] if spec else None,
                    )
            except Exception:
                continue

    # 3. Separate IN_SESSION_ONLY behavioral columns (usable only for live in-session triggers, NOT pre-session)
    in_session_entries: List[Dict[str, Any]] = []
    if t_norm in ("revenue", "converted", "is_converted", "purchased", "purchase"):
        for col in cols:
            if _norm(col) in ("page_values", "pagevalues", "exit_rates", "exitrates", "bounce_rates", "bouncerates"):
                in_session_entries.append({
                    "column": col,
                    "timing_class": "IN_SESSION_ONLY",
                    "reason": f"`{col}` is generated mid-session near checkout; valid for live on-site triggers, NOT pre-click acquisition.",
                })

    return {
        "schema_version": "1.6",
        "target_col": target_col,
        "forbidden_post_event_features": forbidden_entries,
        "forbidden_column_names": [e["column"] for e in forbidden_entries],
        "in_session_only_features": in_session_entries,
        "in_session_column_names": [e["column"] for e in in_session_entries],
    }


def sanitize_hygiene_anomalies_for_recommendations(
    hygiene_report: Optional[Dict[str, Any]],
    forbidden_cols: Sequence[str],
) -> Optional[Dict[str, Any]]:
    """
    Returns a recommendation-safe copy of `data_hygiene_anomalies` with any
    forbidden post-event columns removed from action prompts — original dataset stays untouched.
    """
    if not isinstance(hygiene_report, dict):
        return hygiene_report
    forb_low = {str(c).lower().strip() for c in (forbidden_cols or []) if c}
    if not forb_low:
        return hygiene_report
    clean = copy.deepcopy(hygiene_report)
    if isinstance(clean.get("anomalies"), list):
        kept = [
            a for a in clean["anomalies"]
            if str((a or {}).get("column") or "").lower().strip() not in forb_low
        ]
        clean["anomalies"] = kept
        clean["anomaly_count"] = len(kept)
        if kept:
            clean["summary_en"] = " | ".join(str(a.get("detail_en") or "") for a in kept[:4] if a.get("detail_en")) or None
            clean["summary_hi"] = " | ".join(str(a.get("detail_hi") or "") for a in kept[:4] if a.get("detail_hi")) or None
        else:
            clean["summary_en"] = None
            clean["summary_hi"] = None
    return clean


def _is_explicit_exclusion_disclosure(line: str, forbidden_col: str) -> bool:
    """
    In non-recommendation disclosure text (e.g., Dossier leakage notice), allow sentences that
    explicitly state the column is excluded/blocked due to post-event leakage — as long as they
    do NOT recommend acting on/winsorizing/targeting it.
    """
    ll = line.lower()
    if any(act in ll for act in ("winsoriz", "recommend", "target ", "filter on", "scale ", "prioritize", "segment by", "threshold")):
        return False
    return any(
        ex in ll
        for ex in (
            "blocked", "excluded", "forbidden", "quarantined", "post-call leakage",
            "post-event leakage", "post-event", "never use", "do not use", "omitted",
        )
    )


def audit_text_for_forbidden_features(
    text: str,
    governance_registry: Optional[Dict[str, Any]],
    artifact_name: str,
    strict_recommendation_zone: bool = True,
) -> List[Dict[str, str]]:
    """
    Deterministically audits generated text or JSON-serialized recommendations for direct
    or indirect references to any `POST_EVENT_FORBIDDEN` feature.
    Returns list of violation dicts with `artifact`, `feature`, `pattern`, `snippet`.
    """
    if not text or not isinstance(governance_registry, dict):
        return []
    entries = list(governance_registry.get("forbidden_post_event_features") or [])
    if not entries:
        return []

    findings: List[Dict[str, str]] = []
    lines = [ln.strip() for ln in str(text).splitlines() if ln.strip()]
    if not lines:
        lines = [str(text).strip()]

    for entry in entries:
        col = str(entry.get("column") or "")
        patterns = list(entry.get("forbidden_patterns") or [rf"\b{re.escape(col.lower())}\b"])
        for ln in lines:
            ll = ln.lower()
            if not strict_recommendation_zone and _is_explicit_exclusion_disclosure(ln, col):
                continue
            for pat in patterns:
                m = re.search(pat, ll, flags=re.IGNORECASE)
                if m:
                    s_idx = max(0, m.start() - 35)
                    e_idx = min(len(ln), m.end() + 45)
                    findings.append({
                        "artifact": artifact_name,
                        "feature": col,
                        "pattern": pat,
                        "snippet": ln[s_idx:e_idx],
                    })
                    break
    return findings
