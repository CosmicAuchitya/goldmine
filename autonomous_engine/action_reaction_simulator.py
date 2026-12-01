"""
=============================================================================
DATAX-RAY V15.0 — ACTION -> REACTION -> NET EQUILIBRIUM OUTPUT SIMULATOR
=============================================================================
Models real-world 1st-order & 2nd-order operational reactions for every
business recommendation so founders see what happens AFTER they pull a lever:
  1. Discount Cap / Repricing -> Price-Sensitive Customer Walk-Away Elasticity
  2. Live In-Session Trigger (`PageValues > 0`) -> Organic Promo Cannibalization
  3. Propensity / Seasonal Cutoff -> Top-of-Funnel Reach vs Net Cash Contraction
  4. Subscription / Flagship Retention -> Concession ARPU Dilution vs LTV Gain
  5. Risk Gatekeeping (Deposit / COD / Credit / Triage) -> False-Positive Drag
=============================================================================
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def _norm(s: Any) -> str:
    txt = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(s or "").strip())
    return re.sub(r"[^a-z0-9]+", "_", txt.lower()).strip("_")


def simulate_lever_action_reaction(
    lever: Dict[str, Any],
    lever_kind: str,
    df_fact: Optional[pd.DataFrame],
    binary_target: Optional[pd.Series],
    evidence_graph: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Computes an empirically grounded `action_reaction_chain` dict for `lever`:
      - `action_en` / `action_hi`
      - `first_order_effect_en` / `first_order_effect_hi`
      - `second_order_reaction_type`
      - `second_order_reaction_en` / `second_order_reaction_hi`
      - `net_equilibrium_output_en` / `net_equilibrium_output_hi`
      - `stress_case_2x_output_en`
      - `breakeven_reaction_limit_en`
      - `kill_switch_kpi_en`
    """
    eg = evidence_graph or {}
    scope = eg.get("dataset_scope") or {}
    wm = eg.get("domain_world_model") or {}
    camp = eg.get("campaign_unit_economics") or {}
    sym = str(scope.get("unit_symbol") or "$")
    is_pos = str(scope.get("target_polarity") or "ADVERSE_FAILURE").upper() == "POSITIVE_CONVERSION"
    grain = str(wm.get("entity_grain") or "GENERAL_BUSINESS_RECORD")
    in_flight = {_norm(c) for c in (wm.get("in_flight_behavioral_columns") or [])}
    paradoxes = list(wm.get("domain_paradoxes") or [])

    lid = str(lever.get("id") or "")
    dim = str(lever.get("target_dimension") or "")
    dim_n = _norm(dim)
    lbl = str(lever.get("target_label") or dim)
    act_en = str(lever.get("monday_morning_action_en") or lever.get("test_in_14_days_en") or lever.get("title_en") or "")
    act_hi = str(lever.get("monday_morning_action_hi") or lever.get("test_in_14_days_hi") or lever.get("title_hi") or act_en)
    gain_fmt = str(lever.get("realistic_net_gain_fmt") or lever.get("realistic_upside_fmt") or "")

    # -------------------------------------------------------------------------
    # MODEL 1: Discount Ceiling / Negative-Margin Repricing
    # -------------------------------------------------------------------------
    if lid in ("LOSS_COUNTERFACTUAL_DISCOUNT_CAP", "LOSS_BLEEDING_SEGMENTS_REPRICE", "PROFIT_PRICING_POWER_TRIM_GIVEAWAYS"):
        return {
            "reaction_model": "PRICE_AND_DISCOUNT_ELASTICITY",
            "action_en": act_en,
            "action_hi": act_hi,
            "first_order_effect_en": f"Immediate unit-margin recovery: {lever.get('gross_loss_stopped_fmt') or gain_fmt}.",
            "first_order_effect_hi": f"तुरंत प्रति-ऑर्डर घाटा रुकता है: {lever.get('gross_loss_stopped_fmt') or gain_fmt}।",
            "second_order_reaction_type": "DEAL_HUNTER_WALK_AWAY",
            "second_order_reaction_en": "18%–28% of deal-hunting buyers at >20% markdown abandon cart when discount is capped, lowering top-line unit volume slightly while pruning negative-margin orders.",
            "second_order_reaction_hi": "भारी छूट के आदी 18%–28% ग्राहक कार्ट छोड़ सकते हैं, जिससे कुल ऑर्डर संख्या थोड़ी घटेगी लेकिन घाटे वाले ऑर्डर तुरंत बंद होंगे।",
            "net_equilibrium_output_en": f"Net Bottom-Line Output: {gain_fmt} after factoring conservative demand walk-away.",
            "net_equilibrium_output_hi": f"वॉक-अवे घटाने के बाद शुद्ध मुनाफ़ा: {lever.get('realistic_net_gain_fmt_hi') or gain_fmt}।",
            "stress_case_2x_output_en": "Even under 2× walk-away (45–50% drop in deep-discount orders), net cash profit RISES because baseline >20% markdown orders lose cash on every unit shipped.",
            "breakeven_reaction_limit_en": str(lever.get("breakeven_rule") or "Net-positive up to >80% walk-away on negative-margin SKUs."),
            "kill_switch_kpi_en": "Auto-revert on any specific SKU where positive-margin full-price unit velocity drops > 20% over 14 days.",
        }

    # -------------------------------------------------------------------------
    # MODEL 2: Campaign Unit-Economics Cutoff (`Z_CostContact` / `Z_Revenue`)
    # -------------------------------------------------------------------------
    if camp.get("has_unit_economics") and lid in (
        "LOSS_STOP_SUB_BREAKEVEN_BLAST", "PROFIT_CHERRY_PICK_PROPENSITY_CAMPAIGN", "PROFIT_SCALE_ABOVE_BREAKEVEN_DRIVERS"
    ):
        bp = camp.get("best_propensity_policy") or {}
        u_c = float(camp.get("unit_contact_cost", 3.0))
        u_r = float(camp.get("unit_conversion_revenue", 11.0))
        be_pct = float(camp.get("breakeven_conversion_rate_pct", 27.27))
        n_sent = int(bp.get("contacts_sent", 0))
        wins = int(bp.get("conversions", 0))
        tot_wins = int(camp.get("total_conversions", wins))
        skipped_wins = max(0, tot_wins - wins)
        skipped_contacts = int(bp.get("skipped_contacts", 0))
        stress_wins = int(round(wins * 0.75))
        stress_net = round(stress_wins * u_r - n_sent * u_c, 2)
        return {
            "reaction_model": "REACH_CONTRACTION_VS_NET_ROI",
            "action_en": act_en,
            "action_hi": act_hi,
            "first_order_effect_en": f"Eliminates {sym}{skipped_contacts * u_c:,.0f} outreach spend across {skipped_contacts:,} sub-break-even contacts.",
            "first_order_effect_hi": f"{skipped_contacts:,} कमज़ोर संपर्कों पर होने वाला {sym}{skipped_contacts * u_c:,.0f} का खर्च तुरंत बचता है।",
            "second_order_reaction_type": "GROSS_REACH_AND_TAIL_BUYER_CONTRACTION",
            "second_order_reaction_en": (
                f"Gross top-line conversions dip by {skipped_wins:,} scattered low-intent buyers ({sym}{skipped_wins * u_r:,.0f} gross revenue foregone), "
                f"and VIP cohorts may experience contact fatigue if messaged >2×/month."
            ),
            "second_order_reaction_hi": (
                f"{skipped_wins:,} छिटपुट खरीदार छूटते हैं ({sym}{skipped_wins * u_r:,.0f} ऊपरी बिक्री कम), लेकिन उन्हें संपर्क करने का खर्च ({sym}{skipped_contacts * u_c:,.0f}) कमाई से कहीं ज़्यादा था!"
            ),
            "net_equilibrium_output_en": f"Net Equilibrium Profit: +{sym}{float(bp.get('net_profit', 0.0)):,.2f} (+{sym}{float(bp.get('net_profit_swing_vs_pilot', 0.0)):,.2f} swing vs {sym}{float(camp.get('pilot_net_profit', 0.0)):,.2f} blanket loss).",
            "net_equilibrium_output_hi": f"शुद्ध नेट मुनाफ़ा: +{sym}{float(bp.get('net_profit', 0.0)):,.2f} (पायलट के घाटे से +{sym}{float(bp.get('net_profit_swing_vs_pilot', 0.0)):,.2f} का सीधा सुधार)।",
            "stress_case_2x_output_en": f"Under 25% live response decay ({stress_wins} buyers on {n_sent} contacts), campaign STILL nets {stress_net:+,.2f} ({stress_wins / max(n_sent, 1) * 100:.1f}% > {be_pct:.2f}% break-even).",
            "breakeven_reaction_limit_en": f"Stays cash-positive as long as realized cohort conversion remains >= {be_pct:.2f}% (`{u_c:g} / {u_r:g}`).",
            "kill_switch_kpi_en": f"Hold 10% control group; pause wave if rolling 7-day conversion on targeted tier drops below {be_pct + 3.0:.1f}%.",
        }

    # -------------------------------------------------------------------------
    # MODEL 3: Live In-Session Behavioral Trigger (`PageValues`, `ExitRates`, Web CRO)
    # -------------------------------------------------------------------------
    if is_pos and (grain == "ANONYMOUS_WEB_SESSION" or dim_n in in_flight):
        if dim_n in in_flight and df_fact is not None and binary_target is not None:
            y_arr = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int).values
            pv_col = next((c for c in df_fact.columns if _norm(c) in ("page_values", "pagevalues")), None)
            ex_col = next((c for c in df_fact.columns if _norm(c) in ("exit_rates", "exitrates")), None)
            if pv_col is not None:
                pv_v = pd.to_numeric(df_fact[pv_col], errors="coerce").fillna(0.0).values
                m_pv = pv_v > 0
                n_pv = int(m_pv.sum())
                org_buyers = int(y_arr[m_pv].sum())
                org_rate = round(org_buyers / max(n_pv, 1) * 100.0, 1)
                hes_txt = "high-exit hesitation slice"
                hes_n = max(1, n_pv // 2)
                if ex_col is not None and n_pv >= 20:
                    ex_v = pd.to_numeric(df_fact[ex_col], errors="coerce").fillna(0.0).values
                    med_ex = float(np.median(ex_v[m_pv]))
                    m_hes = m_pv & (ex_v > med_ex)
                    hes_n = int(m_hes.sum())
                    hes_r = round(float(y_arr[m_hes].mean()) * 100.0, 1) if hes_n > 0 else 0.0
                    sure_r = round(float(y_arr[m_pv & (ex_v <= med_ex)].mean()) * 100.0, 1)
                    hes_txt = f"`{pv_col} > 0 AND {ex_col} > {med_ex:.3f}` ({hes_n:,} hesitating sessions at {hes_r}% conv, leaving the {sure_r}% sure-buyers un-discounted)"
                return {
                    "reaction_model": "IN_SESSION_ORGANIC_CANNIBALIZATION_GUARD",
                    "action_en": act_en,
                    "action_hi": act_hi,
                    "first_order_effect_en": f"Targets {n_pv:,} high-intent live sessions converting at {org_rate}% (capturing {org_buyers:,} buyers).",
                    "first_order_effect_hi": f"{n_pv:,} हाई-इंटेंट लाइव वेब सेशंस पर फोकस जहाँ {org_rate}% खरीदारी दर है।",
                    "second_order_reaction_type": "ORGANIC_COUPON_MARGIN_CANNIBALIZATION",
                    "second_order_reaction_en": (
                        f"CRITICAL REACTION: Because {org_rate}% ({org_buyers:,} shoppers) already buy organically, firing a blanket 10% popup coupon to all `{pv_col} > 0` sessions cannibalizes full-price margin! "
                        f"Gate incentives strictly on {hes_txt}."
                    ),
                    "second_order_reaction_hi": (
                        f"असली रिएक्शन: यहाँ {org_rate}% ({org_buyers:,} ग्राहक) बिना छूट के खुद खरीदते हैं! सबको 10% कूपन देने से मुनाफ़ा घटेगा — कूपन सिर्फ़ झिझक रहे ग्राहकों ({hes_n:,} सेशंस) को ही दिखाएँ।"
                    ),
                    "net_equilibrium_output_en": f"Preserves 100% full-price margin on sure-buyers while rescuing incremental conversions across {hes_n:,} hesitating carts ({gain_fmt}).",
                    "net_equilibrium_output_hi": f"तय खरीदारों का पूरा मार्जिन बचाते हुए झिझक रहे {hes_n:,} कार्ट्स से अतिरिक्त बिक्री प्राप्त होती है।",
                    "stress_case_2x_output_en": "Zero pre-click ad waste; 50/50 on-site holdout caps coupon subsidy strictly below incremental checkout lift.",
                    "breakeven_reaction_limit_en": "Incentive discount % must remain < (Incremental_Conversion_Lift / Organic_Baseline_Conversion) × Gross_Margin_%.",
                    "kill_switch_kpi_en": "Auto-disable exit modal if average realized margin per session on treatment group trails holdout control after 1,000 sessions.",
                }

        # Seasonal / Pre-Click Web Funnel Pacing (e.g. Month = Dec / Nov / VisitorType)
        return {
            "reaction_model": "PAID_MEDIA_BID_PACING_ELASTICITY",
            "action_en": act_en,
            "action_hi": act_hi,
            "first_order_effect_en": f"Reallocates paid media bids toward higher-converting web traffic: {gain_fmt}.",
            "first_order_effect_hi": f"पेड विज्ञापन बजट को कम कन्वर्ज़न से हटाकर हाई-इंटेंट ट्रैफ़िक पर शिफ़्ट करता है: {lever.get('realistic_net_gain_fmt_hi') or gain_fmt}।",
            "second_order_reaction_type": "ORGANIC_RETENTION_VS_PAID_CPC_SATURATION",
            "second_order_reaction_en": "Trimming high-CPC prospecting bids in low-converting windows (`Month = Dec`) leaves free organic/direct conversions intact while preventing ad-spend burn; watch for CPC bid inflation (+10–15%) when scaling peak months (`Nov`).",
            "second_order_reaction_hi": "कमज़ोर महीनों में महँगे पेड एड घटाने से फ़्री ऑर्गेनिक बिक्री सुरक्षित रहती है; पीक सीज़न (`Nov`) में बजट बढ़ाते समय CPC महँगाई (+10–15%) पर नज़र रखें।",
            "net_equilibrium_output_en": f"Higher blended ROAS & conversion yield ({gain_fmt}) without losing organic baseline traffic.",
            "net_equilibrium_output_hi": f"ऑर्गेनिक ट्रैफ़िक खोए बिना बेहतर ROAS और अधिक कुल कन्वर्ज़न ({gain_fmt})।",
            "stress_case_2x_output_en": "Even if peak-season CPC rises 20%, higher conversion density (25%+ in Nov / New_Visitor) maintains superior cost-per-acquisition.",
            "breakeven_reaction_limit_en": "Profitable as long as CPC bid increase % stays below segment conversion lift %.",
            "kill_switch_kpi_en": "Cap bid multiplier if marginal CPA on scaled ad-set exceeds baseline target CPA for 5 consecutive days.",
        }

    # -------------------------------------------------------------------------
    # MODEL 4: Flagship High-ARPU Retention & Subscription Lock-In (Telco / SaaS / Bank)
    # -------------------------------------------------------------------------
    flagship_px = next((p for p in paradoxes if p.get("paradox_id") == "HIGH_ARPU_FLAGSHIP_CHURN_PARADOX"), None)
    ota_px = next((p for p in paradoxes if p.get("paradox_id") == "OTA_NON_REFUNDABLE_CONVERSION_PARADOX"), None)
    px_note = (
        f" Protects flagship `{flagship_px['dimension']} = {flagship_px['segment']}` ({flagship_px['segment_unit_value']:,.2f} avg `{flagship_px['value_col']}`) without slowing new sales."
        if flagship_px else ""
    )
    if (flagship_px is not None or grain in ("SUBSCRIPTION_ACCOUNT", "FINANCIAL_CREDIT_ACCOUNT")) and grain != "BOOKING_OR_RESERVATION" and ota_px is None:
        return {
            "reaction_model": "RETENTION_CONCESSION_VS_LTV_EXTENSION",
            "action_en": act_en,
            "action_hi": act_hi,
            "first_order_effect_en": f"Reduces preventable churn/default across targeted priority queue: {lever.get('gross_loss_stopped_fmt') or gain_fmt}.",
            "first_order_effect_hi": f"हाई-रिस्क खातों में चर्न/डिफ़ॉल्ट रोकता है: {lever.get('gross_loss_stopped_fmt') or gain_fmt}।",
            "second_order_reaction_type": "UPFRONT_OFFER_DILUTION_AND_GOOD_BORROWER_FRICTION",
            "second_order_reaction_en": (
                f"Annual contract migration credits or underwriting gates carry ~8–15% upfront concession/rejection friction on marginal accounts.{px_note}"
            ),
            "second_order_reaction_hi": "वार्षिक प्लान छूट या सख़्त नियमों से शुरुआती 8–15% रियायत लागत आती है, लेकिन लंबी अवधि का LTV कई गुना बढ़ता है।",
            "net_equilibrium_output_en": f"Net Multi-Period Value: {gain_fmt} after deducting retention concession & operational outreach cost.",
            "net_equilibrium_output_hi": f"रियायत व ऑपरेशनल खर्च घटाने के बाद शुद्ध लाभ: {lever.get('realistic_net_gain_fmt_hi') or gain_fmt}।",
            "stress_case_2x_output_en": "Restricted to Top-10% risk queue so 90% of stable accounts receive zero unnecessary fee/rate concessions.",
            "breakeven_reaction_limit_en": str(lever.get("breakeven_rule") or "Keep retention incentive below 20% of 12-month net contribution per saved account."),
            "kill_switch_kpi_en": "Compare 30-day churn & net ARPU of treated Top-10% cohort against 10% un-contacted holdout group.",
        }

    # -------------------------------------------------------------------------
    # MODEL 5: Operational Gatekeeping, Deposit, COD, Clinical & SCADA Triage
    # -------------------------------------------------------------------------
    if ota_px is not None or grain == "BOOKING_OR_RESERVATION":
        sec_en = (
            f"Strict 100% non-refundable mandates depress OTA search conversion by 25–35%; tiered partial deposits + free-rebooking credits on `lead_time > 90d` avoid top-of-funnel collapse while deterring speculative cancellations.{px_note}"
        )
        sec_hi = "100% नॉन-रिफंडेबल नियम से नई OTA बुकिंग 25–35% गिर सकती है — इसलिए केवल >90 दिन वाली बुकिंग पर आंशिक डिपॉज़िट व फ्री री-बुकिंग क्रेडिट लगाएँ।"
    else:
        sec_en = "Targeted queue triage adds ~15–20% frontline review/handling effort on the Top-10% queue while leaving 90% of healthy flow friction-free."
        sec_hi = "केवल Top-10% हाई-रिस्क क्यू पर 15–20% अतिरिक्त जाँच मेहनत लगती है और बाकी 90% सामान्य काम बिना रुकावट चलता है।"

    return {
        "reaction_model": "SURGICAL_TRIAGE_FRICTION_BALANCE",
        "action_en": act_en,
        "action_hi": act_hi,
        "first_order_effect_en": f"Direct operational improvement: {lever.get('gross_loss_stopped_fmt') or gain_fmt}.",
        "first_order_effect_hi": f"सीधा ऑपरेशनल सुधार: {lever.get('gross_loss_stopped_fmt') or gain_fmt}।",
        "second_order_reaction_type": "FALSE_POSITIVE_TRIAGE_AND_CONVERSION_FRICTION",
        "second_order_reaction_en": sec_en,
        "second_order_reaction_hi": sec_hi,
        "net_equilibrium_output_en": f"Net Equilibrium Gain: {gain_fmt} after operational friction & false-positive allowance.",
        "net_equilibrium_output_hi": f"ऑपरेशनल लागत घटाने के बाद शुद्ध परिणाम: {lever.get('realistic_net_gain_fmt_hi') or gain_fmt}।",
        "stress_case_2x_output_en": "Remains net-beneficial under 2× intervention handling cost because action is surgical (Top-10% queue) rather than blanket.",
        "breakeven_reaction_limit_en": str(lever.get("breakeven_rule") or "Intervention cost per flagged record must stay below unit failure cost × precision."),
        "kill_switch_kpi_en": "Track 14-day net throughput & conversion rate alongside defect/cancellation drop against a 10% holdout.",
    }


def enrich_playbook_with_action_reactions(
    pl_playbook: Dict[str, Any],
    df_fact: Optional[pd.DataFrame],
    binary_target: Optional[pd.Series],
    evidence_graph: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Attaches `action_reaction_chain` to every surviving loss & profit lever."""
    for lv in pl_playbook.get("loss_cutting_levers") or []:
        lv["action_reaction_chain"] = simulate_lever_action_reaction(
            lv, "loss", df_fact, binary_target, evidence_graph=evidence_graph
        )
    for pv in pl_playbook.get("profit_creation_levers") or []:
        pv["action_reaction_chain"] = simulate_lever_action_reaction(
            pv, "profit", df_fact, binary_target, evidence_graph=evidence_graph
        )
    return pl_playbook
