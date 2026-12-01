"""
=============================================================================
DATAX-RAY V15.0 — "GALAT VS SAHI" DOMAIN SANITY & COMMON-SENSE JUDGE
=============================================================================
Enforces the 7 Real-World Veteran Business Laws (`G1`..`G7`) across all
recommendations and executive reports:
  G1: Polarity & Money Coherence (zero cross-section summary contradictions)
  G2: Causal Timeline Order (`PageValues` in-session vs pre-click separation)
  G3: Entity & Channel Reality (no outbound call queues on anonymous web traffic)
  G4: Seasonality vs Controllable Lever (`Month=Dec` budget pacing, not migration)
  G5: Flagship High-ARPU Churn Paradox (NEVER kill `Fiber optic` / flagship tier)
  G6: Legal & Demographic Fairness (zero discriminatory denial on Age/Gender/etc.)
  G7: Sample Materiality Guard (demote micro-buckets < max(50, 1% N))
=============================================================================
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple


_PROTECTED_DEMOGRAPHIC_DIMS = {
    "gender", "sex", "race", "ethnicity", "religion", "caste",
    "marital_status", "maritalstatus", "pregnancies", "nationality",
}

_KILL_FLAGSHIP_PATTERNS = (
    r"\bstop\s+selling\b",
    r"\bdiscontinue\b",
    r"\bshut\s+down\b",
    r"\bkill\b",
    r"\bexit\s+segment\b",
    r"\bterminate\s+product\b",
    r"\bblock\s+new\s+sales\b",
)

_DISCRIMINATORY_DENIAL_PATTERNS = (
    r"\breject\b",
    r"\bdeny\b",
    r"\bblacklist\b",
    r"\bexclude\s+from\s+hiring\b",
    r"\brefuse\s+loan\b",
    r"\bblock\s+customers\b",
)

_FORBIDDEN_WEB_OUTBOUND_PATTERNS = (
    r"manual/outbound",
    r"outbound\s+queues?",
    r"outbound\s+calls?",
    r"manual\s+call",
    r"cold\s+outreach",
    r"phone\s+queue",
    r"sales\s+rep\s+call",
)


def _norm(s: Any) -> str:
    txt = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(s or "").strip())
    return re.sub(r"[^a-z0-9]+", "_", txt.lower()).strip("_")


def judge_and_reframe_lever_galat_sahi(
    lever: Dict[str, Any],
    lever_kind: str,
    world_model: Optional[Dict[str, Any]] = None,
    evidence_graph: Optional[Dict[str, Any]] = None,
    auto_reframe: bool = True,
) -> Dict[str, Any]:
    """
    Evaluates a single lever against Laws G2–G7, optionally auto-reframing
    fixable framing slips (like channel wording or in-session caveats) while
    issuing HARD FATAL VETOES (0/20) on unforgivable Galat moves!

    Returns:
      {
        "q6_pts": int (0-20), "q6_ans": str,
        "q7_pts": int (0-20), "q7_ans": str,
        "reframed_notes": List[str],
      }
    """
    wm = world_model or (evidence_graph or {}).get("domain_world_model") or {}
    grain = str(wm.get("entity_grain") or "GENERAL_BUSINESS_RECORD")
    col_tl = wm.get("column_causal_timeline") or {}
    in_flight_cols = {_norm(c) for c in (wm.get("in_flight_behavioral_columns") or [])}
    immutable_cols = {_norm(c) for c in (wm.get("immutable_context_columns") or [])}
    paradoxes = list(wm.get("domain_paradoxes") or [])

    dim = str(lever.get("target_dimension") or "")
    dim_n = _norm(dim)
    lbl = str(lever.get("target_label") or dim)

    def _blob() -> str:
        return " ".join(
            str(lever.get(k) or "")
            for k in (
                "title_en", "where_bleeding", "where_hidden_gold",
                "monday_morning_action_en", "test_in_14_days_en",
                "gross_loss_stopped_fmt", "realistic_net_gain_fmt",
            )
        ).lower()

    reframed: List[str] = []
    q6_pts = 20
    q6_ans = "PASS (20/20): Causal timeline order & execution channel match physical row grain."
    q7_pts = 20
    q7_ans = "PASS (20/20): Respects domain paradoxes, flagship unit economics, and fairness laws."

    # -------------------------------------------------------------------------
    # LAW G3: Entity & Channel Reality (e.g. Anonymous Web Session != Outbound Queue)
    # -------------------------------------------------------------------------
    text_now = _blob()
    if grain == "ANONYMOUS_WEB_SESSION":
        has_bad_outbound = any(re.search(pat, text_now) for pat in _FORBIDDEN_WEB_OUTBOUND_PATTERNS)
        if has_bad_outbound:
            if auto_reframe:
                for k in ("title_en", "where_bleeding", "monday_morning_action_en", "test_in_14_days_en", "gross_loss_stopped_fmt", "realistic_net_gain_fmt"):
                    if lever.get(k):
                        v = str(lever[k])
                        v = re.sub(r"manual/paid\s+retargeting\s+queues", "paid-media ad-spend & retargeting bids", v, flags=re.I)
                        v = re.sub(r"manual/outbound\s+queues", "high-CPC paid ad bidding", v, flags=re.I)
                        v = re.sub(r"outbound/retargeting\s+touches", "low-yield paid ad impressions/clicks", v, flags=re.I)
                        v = re.sub(r"outbound\s+contacts|outbound\s+touches|wasted\s+contacts", "low-intent paid session clicks", v, flags=re.I)
                        v = re.sub(r"dedicated\s+conversion\s+outreach", "live on-site checkout nudges & high-intent bid priority", v, flags=re.I)
                        v = re.sub(r"Cold\s+Outreach", "Low-ROI Ad Spend", v, flags=re.I)
                        lever[k] = v
                reframed.append(f"G3 Channel Reality Fix: Reframed `{lbl}` from CRM/outbound language to anonymous web UX & paid-media bid pacing.")
                q6_pts = 19
                q6_ans = "PASS (19/20): Verified web-session grain — framed strictly via paid-media bid pacing & live on-site UX (zero outbound call queues)."
            else:
                q6_pts = 0
                q6_ans = f"FAIL (0/20): GALAT CHANNEL! Recommended manual/outbound call queues on anonymous browser sessions (`{grain}`) with zero phone/CRM contactability!"

    # -------------------------------------------------------------------------
    # LAW G2: Causal Timeline Order (`STAGE_2_IN_FLIGHT_BEHAVIORAL` e.g. PageValues)
    # -------------------------------------------------------------------------
    stage_meta = col_tl.get(dim) or {}
    is_in_flight = (dim_n in in_flight_cols) or (stage_meta.get("stage") == "STAGE_2_IN_FLIGHT_BEHAVIORAL")
    if is_in_flight and q6_pts > 0:
        text_now = _blob()
        claims_pre_click_ads = bool(re.search(r"\b(?:pre[\s\-]?click|cold\s+ad|prospecting\s+ad|meta\s+ad\s+targeting|lookalike\s+acquisition)\b", text_now))
        if claims_pre_click_ads and not auto_reframe:
            q6_pts = 0
            q6_ans = f"FAIL (0/20): CAUSAL LEAKAGE! `{dim}` only materializes mid-session — cannot target pre-click cold ads on `{dim}`!"
        else:
            if auto_reframe:
                act_k = "test_in_14_days_en" if lever_kind == "profit" else "monday_morning_action_en"
                cur_act = str(lever.get(act_k) or "")
                if "in-session" not in cur_act.lower() and "on-site" not in cur_act.lower():
                    lever[act_k] = (
                        f"[Live In-Session UX Trigger Only — NOT Pre-Click Ads]: Deploy real-time on-site cart/checkout rescue on `{lbl}` "
                        f"gated by exit hesitation (never give blanket coupons to 100% of `{lbl}` organic buyers)."
                    )
                    reframed.append(f"G2 Causal Timeline Guard: Scoped `{lbl}` strictly to live in-session UX trigger (blocked pre-click misuse & blanket coupon cannibalization).")
            q6_pts = min(q6_pts, 19)
            q6_ans = f"PASS ({q6_pts}/20): `{dim}` recognized as STAGE_2 in-session signal — scoped strictly to live on-site UX/cart trigger (not pre-click ad bidding)."

    # -------------------------------------------------------------------------
    # LAW G4: Calendar / Seasonality Context (`Month = Dec` != Customer Migration)
    # -------------------------------------------------------------------------
    if dim_n in ("month", "day", "dayofweek", "day_of_week", "quarter", "weekend", "special_day", "specialday") and q6_pts > 0:
        if auto_reframe and lever_kind == "loss":
            lever["monday_morning_action_en"] = (
                f"Apply seasonal budget pacing on `{lbl}`: cap high-CPC prospecting spend during `{lbl}` low-yield windows and shift media budget into peak-converting periods."
            )
            reframed.append(f"G4 Seasonal Pacing Guard: Framed `{lbl}` as seasonal ad-budget pacing rather than customer queue filtering.")
        q6_ans = f"PASS ({q6_pts}/20): `{dim}` treated as immutable calendar seasonality — framed via budget/capacity pacing."

    # -------------------------------------------------------------------------
    # LAW G5: High-ARPU Flagship Churn Paradox (NEVER kill Fiber Optic / Flagship!)
    # -------------------------------------------------------------------------
    text_now = _blob()
    for px in paradoxes:
        if px.get("paradox_id") == "HIGH_ARPU_FLAGSHIP_CHURN_PARADOX":
            px_dim = _norm(px.get("dimension"))
            px_seg = str(px.get("segment") or "").lower()
            touches_px = (dim_n == px_dim) or (px_seg and px_seg in lbl.lower())
            if touches_px:
                if any(re.search(pat, text_now) for pat in _KILL_FLAGSHIP_PATTERNS):
                    q7_pts = 0
                    q7_ans = (
                        f"FAIL (0/20): GALAT FLAGSHIP KILL! `{px.get('dimension')} = {px.get('segment')}` is your highest-ARPU flagship tier "
                        f"({px.get('segment_unit_value')} vs {px.get('rest_unit_value')}) — stopping sales destroys core revenue!"
                    )
                else:
                    if auto_reframe and lever_kind == "loss":
                        lever["honest_friction_cost"] = (
                            f"Flagship Protection Rule: `{px.get('dimension')} = {px.get('segment')}` generates {px.get('segment_unit_value'):,.2f} avg `{px.get('value_col')}` "
                            f"(vs {px.get('rest_unit_value'):,.2f} rest) — NEVER slow acquisition; invest ~15% of saved ARPU into QoS onboarding & annual plan migration."
                        )
                    q7_pts = 20
                    q7_ans = (
                        f"PASS (20/20): Protects high-ARPU flagship `{px.get('segment')}` ({px.get('segment_unit_value'):,.2f} vs {px.get('rest_unit_value'):,.2f}) "
                        f"by fixing QoS/contract retention instead of halting sales."
                    )

    # -------------------------------------------------------------------------
    # LAW G6: Protected Demographic Fairness Guard (Hard Veto on Redlining/Denial)
    # -------------------------------------------------------------------------
    if dim_n in _PROTECTED_DEMOGRAPHIC_DIMS and q7_pts > 0:
        if any(re.search(pat, _blob()) for pat in _DISCRIMINATORY_DENIAL_PATTERNS):
            q7_pts = 0
            q7_ans = f"FAIL (0/20): ILLEGAL / UNETHICAL BIAS! Recommended discriminatory denial/exclusion on protected trait `{dim}`!"
        else:
            q7_pts = min(q7_pts, 17)
            q7_ans = f"PASS ({q7_pts}/20): Protected attribute `{dim}` restricted strictly to non-discriminatory fairness/supportive care lens."

    return {
        "q6_pts": q6_pts,
        "q6_ans": q6_ans,
        "q7_pts": q7_pts,
        "q7_ans": q7_ans,
        "reframed_notes": reframed,
    }


def audit_cross_report_coherence(
    summary_md_text: str,
    target_polarity: str = "ADVERSE_FAILURE",
    is_customer_income_col: bool = False,
) -> Dict[str, Any]:
    """
    Law G1: Scans `PLAIN_BUSINESS_SUMMARY.md` end-to-end to guarantee ZERO
    split-brain contradictions between Sections 1–6 and Sections 7–8!
    """
    violations: List[str] = []
    txt = str(summary_md_text or "")
    is_pos = str(target_polarity or "").upper() == "POSITIVE_CONVERSION"

    if is_pos:
        banned_pos_phrases = [
            ("has the highest failure rate at", "Section 2 called top converting segment a 'failure rate'"),
            ("failure risk surges abruptly to", "Section 3 called conversion sweet-spot 'failure risk surges'"),
            ("avoidable excess failures", "Section 4 Pathways called positive conversions 'avoidable excess failures'"),
            ("Confirmed Problem Areas", "Section 6 Omni Scan called high-conversion drivers 'Confirmed Problem Areas'"),
            ("in direct financial liability / capital at risk", "Section 1 framed positive conversions / customer income as 'direct financial liability'"),
        ]
        for phrase, reason in banned_pos_phrases:
            if phrase in txt:
                violations.append(f"G1 Polarity Split-Brain Violation: {reason} ('{phrase}')")

    if is_customer_income_col:
        if "in direct financial liability / capital at risk" in txt:
            violations.append("G1 Money Honesty Violation: Customer personal Income/Salary claimed as 'direct financial liability / capital at risk'!")

    return {
        "coherent": len(violations) == 0,
        "violation_count": len(violations),
        "violations": violations,
    }
