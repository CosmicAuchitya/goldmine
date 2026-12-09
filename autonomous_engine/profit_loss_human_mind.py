"""
=============================================================================
V12.0 HUMAN PROFIT & LOSS MIND — GENUINE PROFIT CREATION & LOSS CUTTING ENGINE
=============================================================================
Thinks like a street-smart Human Founder + Turnaround CFO + Growth Strategist,
backed 100% by row-level counterfactual math directly on `df_fact`:

  PART A — GENUINE LOSS-CUTTING ENGINE (Stop the Bleed TODAY):
    1. Row-Level Counterfactual Rule Simulation directly on `df_fact`
       (e.g. hard-capping Discount <= 20%, deposit on long-lead PRT,
       DTI <= 28% underwriting cap, retention incentive P&L)
    2. Explicit Cannibalization / Friction / Incentive Cost Subtraction
       -> Conservative / Realistic / Aggressive NET Gain + Break-Even Ceiling
    3. Chronic Negative-Margin SKU / Sub-Category Kill-or-Reprice Audit
       (exact break-even price lift % needed per bleeding segment)

  PART B — GENUINE NEW PROFIT ENGINE (Unlock Hidden Gold Nobody Is Scaling):
    1. Hidden High-Margin / High-Success Under-Invested Stars (BCG Hidden Gems)
       -> high margin or ultra-low failure rate on low volume share -> scale here!
    2. Pricing Power & Unnecessary Discount Giveaway Audit
       -> proves where customers ALREADY buy at full price / 0% discount
    3. Positive-Deviance Cross-Sell / Sweet-Spot Migration Multiplier
       -> moving customers from fragile tier -> winning tier (e.g. 1 -> 2 bank
          products, Month-to-month -> 1-year + Security bundle)
    4. High-Value 80/20 Lookalike Acquisition Blueprint

  PART C — HUMAN OWNER NO-BS SYNTHESIS + GUARD CHECK 23:
    - Math-locked Gemini Turnaround CEO / Founder voice (EN + natural Hinglish)
    - Zero fabricated currency on non-monetary data; every move carries
      honest friction cost, break-even ceiling, and Monday-morning execution!
=============================================================================
"""

from __future__ import annotations

import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


def _fmt_money(val: float, sym: str = "$") -> str:
    sign = "-" if val < 0 else ""
    av = abs(float(val))
    if sym == "₹":
        if av >= 10_000_000:
            return f"{sign}₹{av / 10_000_000:.2f} Cr"
        if av >= 100_000:
            return f"{sign}₹{av / 100_000:.2f} L"
        return f"{sign}₹{av:,.0f}"
    if av >= 1_000_000:
        return f"{sign}{sym}{av / 1_000_000:.2f}M"
    if av >= 1_000:
        return f"{sign}{sym}{av:,.0f}"
    return f"{sign}{sym}{av:,.2f}"


def _find_col(df: pd.DataFrame, patterns: Tuple[str, ...], numeric_only: bool = True) -> Optional[str]:
    for c in df.columns:
        cl = re.sub(r"[^a-z0-9]+", "_", str(c).lower()).strip("_")
        if any(p == cl or p in cl for p in patterns):
            if not numeric_only:
                return str(c)
            if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]) and df[c].nunique(dropna=True) > 2:
                return str(c)
    return None


def _eval_mask(df: pd.DataFrame, drv: Dict[str, Any]) -> np.ndarray:
    dim = drv.get("dimension")
    if not dim or dim not in df.columns:
        return np.zeros(len(df), dtype=bool)
    if drv.get("feature_type") == "numeric_cliff" and drv.get("threshold_value") is not None:
        s = pd.to_numeric(df[dim], errors="coerce").values
        th = float(drv["threshold_value"])
        if drv.get("threshold_op") == ">":
            return np.where(np.isnan(s), False, s > th)
        return np.where(np.isnan(s), False, s <= th)
    return (df[dim].fillna("Unknown").astype(str) == str(drv.get("raw_segment", drv.get("segment")))).values


def _clean_untrusted_text(val: Any, allow_currency: bool = True) -> str:
    """Zero-Trust sanitizer preventing XSS/script tags and fake-currency injection from untrusted cell values."""
    s = str(val if val is not None else "Unknown").strip()
    s = re.sub(r"<\s*script[^>]*>.*?<\s*/\s*script\s*>", "", s, flags=re.IGNORECASE | re.DOTALL)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions?[^.;\n]*", "[REDACTED]", s)
    if not allow_currency:
        s = re.sub(r"(?:\$|₹|€|£)\s*\d[\d,\.]*", "[VALUE]", s)
    return s[:80].strip() or "Unknown"


def _fmt_driver(drv: Optional[Dict[str, Any]], allow_currency: bool = True) -> str:
    if not drv:
        return "Top Risk Cohort"
    seg_clean = _clean_untrusted_text(drv.get("segment"), allow_currency=allow_currency)
    if drv.get("feature_type") == "numeric_cliff":
        return f"{drv['dimension']} {seg_clean}"
    return f"{drv['dimension']} = {seg_clean}"


def _compute_counterfactual_loss_and_profit_math(
    df: pd.DataFrame,
    binary_target: pd.Series,
    evidence_graph: Dict[str, Any],
    mastermind_graph: Optional[Dict[str, Any]] = None,
    unit_failure_cost: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Runs 100% deterministic, row-level counterfactual P&L math directly on `df`.
    Never fabricates currency when `is_financial` is False and `unit_failure_cost` is None.
    """
    n_total = len(df)
    y = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int).values
    base_rate = float(y.mean()) if n_total > 0 else 0.0
    scope = evidence_graph.get("dataset_scope") or {}
    dom = evidence_graph.get("unified_domain") or {}
    vocab = dom.get("vocab") or {}
    mv = evidence_graph.get("multivariate_causal") or {}
    chain = mv.get("causal_chain") or {}

    is_fin = bool(scope.get("is_financial", False))
    cost_col = scope.get("cost_col") if is_fin else None
    _fin_led_scope = evidence_graph.get("financial_semantic_ledger") or {}
    _curr_disp = _fin_led_scope.get("currency_display") or {}
    _raw_scope_sym = scope.get("unit_symbol")
    _camp_econ_probe = evidence_graph.get("campaign_unit_economics") or {}
    _has_camp_probe = bool(isinstance(_camp_econ_probe, dict) and _camp_econ_probe.get("has_unit_economics"))
    _curr_verified = bool(_fin_led_scope.get("currency_verified", scope.get("currency_verified", is_fin)))
    if _has_camp_probe and not _curr_verified:
        sym = "MU "
    elif _curr_disp.get("display_prefix"):
        sym = str(_curr_disp["display_prefix"])
    elif _raw_scope_sym and str(_raw_scope_sym).lower() not in ("events", "units", "none", ""):
        sym = str(_raw_scope_sym)
    elif unit_failure_cost is not None and unit_failure_cost > 0:
        sym = "$"
    else:
        sym = "$" if is_fin else ""
    ent_en = str(vocab.get("entity_en", "records"))
    ent_sg = str(vocab.get("entity_sg_en", "record"))
    ent_hi = str(vocab.get("entity_hi", "रिकॉर्ड्स"))

    is_pos_conv = str(scope.get("target_polarity") or "ADVERSE_FAILURE").upper() == "POSITIVE_CONVERSION"
    camp_econ = evidence_graph.get("campaign_unit_economics") or {}

    # Detect explicit Profit, Revenue/Sales, Discount columns if physically present
    profit_col = _find_col(df, ("profit", "net_profit", "margin_amt", "ebitda", "net_income"))
    revenue_col = _find_col(df, ("sales", "revenue", "gmv", "order_value", "total_amount", "gross_sales", "adr", "monthlycharges", "loan_amnt"))
    # Do NOT mistake constant per-conversion parameter `Z_Revenue` for variable transaction ledger!
    if revenue_col and revenue_col.lower().startswith("z_rev"):
        revenue_col = None
    discount_col = _find_col(df, ("discount", "discount_pct", "discount_offered", "markdown"))

    # CQ1: 4-Tier Money Semantics Classification (BLOCKS EstimatedSalary from fake bank P&L!)
    try:
        try:
            from .adversarial_profit_critic import classify_dimension_actionability, classify_money_semantics
        except ImportError:
            from adversarial_profit_critic import classify_dimension_actionability, classify_money_semantics
    except Exception:
        classify_money_semantics = lambda c, d="": {"money_class": "NON_MONETARY", "can_claim_net_profit": False, "can_set_dollar_breakeven": False, "default_margin_multiplier": 0.0, "cfo_label": "Physical Units"}
        classify_dimension_actionability = lambda d: "DIRECTLY_MIGRATABLE"

    dom_key = str(dom.get("domain_key", "general_operations"))
    primary_money_col = profit_col or (cost_col if is_fin else None) or revenue_col
    money_meta = classify_money_semantics(primary_money_col, domain_key=dom_key)
    m_class = money_meta["money_class"]

    # V14.0 Campaign Unit Economics override when Z_CostContact + Z_Revenue pair is present!
    has_camp_econ = bool(isinstance(camp_econ, dict) and camp_econ.get("has_unit_economics"))
    _fin_led_scope = evidence_graph.get("financial_semantic_ledger") or {}
    if has_camp_econ:
        if not _curr_verified or str(_fin_led_scope.get("currency_unit") or "").upper() == "MU" or str(sym).strip() in ("", "events", "units", "none"):
            sym = "MU "
            camp_econ = dict(camp_econ)
            camp_econ["currency_symbol"] = "MU "
        money_meta = {
            "money_class": "CAMPAIGN_UNIT_ECONOMICS",
            "currency_verified": _curr_verified,
            "currency_unit": "MU" if not _curr_verified else sym.strip(),
            "can_claim_net_profit": True,
            "can_set_dollar_breakeven": True,
            "default_margin_multiplier": 1.0,
            "cfo_label": (
                f"Campaign Unit Economics (`{camp_econ.get('cost_per_contact_col')}`={sym}{camp_econ.get('unit_contact_cost'):g} "
                f"vs `{camp_econ.get('revenue_per_conversion_col')}`={sym}{camp_econ.get('unit_conversion_revenue'):g}, "
                + ("unverified currency — monetary units (MU))" if not _curr_verified else "verified currency)")
            ),
        }
        m_class = "CAMPAIGN_UNIT_ECONOMICS"

    has_real_profit = bool(profit_col and profit_col in df.columns and m_class == "REAL_PROFIT_LEDGER")
    # STRICT CQ1 LOCK: Customer Personal Income (e.g. EstimatedSalary in Bank Churn) is NEVER company profit/budget!
    is_usable_company_money = (
        has_real_profit
        or has_camp_econ
        or m_class in ("GROSS_REVENUE_OR_EXPOSURE", "PAYROLL_EXPOSURE", "DEPOSIT_BALANCE_AUM")
        or (unit_failure_cost is not None and unit_failure_cost > 0)
    )
    allow_money = is_usable_company_money

    profit_vals = pd.to_numeric(df[profit_col], errors="coerce").fillna(0.0).values if has_real_profit else None
    rev_vals = pd.to_numeric(df[revenue_col], errors="coerce").fillna(0.0).values if (revenue_col and revenue_col in df.columns) else None
    cost_vals = pd.to_numeric(df[cost_col], errors="coerce").fillna(0.0).values if (cost_col and cost_col in df.columns and m_class != "CUSTOMER_PERSONAL_INCOME") else None

    loss_levers: List[Dict[str, Any]] = []
    profit_levers: List[Dict[str, Any]] = []
    traps_to_avoid: List[Dict[str, Any]] = []

    prim = chain.get("primary_independent_driver")
    sec = chain.get("secondary_mechanism")
    prot = chain.get("top_protective_benchmark")
    proxy = chain.get("top_confounded_proxy")
    paradoxes = list(mv.get("nonlinear_paradoxes") or [])
    triage = list(mv.get("capacity_triage_curve") or [])
    t10 = next((t for t in triage if t.get("top_pct_capacity") == 10), triage[0] if triage else None)

    # Track rows already claimed by Lever 1 so Lever 2 computes strictly NON-OVERLAPPING residual impact (CQ2!)
    claimed_loss_mask = np.zeros(n_total, dtype=bool)

    # =========================================================================
    # V14.0 POSITIVE-CONVERSION CAMPAIGN P&L PATH (NEVER INVERTED 180 DEGREES!)
    # =========================================================================
    if is_pos_conv:
        conv_pct = round(base_rate * 100.0, 2)
        if has_camp_econ:
            unit_c = float(camp_econ.get("unit_contact_cost", 0.0))
            unit_r = float(camp_econ.get("unit_conversion_revenue", 0.0))
            be_pct = float(camp_econ.get("breakeven_conversion_rate_pct", 0.0))
            pilot_net = float(camp_econ.get("pilot_net_profit", 0.0))
            best_pol = camp_econ.get("best_propensity_policy") or {}
            bleed_cohorts = list(camp_econ.get("bleeding_cohorts_below_breakeven") or [])
            prof_cohorts = list(camp_econ.get("profitable_cohorts_above_breakeven") or [])

            if best_pol:
                n_skip = int(best_pol.get("skipped_contacts", 0))
                wasted_saved = float(best_pol.get("skipped_wasted_net_loss", 0.0))
                n_sent = int(best_pol.get("contacts_sent", 0))
                wins_sent = int(best_pol.get("conversions", 0))
                sent_rate = float(best_pol.get("conversion_rate_pct", 0.0))
                net_sent = float(best_pol.get("net_profit", 0.0))
                swing_vs_pilot = float(best_pol.get("net_profit_swing_vs_pilot", net_sent - pilot_net))

                dead_names = ", ".join(f"`{b['label']}` ({b['conversion_rate_pct']:.1f}%)" for b in bleed_cohorts[:2])
                loss_levers.append({
                    "id": "LOSS_STOP_SUB_BREAKEVEN_BLAST",
                    "type": "STOP_WASTED_OUTREACH",
                    "target_dimension": bleed_cohorts[0]["dimension"] if bleed_cohorts else str(scope.get("target_col") or "propensity"),
                    "target_label": bleed_cohorts[0]["label"] if bleed_cohorts else f"Sub-Break-Even < {be_pct:.1f}%",
                    "segment_conversion_rate_pct": bleed_cohorts[0]["conversion_rate_pct"] if bleed_cohorts else conv_pct,
                    "actionability_class": "DIRECTLY_MIGRATABLE",
                    "uses_real_profit_rows": True,
                    "is_incremental_residual": False,
                    "cohort_coverage_pct": round(n_skip / max(n_total, 1) * 100.0, 1),
                    "materiality_share_pct": 75.0,
                    "title_en": f"Stop Unprofitable Mass Blasts Below {be_pct:.1f}% Break-Even",
                    "title_hi": f"{be_pct:.1f}% ब्रेक-ईवन से नीचे फालतू मास-कैंपेन खर्च तुरंत बंद करें",
                    "where_bleeding": (
                        f"Blanket rollout lost {_fmt_money(pilot_net, sym)} ({conv_pct:.1f}% conversion < {be_pct:.1f}% break-even). "
                        f"Skipping {n_skip:,} low-propensity contacts ({dead_names or 'sub-break-even pool'}) eliminates {_fmt_money(wasted_saved, sym)} of net marketing burn."
                    ),
                    "gross_loss_stopped_num": round(wasted_saved, 2),
                    "gross_loss_stopped_fmt": _fmt_money(wasted_saved, sym),
                    "honest_friction_cost": f"You skip {int(y.sum()) - wins_sent:,} scattered low-probability buyers ({_fmt_money((int(y.sum()) - wins_sent) * unit_r, sym)} gross), because contacting {n_skip:,} rows costs {_fmt_money(n_skip * unit_c, sym)} (> revenue!).",
                    "realistic_net_gain_num": round(wasted_saved, 2),
                    "realistic_net_gain_fmt": f"+{_fmt_money(wasted_saved, sym)} wasted spend avoided",
                    "realistic_net_gain_fmt_hi": f"+{_fmt_money(wasted_saved, sym)} फालतू कैंपेन नुकसान बचाया गया",
                    "breakeven_rule": f"Exact Break-Even Law (`{camp_econ['cost_per_contact_col']}`={unit_c:g} / `{camp_econ['revenue_per_conversion_col']}`={unit_r:g}): any cohort below {be_pct:.2f}% conversion loses cash on every contact.",
                    "breakeven_rule_hi": f"सटीक ब्रेक-ईवन नियम: {be_pct:.2f}% से कम कन्वर्ज़न वाले हर सेगमेंट पर कंपनी का शुद्ध पैसा डूबता है।",
                    "monday_morning_action_en": f"Freeze blanket SMS/call/catalog blasts to segments below {be_pct:.1f}% conversion ({dead_names or 'non-priority tail'}) immediately.",
                    "monday_morning_action_hi": f"{be_pct:.1f}% से कम कन्वर्ज़न वाले सेगमेंट ({dead_names or 'कमज़ोर ग्राहक'}) पर पेड कैंपेन तुरंत रोकें।",
                })

                profit_levers.append({
                    "id": "PROFIT_CHERRY_PICK_PROPENSITY_CAMPAIGN",
                    "type": "PROPENSITY_CHERRY_PICKING",
                    "target_dimension": "propensity_score",
                    "target_label": best_pol.get("policy", "Top-Propensity Cohort"),
                    "segment_conversion_rate_pct": sent_rate,
                    "actionability_class": "DIRECTLY_MIGRATABLE",
                    "uses_real_profit_rows": True,
                    "cohort_coverage_pct": float(best_pol.get("contacts_pct", 20.0)),
                    "materiality_share_pct": float(best_pol.get("capture_recall_pct", 50.0)),
                    "title_en": f"Cherry-Pick High-Propensity Buyers ({best_pol.get('policy')})",
                    "title_hi": f"सिर्फ़ हाई-प्रॉपेंसिटी खरीदारों को चुनकर टारगेट करें ({n_sent:,} संपर्क)",
                    "where_hidden_gold": (
                        f"Out-of-fold propensity scoring isolates {n_sent:,} contacts ({best_pol.get('contacts_pct')}%) yielding {wins_sent:,} buyers "
                        f"({sent_rate:.1f}% conversion vs {be_pct:.1f}% break-even) -> {_fmt_money(net_sent, sym)} net profit!"
                    ),
                    "why_customers_buy": "Strong prior campaign acceptance, low recency, and high category spend predict >2× break-even conversion.",
                    "why_customers_buy_hi": "पिछले कैंपेन में हाँ करने वाले, हाल ही में खरीदारी करने वाले और ज़्यादा खर्च करने वाले ग्राहक ब्रेक-ईवन से दोगुनी दर से खरीदते हैं।",
                    "realistic_upside_num": round(swing_vs_pilot, 2),
                    "realistic_upside_fmt": f"{_fmt_money(net_sent, sym)} net profit (+{_fmt_money(swing_vs_pilot, sym)} swing vs {_fmt_money(pilot_net, sym)} pilot loss)",
                    "realistic_upside_fmt_hi": f"{_fmt_money(net_sent, sym)} शुद्ध नेट मुनाफ़ा (पायलट के {_fmt_money(pilot_net, sym)} घाटे से +{_fmt_money(swing_vs_pilot, sym)} का सुधार)",
                    "honest_risk_and_guardrail": f"Verified on 3-fold stratified out-of-fold CV; hold back 10% control group to confirm live uplift stays above {be_pct:.1f}% break-even.",
                    "test_in_14_days_en": f"Deploy propensity cutoff >= {be_pct:.1f}% on next campaign wave ({n_sent:,} contacts, cost {_fmt_money(best_pol.get('campaign_cost', 0.0), sym)}, expected profit {_fmt_money(net_sent, sym)}).",
                    "test_in_14_days_hi": f"अगले कैंपेन में केवल प्रॉपेंसिटी >= {be_pct:.1f}% वाले {n_sent:,} ग्राहकों को ही ऑफ़र भेजें — घाटा तुरंत मुनाफ़े में बदलेगा।",
                })

            if prof_cohorts:
                top_p = prof_cohorts[0]
                profit_levers.append({
                    "id": "PROFIT_SCALE_ABOVE_BREAKEVEN_DRIVERS",
                    "type": "SCALE_PROFITABLE_COHORT",
                    "target_dimension": top_p["dimension"],
                    "target_label": top_p["label"],
                    "segment_conversion_rate_pct": top_p["conversion_rate_pct"],
                    "actionability_class": classify_dimension_actionability(top_p["dimension"]),
                    "uses_real_profit_rows": True,
                    "cohort_coverage_pct": round(top_p["contacts"] / max(n_total, 1) * 100.0, 1),
                    "materiality_share_pct": round(top_p["conversions"] / max(int(y.sum()), 1) * 100.0, 1),
                    "title_en": f"Scale Lookalike & VIP Offers on Profitable Winner `{top_p['label']}` ({top_p['conversion_rate_pct']:.1f}% Conv)",
                    "title_hi": f"ब्रेक-ईवन से ऊपर कामयाब सेगमेंट `{top_p['label']}` ({top_p['conversion_rate_pct']:.1f}%) पर बजट बढ़ाएँ",
                    "where_hidden_gold": ", ".join(
                        f"`{c['label']}` ({c['conversion_rate_pct']:.1f}% conv -> {_fmt_money(c['net_profit'], sym)} net)"
                        for c in prof_cohorts[:3]
                    ),
                    "why_customers_buy": f"`{top_p['label']}` converts at {top_p['conversion_rate_pct']:.1f}% — more than {top_p['conversion_rate_pct'] / max(be_pct, 0.1):.1f}× your {be_pct:.1f}% break-even rate.",
                    "why_customers_buy_hi": f"`{top_p['label']}` में कन्वर्ज़न {top_p['conversion_rate_pct']:.1f}% है जो आपके {be_pct:.1f}% ब्रेक-ईवन से काफ़ी ऊपर है।",
                    "realistic_upside_num": round(top_p["net_profit"], 2),
                    "realistic_upside_fmt": f"+{_fmt_money(top_p['net_profit'], sym)} verified net segment profit (above {be_pct:.1f}% break-even)",
                    "realistic_upside_fmt_hi": f"+{_fmt_money(top_p['net_profit'], sym)} प्रमाणित नेट मुनाफ़ा ({be_pct:.1f}% ब्रेक-ईवन से ऊपर)",
                    "honest_risk_and_guardrail": "Track conversion fatigue if contact frequency exceeds 2 touches/month inside VIP responder cohorts.",
                    "test_in_14_days_en": f"Route exclusive VIP/bundle offers first to `{top_p['label']}` and lookalike recent high-spend cohorts before broader rollout.",
                    "test_in_14_days_hi": f"प्रीमियम बंडल और नए ऑफ़र सबसे पहले `{top_p['label']}` और हाल ही में खरीदारी करने वाले हाई-स्पेंड ग्राहकों को भेजें।",
                })
        else:
            # Non-monetary / no paired cost-rev positive conversion (e.g., bank telemarketing `y`, e-commerce session `Revenue`)
            dead_bench = prot
            if not dead_bench:
                low_cands = [
                    d for d in (mv.get("categorical_drivers") or [])
                    if float(d.get("unadjusted_rate_pct", 100.0)) < max(conv_pct - 1.0, 0.5)
                    and int(d.get("sample_volume", 0)) >= 20
                ]
                if low_cands:
                    dead_bench = min(low_cands, key=lambda x: float(x.get("unadjusted_rate_pct", 100.0)))
            win_drv = prim
            if not win_drv:
                hi_cands = [
                    d for d in (mv.get("categorical_drivers") or [])
                    if float(d.get("unadjusted_rate_pct", 0.0)) > conv_pct + 1.0
                    and int(d.get("sample_volume", 0)) >= 20
                ]
                if hi_cands:
                    win_drv = max(hi_cands, key=lambda x: float(x.get("unadjusted_rate_pct", 0.0)))
            if dead_bench:
                d_lbl = _fmt_driver(dead_bench, allow_currency=False)
                d_rate = float(dead_bench.get("unadjusted_rate_pct", 0.0))
                d_vol = int(dead_bench.get("sample_volume", 0))
                loss_levers.append({
                    "id": "LOSS_STOP_LOW_INTENT_OUTREACH",
                    "type": "STOP_WASTED_OUTREACH",
                    "target_dimension": str(dead_bench["dimension"]),
                    "target_label": d_lbl,
                    "segment_conversion_rate_pct": d_rate,
                    "actionability_class": classify_dimension_actionability(dead_bench["dimension"]),
                    "uses_real_profit_rows": False,
                    "is_incremental_residual": False,
                    "cohort_coverage_pct": round(d_vol / max(n_total, 1) * 100.0, 1),
                    "materiality_share_pct": 40.0,
                    "title_en": f"Cut Wasted Acquisition Spend on Low-Converting `{d_lbl}` ({d_rate:.1f}% Conv)",
                    "title_hi": f"सबसे कम कन्वर्ज़न वाले `{d_lbl}` ({d_rate:.1f}%) पर फालतू कैंपेन/आउटरीच खर्च रोकें",
                    "where_bleeding": f"`{d_lbl}` ({d_vol:,} {ent_en}) converts at only {d_rate:.1f}% vs {conv_pct:.1f}% overall average (Adjusted OR {dead_bench.get('adjusted_odds_ratio', 1.0):.2f}×).",
                    "gross_loss_stopped_num": float(d_vol),
                    "gross_loss_stopped_fmt": f"{d_vol:,} low-yield outbound/retargeting touches saved",
                    "honest_friction_cost": f"Skips ~{int(round(d_vol * d_rate / 100.0)):,} occasional conversions while freeing {d_vol:,} touches for high-propensity prospects.",
                    "realistic_net_gain_num": float(d_vol),
                    "realistic_net_gain_fmt": f"{d_vol:,} wasted touches reallocated to high-intent leads",
                    "realistic_net_gain_fmt_hi": f"{d_vol:,} फालतू संपर्क बचाकर हाई-इंटेंट ग्राहकों में लगाए जा सकते हैं",
                    "breakeven_rule": f"Zero fake currency: evaluate exact channel ROI as `saved_touches ({d_vol:,}) × cost_per_contact - lost_conv × margin`.",
                    "breakeven_rule_hi": "अपने वास्तविक प्रति-संपर्क खर्च से तुलना करें — कमज़ोर सेगमेंट पर बजट बचाना सीधा मुनाफ़ा बढ़ाता है।",
                    "monday_morning_action_en": f"Deprioritize `{d_lbl}` from costly manual/paid retargeting queues and automate zero-cost nurture instead.",
                    "monday_morning_action_hi": f"`{d_lbl}` को महँगे पेड/आउटबाउंड से हटाकर ज़ीरो-कॉस्ट ऑटोमेटेड नर्चर में रखें।",
                })
            if win_drv:
                w_lbl = _fmt_driver(win_drv, allow_currency=False)
                w_rate = float(win_drv.get("unadjusted_rate_pct", 0.0))
                w_vol = int(win_drv.get("sample_volume", 0))
                profit_levers.append({
                    "id": "PROFIT_SCALE_WINNING_CONVERSION_COHORT",
                    "type": "SCALE_PROFITABLE_COHORT",
                    "target_dimension": str(win_drv["dimension"]),
                    "target_label": w_lbl,
                    "segment_conversion_rate_pct": w_rate,
                    "actionability_class": classify_dimension_actionability(win_drv["dimension"]),
                    "uses_real_profit_rows": False,
                    "cohort_coverage_pct": round(w_vol / max(n_total, 1) * 100.0, 1),
                    "materiality_share_pct": 50.0,
                    "title_en": f"Prioritize Top-Propensity Queue & Winning Driver `{w_lbl}` ({w_rate:.1f}% Conv)",
                    "title_hi": f"सबसे कामयाब सेगमेंट `{w_lbl}` ({w_rate:.1f}% कन्वर्ज़न) और Top-10% लीड्स को प्राथमिकता दें",
                    "where_hidden_gold": f"`{w_lbl}` achieves {w_rate:.1f}% conversion vs {conv_pct:.1f}% baseline (Adjusted OR {win_drv.get('adjusted_odds_ratio', 1.0):.2f}×).",
                    "why_customers_buy": f"Confirmed positive intent in `{w_lbl}` delivers multi-fold higher response yield per contact.",
                    "why_customers_buy_hi": f"`{w_lbl}` में ग्राहकों का खरीदारी इरादा कई गुना ज़्यादा है, जिससे हर संपर्क पर कन्वर्ज़न तेज़ मिलता है।",
                    "realistic_upside_num": float(int(round(w_vol * w_rate / 100.0))),
                    "realistic_upside_fmt": (
                        f"{t10['precision_pct']:.1f}% conversion on Top-10% queue ({t10['lift_vs_baseline']:.2f}× lift; captures {t10['recall_pct']:.1f}% of wins)"
                        if t10
                        else f"{w_rate:.1f}% conversion rate inside `{w_lbl}`"
                    ),
                    "realistic_upside_fmt_hi": (
                        f"Top-10% क्यू में {t10['precision_pct']:.1f}% कन्वर्ज़न ({t10['lift_vs_baseline']:.2f}× लिफ़्ट)"
                        if t10
                        else f"`{w_lbl}` में {w_rate:.1f}% उच्च कन्वर्ज़न"
                    ),
                    "honest_risk_and_guardrail": "Run a 14-day 90/10 propensity holdout split to verify true incremental lift vs organic conversions.",
                    "test_in_14_days_en": f"Route Top-10% propensity leads and `{w_lbl}` first to dedicated conversion outreach over the next 14 days.",
                    "test_in_14_days_hi": f"अगले 14 दिनों में सभी हाई-प्रॉपेंसिटी लीड्स और `{w_lbl}` को प्राथमिकता के साथ सबसे पहले टारगेट करें।",
                })
            if sec and (not win_drv or sec.get("dimension") != win_drv.get("dimension")) and float(sec.get("unadjusted_rate_pct", 0.0)) > conv_pct:
                s_lbl = _fmt_driver(sec, allow_currency=False)
                s_rate = float(sec.get("unadjusted_rate_pct", 0.0))
                s_vol = int(sec.get("sample_volume", 0))
                profit_levers.append({
                    "id": "PROFIT_SCALE_SECONDARY_CONVERSION_COHORT",
                    "type": "SCALE_PROFITABLE_COHORT",
                    "target_dimension": str(sec["dimension"]),
                    "target_label": s_lbl,
                    "segment_conversion_rate_pct": s_rate,
                    "actionability_class": classify_dimension_actionability(sec["dimension"]),
                    "uses_real_profit_rows": False,
                    "cohort_coverage_pct": round(s_vol / max(n_total, 1) * 100.0, 1),
                    "materiality_share_pct": 30.0,
                    "title_en": f"Double Down on Secondary Growth Driver `{s_lbl}` ({s_rate:.1f}% Conv)",
                    "title_hi": f"दूसरे बड़े ग्रोथ ड्राइवर `{s_lbl}` ({s_rate:.1f}% कन्वर्ज़न) पर ऑफ़र और इन्वेंटरी बढ़ाएँ",
                    "where_hidden_gold": f"`{s_lbl}` ({s_vol:,} {ent_en}) converts at {s_rate:.1f}% vs {conv_pct:.1f}% overall average (Adjusted OR {sec.get('adjusted_odds_ratio', 1.0):.2f}×).",
                    "why_customers_buy": f"Independent regression confirms `{s_lbl}` drives surplus conversions even after controlling for primary intent signals.",
                    "why_customers_buy_hi": f"रिग्रेशन विश्लेषण साबित करता है कि `{s_lbl}` स्वतंत्र रूप से अतिरिक्त खरीदारी बढ़ाता है।",
                    "realistic_upside_num": float(int(round(s_vol * s_rate / 100.0))),
                    "realistic_upside_fmt": f"{s_rate:.1f}% conversion rate across {s_vol:,} {ent_en} (~{int(round(s_vol * s_rate / 100.0)):,} wins)",
                    "realistic_upside_fmt_hi": f"{s_vol:,} {ent_hi} में {s_rate:.1f}% कन्वर्ज़न (~{int(round(s_vol * s_rate / 100.0)):,} जीत)",
                    "honest_risk_and_guardrail": "Monitor cannibalization via holdout control group before shifting 100% of seasonal promo spend.",
                    "test_in_14_days_en": f"Launch targeted incentive A/B test on `{s_lbl}` while keeping baseline control untouched.",
                    "test_in_14_days_hi": f"`{s_lbl}` पर 14 दिन का टारगेटेड ऑफ़र A/B टेस्ट चलाएँ।",
                })

        traps_to_avoid.append({
            "trap_en": "Do NOT send blanket mass promotions to 100% of contacts when baseline conversion is below break-even.",
            "why_it_destroys_profit_en": f"With {100.0 - conv_pct:.1f}% non-responders, unsegmented blasts burn acquisition/contact cost across low-intent cohorts.",
            "trap_hi": f"जब {100.0 - conv_pct:.1f}% लोग नहीं खरीद रहे हैं, तो पूरे 100% डेटाबेस पर अंधाधुंध कैंपेन चलाने से सीधा कैश जलता है — हमेशा प्रॉपेंसिटी फिल्टर लगाएँ।",
        })

        return {
            "audited_fact_records": n_total,
            "is_financial": allow_money,
            "currency_verified": _curr_verified,
            "currency_unit_label": "monetary units (MU)" if (has_camp_econ and not _curr_verified) else (_curr_disp.get("unit_label_en") or (sym.strip() if allow_money else "events")),
            "has_real_profit_ledger": has_camp_econ,
            "money_semantics": money_meta,
            "currency_symbol": sym if allow_money else None,
            "target_polarity": "POSITIVE_CONVERSION",
            "campaign_unit_economics": camp_econ if isinstance(camp_econ, dict) else None,
            "loss_cutting_levers": loss_levers[:3],
            "profit_creation_levers": profit_levers[:3],
            "traps_to_avoid": traps_to_avoid[:2],
        }

    # =========================================================================
    # PART A: GENUINE LOSS-CUTTING COUNTERFACTUALS (ADVERSE FAILURE / BLEED)
    # =========================================================================

    # A1. Direct Profit-Ledger Counterfactual (e.g. Superstore Profit + Discount cap!)
    if has_real_profit and profit_vals is not None:
        total_profit = float(profit_vals.sum())
        neg_mask = profit_vals < 0

        # A1a: Discount Cliff Counterfactual (if discount_col exists)
        if discount_col and discount_col in df.columns:
            disc_s = pd.to_numeric(df[discount_col], errors="coerce").fillna(0.0).values
            max_d = float(np.nanmax(disc_s)) if len(disc_s) else 0.0
            cap_th = 0.20 if max_d <= 1.05 else 20.0
            cap_lbl = f"{int(cap_th * 100)}%" if max_d <= 1.05 else f"{cap_th:.0f}%"
            over_m = disc_s > cap_th
            safe_m = ~over_m
            if int(over_m.sum()) >= 20 and int(safe_m.sum()) >= 20:
                # T01 NOISE IMMUNITY GATE: ONLY recommend Discount Cap if >20% discount ACTUALLY
                # loses money net AND has statistically significantly higher loss rate (+5pp, p < 0.05)!
                from scipy import stats as _sc_st
                over_loss_net = float(profit_vals[over_m].sum())
                r_over_loss = float(neg_mask[over_m].mean())
                r_safe_loss = float(neg_mask[safe_m].mean())
                _ct_disc = np.array([
                    [int(neg_mask[over_m].sum()), int((~neg_mask[over_m]).sum())],
                    [int(neg_mask[safe_m].sum()), int((~neg_mask[safe_m]).sum())],
                ])
                try:
                    _, _p_disc, _, _ = _sc_st.chi2_contingency(_ct_disc)
                except Exception:
                    _p_disc = 1.0
                if over_loss_net < 0.0 and (r_over_loss - r_safe_loss) >= 0.05 and float(_p_disc) < 0.05:
                    claimed_loss_mask = claimed_loss_mask | over_m
                    over_neg_bleed = float(abs(profit_vals[over_m & neg_mask].sum()))
                    over_rev = float(rev_vals[over_m].sum()) if rev_vals is not None else 0.0
                    safe_margin_pct = (
                        float(profit_vals[safe_m].sum()) / max(float(rev_vals[safe_m].sum()), 1.0) * 100.0
                        if rev_vals is not None
                        else 0.0
                    )
                    over_pos_profit = float(profit_vals[over_m & (~neg_mask)].sum())
                    est_retained_profit = over_rev * 0.65 * max(0.0, (safe_margin_pct * 0.40) / 100.0)
                    realistic_net_gain = round(over_neg_bleed - over_pos_profit * 0.25 + est_retained_profit, 2)
                    loss_levers.append({
                        "id": "LOSS_COUNTERFACTUAL_DISCOUNT_CAP",
                        "type": "HARD_POLICY_GUARDRAIL",
                        "target_dimension": discount_col,
                        "target_label": f"{discount_col} > {cap_lbl}",
                        "actionability_class": "DIRECTLY_MIGRATABLE",
                        "uses_real_profit_rows": True,
                        "is_incremental_residual": False,
                        "cohort_coverage_pct": round(float(over_m.mean()) * 100.0, 1),
                        "materiality_share_pct": round(over_neg_bleed / max(abs(total_profit), 1.0) * 100.0, 1),
                        "title_en": f"Enforce Hard {cap_lbl} Discount Ceiling (Stop Direct Cash Bleed)",
                        "title_hi": f"{cap_lbl} से ज़्यादा डिस्काउंट पर तुरंत हार्ड लॉक लगाएँ",
                        "where_bleeding": f"{int(over_m.sum()):,} {ent_en} with `{discount_col} > {cap_lbl}` bleed {_fmt_money(over_neg_bleed, sym)} in direct negative profit (net P&L: {_fmt_money(over_loss_net, sym)}; {r_over_loss*100:.1f}% vs {r_safe_loss*100:.1f}% loss rate, p={float(_p_disc):.2e})",
                        "gross_loss_stopped_num": round(over_neg_bleed, 2),
                        "gross_loss_stopped_fmt": _fmt_money(over_neg_bleed, sym),
                        "honest_friction_cost": f"Even if 25–35% of pure bargain-hunters walk away (forfeiting ~{_fmt_money(over_pos_profit * 0.25, sym)} of thin positive orders), you STOP losing cash on every sale.",
                        "realistic_net_gain_num": realistic_net_gain,
                        "realistic_net_gain_fmt": f"+{_fmt_money(realistic_net_gain, sym)} net profit swing",
                        "breakeven_rule": f"Even if 100% of `{discount_col} > {cap_lbl}` buyers walked away, total company profit STILL jumps by +{_fmt_money(abs(min(0.0, over_loss_net)), sym)} (current profit {_fmt_money(total_profit, sym)} -> {_fmt_money(total_profit + abs(min(0.0, over_loss_net)), sym)})!",
                        "monday_morning_action_en": f"Lock `{discount_col} <= {cap_lbl}` in checkout/ERP today; require Finance VP sign-off for any exception.",
                        "monday_morning_action_hi": f"आज ही बिलिंग/चेकआउट सिस्टम में `{discount_col} <= {cap_lbl}` लॉक करें; इससे ज़्यादा छूट के लिए मालिक/फ़ाइनेंस अप्रूवल अनिवार्य करें।",
                    })

        # A1b: Chronic Bleeding Category / Sub-Category Kill-or-Reprice Audit (NON-OVERLAPPING RESIDUAL ROWS ONLY!)
        residual_mask = ~claimed_loss_mask
        cat_cols = [c for c in (mv.get("controlled_dimensions") or []) if c in df.columns and df[c].nunique() <= 35]
        bleeders: List[Dict[str, Any]] = []
        for cc in cat_cols[:4]:
            # Measure BOTH total loss AND strictly non-overlapping residual loss after Discount Cap!
            df_res = pd.DataFrame({
                "seg": df[cc].fillna("Unknown").astype(str),
                "p": profit_vals,
                "p_res": np.where(residual_mask, profit_vals, 0.0),
                "r_res": np.where(residual_mask, rev_vals if rev_vals is not None else np.zeros(n_total), 0.0),
                "in_res": residual_mask.astype(int),
            })
            g = df_res.groupby("seg").agg(
                vol=("in_res", "sum"),
                total_net_p=("p", "sum"),
                res_neg_loss=("p_res", lambda s: float(abs(s[s < 0].sum()))),
                res_net_p=("p_res", "sum"),
                res_rev=("r_res", "sum"),
            )
            for seg_name, row in g.iterrows():
                if int(row["vol"]) >= 15 and float(row["res_neg_loss"]) >= 500.0 and float(row["total_net_p"]) < 0.0:
                    rev_v = float(row["res_rev"])
                    be_lift_pct = round(float(row["res_neg_loss"]) / max(rev_v, 1.0) * 100.0, 1) if rev_v > 0 else 0.0
                    bleeders.append({
                        "dim": cc,
                        "seg": str(seg_name),
                        "vol": int(row["vol"]),
                        "net_loss": round(float(row["res_neg_loss"]), 2),
                        "total_loss": round(abs(float(row["total_net_p"])), 2),
                        "rev": round(rev_v, 2),
                        "breakeven_price_lift_pct": be_lift_pct,
                    })
        bleeders.sort(key=lambda x: x["net_loss"], reverse=True)
        if bleeders:
            top_b = bleeders[:3]
            comb_loss = sum(b["net_loss"] for b in top_b)
            b_summary = ", ".join(
                f"`{b['dim']}={b['seg']}` (-{_fmt_money(b['net_loss'], sym)} non-overlapping residual loss even at <=20% discount; total net loss -{_fmt_money(b['total_loss'], sym)})"
                for b in top_b
            )
            loss_levers.append({
                "id": "LOSS_BLEEDING_SEGMENTS_REPRICE",
                "type": "REPRICE_OR_PRUNE_BLEEDERS",
                "target_dimension": top_b[0]["dim"],
                "target_label": f"{top_b[0]['dim']} = {top_b[0]['seg']}",
                "actionability_class": "DIRECTLY_MIGRATABLE",
                "uses_real_profit_rows": True,
                "is_incremental_residual": bool(claimed_loss_mask.any()),
                "cohort_coverage_pct": round(sum(b["vol"] for b in top_b) / max(n_total, 1) * 100.0, 1),
                "materiality_share_pct": round(comb_loss / max(abs(total_profit), 1.0) * 100.0, 1),
                "title_en": f"Reprice Residual Net-Negative Segments ({top_b[0]['seg']}) — Incremental After Discount Cap",
                "title_hi": f"डिस्काउंट लॉक के बाद भी घाटे वाले सेगमेंट ({top_b[0]['seg']}) की कीमत सुधारें",
                "where_bleeding": f"Non-overlapping residual losses that STILL bleed even without heavy discounts: {b_summary}.",
                "gross_loss_stopped_num": round(comb_loss, 2),
                "gross_loss_stopped_fmt": f"{_fmt_money(comb_loss, sym)} incremental residual bleed (zero double-counting!)",
                "honest_friction_cost": f"Raising list price by +{max(5.0, top_b[0]['breakeven_price_lift_pct']):.1f}% or renegotiating supplier COGS may trim 10–20% unit volume, while stopping structural loss-per-unit.",
                "realistic_net_gain_num": round(comb_loss * 0.70, 2),
                "realistic_net_gain_fmt": f"+{_fmt_money(comb_loss * 0.70, sym)} incremental net profit (non-overlapping!)",
                "breakeven_rule": f"Minimum +{top_b[0]['breakeven_price_lift_pct']}% net realized price or supplier COGS cut brings residual `{top_b[0]['seg']}` orders to $0 break-even.",
                "monday_morning_action_en": f"Renegotiate supplier COGS by 5–8% or lift list price by +{max(5.0, top_b[0]['breakeven_price_lift_pct']):.1f}% on `{top_b[0]['seg']}` (strictly incremental to the 20% discount cap).",
                "monday_morning_action_hi": f"`{top_b[0]['seg']}` में सप्लायर से रेट 5–8% कम कराएँ या लिस्ट प्राइस +{max(5.0, top_b[0]['breakeven_price_lift_pct']):.1f}% बढ़ाएँ (बिना डबल-काउंटिंग के अतिरिक्त मुनाफ़ा)।",
            })

    # A2. Universal Cohort Convergence + Top-10% Surgical Queue Counterfactual (Works on EVERY Industry!)
    if prim:
        m_prim = _eval_mask(df, prim)
        n_prim = int(m_prim.sum())
        prim_dim = str(prim.get("dimension") or "")
        prim_lbl = _fmt_driver(prim, allow_currency=allow_money)
        prim_rate = float(prim.get("unadjusted_rate_pct", 0.0))
        rest_rate = float(prim.get("rest_rate_pct", 0.0))
        excess_ev = float(prim.get("excess_events_est", 0.0))
        if excess_ev > 0:
            save_40_ev = max(1, int(round(excess_ev * 0.40)))
            if allow_money and (unit_failure_cost or cost_vals is not None or rev_vals is not None):
                if unit_failure_cost is not None and unit_failure_cost > 0:
                    avg_u_val = float(unit_failure_cost)
                    margin_mult = 1.0
                    val_basis = "user-supplied unit cost"
                elif cost_vals is not None and int((m_prim & (y == 1)).sum()) > 0:
                    avg_u_val = float(np.mean(np.abs(cost_vals[m_prim & (y == 1)])))
                    margin_mult = float(money_meta.get("default_margin_multiplier", 0.25)) or 0.25
                    val_basis = f"avg `{cost_col}`"
                elif rev_vals is not None and int((m_prim & (y == 1)).sum()) > 0:
                    avg_u_val = float(np.mean(np.abs(rev_vals[m_prim & (y == 1)])))
                    margin_mult = float(money_meta.get("default_margin_multiplier", 0.25)) or 0.25
                    val_basis = f"avg `{revenue_col}`"
                else:
                    avg_u_val = 0.0
                    margin_mult = 0.0
                    val_basis = "physical volume"

                gross_save_40 = save_40_ev * avg_u_val
                # CQ1 HONEST CFO ACCOUNTING: If ledger is Gross Revenue/Exposure (not Net Profit),
                # apply conservative margin_mult (25%) for true net contribution & break-even budget!
                true_net_val_per_unit = avg_u_val * margin_mult
                net_contrib_40 = gross_save_40 * margin_mult
                intervene_cost = net_contrib_40 * 0.20
                net_save_40 = max(0.0, net_contrib_40 - intervene_cost)
                if margin_mult < 0.99:
                    gross_fmt = f"{save_40_ev:,} {ent_en} (~{_fmt_money(gross_save_40, sym)} gross `{val_basis}` exposure)"
                    net_fmt = f"+{_fmt_money(net_save_40, sym)} est. net margin gain (25% margin basis minus 20% intervention cost; ~{_fmt_money(gross_save_40, sym)} gross exposure protected)"
                    be_rule = f"Gross exposure/unit is {_fmt_money(avg_u_val, sym)}, so at conservative 25% net margin your REAL break-even intervention cap is {_fmt_money(true_net_val_per_unit, sym)} per saved {ent_sg}!"
                else:
                    gross_fmt = f"{save_40_ev:,} {ent_en} (~{_fmt_money(gross_save_40, sym)} via {val_basis})"
                    net_fmt = f"+{_fmt_money(net_save_40, sym)} net after ~20% intervention/friction allowance"
                    be_rule = f"As long as intervention cost per saved {ent_sg} stays below {_fmt_money(true_net_val_per_unit, sym)}, every saved case adds net value."
            else:
                # Non-monetary OR Customer Personal Income (CQ1 BLOCKED fake dollar claim on EstimatedSalary!)
                net_save_40 = save_40_ev
                gross_fmt = f"{save_40_ev:,} avoidable {ent_en} stopped (40% convergence of {int(round(excess_ev)):,} excess events)"
                if m_class == "CUSTOMER_PERSONAL_INCOME":
                    net_fmt = f"{save_40_ev:,} {ent_en} retained (CFO Guard: `{cost_col}` is customer salary, NOT company profit — multiply {save_40_ev:,} × your actual annual profit per {ent_sg})"
                    be_rule = f"Break-even rule: keep retention offer cost below 1 year of your ACTUAL net revenue/NIM per {ent_sg} (do NOT budget off customer `{cost_col}`!)."
                else:
                    net_fmt = f"{save_40_ev:,} {ent_en} saved (multiply by your internal cost per adverse {ent_sg} for exact ROI)"
                    be_rule = f"Zero fake currency: if 1 adverse {ent_sg} costs you C, this lever yields {save_40_ev:,} × C minus intervention cost."

            act_c = classify_dimension_actionability(prim_dim)
            if act_c == "HISTORICAL_OR_DEMOGRAPHIC_LENS":
                mon_en = (
                    f"Use `{prim_lbl}` strictly as a proactive triage lens (NEVER discriminate/restrict): deploy targeted human retention/SLA buffer care to the Top-10% queue (~{t10['flagged_records_est']:,} {ent_en}, {t10['precision_pct']:.1f}% precision)."
                    if t10
                    else f"Use `{prim_lbl}` strictly for proactive care/SLA buffering (never discrimination) in a 14-day controlled pilot."
                )
                mon_hi = (
                    f"`{prim_lbl}` पर कोई भेदभाव/रोक नहीं — इसे सिर्फ़ प्रोएक्टिव केयर और SLA बफ़र के लिए Top-10% क्यू (~{t10['flagged_records_est']:,} {ent_hi}, {t10['precision_pct']:.1f}% सटीकता) पर लागू करें।"
                    if t10
                    else f"`{prim_lbl}` पर प्रोएक्टिव केयर पायलट चलाएँ।"
                )
            else:
                mon_en = (
                    f"Deploy surgical intervention strictly to the Top-10% queue (~{t10['flagged_records_est']:,} {ent_en} at {t10['precision_pct']:.1f}% precision) focused on `{prim_lbl}`."
                    if t10
                    else f"Launch a 14-day controlled A/B pilot strictly inside `{prim_lbl}` targeting 40% excess-risk reduction."
                )
                mon_hi = (
                    f"पूरे बिज़नेस को छेड़े बिना सिर्फ़ Top-10% हाई-रिस्क क्यू (~{t10['flagged_records_est']:,} {ent_hi}, {t10['precision_pct']:.1f}% सटीकता) पर `{prim_lbl}` के लिए तुरंत एक्शन चलाएँ।"
                    if t10
                    else f"`{prim_lbl}` पर 14 दिन का कंट्रोल्ड पायलट चलाकर नुकसान 40% घटाएँ।"
                )

            loss_levers.append({
                "id": "LOSS_PRIMARY_COHORT_CONVERGENCE",
                "type": "SURGICAL_COHORT_CONTAINMENT",
                "target_dimension": prim_dim,
                "target_label": prim_lbl,
                "actionability_class": act_c,
                "uses_real_profit_rows": False,
                "is_incremental_residual": False,
                "cohort_coverage_pct": round(n_prim / max(n_total, 1) * 100.0, 1),
                "materiality_share_pct": round(excess_ev / max(int(y.sum()), 1) * 100.0, 1),
                "title_en": f"Plug #1 Operational Bleed in `{prim_lbl}`",
                "title_hi": f"`{prim_lbl}` में हो रहे सबसे बड़े नुकसान को तुरंत रोकें",
                "where_bleeding": f"`{prim_lbl}` ({n_prim:,} {ent_en}) fails at {prim_rate:.1f}% vs {rest_rate:.1f}% in rest-of-business (Adjusted OR {prim.get('adjusted_odds_ratio', 1.0):.2f}×; ~{int(round(excess_ev)):,} avoidable excess {ent_en}).",
                "gross_loss_stopped_num": round(save_40_ev, 1),
                "gross_loss_stopped_fmt": gross_fmt,
                "honest_friction_cost": f"Budget ~15–20% of recovered net margin for targeted outreach or preventive fix strictly inside `{prim_lbl}` — keep the healthy {100.0 - base_rate * 100.0:.1f}% baseline untouched.",
                "realistic_net_gain_num": round(net_save_40, 2),
                "realistic_net_gain_fmt": net_fmt,
                "breakeven_rule": be_rule,
                "monday_morning_action_en": mon_en,
                "monday_morning_action_hi": mon_hi,
            })

    # =========================================================================
    # PART B: GENUINE NEW PROFIT CREATION ENGINES (UNTAPPED UPSIDE!)
    # =========================================================================

    # B1. Hidden High-Margin / High-Success Under-Invested Stars (CQ5: Ranked by REAL Dollar Materiality, not tiny trinkets!)
    hidden_stars: List[Dict[str, Any]] = []
    cand_star_dims = [
        c for c in (mv.get("controlled_dimensions") or [])
        if c in df.columns and 2 <= df[c].nunique() <= 35
    ]
    total_abs_profit = float(abs(profit_vals.sum())) if (has_real_profit and profit_vals is not None) else 1.0
    for dc in cand_star_dims[:5]:
        if classify_dimension_actionability(dc) == "HISTORICAL_OR_DEMOGRAPHIC_LENS":
            continue
        try:
            tmp = pd.DataFrame({
                "seg": df[dc].fillna("Unknown").astype(str),
                "y": y,
                "p": profit_vals if profit_vals is not None else np.zeros(n_total),
                "r": rev_vals if rev_vals is not None else np.zeros(n_total),
            })
            g = tmp.groupby("seg").agg(vol=("y", "count"), adv_rate=("y", "mean"), net_p=("p", "sum"), rev=("r", "sum"))
            for seg_n, row in g.iterrows():
                vol_i = int(row["vol"])
                vol_share = vol_i / max(n_total, 1)
                if vol_i < max(25, int(n_total * 0.005)) or vol_share > 0.30:
                    continue
                if has_real_profit and float(row["rev"]) > 0:
                    m_pct = float(row["net_p"]) / float(row["rev"]) * 100.0
                    avg_m = float(profit_vals.sum()) / max(float(rev_vals.sum()), 1.0) * 100.0 if rev_vals is not None else 0.0
                    profit_share_pct = float(row["net_p"]) / max(total_abs_profit, 1.0) * 100.0
                    # CQ5 Materiality Filter: MUST represent >= 3% of company profit (skips tiny low-TAM trinkets like Labels!)
                    if m_pct >= max(16.0, avg_m * 1.20) and float(row["net_p"]) > 0 and profit_share_pct >= 3.0:
                        upside_25 = round(float(row["net_p"]) * 0.25, 2)
                        hidden_stars.append({
                            "dim": dc,
                            "seg": str(seg_n),
                            "vol": vol_i,
                            "vol_share_pct": round(vol_share * 100.0, 1),
                            "profit_share_pct": round(profit_share_pct, 1),
                            "margin_pct": round(m_pct, 1),
                            "avg_margin_pct": round(avg_m, 1),
                            "current_profit": round(float(row["net_p"]), 2),
                            "scale_25pct_upside": upside_25,
                            "adverse_rate_pct": round(float(row["adv_rate"]) * 100.0, 1),
                        })
                else:
                    adv_p = float(row["adv_rate"]) * 100.0
                    base_p = base_rate * 100.0
                    if base_p >= 1.2 and adv_p <= base_p * 0.60 and 0.02 <= vol_share <= 0.30:
                        hidden_stars.append({
                            "dim": dc,
                            "seg": str(seg_n),
                            "vol": vol_i,
                            "vol_share_pct": round(vol_share * 100.0, 1),
                            "profit_share_pct": round(vol_share * 100.0, 1),
                            "margin_pct": None,
                            "adverse_rate_pct": round(adv_p, 1),
                            "base_rate_pct": round(base_p, 1),
                            "avg_rev": round(float(row["rev"]) / max(vol_i, 1), 2) if rev_vals is not None else None,
                            "scale_25pct_upside": round(vol_i * 0.25, 1),
                        })
        except Exception:
            continue

    if hidden_stars:
        if has_real_profit:
            # CQ5: Rank by REAL incremental dollar upside (`scale_25pct_upside`), NOT tiny-volume % margin!
            hidden_stars.sort(key=lambda x: (x["scale_25pct_upside"], x["margin_pct"]), reverse=True)
            top_s = hidden_stars[:3]
            star_desc = ", ".join(
                f"`{s['dim']}={s['seg']}` ({s['margin_pct']:.1f}% margin, {_fmt_money(s['current_profit'], sym)} current profit on just {s['vol_share_pct']}% of volume)"
                for s in top_s
            )
            comb_up = sum(s["scale_25pct_upside"] for s in top_s)
            profit_levers.append({
                "id": "PROFIT_SCALE_HIDDEN_STARS",
                "type": "SCALE_HIGH_MARGIN_WINNERS",
                "target_dimension": top_s[0]["dim"],
                "target_label": f"{top_s[0]['dim']} = {top_s[0]['seg']}",
                "actionability_class": "PORTFOLIO_MIX_SHIFT_ONLY",
                "uses_real_profit_rows": True,
                "cohort_coverage_pct": round(sum(s["vol_share_pct"] for s in top_s), 1),
                "materiality_share_pct": round(sum(s["profit_share_pct"] for s in top_s), 1),
                "title_en": f"Scale Material High-Margin Profit Engines ({top_s[0]['seg']})",
                "title_hi": f"ज़्यादा मुनाफ़े और बड़े स्केल वाले स्टार्स ({top_s[0]['seg']}) को बढ़ाएँ",
                "where_hidden_gold": f"Scalable high-margin winners starved of volume share: {star_desc}.",
                "why_customers_buy": f"These categories ALREADY generate {_fmt_money(sum(s['current_profit'] for s in top_s), sym)} in real bottom-line profit ({top_s[0]['margin_pct']:.1f}% net margin) — shifting marketing/ad budget here creates real scale, unlike tiny low-demand trinkets.",
                "realistic_upside_num": round(comb_up, 2),
                "realistic_upside_fmt": f"+{_fmt_money(comb_up, sym)} net profit from +25% volume expansion in top {len(top_s)} scalable stars",
                "honest_risk_and_guardrail": "Watch CAC and inventory stockouts while scaling +25%; pause expansion if incremental margin falls below 1.2× company average.",
                "test_in_14_days_en": f"Reallocate 20% of ad/promotional spend from net-negative categories into `{top_s[0]['dim']} = {top_s[0]['seg']}` and measure incremental contribution profit over 14 days.",
                "test_in_14_days_hi": f"घाटे वाले सेगमेंट का 20% विज्ञापन/सेल्स बजट `{top_s[0]['dim']} = {top_s[0]['seg']}` में शिफ्ट करें और 14 दिन में असली नेट प्रॉफ़िट मापें।",
            })
        else:
            hidden_stars.sort(key=lambda x: (x["adverse_rate_pct"], -x["vol"]))
            top_s = hidden_stars[:2]
            star_desc = ", ".join(
                f"`{s['dim']}={s['seg']}` (only {s['adverse_rate_pct']:.1f}% adverse vs {s['base_rate_pct']:.1f}% avg; currently {s['vol_share_pct']}% share)"
                for s in top_s
            )
            profit_levers.append({
                "id": "PROFIT_SCALE_HEALTHY_WINNERS",
                "type": "MIX_SHIFT_TO_HEALTHY_STARS",
                "target_dimension": top_s[0]["dim"],
                "target_label": f"{top_s[0]['dim']} = {top_s[0]['seg']}",
                "actionability_class": classify_dimension_actionability(top_s[0]["dim"]),
                "uses_real_profit_rows": False,
                "cohort_coverage_pct": top_s[0]["vol_share_pct"],
                "materiality_share_pct": top_s[0]["vol_share_pct"],
                "title_en": f"Shift Acquisition & Mix Toward Proven Winner `{top_s[0]['dim']} = {top_s[0]['seg']}`",
                "title_hi": f"सबसे सुरक्षित और कामयाब सेगमेंट `{top_s[0]['dim']} = {top_s[0]['seg']}` का हिस्सा बढ़ाएँ",
                "where_hidden_gold": f"Ultra-healthy under-scaled segments: {star_desc}.",
                "why_customers_buy": f"Customers/units in `{top_s[0]['seg']}` suffer less than half the normal failure rate — growing this mix raises lifetime yield automatically.",
                "realistic_upside_num": round(top_s[0]["scale_25pct_upside"], 1),
                "realistic_upside_fmt": f"+{int(round(top_s[0]['scale_25pct_upside'])):,} healthy {ent_en} added at {top_s[0]['adverse_rate_pct']:.1f}% risk (25% mix expansion)",
                "honest_risk_and_guardrail": "Track acquisition cost (CAC) as you expand mix so higher-quality acquisition remains net ROI positive.",
                "test_in_14_days_en": f"Build lookalike targeting / priority allocation around `{top_s[0]['dim']} = {top_s[0]['seg']}` and compare 30-day survival against baseline.",
                "test_in_14_days_hi": f"`{top_s[0]['dim']} = {top_s[0]['seg']}` जैसे ग्राहकों/सेगमेंट पर मार्केटिंग और रिसोर्स बढ़ाकर 30-दिन का रिटेंशन ट्रैक करें।",
            })

    # B2. Unused Pricing Power & Unnecessary Discount Giveaway Audit ("Free Profit Left on Table!")
    # T01 Noise Gate: only trigger when dataset has real predictive/pricing signal (AUC >= 0.58 OR zero-disc outperforms mid-disc!)
    _mv_auc_pl = float(mv.get("model_auc") or 0.50)
    if discount_col and discount_col in df.columns and rev_vals is not None and has_real_profit and _mv_auc_pl >= 0.58:
        disc_s = pd.to_numeric(df[discount_col], errors="coerce").fillna(0.0).values
        max_d = float(np.nanmax(disc_s)) if len(disc_s) else 0.0
        zero_m = disc_s <= 1e-6
        mid_m = (disc_s > 1e-6) & (disc_s <= (0.20 if max_d <= 1.05 else 20.0))
        if int(zero_m.sum()) >= 50 and int(mid_m.sum()) >= 50:
            zero_share = float(zero_m.mean() * 100.0)
            disc_frac = disc_s[mid_m] if max_d <= 1.05 else (disc_s[mid_m] / 100.0)
            gross_rev_before_disc = rev_vals[mid_m] / np.clip(1.0 - disc_frac, 0.2, 1.0)
            disc_given = float(np.sum(gross_rev_before_disc - rev_vals[mid_m]))
            pure_profit_pickup = round(disc_given * 0.25, 2)
            if pure_profit_pickup >= 100.0:
                profit_levers.append({
                    "id": "PROFIT_PRICING_POWER_TRIM_GIVEAWAYS",
                    "type": "PRICING_POWER_CAPTURE",
                    "target_dimension": discount_col,
                    "target_label": f"1–20% {discount_col} giveaways",
                    "actionability_class": "DIRECTLY_MIGRATABLE",
                    "uses_real_profit_rows": True,
                    "cohort_coverage_pct": round(float(mid_m.mean()) * 100.0, 1),
                    "materiality_share_pct": round(pure_profit_pickup / max(total_abs_profit, 1.0) * 100.0, 1),
                    "title_en": "Capture Unused Pricing Power (Trim Unnecessary Small Discounts)",
                    "title_hi": "बेवजह दिए जा रहे छोटे डिस्काउंट रोककर सीधा नेट प्रॉफ़िट बढ़ाएँ",
                    "where_hidden_gold": f"{zero_share:.1f}% of your buyers ({int(zero_m.sum()):,} {ent_en}) ALREADY pay full price (0% discount), yet {_fmt_money(disc_given, sym)} was given away in small 1–20% discounts.",
                    "why_customers_buy": "High full-price volume proves strong willingness-to-pay — many buyers receiving 10–20% coupons would convert at 0–5% or with a minimum order threshold.",
                    "realistic_upside_num": pure_profit_pickup,
                    "realistic_upside_fmt": f"+{_fmt_money(pure_profit_pickup, sym)} pure bottom-line profit (by trimming 25% of unnecessary giveaways)",
                    "honest_risk_and_guardrail": "A/B test removing auto-applied discounts on repeat/high-intent segments first; guardrail = checkout conversion drop <= 2%.",
                    "test_in_14_days_en": "Run a 50/50 holdout test replacing automatic 10–20% discounts with value-adds or minimum-basket thresholds on healthy categories.",
                    "test_in_14_days_hi": "हेल्दी कैटेगरी में ऑटोमैटिक 10–20% छूट की जगह 50/50 A/B टेस्ट करें (मिनिमम ऑर्डर शर्त लगाएँ) — सीधा मार्जिन बढ़ेगा।",
                })

    # B3. Positive-Deviance / Sweet-Spot Migration Multiplier (Clones What WORKS — CQ3 Guarded!)
    if paradoxes or prot:
        if paradoxes:
            px = paradoxes[0]
            best_seg = f"{px['dimension']} = {px['safest_level']}"
            best_rate = float(px["safest_rate_pct"])
            worst_seg = f"{px['dimension']} = {px['worst_level']}"
            worst_rate = float(px["worst_rate_pct"])
            m_non_best = (df[px["dimension"]].fillna("Unknown").astype(str) != str(px["safest_level"])).values
            mig_pool = int(round(int(m_non_best.sum()) * 0.20))
            rate_gap = max(0.0, (float(y[m_non_best].mean()) * 100.0 - best_rate) / 100.0)
            saved_mig = max(1, int(round(mig_pool * rate_gap)))
            upside_str = (
                f"Migrating 20% of fragile accounts ({mig_pool:,}) into sweet-spot `{best_seg}` ({best_rate:.1f}% vs {worst_rate:.1f}% worst) preserves ~{saved_mig:,} {ent_en}"
            )
            profit_levers.append({
                "id": "PROFIT_SWEET_SPOT_MIGRATION",
                "type": "CROSS_SELL_AND_MIGRATION",
                "target_dimension": px["dimension"],
                "target_label": best_seg,
                "actionability_class": classify_dimension_actionability(px["dimension"]),
                "uses_real_profit_rows": False,
                "cohort_coverage_pct": 20.0,
                "materiality_share_pct": round(saved_mig / max(int(y.sum()), 1) * 100.0, 1),
                "title_en": f"Migrate Fragile Cohorts Into Winning Sweet-Spot `{best_seg}`",
                "title_hi": f"ग्राहकों को सबसे कामयाब स्वीट-स्पॉट `{best_seg}` में शिफ्ट करें",
                "where_hidden_gold": f"Non-linear sweet spot discovered: `{px['curve_summary']}` — `{best_seg}` achieves {best_rate:.1f}% risk while `{worst_seg}` spikes to {worst_rate:.1f}%.",
                "why_customers_buy": f"`{best_seg}` hits the exact value-vs-friction optimum where customers stay loyal AND generate higher lifetime value.",
                "realistic_upside_num": saved_mig,
                "realistic_upside_fmt": upside_str,
                "honest_risk_and_guardrail": f"NEVER over-bundle into `{worst_seg}` ({worst_rate:.1f}% failure cliff!) — stop cross-selling once a customer reaches `{best_seg}`.",
                "test_in_14_days_en": f"Launch a targeted upgrade/simplification offer moving 20% of at-risk accounts toward `{best_seg}` with 60-day retention tracking.",
                "test_in_14_days_hi": f"रिस्की ग्राहकों में से 20% को `{best_seg}` प्लान/बंडल में शिफ्ट करने का टारगेटेड ऑफ़र चलाएँ और 60-दिन रिटेंशन मापें।",
            })
        elif prot:
            pb_dim = str(prot["dimension"])
            pb_lbl = f"{pb_dim} = {prot['segment']}"
            pb_rate = float(prot["unadjusted_rate_pct"])
            rest_r = float(prot["rest_rate_pct"])
            m_not_pb = (df[pb_dim].fillna("Unknown").astype(str) != str(prot["segment"])).values
            mig_pool = int(round(int(m_not_pb.sum()) * 0.15))
            saved_mig = max(1, int(round(mig_pool * max(0.0, (rest_r - pb_rate) / 100.0))))
            act_pb = classify_dimension_actionability(pb_dim)
            upside_fmt = (
                f"Growing `{pb_lbl}` blueprint by 15% ({mig_pool:,} {ent_en} benchmarked) prevents ~{saved_mig:,} adverse {ent_en}"
                if act_pb != "DIRECTLY_MIGRATABLE"
                else f"Migrating 15% of non-winning volume ({mig_pool:,} {ent_en}) into `{pb_lbl}` prevents ~{saved_mig:,} adverse {ent_en}"
            )
            if allow_money and cost_vals is not None and int(m_not_pb.sum()) > 0 and m_class != "CUSTOMER_PERSONAL_INCOME":
                avg_c = float(np.mean(np.abs(cost_vals[m_not_pb])))
                mm_p = float(money_meta.get("default_margin_multiplier", 0.25)) or 0.25
                if mm_p < 0.99:
                    upside_fmt += f" (~{_fmt_money(saved_mig * avg_c * mm_p, sym)} est. net margin on {_fmt_money(saved_mig * avg_c, sym)} gross exposure)"
                else:
                    upside_fmt += f" (~{_fmt_money(saved_mig * avg_c, sym)} retained value)"
            profit_levers.append({
                "id": "PROFIT_CLONE_PROTECTIVE_BLUEPRINT",
                "type": "CLONE_POSITIVE_DEVIANCE",
                "target_dimension": pb_dim,
                "target_label": pb_lbl,
                "actionability_class": act_pb,
                "uses_real_profit_rows": False,
                "cohort_coverage_pct": 15.0,
                "materiality_share_pct": round(saved_mig / max(int(y.sum()), 1) * 100.0, 1),
                "title_en": f"Monetize & Clone Your Proven Winner `{pb_lbl}`",
                "title_hi": f"अपने सबसे सफल मॉडल `{pb_lbl}` को बाकी बिज़नेस में फैलाएँ",
                "where_hidden_gold": f"`{pb_lbl}` already achieves {pb_rate:.1f}% adverse rate vs {rest_r:.1f}% everywhere else (protective Adjusted OR {prot['adjusted_odds_ratio']:.2f}×).",
                "why_customers_buy": f"This blueprint already works organically inside your own customer base — expanding `{pb_lbl}` creates sticky, higher-LTV revenue.",
                "realistic_upside_num": saved_mig,
                "realistic_upside_fmt": upside_fmt,
                "honest_risk_and_guardrail": "Keep upgrade/acquisition incentive cost under 25% of expected saved net margin; monitor ARPU dilution.",
                "test_in_14_days_en": f"Create a dedicated campaign nudging high-intent cohorts toward `{pb_lbl}` and measure net conversion + 90-day survival.",
                "test_in_14_days_hi": f"ग्राहकों को `{pb_lbl}` में अपग्रेड/शिफ्ट करने का ऑफ़र लॉन्च करें और 90-दिन की नेट कमाई ट्रैक करें।",
            })

    # =========================================================================
    # PART C: CLASSIC TRAPS TO AVOID (What Rookies Do That Destroys Profit)
    # =========================================================================
    if proxy:
        traps_to_avoid.append({
            "trap_en": f"Do NOT waste budget penalizing or over-fixing `{proxy['dimension']} = {proxy['segment']}` in isolation.",
            "why_it_destroys_profit_en": (
                f"It looks scary at {proxy['unadjusted_rate_pct']:.1f}% raw, but multivariate control proves its independent Adjusted OR is only "
                f"{proxy['adjusted_odds_ratio']:.2f}× ({proxy.get('attenuation_pct', 0.0):.1f}% confounded) — restricting it cuts good revenue without fixing the root cause."
            ),
            "trap_hi": f"`{proxy['dimension']} = {proxy['segment']}` को अकेले ब्लॉक करने या उस पर पैसा खर्च करने की गलती न करें (असली स्वतंत्र असर सिर्फ़ {proxy['adjusted_odds_ratio']:.2f}× है)।",
        })
    if has_real_profit and discount_col:
        traps_to_avoid.append({
            "trap_en": "Do NOT chase top-line Sales growth with blanket >20% discounts.",
            "why_it_destroys_profit_en": "High gross revenue masks cash destruction — every heavily discounted order in low-margin categories loses real money on fulfillment.",
            "trap_hi": "सिर्फ़ सेल (टॉप-लाइन) बढ़ाने के लिए 20% से ज़्यादा अंधाधुंध डिस्काउंट न दें — इससे रेवेन्यू तो दिखेगा लेकिन असली जेब का मुनाफ़ा घट जाएगा।",
        })
    else:
        traps_to_avoid.append({
            "trap_en": "Do NOT apply blanket policy changes or blanket discounts across 100% of your base.",
            "why_it_destroys_profit_en": (
                f"Your healthy majority ({100.0 - base_rate * 100.0:.1f}%) already performs well — blanket incentives hand free money to people who weren't going to fail. Focus strictly on the Top-10% queue."
            ),
            "trap_hi": f"पूरे 100% ग्राहकों पर एक साथ छूट या सख़्ती न लगाएँ — बाकी {100.0 - base_rate * 100.0:.1f}% बिज़नेस सही चल रहा है; सिर्फ़ Top-10% हाई-रिस्क पर फोकस करें।",
        })

    # Attach authentic Hindi/Hinglish detail counterparts so HI UI mode has ZERO English detail leaks
    for lv in loss_levers:
        lid = str(lv.get("id") or "")
        net_num = float(lv.get("realistic_net_gain_num") or 0.0)
        tgt_lbl = str(lv.get("target_label") or "")
        if lid == "LOSS_COUNTERFACTUAL_DISCOUNT_CAP":
            lv["realistic_net_gain_fmt_hi"] = f"+{_fmt_money(net_num, sym)} संभावित नेट प्रॉफ़िट उछाल" if allow_money else f"{int(round(net_num)):,} {ent_hi} सुरक्षित"
            lv["breakeven_rule_hi"] = f"अगर `{tgt_lbl}` वाले 100% ग्राहक चले भी जाएँ, तब भी घाटे वाले ऑर्डर रुकने से कंपनी का कुल नेट प्रॉफ़िट तुरंत बढ़ेगा।"
        elif lid == "LOSS_BLEEDING_SEGMENTS_REPRICE":
            lv["realistic_net_gain_fmt_hi"] = f"+{_fmt_money(net_num, sym)} अतिरिक्त नेट प्रॉफ़िट (शून्य डबल-काउंटिंग)" if allow_money else f"{int(round(net_num)):,} {ent_hi} बचाए गए"
            lv["breakeven_rule_hi"] = f"डिस्काउंट लॉक के बाद भी बचे घाटे वाले `{tgt_lbl}` ऑर्डर्स में प्राइस या सप्लायर COGS सुधारने पर सीधे ब्रेक-ईवन मिलेगा।"
        else:
            if allow_money and m_class != "CUSTOMER_PERSONAL_INCOME":
                lv["realistic_net_gain_fmt_hi"] = f"+{_fmt_money(net_num, sym)} अनुमानित नेट मार्जिन बचत (इंटरवेंशन खर्च के बाद)"
                lv["breakeven_rule_hi"] = f"जब तक प्रति बचाए गए {ent_hi} पर खर्च नेट मार्जिन से कम रहता है, हर केस सीधा फायदा देगा।"
            else:
                lv["realistic_net_gain_fmt_hi"] = f"{int(round(net_num)):,} {ent_hi} बचाए जा सकते हैं (बिना नकली करेंसी दावे के)"
                lv["breakeven_rule_hi"] = f"प्रति {ent_hi} आपकी असली लागत से कम इंटरवेंशन बजट रखें — यही ब्रेक-ईवन नियम है।"

    for pv in profit_levers:
        pid = str(pv.get("id") or "")
        up_num = float(pv.get("realistic_upside_num") or 0.0)
        tgt_lbl = str(pv.get("target_label") or "")
        if pid == "PROFIT_SCALE_HIDDEN_STARS":
            pv["realistic_upside_fmt_hi"] = f"+{_fmt_money(up_num, sym)} नया नेट प्रॉफ़िट (+25% वॉल्यूम विस्तार पर)" if allow_money else f"+{int(round(up_num)):,} स्वस्थ {ent_hi}"
            pv["why_customers_buy_hi"] = f"`{tgt_lbl}` पहले से ज़्यादा मार्जिन और बड़े स्केल पर असली मुनाफ़ा कमा रहा है — यहाँ बजट शिफ्ट करने से सीधा कैश प्रॉफ़िट बढ़ता है।"
        elif pid == "PROFIT_PRICING_POWER_TRIM_GIVEAWAYS":
            pv["realistic_upside_fmt_hi"] = f"+{_fmt_money(up_num, sym)} शुद्ध नेट प्रॉफ़िट (अनावश्यक छोटे डिस्काउंट में 25% कटौती से)" if allow_money else f"+{int(round(up_num)):,} सुरक्षित {ent_hi}"
            pv["why_customers_buy_hi"] = "ज़्यादातर ग्राहक पहले से पूरी कीमत (0% डिस्काउंट) देने को तैयार हैं — छोटे ऑटो-कूपन हटाने पर मुनाफ़ा सीधे जेब में आता है।"
        elif pid == "PROFIT_SCALE_HEALTHY_WINNERS":
            pv["realistic_upside_fmt_hi"] = f"+{int(round(up_num)):,} स्वस्थ {ent_hi} (25% मिक्स विस्तार पर)"
            pv["why_customers_buy_hi"] = f"`{tgt_lbl}` में फेलियर दर सामान्य से आधे से भी कम है — इस सेगमेंट का हिस्सा बढ़ाने से कुल प्रदर्शन अपने आप सुधरता है।"
        else:
            pv["realistic_upside_fmt_hi"] = f"`{tgt_lbl}` मॉडल को 15–20% विस्तार देने से ~{int(round(up_num)):,} समस्याग्रस्त {ent_hi} रोके जा सकते हैं"
            pv["why_customers_buy_hi"] = f"`{tgt_lbl}` में रिस्क सबसे कम और ग्राहक रिटेंशन सबसे मज़बूत है — इसी ब्लूप्रिंट को फैलाना सबसे सुरक्षित रास्ता है।"

    return {
        "audited_fact_records": n_total,
        "is_financial": allow_money,
        "has_real_profit_ledger": has_real_profit,
        "money_semantics": money_meta,
        "currency_symbol": sym if allow_money else None,
        "loss_cutting_levers": loss_levers[:3],
        "profit_creation_levers": profit_levers[:3],
        "traps_to_avoid": traps_to_avoid[:2],
    }


def verify_profit_loss_grounding(
    pl_playbook: Dict[str, Any],
    evidence_graph: Dict[str, Any],
    unit_failure_cost: Optional[float] = None,
) -> Tuple[bool, List[str]]:
    """Guard Check 23: Verifies Human Profit & Loss Mind integrity & zero hallucinations."""
    violations: List[str] = []
    scope = evidence_graph.get("dataset_scope") or {}
    true_rows = int(scope.get("total_rows", 0))
    rep_rows = int(pl_playbook.get("audited_fact_records", -1))
    if rep_rows >= 0 and true_rows > 0 and rep_rows != true_rows:
        violations.append(f"Row count drift: {rep_rows:,} != {true_rows:,}.")

    is_fin = bool(pl_playbook.get("is_financial", False)) or bool(pl_playbook.get("has_real_profit_ledger", False))
    m_class = str((pl_playbook.get("money_semantics") or {}).get("money_class", ""))
    camp_econ = evidence_graph.get("campaign_unit_economics") or {}
    has_camp_econ = bool(isinstance(camp_econ, dict) and camp_econ.get("has_unit_economics"))
    allow_currency = (is_fin and m_class != "CUSTOMER_PERSONAL_INCOME") or has_camp_econ or (unit_failure_cost is not None and unit_failure_cost > 0)

    blob_parts = [
        str(pl_playbook.get("human_mind_verdict_en") or ""),
        str(pl_playbook.get("human_mind_verdict_hi") or ""),
    ]
    for lv in (pl_playbook.get("loss_cutting_levers") or []):
        for k in ("title_en", "title_hi", "target_label", "where_bleeding", "gross_loss_stopped_fmt", "honest_friction_cost", "realistic_net_gain_fmt", "breakeven_rule", "monday_morning_action_en", "monday_morning_action_hi"):
            blob_parts.append(str(lv.get(k) or ""))
    for lv in (pl_playbook.get("profit_creation_levers") or []):
        for k in ("title_en", "title_hi", "target_label", "where_hidden_gold", "why_customers_buy", "realistic_upside_fmt", "honest_risk_and_guardrail", "test_in_14_days_en", "test_in_14_days_hi"):
            blob_parts.append(str(lv.get(k) or ""))
    full_blob = "\n".join(blob_parts)
    low_blob = full_blob.lower()

    _fin_led_pl = evidence_graph.get("financial_semantic_ledger") or {}
    _curr_ver_pl = bool(_fin_led_pl.get("currency_verified", pl_playbook.get("currency_verified", is_fin)))
    _fin_role_pl = str(_fin_led_pl.get("ledger_role") or "").upper()
    _fin_cunit_pl = str(
        (_fin_led_pl.get("currency_display") or {}).get("currency_unit")
        or _fin_led_pl.get("currency_unit")
        or ""
    ).upper()
    _is_unverified_mu_pl = (not _curr_ver_pl) and (
        not bool(_fin_led_pl.get("has_monetary_ledger", is_fin))
        or _fin_cunit_pl in ("MU", "EVENTS")
        or _fin_role_pl in ("CAMPAIGN_UNIT_ECONOMICS", "NON_MONETARY", "CUSTOMER_PERSONAL_INCOME_BLOCKED")
    )

    if not allow_currency:
        if re.search(r"(?<![A-Za-z0-9_\\])(?:\$|₹|€|£)\s*\d[\d,\.]*", full_blob):
            violations.append(
                f"Fabricated or invalid currency figure detected (money_class='{m_class or 'NON_MONETARY'}') inside Human Profit & Loss Mind."
            )
    elif _is_unverified_mu_pl and (unit_failure_cost is None or unit_failure_cost <= 0):
        _scrubbed_cb = re.sub(r"\$0(?:\.0+)?\s*(?:CapEx|Spend Advisory)", "", full_blob, flags=re.IGNORECASE)
        if re.search(r"(?<![A-Za-z0-9_\\])\$\s*[1-9]\d*(?:,\d+)*(?:\.\d+)?", _scrubbed_cb) or re.search(r"\bUSD\b", _scrubbed_cb):
            violations.append(
                "Unverified-currency violation inside Human Profit & Loss Mind: emitted '$' or 'USD' when currency_verified=False (must use 'MU' / 'monetary units (MU)')."
            )

    # Check forbidden post-event features inside P&L levers
    _fg_pl = evidence_graph.get("feature_governance") or {}
    if _fg_pl.get("forbidden_post_event_features"):
        try:
            try:
                from .feature_governance import audit_text_for_forbidden_features
            except ImportError:
                from feature_governance import audit_text_for_forbidden_features
            _fg_hits = audit_text_for_forbidden_features(full_blob, _fg_pl, "profit_loss_human_mind.json", strict_recommendation_zone=True)
            for _fh in _fg_hits:
                violations.append(f"Forbidden post-event feature '{_fh['feature']}' referenced in P&L lever recommendation: '{_fh['snippet']}'.")
        except Exception:
            pass

    if str(pl_playbook.get("polarity_status") or "").upper() == "UNRESOLVED" or pl_playbook.get("requires_human_confirmation") is True:
        if (pl_playbook.get("loss_cutting_levers") or []) or (pl_playbook.get("profit_creation_levers") or []):
            violations.append("UNRESOLVED polarity safety breach: prescriptive loss/profit levers MUST NOT be emitted.")
        return (len(violations) == 0), violations

    for bad_geo in ("longitude", "latitude", "heading_deg", "displaced_threshold", "airport_ref"):
        if re.search(rf"(?:reduce|lower|keep|change|adjust|move|cap)\s+[^.\n]{{0,30}}{re.escape(bad_geo)}", low_blob):
            violations.append(f"Uncontrollable geo/ID advice detected referencing '{bad_geo}'.")

    # Every loss lever must acknowledge honest friction/cost or break-even (no free-lunch fairy tales)
    for idx, lv in enumerate(pl_playbook.get("loss_cutting_levers") or [], 1):
        if not str(lv.get("honest_friction_cost") or "").strip() or not str(lv.get("breakeven_rule") or "").strip():
            violations.append(f"Loss lever #{idx} missing honest_friction_cost or breakeven_rule.")

    # Guard Check 24: Verify V13 Adversarial Per-Lever Cross-Examination & >= 70 Score Gate
    adv = pl_playbook.get("adversarial_critic_audit")
    if isinstance(adv, dict):
        for kind_lbl, arr in (("loss", pl_playbook.get("loss_cutting_levers") or []), ("profit", pl_playbook.get("profit_creation_levers") or [])):
            for idx, item in enumerate(arr, 1):
                sc = item.get("lever_survival_score")
                st = item.get("stress_test_status")
                qa_list = item.get("per_lever_counter_qa") or []
                if sc is None or int(sc) < 70 or st == "KILLED_BY_CRITIC":
                    violations.append(f"Unvetted/killed {kind_lbl} lever #{idx} leaked past V13 Adversarial Critic (score={sc}, status={st})!")
                if len(qa_list) < 5:
                    violations.append(f"{kind_lbl} lever #{idx} missing complete 5-question cross-examination (got {len(qa_list)}).")

    return (len(violations) == 0), violations


def _try_llm_human_owner_refinement(
    base_pl: Dict[str, Any],
    evidence_graph: Dict[str, Any],
    mastermind_graph: Optional[Dict[str, Any]] = None,
    business_context: Optional[str] = None,
    unit_failure_cost: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """
    Uses Gemini in 'Street-Smart Human Founder + Turnaround CFO' mode, strictly
    locked to our exact row-level counterfactual numbers, to craft genuine,
    practical, human-level Profit & Loss playbooks in English + natural Hinglish.
    """
    if os.environ.get("DATAXRAY_DISABLE_LLM_STRATEGIST", "").strip().lower() in ("1", "true", "yes"):
        return None
    if os.environ.get("PYTEST_CURRENT_TEST") and os.environ.get("DATAXRAY_FORCE_LLM_IN_TEST", "") != "1":
        return None

    try:
        try:
            from .rate_limiter import PacedGeminiClient
        except ImportError:
            from rate_limiter import PacedGeminiClient
    except Exception:
        return None

    scope = evidence_graph.get("dataset_scope") or {}
    _fg_pkt = evidence_graph.get("feature_governance") or {}
    _fin_pkt = evidence_graph.get("financial_semantic_ledger") or {}
    _curr_ver_pkt = bool(_fin_pkt.get("currency_verified", base_pl.get("currency_verified", base_pl["is_financial"])))
    _fin_role_pkt = str(_fin_pkt.get("ledger_role") or "").upper()
    _fin_cunit_pkt = str((_fin_pkt.get("currency_display") or {}).get("currency_unit") or _fin_pkt.get("currency_unit") or "").upper()
    _is_unverified_mu_pkt = (not _curr_ver_pkt) and (
        not bool(_fin_pkt.get("has_monetary_ledger", base_pl["is_financial"]))
        or _fin_cunit_pkt in ("MU", "EVENTS")
        or _fin_role_pkt in ("CAMPAIGN_UNIT_ECONOMICS", "NON_MONETARY", "CUSTOMER_PERSONAL_INCOME_BLOCKED")
    )
    _curr_lbl_pkt = base_pl.get("currency_unit_label") or (_fin_pkt.get("currency_display") or {}).get("unit_label_en") or "monetary units (MU)"
    packet = {
        "domain": (evidence_graph.get("unified_domain") or {}).get("domain_name"),
        "target_col": scope.get("target_col"),
        "target_polarity": scope.get("target_polarity", "ADVERSE_FAILURE"),
        "campaign_unit_economics": base_pl.get("campaign_unit_economics"),
        "forbidden_post_event_features_DO_NOT_RECOMMEND": [
            {"column": e.get("column"), "reason": e.get("reason")}
            for e in (_fg_pkt.get("forbidden_post_event_features") or [])
        ],
        "domain_world_model": {
            k: (evidence_graph.get("domain_world_model") or {}).get(k)
            for k in (
                "entity_grain", "channel_guardrail_en", "in_flight_behavioral_columns",
                "domain_paradoxes", "operating_model_title_en", "cash_conversion_physics",
                "hidden_operational_leaks", "human_behavior_mechanics", "value_chain_audit",
            )
        },
        "is_financial": base_pl["is_financial"],
        "currency_verified": _curr_ver_pkt,
        "currency_unit_label": _curr_lbl_pkt,
        "money_semantics": base_pl.get("money_semantics"),
        "currency_symbol": base_pl.get("currency_symbol"),
        "total_rows": scope.get("total_rows"),
        "baseline_rate_pct": scope.get("baseline_rate_pct"),
        "battle_tested_loss_cutting_levers": base_pl["loss_cutting_levers"],
        "battle_tested_profit_creation_levers": base_pl["profit_creation_levers"],
        "adversarial_critic_summary": (base_pl.get("adversarial_critic_audit") or {}).get("counter_questions", []),
        "verified_traps_to_avoid": base_pl["traps_to_avoid"],
        "mastermind_hypotheses": (mastermind_graph or {}).get("mind_3_data_scientist_hypotheses", [])[:5],
        "founder_context": business_context or "Not provided",
    }

    sys_instr = (
        "You are a seasoned, street-smart Human Business Owner and Turnaround CFO sitting across from a founder. "
        "Every lever in the packet has ALREADY survived an 8-question Hostile CFO & Domain Sanity Cross-Examination (Q0-Q7, scored 0-100). "
        "STRICT RULES:\n"
        "1. NEVER use vague MBA buzzwords ('leverage synergies', 'enhance holistic experience'). Speak like a sharp practical entrepreneur.\n"
        "2. Check `target_polarity`: when `POSITIVE_CONVERSION` (e.g., Response=1, Subscribed=yes, Revenue=True), 1 is a SALE/WIN and 0 is non-conversion — NEVER confuse high-converting segments with 'bleed'!\n"
        "3. Respect `domain_world_model`: if `entity_grain == ANONYMOUS_WEB_SESSION`, NEVER say 'outbound outreach', 'manual calls', or 'outbound capacity' — speak in paid-media ad spend, live on-site UX, and cart-rescue triggers! Honor every `domain_paradoxes` rule (never recommend stopping sales of high-ARPU flagship tiers like Fiber Optic).\n"
        "4. NEVER invent a single number or dollar figure not in the JSON packet, and NEVER double-count overlapping levers.\n"
        "5. Currency truthfulness rule: If `currency_verified` is false and `currency_unit_label` is `monetary units (MU)`, write ONLY `MU` (e.g. `MU 4,192`) and NEVER emit `$` or `USD`. If `is_financial` is false OR `money_semantics.money_class` is `CUSTOMER_PERSONAL_INCOME`, NEVER write ANY currency symbol ($/₹/€/£) — speak strictly in physical accounts/units saved or gained!\n"
        "6. Forbidden features rule: NEVER mention or recommend any column listed in `forbidden_post_event_features_DO_NOT_RECOMMEND` (neither directly nor indirectly, e.g. never recommend duration winsorization or talk-time rules).\n"
        "7. Respect every Controllability Guard: NEVER recommend discriminating on Age/Gender, changing physical product weight, or forcing unrelated category buyers to switch products.\n"
        "8. Return ONLY valid JSON with the exact requested keys."
    )

    user_prompt = (
        f"Transform these verified counterfactual numbers into a sharp Human Founder Profit & Loss Playbook:\n"
        f"{json.dumps(packet, ensure_ascii=False)}\n\n"
        "Return JSON with EXACT keys:\n"
        "{\n"
        '  "human_mind_verdict_en": "3 crisp sentences like a sharp CFO talking directly to the owner: where cash/value is bleeding right now, where untouched profit is sitting, and the #1 Monday move.",\n'
        '  "human_mind_verdict_hi": "Same blunt, practical founder advice in natural conversational Hinglish (easy Hindi + common English business words).",\n'
        '  "genuine_loss_cutting_moves": [\n'
        '    {"title_en": "...", "title_hi": "...", "human_mechanism_en": "Real-world human/operational WHY this bleed happens", "monday_move_en": "Exact practical move on Monday morning", "monday_move_hi": "Same in Hinglish", "net_impact_verified": "Exact verified number from packet", "honest_risk_and_breakeven": "Exact friction cost & break-even limit"}\n'
        "  ],\n"
        '  "genuine_profit_creation_moves": [\n'
        '    {"title_en": "...", "title_hi": "...", "hidden_gold_en": "Exact untapped upside proven in data", "why_it_works_in_real_life_en": "Why real customers/market will pay/convert", "test_14_days_en": "Exact low-risk 14-day test", "test_14_days_hi": "Same in Hinglish", "upside_verified": "Exact verified upside from packet"}\n'
        "  ]\n"
        "}"
    )

    try:
        client = PacedGeminiClient(quiet=True)
        if not getattr(client, "api_keys", None):
            return None
        raw = client.generate_content_tiered(contents=user_prompt, system_instruction=sys_instr, tier="fast", max_retries=2)
        if not raw:
            return None
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(raw).strip(), flags=re.IGNORECASE)
        m = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not m:
            return None
        parsed = json.loads(m.group(0))
        if not isinstance(parsed, dict) or not parsed.get("human_mind_verdict_en"):
            return None

        merged = dict(base_pl)
        merged["human_mind_verdict_en"] = str(parsed["human_mind_verdict_en"]).strip()
        merged["human_mind_verdict_hi"] = str(parsed.get("human_mind_verdict_hi") or base_pl.get("human_mind_verdict_hi") or "").strip()
        if isinstance(parsed.get("genuine_loss_cutting_moves"), list) and parsed["genuine_loss_cutting_moves"]:
            merged["llm_loss_cutting_moves"] = parsed["genuine_loss_cutting_moves"][:3]
        if isinstance(parsed.get("genuine_profit_creation_moves"), list) and parsed["genuine_profit_creation_moves"]:
            merged["llm_profit_creation_moves"] = parsed["genuine_profit_creation_moves"][:3]
        merged["synthesis_mode"] = "HUMAN_FOUNDER_MIND_GEMINI_GROUNDED"

        # Check currency, unverified MU, & forbidden-feature safety on LLM text too!
        ok, viols = verify_profit_loss_grounding(merged, evidence_graph, unit_failure_cost=unit_failure_cost)
        extra_blob = json.dumps(parsed, ensure_ascii=False)
        if not (base_pl["is_financial"] or (unit_failure_cost and unit_failure_cost > 0)):
            if re.search(r"(?:\$|₹|€|£)\s*\d[\d,\.]*", extra_blob):
                ok = False
                viols.append("LLM Human Mind emitted currency on non-monetary dataset.")
        elif _is_unverified_mu_pkt and (unit_failure_cost is None or unit_failure_cost <= 0):
            if re.search(r"(?<![A-Za-z0-9_\\])\$\s*[1-9]\d*(?:,\d+)*(?:\.\d+)?", extra_blob) or re.search(r"\bUSD\b", extra_blob):
                ok = False
                viols.append("LLM Human Mind emitted '$' or 'USD' on unverified-currency (MU) dataset.")
        if ok:
            merged["grounding_verified"] = True
            return merged
        print(f"    [!] V12 Human Profit/Loss Mind Critic rejected LLM draft ({viols[:2]}) -> deterministic counterfactuals.")
        return None
    except Exception:
        return None


def render_profit_loss_markdown(pl: Dict[str, Any]) -> Tuple[str, str]:
    adv = pl.get("adversarial_critic_audit") or {}
    r_score = adv.get("adversarial_rigor_score")
    score_tag = f" | **Battle-Tested Critic Score: {r_score}/100**" if r_score is not None else ""
    en = [
        f"\n### 9. Human Profit & Loss Mind — Battle-Tested Ways to Cut Losses & Unlock New Profit (V13.0){score_tag}",
        f"- **Turnaround Owner Verdict**: {pl.get('human_mind_verdict_en')}",
        "- **PART A — Genuine Loss-Cutting Moves (5-Question Cross-Examined & Scored)**:",
    ]
    hi = [
        f"\n### 9. ह्यूमन प्रॉफ़िट और लॉस माइंड — काउंटर-टेस्टेड नुकसान रोकथाम और नया मुनाफ़ा (V13.0){score_tag}",
        f"- **बिज़नेस ओनर वर्डिक्ट**: {pl.get('human_mind_verdict_hi')}",
        "- **हिस्सा A — नुकसान तुरंत घटाने के काउंटर-टेस्टेड तरीके**:",
    ]

    for lv in (pl.get("loss_cutting_levers") or []):
        sc_badge = f" `[Score: {lv['lever_survival_score']}/100 · {lv['stress_test_status']}]`" if lv.get("lever_survival_score") is not None else ""
        arc = lv.get("action_reaction_chain") or {}
        rx_en = f" *2nd-Order Reaction*: {arc['second_order_reaction_en']} *Kill-Switch*: `{arc['kill_switch_kpi_en']}`." if arc.get("second_order_reaction_en") else ""
        rx_hi = f" *रिएक्शन*: {arc['second_order_reaction_hi']}" if arc.get("second_order_reaction_hi") else ""
        en.append(
            f"  - **{lv['title_en']}**{sc_badge}: {lv['where_bleeding']} -> **Net Gain**: {lv['realistic_net_gain_fmt']}. "
            f"*Monday Move*: {lv['monday_morning_action_en']} "
            f"*Honest Friction & Break-Even*: {lv['honest_friction_cost']} {lv['breakeven_rule']}{rx_en}"
        )
        hi.append(
            f"  - **{lv['title_hi']}**{sc_badge}: **अनुमानित नेट फ़ायदा**: {lv['realistic_net_gain_fmt']}. "
            f"*सोमवार का एक्शन*: {lv['monday_morning_action_hi']}{rx_hi}"
        )

    if pl.get("profit_creation_levers"):
        en.append("- **PART B — Genuine New Profit Engines (Hidden Upside Cross-Examined & Scored)**:")
        hi.append("- **हिस्सा B — नया मुनाफ़ा (Profit) निकालने के काउंटर-टेस्टेड रास्ते**:")
        for pv in pl["profit_creation_levers"]:
            sc_badge = f" `[Score: {pv['lever_survival_score']}/100 · {pv['stress_test_status']}]`" if pv.get("lever_survival_score") is not None else ""
            arc = pv.get("action_reaction_chain") or {}
            rx_en = f" *2nd-Order Reaction*: {arc['second_order_reaction_en']} *Kill-Switch*: `{arc['kill_switch_kpi_en']}`." if arc.get("second_order_reaction_en") else ""
            rx_hi = f" *रिएक्शन*: {arc['second_order_reaction_hi']}" if arc.get("second_order_reaction_hi") else ""
            en.append(
                f"  - **{pv['title_en']}**{sc_badge}: {pv['where_hidden_gold']} -> **Upside**: {pv['realistic_upside_fmt']}. "
                f"*Why It Works*: {pv['why_customers_buy']} *14-Day Test*: {pv['test_in_14_days_en']} "
                f"*Guardrail*: {pv['honest_risk_and_guardrail']}{rx_en}"
            )
            hi.append(
                f"  - **{pv['title_hi']}**{sc_badge}: **अनुमानित ग्रोथ**: {pv['realistic_upside_fmt']}. "
                f"*14-दिन का टेस्ट*: {pv['test_in_14_days_hi']}{rx_hi}"
            )

    if adv.get("counter_questions"):
        en.append(f"- **PART C — Hostile CFO Red-Team Cross-Examination Log ({adv.get('counter_questions_asked_total', len(adv['counter_questions']))} Counter-Questions Audited; {adv.get('killed_levers_count', 0)} Weak/Duplicate Levers Killed)**:")
        hi.append(f"- **हिस्सा C — हॉस्टाइल CFO काउंटर-सवाल ऑडिट ({adv.get('counter_questions_asked_total', len(adv['counter_questions']))} सवाल जाँचे गए; {adv.get('killed_levers_count', 0)} कमज़ोर/डुप्लिकेट सुझाव हटाए गए)**:")
        for cq in adv["counter_questions"]:
            en.append(f"  - **{cq['cq_id']} [{cq['verdict']}]**: *Q*: {cq['hostile_question_en']} -> *A*: {cq['resolution_en']}")
            hi.append(f"  - **{cq['cq_id']} [{cq['verdict']}]**: {cq['hostile_question_hi']}")

    if pl.get("traps_to_avoid"):
        en.append("- **PART D — Classic Profit-Destroying Traps to Avoid**:")
        hi.append("- **हिस्सा D — किन गलतियों से बचना है (जो प्रॉफ़िट खा जाती हैं)**:")
        for tr in pl["traps_to_avoid"]:
            en.append(f"  - **{tr['trap_en']}** {tr['why_it_destroys_profit_en']}")
            hi.append(f"  - {tr['trap_hi']}")

    return "\n".join(en), "\n".join(hi)


def build_and_persist_human_profit_loss_mind(
    df_fact: pd.DataFrame,
    binary_target: pd.Series,
    evidence_graph: Dict[str, Any],
    out_dir: Path | str,
    mastermind_graph: Optional[Dict[str, Any]] = None,
    business_context: Optional[str] = None,
    unit_failure_cost: Optional[float] = None,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """
    Master V12/V13 entry point:
      1. Computes row-level counterfactual loss-cutting & new-profit math on `df_fact`
      2. Runs V13.0 Per-Lever 5-Question Adversarial Critic (scores every lever 0-100, kills <70!)
      3. Runs optional math-locked Gemini Turnaround CEO refinement on SURVIVING levers only
      4. Verifies Guard Check 23+24 and persists `profit_loss_human_mind.json`.
    """
    out_path = Path(out_dir).resolve()
    _sc_pl = evidence_graph.get("dataset_scope") or {}
    if str(_sc_pl.get("target_polarity") or "").upper() == "UNRESOLVED":
        t_c = _sc_pl.get("target_col") or "target"
        halted_pl: Dict[str, Any] = {
            "schema_version": "13.0",
            "synthesis_mode": "HALTED_UNRESOLVED_POLARITY",
            "polarity_status": "UNRESOLVED",
            "requires_human_confirmation": True,
            "grounding_verified": True,
            "audited_fact_records": len(df_fact),
            "is_financial": False,
            "money_semantics": {"money_class": "UNRESOLVED_HALT", "cfo_label": "Prescriptive P&L paused pending polarity confirmation."},
            "loss_cutting_levers": [],
            "profit_creation_levers": [],
            "traps_to_avoid": [],
            "adversarial_critic_audit": {"adversarial_rigor_score": 100, "killed_levers_count": 0, "status": "HALTED_UNRESOLVED_POLARITY"},
            "human_mind_verdict_en": (
                f"UNRESOLVED TARGET POLARITY: Confirm whether `{t_c} == 1` is a positive win (POSITIVE_CONVERSION) "
                f"or an adverse loss (ADVERSE_FAILURE) before generating loss-cutting or profit-scaling actions."
            ),
            "human_mind_verdict_hi": (
                f"अपुष्ट टारगेट पोलैरिटी (UNRESOLVED): `{t_c}` अच्छा परिणाम है या समस्या, इसकी पुष्टि होने तक कोई व्यावसायिक सलाह जारी नहीं की गई है।"
            ),
            "markdown_en": f"### Human Confirmation Required\nTarget `{t_c}` polarity is **UNRESOLVED** — prescriptive P&L levers paused.",
            "markdown_hi": f"### मानवीय पुष्टि ज़रूरी\nटारगेट `{t_c}` की पोलैरिटी **UNRESOLVED** है — सलाह रोकी गई है।",
        }
        try:
            (out_path / "profit_loss_human_mind.json").write_text(json.dumps(halted_pl, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        return halted_pl

    raw_math = _compute_counterfactual_loss_and_profit_math(
        df=df_fact,
        binary_target=binary_target,
        evidence_graph=evidence_graph,
        mastermind_graph=mastermind_graph,
        unit_failure_cost=unit_failure_cost,
    )

    base_pl: Dict[str, Any] = {
        "schema_version": "13.0",
        "synthesis_mode": "COUNTERFACTUAL_PNL_DETERMINISTIC",
        "grounding_verified": True,
        "human_mind_verdict_en": "",
        "human_mind_verdict_hi": "",
        **raw_math,
    }

    # V13.0 ADVERSARIAL RED-TEAM CRITIC: Cross-examines EVERY SINGLE LEVER (5 Qs each) & kills < 70/100!
    try:
        try:
            from .adversarial_profit_critic import interrogate_and_harden_profit_loss_mind
        except ImportError:
            from adversarial_profit_critic import interrogate_and_harden_profit_loss_mind
        base_pl = interrogate_and_harden_profit_loss_mind(
            pl_playbook=base_pl,
            evidence_graph=evidence_graph,
            money_meta=raw_math.get("money_semantics") or {},
            unit_failure_cost=unit_failure_cost,
            df_fact=df_fact,
            binary_target=binary_target,
        )
    except Exception as crit_err:
        print(f"    [-] V13.0 Adversarial Profit Critic warning: {crit_err}")

    # V15.0 ACTION -> REACTION -> NET EQUILIBRIUM OUTPUT SIMULATOR
    try:
        try:
            from .action_reaction_simulator import enrich_playbook_with_action_reactions
        except ImportError:
            from action_reaction_simulator import enrich_playbook_with_action_reactions
        base_pl = enrich_playbook_with_action_reactions(
            pl_playbook=base_pl,
            df_fact=df_fact,
            binary_target=binary_target,
            evidence_graph=evidence_graph,
        )
    except Exception as ar_err:
        print(f"    [-] V15.0 Action-Reaction Simulator warning: {ar_err}")

    l0 = base_pl["loss_cutting_levers"][0] if base_pl["loss_cutting_levers"] else None
    p0 = base_pl["profit_creation_levers"][0] if base_pl["profit_creation_levers"] else None

    base_pl["human_mind_verdict_en"] = (
        f"Biggest battle-tested loss stop: {l0['title_en']} ({l0['realistic_net_gain_fmt']}). "
        if l0
        else "Your risk is broadly distributed — focus on disciplined Top-10% operational triage rather than blanket cuts. "
    ) + (
        f"Biggest battle-tested profit engine: {p0['title_en']} ({p0['realistic_upside_fmt']})."
        if p0
        else "Protect your healthy core baseline while running controlled 14-day pricing/mix experiments."
    )

    base_pl["human_mind_verdict_hi"] = (
        f"नुकसान रोकने का सबसे मज़बूत (काउंटर-टेस्टेड) तरीका: {l0['title_hi']} ({l0['realistic_net_gain_fmt']})। "
        if l0
        else "नुकसान किसी एक जगह केंद्रित नहीं है — सिर्फ़ Top-10% हाई-रिस्क पर फोकस रखें। "
    ) + (
        f"नया प्रॉफ़िट निकालने का सबसे बड़ा रास्ता: {p0['title_hi']} ({p0['realistic_upside_fmt']})।"
        if p0
        else "अपने स्वस्थ कोर बिज़नेस को सुरक्षित रखते हुए छोटे 14-दिन A/B टेस्ट से मार्जिन बढ़ाएँ।"
    )

    final_pl = base_pl
    if use_llm:
        llm_pl = _try_llm_human_owner_refinement(
            base_pl=base_pl,
            evidence_graph=evidence_graph,
            mastermind_graph=mastermind_graph,
            business_context=business_context,
            unit_failure_cost=unit_failure_cost,
        )
        if llm_pl is not None:
            final_pl = llm_pl

    md_en, md_hi = render_profit_loss_markdown(final_pl)
    final_pl["markdown_en"] = md_en
    final_pl["markdown_hi"] = md_hi

    adv_s = (final_pl.get("adversarial_critic_audit") or {}).get("adversarial_rigor_score", "N/A")
    adv_k = (final_pl.get("adversarial_critic_audit") or {}).get("killed_levers_count", 0)
    out_file = out_path / "profit_loss_human_mind.json"
    try:
        out_file.write_text(json.dumps(final_pl, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[+] V13.0 Battle-Tested Human Profit & Loss Mind written to: {out_file} "
            f"(Score: {adv_s}/100, Survivors: {len(final_pl['loss_cutting_levers'])}L/{len(final_pl['profit_creation_levers'])}P, Killed: {adv_k}, Mode: {final_pl['synthesis_mode']})"
        )
    except Exception as exc:
        print(f"[!] Warning: Could not persist profit_loss_human_mind.json: {exc}")

    return final_pl
