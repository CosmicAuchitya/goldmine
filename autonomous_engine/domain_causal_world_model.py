"""
=============================================================================
DATAX-RAY V15.0 — 16-INDUSTRY DOMAIN CAUSAL WORLD-MODEL
=============================================================================
Teaches the autonomous brain what a 15-year domain veteran knows BEFORE
formulating recommendations:
  1. Row Entity Grain & Channel Reality (`ANONYMOUS_WEB_SESSION` vs
     `KNOWN_CRM_CUSTOMER` vs `TRANSACTION_ORDER_LINE` vs `BOOKING` etc.) —
     prevents impossible actions like "outbound phone queues" on anonymous
     browser sessions!
  2. 4-Stage Column Causal Timeline (`STAGE_0_IMMUTABLE_CONTEXT`,
     `STAGE_1_PRE_DECISION_UPSTREAM`, `STAGE_2_IN_FLIGHT_BEHAVIORAL`,
     `STAGE_3_POST_OUTCOME_LEAKAGE`) — separates pre-click acquisition levers
     from live in-session triggers (`PageValues`, `ExitRates`)!
  3. Empirical Domain Paradox Detector — catches High-ARPU Flagship Churn
     (`Fiber optic`), Organic Promo Cannibalization (`PageValues > 0`),
     Window-Shopping Returning Visitor Paradox, and Deposit vs OTA Conversion
     trade-offs directly from physical data!
  4. 16-Vertical Industry Playbooks with Galat-vs-Sahi operational laws and
     second-order reaction elasticity priors.
=============================================================================
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd

try:
    from .business_operations_knowledge_graph import (
        BUSINESS_OPERATIONS_ENCYCLOPEDIA,
        evaluate_supply_chain_ripples,
        map_dataset_to_value_chain,
        resolve_business_operating_model,
        sample_value_tokens,
    )
except ImportError:
    from business_operations_knowledge_graph import (
        BUSINESS_OPERATIONS_ENCYCLOPEDIA,
        evaluate_supply_chain_ripples,
        map_dataset_to_value_chain,
        resolve_business_operating_model,
        sample_value_tokens,
    )


def _norm_col(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name or "").strip())
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _col_tokens(columns: Sequence[str]) -> Tuple[List[str], set]:
    norm_list = [_norm_col(c) for c in columns]
    toks = set()
    for nc in norm_list:
        toks.update(t for t in nc.split("_") if t)
    return norm_list, toks


def _has_word_signal(norm_cols: Sequence[str], toks: set, joined: str, signals: Sequence[str]) -> bool:
    """Word-boundary & CamelCase token matcher — blocks substring collisions like 'adr' in 'address'."""
    norm_set = set(norm_cols)
    j_pad = f" {joined} "
    for sig in signals:
        s = _norm_col(sig)
        if not s:
            continue
        if s in norm_set:
            return True
        if "_" in s:
            if re.search(rf"(?:^|[_\s]){re.escape(s)}(?:$|[_\s])", j_pad):
                return True
        elif len(s) >= 3 and s in toks:
            return True
    return False


# =============================================================================
# 16-VERTICAL INDUSTRY PLAYBOOKS (Unit Economics, Galat vs Sahi, Elasticities)
# =============================================================================
DOMAIN_PLAYBOOK_CATALOG: Dict[str, Dict[str, Any]] = {
    "web_cro_funnel": {
        "domain_id": "web_cro_funnel",
        "title_en": "Web & App Conversion Funnel (Digital CRO)",
        "title_hi": "वेबसाइट व ऐप कन्वर्ज़न फ़नल (Digital CRO)",
        "unit_economics_law": "Net Promo Lift = (Incremental Buyers × Margin) - (Organic Sure-Buyers × Coupon Subsidy) - Ad Spend",
        "galat_traps": [
            "Using mid-session `PageValues` for pre-click Meta/Google ad targeting (it only exists after product/cart engagement).",
            "Giving blanket 10–15% coupons to 100% of `PageValues > 0` visitors (subsidizes the ~55% who already buy organically!).",
            "Recommending manual outbound phone calls or CRM queues on anonymous browser sessions.",
        ],
        "sahi_moves": [
            "Split strategy into Track A (Pre-Click Acquisition: `Month=Nov` budget surge, `New_Visitor` landing speed) and Track B (Live In-Session Trigger: fire exit-intent rescue ONLY when `PageValues > 0` AND `ExitRates` rises).",
            "Convert undecided `Returning_Visitor` comparison-shoppers via cart persistence, social proof, and back-in-stock nudges.",
        ],
        "default_elasticity": {"price_walkaway": 0.22, "organic_cannibalization_share": 0.56},
    },
    "crm_growth_marketing": {
        "domain_id": "crm_growth_marketing",
        "title_en": "CRM Direct Marketing & Propensity Targeting",
        "title_hi": "CRM डायरेक्ट मार्केटिंग व प्रॉपेंसिटी टारगेटिंग",
        "unit_economics_law": "Break-Even Conversion p* = Cost_Per_Contact (C) / Revenue_Per_Conversion (R); Profit = N × (p × R - C)",
        "galat_traps": [
            "Blasting 100% of database when baseline conversion is below C/R break-even.",
            "Treating customer personal `Income` as company revenue or financial loss.",
            "Over-messaging past VIP responders (`AcceptedCmp5=1`) >2×/month without offer rotation (causes opt-out fatigue).",
        ],
        "sahi_moves": [
            "Enforce strict out-of-fold propensity cutoff `p >= C/R` for paid catalog/call outreach; shift sub-break-even cohorts to zero-cost automated email.",
            "Clean demographic/income data anomalies (`Year_Birth < 1920`, extreme income spikes) before scoring.",
        ],
        "default_elasticity": {"reach_contraction_tradeoff": 0.75, "vip_fatigue_decay": 0.18},
    },
    "d2c_marketplace": {
        "domain_id": "d2c_marketplace",
        "title_en": "D2C & Marketplace E-Commerce Fulfillment",
        "title_hi": "D2C व मार्केटप्लेस ई-कॉमर्स ऑपरेशंस",
        "unit_economics_law": "CM3 = Gross Margin - Forward Shipping - (RTO_Rate × Reverse_Shipping) - Discount_Burn - Payment_Gateway_Fee",
        "galat_traps": [
            "Disabling COD across 100% of Tier-2/3 pin codes overnight (wipes out 25–40% of legitimate gross order volume).",
            "Judging promotions by Gross GMV instead of net realized delivered margin after RTO.",
        ],
        "sahi_moves": [
            "Gate COD strictly on high-risk courier × pin-code × repeat-RTO cohorts; offer ₹25–₹50 UPI/Prepaid instant checkout incentive.",
            "Cap toxic discount slabs (>20%) where unit margin turns negative.",
        ],
        "default_elasticity": {"cod_block_volume_drop": 0.28, "discount_cap_walkaway": 0.20},
    },
    "retail_pos_inventory": {
        "domain_id": "retail_pos_inventory",
        "title_en": "Retail POS, Supermarket & SKU Profitability",
        "title_hi": "रिटेल POS, सुपरमार्केट व SKU मुनाफ़ा",
        "unit_economics_law": "Net Store Profit = Sum(Unit_Margin × Qty) - Markdown_Giveaway - Return_Credit_Notes",
        "galat_traps": [
            "Running 30–50% markdowns on structural loss-makers (Furniture/Binders/Tables) hoping volume will fix negative unit margin.",
            "Delisting loss-leader traffic builders without checking multi-item basket attachment.",
        ],
        "sahi_moves": [
            "Enforce hard discount ceiling (`<= 20%`) on negative-margin sub-categories; require profitable bundle attachment for deeper promos.",
        ],
        "default_elasticity": {"discount_cap_walkaway": 0.22, "reprice_walkaway": 0.15},
    },
    "telecom_subscriptions": {
        "domain_id": "telecom_subscriptions",
        "title_en": "Telecom & Consumer Subscription Retention",
        "title_hi": "टेलीकॉम व सब्सक्रिप्शन ग्राहक रिटेंशन",
        "unit_economics_law": "Retained LTV = Saved_Subscribers × Monthly_ARPU × Gross_Margin_% × Expected_Months_Extended - Retention_Offer_Cost",
        "galat_traps": [
            "Seeing `Fiber optic` churn higher than `DSL` and recommending 'stop selling Fiber optic' (destroys your highest-ARPU flagship tier!).",
            "Offering blanket bill discounts to stable 1-year / 2-year contract customers.",
        ],
        "sahi_moves": [
            "Diagnose high-ARPU `Fiber optic` + `Month-to-month` churn in Months 1–6 as onboarding/router/price-shock friction — deploy proactive technical QoS check + annual contract migration incentive.",
            "Move `Electronic check` payers to auto-pay credit/bank debit to cut involuntary & friction churn.",
        ],
        "default_elasticity": {"annual_lockin_adoption": 0.30, "retention_credit_cost_ratio": 0.15},
    },
    "b2b_saas_devtools": {
        "domain_id": "b2b_saas_devtools",
        "title_en": "B2B SaaS, Cloud & Subscription Platforms",
        "title_hi": "B2B SaaS व क्लाउड सब्सक्रिप्शन",
        "unit_economics_law": "Net Dollar Retention (NDR) = (Starting_ARR + Expansion - Contraction - Churn) / Starting_ARR",
        "galat_traps": ["Treating involuntary credit-card expiry churn the same as product-dissatisfaction churn."],
        "sahi_moves": ["Deploy dunning retry automation for payment failures and CSM 60-day pre-renewal playbooks on low-usage seats."],
        "default_elasticity": {"annual_discount_arpu_drag": 0.12},
    },
    "b2b_wholesale_udhaar": {
        "domain_id": "b2b_wholesale_udhaar",
        "title_en": "B2B Wholesale, Invoicing & Credit (Udhaar/DSO)",
        "title_hi": "B2B थोक व्यापार व बकाया उधारी (DSO)",
        "unit_economics_law": "Working Capital Cost = Overdue_Receivables × (Days_Overdue / 365) × Cost_of_Capital_%",
        "galat_traps": ["Freezing shipments to loyal high-volume dealers over minor 7-day GST/goods-dispute delays before reconciliation."],
        "sahi_moves": ["Enforce automated credit-hold milestones at >45/60 DPD + 1.5% early-payment cash discount (`2/10 Net 30`)."],
        "default_elasticity": {"credit_tightening_volume_dip": 0.14},
    },
    "fintech_credit_lending": {
        "domain_id": "fintech_credit_lending",
        "title_en": "Banking, Retail Credit & Underwriting Risk",
        "title_hi": "बैंकिंग, लोन अंडरराइटिंग व क्रेडिट रिस्क",
        "unit_economics_law": "Net Credit Portfolio Yield = Performing_Interest_NIM - (EAD × PD × LGD) - Origination_Cost",
        "galat_traps": [
            "Using customer `EstimatedSalary` or `Income` as bank P&L loss.",
            "Setting ultra-strict credit cutoffs that reject 60% of profitable performing borrowers to avoid 5% defaults.",
            "Using `Age`, `Gender`, or `Geography` for discriminatory credit denial.",
        ],
        "sahi_moves": [
            "Apply risk-based pricing and DTI/income-verified loan caps on the highest default decile while preserving performing loan volume.",
        ],
        "default_elasticity": {"underwriting_cutoff_good_loan_loss": 0.20},
    },
    "insurance_actuarial": {
        "domain_id": "insurance_actuarial",
        "title_en": "Insurance Underwriting, Actuarial & Claims",
        "title_hi": "इंश्योरेंस अंडरराइटिंग व क्लेम रिस्क",
        "unit_economics_law": "Combined Ratio = (Incurred_Claims + Adjustment_Expenses + Underwriting_Cost) / Earned_Premium",
        "galat_traps": ["Cherry-picking noisy regional splits when omnibus p >= 0.05."],
        "sahi_moves": ["Align risk-tier deductibles, telematics/wellness incentives, and fraud SIU audit strictly to statistically verified risk cohorts."],
        "default_elasticity": {"premium_hike_lapse_rate": 0.16},
    },
    "hotel_airline_rev_mgmt": {
        "domain_id": "hotel_airline_rev_mgmt",
        "title_en": "Hotels, Hospitality & Airline Revenue Management",
        "title_hi": "होटल बुकिंग व रेवेन्यू मैनेजमेंट",
        "unit_economics_law": "Realized RevPAR = Occupancy × ADR × (1 - Net_Unresold_Cancellation_Rate) - OTA_Commission",
        "galat_traps": [
            "Forcing 100% strict Non-Refundable deposits across all OTA bookings (tanks OTA search ranking and top-of-funnel conversion by 25–40%!).",
            "Using post-event `reservation_status` as a predictor.",
        ],
        "sahi_moves": [
            "Apply tiered deposit / card-guarantee + 14-day free-rebooking credit strictly on high-risk `lead_time > 90d` OTA/group segments, paired with calibrated dynamic overbooking buffers.",
        ],
        "default_elasticity": {"deposit_gate_booking_dropoff": 0.24, "rebooking_salvage_rate": 0.35},
    },
    "qsr_cloud_kitchen": {
        "domain_id": "qsr_cloud_kitchen",
        "title_en": "Restaurants, QSR & Cloud Kitchen Operations",
        "title_hi": "रेस्टोरेंट, कैफ़े व क्लाउड किचन",
        "unit_economics_law": "Outlet Contribution = Net_Bill - Raw_Food_Cost - Packaging - Aggregator_Commission",
        "galat_traps": ["Cutting kitchen prep staff during Friday/weekend dinner peaks (causes prep-time spikes and rating collapse)."],
        "sahi_moves": ["Pre-stage peak-shift prep inventory and streamline top-selling combo SKUs during high-volume dining windows."],
        "default_elasticity": {"menu_reprice_elasticity": 0.12},
    },
    "logistics_3pl_fleet": {
        "domain_id": "logistics_3pl_fleet",
        "title_en": "Supply Chain, 3PL, Aviation & Fleet Logistics",
        "title_hi": "सप्लाई चेन, फ़्लीट व एविएशन लॉजिस्टिक्स",
        "unit_economics_law": "Net Route Margin = Freight_Revenue - Fuel_&_Driver_Cost - SLA_Delay_Penalties - Deadhead_Miles",
        "galat_traps": ["Using `arr_delay` to predict `dep_delay` or treating flight/route IDs as dollar amounts."],
        "sahi_moves": ["Insert turnaround buffer padding before late-afternoon cascading delay waves (`hour >= 17`) and rebalance hub carrier allocation."],
        "default_elasticity": {"carrier_switch_cost_premium": 0.09},
    },
    "manufacturing_scada": {
        "domain_id": "manufacturing_scada",
        "title_en": "Industrial Manufacturing, SCADA & Quality Control",
        "title_hi": "मैन्युफैक्चरिंग, प्लांट व क्वालिटी कंट्रोल",
        "unit_economics_law": "Net Yield Gain = (Unplanned_Downtime_Stopped × Cost_Per_Failure) - Preventive_Tool_Swap_Cost - False_Scrap_Loss",
        "galat_traps": ["Using post-failure sub-flags (`HDF`, `OSF`, `PWF`) as upstream predictors or inventing fake currency on sensor telemetry."],
        "sahi_moves": ["Trigger predictive tool replacement / RPM derating when `Torque × Tool_wear` enters the compound overstrain zone."],
        "default_elasticity": {"preventive_swap_overhead": 0.12},
    },
    "healthcare_clinical": {
        "domain_id": "healthcare_clinical",
        "title_en": "Healthcare Clinical Triage & Patient Outcomes",
        "title_hi": "हेल्थकेयर व क्लीनिकल मरीज़ स्क्रीनिंग",
        "unit_economics_law": "Clinical Utility prioritizes Sensitivity (minimizing false-negative missed mortality/complications) over screening cost",
        "galat_traps": ["Fabricating dollar profit on non-monetary patient records or denying care to high-risk elderly cohorts."],
        "sahi_moves": ["Deploy early biomarker/ICU step-down screening protocols when `ejection_fraction`, `glucose`, or `creatinine` crosses clinical red-lines."],
        "default_elasticity": {"extra_screening_load": 0.18},
    },
    "hr_workforce_attrition": {
        "domain_id": "hr_workforce_attrition",
        "title_en": "HR Workforce Retention & People Operations",
        "title_hi": "HR कर्मचारी रिटेंशन व वर्कफ़ोर्स प्रबंधन",
        "unit_economics_law": "Net Turnover Saving = Retained_Staff × Replacement_Cost (0.5×–0.75× Annual_Pay) - Overtime/Comp_Adjustment",
        "galat_traps": ["Recommending 'fire/stop hiring Sales Reps or single employees' instead of fixing burnout & incentive structure."],
        "sahi_moves": ["Rebalance mandatory `OverTime` load, recalibrate entry-band Sales Rep quota/commission ramps, and establish 6-month stay check-ins."],
        "default_elasticity": {"comp_adjustment_cost_share": 0.20},
    },
    "realestate_edtech": {
        "domain_id": "realestate_edtech",
        "title_en": "Real Estate Valuation & EdTech Cohort Operations",
        "title_hi": "रियल एस्टेट वैल्यूएशन व एडटेक ऑपरेशंस",
        "unit_economics_law": "Net Realized Yield = Gross_Valuation_or_Fee - Vacancy_or_Refund_Drag - Carrying_Cost",
        "galat_traps": ["Treating `latitude`/`longitude` coordinates as controllable operational levers."],
        "sahi_moves": ["Price distress risk into inland/corridor underwriting caps (PropTech) or gate Week-1 onboarding mentor check-ins (EdTech)."],
        "default_elasticity": {"appraisal_haircut_safety": 0.15},
    },
}

GENERAL_OPERATIONS_FALLBACK_PLAYBOOK: Dict[str, Any] = {
    "domain_id": "general_enterprise_operations",
    "title_en": "General Enterprise & Empirical Decision Operations",
    "title_hi": "सामान्य एंटरप्राइज व डेटा-आधारित संचालन",
    "unit_economics_law": "Net Decision Gain = Verified_Incremental_Outcome_Improvement - Intervention_Cost - Extrapolation_Risk",
    "galat_traps": [
        "Forcing retail/inventory metaphors onto census, demographic, or unfamiliar tabular cohorts.",
        "Acting on correlated demographic proxies instead of controllable operational policies.",
    ],
    "sahi_moves": ["Validate any operational threshold or policy change with a 14-day controlled holdout pilot."],
    "default_elasticity": {"pilot_holdout_share": 0.20},
}


# =============================================================================
# ROW ENTITY GRAIN & CHANNEL REALITY CLASSIFIER
# =============================================================================
def classify_entity_grain_and_channels(
    df: pd.DataFrame,
    target_col: Optional[str] = None,
) -> Dict[str, Any]:
    cols = list(df.columns) if isinstance(df, pd.DataFrame) else []
    norm_cols, toks = _col_tokens(cols)
    joined = " ".join(norm_cols)
    val_toks = sample_value_tokens(df) if isinstance(df, pd.DataFrame) else set()

    has_web_session_telemetry = sum(
        1 for k in ("bounce_rates", "bouncerates", "exit_rates", "exitrates", "page_values", "pagevalues", "product_related", "visitor_type", "browser")
        if k in norm_cols or k in toks
    ) >= 3
    has_ad_funnel_telemetry = (
        ("ad_position" in norm_cols or "ad_click" in joined or "browsing_history" in norm_cols)
        and ("click" in toks or "ctr" in toks or "impression" in toks or "device_type" in norm_cols)
    )
    has_crm_identity = any(
        k in norm_cols or k in toks
        for k in ("customer_id", "customerid", "client_id", "phone", "email", "accepted_cmp1", "acceptedcmp1", "z_costcontact", "z_cost_contact")
    )
    telco_val_hits = sum(
        1 for vs in ("month_to_month", "one_year", "two_year", "fiber_optic", "electronic_check", "mailed_check", "no_internet_service", "no_phone_service")
        if vs in val_toks
    )
    hr_val_hits = sum(
        1 for vs in ("travel_rarely", "travel_frequently", "research_development", "human_resources", "sales_executive", "laboratory_technician", "healthcare_representative", "manufacturing_director", "life_sciences")
        if vs in val_toks
    )
    retail_val_hits = sum(
        1 for vs in ("standard_class", "second_class", "first_class", "office_supplies", "furniture", "home_office")
        if vs in val_toks
    )

    clinical_val_hits = sum(
        1 for vs in ("malignant", "benign", "hospital", "physician", "health_professional", "lay_user_patient", "inpatient", "outpatient")
        if vs in val_toks
    )
    dairy_val_hits = sum(
        1 for vs in ("paneer", "buttermilk", "curd", "ghee", "lassi", "tetra_pack", "polythene_packet", "amul", "mother_dairy", "dodla_dairy")
        if vs in val_toks
    )

    if (has_web_session_telemetry or has_ad_funnel_telemetry) and not has_crm_identity:
        grain = "ANONYMOUS_WEB_SESSION"
        playbook_id = "web_cro_funnel"
        entity_en, entity_hi = "anonymous web sessions", "वेबसाइट विज़िटर सेशंस"
        allowed = ["on_site_ux_flow", "live_exit_intent_modal", "cart_checkout_rescue", "paid_media_bid_pacing", "landing_page_cro"]
        forbidden = ["manual_outbound_calls", "crm_phone_queue", "sms_whatsapp_blast", "account_manager_visit"]
        guard_en = "Rows are anonymous browser sessions (no phone/CRM ID) — use on-site UX triggers and paid-media bid pacing, NEVER manual outbound call queues."
        guard_hi = "यह डेटा अनाम वेबसाइट सेशंस का है (फ़ोन/CRM आईडी नहीं है) — यहाँ मैनुअल कॉल क्यू नहीं, बल्कि लाइव वेबसाइट पॉपअप, चेकआउट सुधार और एड बजट पेसिंग लागू करें।"
    elif _has_word_signal(
        norm_cols, toks, joined,
        (
            "z_costcontact", "z_cost_contact", "accepted_cmp1", "accepted_cmp2", "accepted_cmp3",
            "accepted_cmp4", "accepted_cmp5", "acceptedcmp1", "acceptedcmp5",
            "mnt_wines", "mntwines", "num_web_purchases", "numwebpurchases", "poutcome",
        ),
    ):
        grain = "KNOWN_CRM_CUSTOMER"
        playbook_id = "crm_growth_marketing"
        entity_en, entity_hi = "CRM customer profiles", "CRM ग्राहक प्रोफ़ाइल"
        allowed = ["propensity_scored_outreach", "vip_bundle_offer", "automated_email_nurture", "contact_frequency_cap"]
        forbidden = ["anonymous_browser_pixel_only"]
        guard_en = "Rows are addressable CRM contacts — gate paid outreach strictly at or above unit-economic break-even conversion."
        guard_hi = "ये पहचाने गए CRM ग्राहक हैं — पेड कैंपेन सिर्फ़ ब्रेक-ईवन कन्वर्ज़न से ऊपर वाले ग्राहकों पर ही चलाएँ।"
    elif _has_word_signal(norm_cols, toks, joined, ("lead_time", "assigned_room_type", "reserved_room_type", "stays_in_weekend", "stays_in_weekend_nights", "is_canceled")) and _has_word_signal(norm_cols, toks, joined, ("hotel", "adr", "deposit_type", "room_type", "assigned_room_type")):
        grain = "BOOKING_OR_RESERVATION"
        playbook_id = "hotel_airline_rev_mgmt"
        entity_en, entity_hi = "reservations", "बुकिंग रिकॉर्ड्स"
        allowed = ["tiered_deposit_policy", "pre_arrival_reconfirmation", "dynamic_overbooking_buffer", "direct_channel_incentive"]
        forbidden = ["blanket_100pct_non_refundable_ota_ban"]
        guard_en = "Avoid 100% strict non-refundable mandates on OTAs (hurts search conversion); use tiered deposits + rebooking credits on long lead-times."
        guard_hi = "सभी OTA बुकिंग पर 100% नॉन-रिफंडेबल शर्त न थोपें (इससे नई बुकिंग गिरती है); केवल लंबे लीड-टाइम पर आंशिक डिपॉज़िट व री-बुकिंग विकल्प दें।"
    elif (
        _has_word_signal(norm_cols, toks, joined, ("internet_service", "internetservice", "monthly_charges", "monthlycharges", "tipo_contrato", "tipocontrato"))
        or ("tenure" in toks and "contract" in toks and "churn" in toks)
        or telco_val_hits >= 2
    ):
        grain = "SUBSCRIPTION_ACCOUNT"
        playbook_id = "telecom_subscriptions"
        entity_en, entity_hi = "subscriber accounts", "सब्सक्राइबर खाते"
        allowed = ["contract_term_migration_incentive", "technical_qos_onboarding_fix", "autopay_enrollment_nudge", "proactive_6mo_retention_care"]
        forbidden = ["kill_high_arpu_flagship_plan"]
        guard_en = "Never discontinue high-ARPU flagship tiers (like Fiber Optic) when churn spikes — fix service QoS and migrate month-to-month users to annual plans."
        guard_hi = "महँगे हाई-ARPU प्लान (जैसे Fiber Optic) में चर्न दिखने पर उसे बेचना बंद न करें — सर्विस क्वालिटी सुधारें और मंथली ग्राहकों को वार्षिक प्लान पर शिफ़्ट करें।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "attrition", "job_role", "jobrole", "years_at_company", "yearsatcompany",
                "over_time", "overtime", "empid", "emp_id", "employee_name",
                "dateofhire", "date_of_hire", "dateoftermination", "date_of_termination",
                "termd", "perfscoreid", "recruitment_source", "engagement_survey", "managername",
            ),
        )
        or hr_val_hits >= 2
    ):
        grain = "WORKFORCE_EMPLOYEE"
        playbook_id = "hr_workforce_attrition"
        entity_en, entity_hi = "employees", "कर्मचारी"
        allowed = ["overtime_load_rebalancing", "comp_band_calibration", "manager_stay_interview", "internal_role_progression"]
        forbidden = ["demographic_hiring_filter", "stop_hiring_core_sales_role"]
        guard_en = "Never freeze core revenue roles or filter demographics; fix overtime burnout, quota ramp, and early-tenure coaching."
        guard_hi = "मुख्य सेल्स रोल बंद न करें और उम्र/वैवाहिक स्थिति पर भेदभाव न करें — ओवरटाइम बोझ व शुरुआती ट्रेनिंग सुधारें।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "ejection_fraction", "serum_creatinine", "glucose", "insulin", "pregnancies", "stroke", "death_event",
                "radius_mean", "texture_mean", "perimeter_mean", "concavity_mean", "concave_points_mean", "biopsy", "malignant",
                "patient", "patient_age", "patient_sex", "patient_id", "hospital", "medical_condition", "medication",
                "doctor", "physician", "health_professional", "device_operator", "device_class", "implant_flag",
                "severe_patient_harm", "adverse_event_flag", "admission_type", "blood_type", "mdr_report_key",
            ),
        )
        or ("diagnosis" in toks and ("radius_worst" in toks or "area_mean" in toks or "tumor" in toks))
        or clinical_val_hits >= 2
    ):
        grain = "CLINICAL_PATIENT_RECORD"
        playbook_id = "healthcare_clinical"
        entity_en, entity_hi = "patient records", "मरीज़ रिकॉर्ड्स"
        allowed = ["early_clinical_screening_protocol", "biomarker_threshold_alert", "specialist_followup_pathway"]
        forbidden = ["commercial_discount_promo", "deny_high_risk_patient_admission"]
        guard_en = "Clinical records require high-sensitivity early screening protocols — zero commercial pricing/promo framing."
        guard_hi = "क्लीनिकल डेटा में समय पर मरीज़ स्क्रीनिंग और मेडिकल प्रोटोकॉल लागू करें — कोई कमर्शियल ऑफ़र भाषा नहीं।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "policy_number", "policy_id", "policy_deductable", "policy_annual_premium", "total_claim_amount",
                "bodily_injuries", "umbrella_limit", "fraud_reported", "is_claim", "sum_insured", "policy_tenure",
            ),
        )
    ):
        grain = "INSURANCE_POLICY_CLAIM"
        playbook_id = "insurance_actuarial"
        entity_en, entity_hi = "insurance policies & claims", "बीमा पॉलिसी व क्लेम"
        allowed = ["actuarial_pricing_tier", "siu_fraud_triage", "deductible_recalibration", "network_tariff_audit"]
        forbidden = ["blanket_renewal_price_shock", "demographic_redlining"]
        guard_en = "Price actuarial risk segments accurately and route anomalies to SIU triage without chasing statistically uniform regional noise."
        guard_hi = "सही रिस्क स्कोरिंग और संदिग्ध क्लेम जांच (SIU) करें — सभी ग्राहकों पर एक साथ प्रीमियम बढ़ाकर कम क्लेम वाले ग्राहक न भगाएँ।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "rotational_speed", "tool_wear", "machine_failure", "torque", "cylinders", "mpg", "carat", "clarity",
                "sweetness", "crunchiness", "juiciness", "ripeness", "acidity", "turbidity", "temprature",
                "vin", "drive_train", "fuel_type", "trans_type", "tire_size", "crash", "maketxt", "modeltxt",
                "veh_speed", "milk", "dairy", "number_of_cows", "farm_size",
            ),
        )
        or dairy_val_hits >= 2
    ):
        grain = "INDUSTRIAL_ASSET_OR_QUALITY_UNIT"
        playbook_id = "manufacturing_scada"
        entity_en, entity_hi = "production/engineering units", "मशीन / प्रोडक्शन यूनिट्स"
        allowed = ["predictive_maintenance_interlock", "operating_parameter_derating", "inline_qa_inspection_gate"]
        forbidden = ["customer_sms_campaign", "coupon_discounting"]
        guard_en = "Physical engineering telemetry — restrict levers strictly to SCADA maintenance interlocks, process tolerances, and QA gates."
        guard_hi = "यह मशीन/प्रोडक्शन टेलीमेट्री है — केवल मेंटेनेंस अलर्ट, ऑपरेटिंग सीमा और क्वालिटी चेक लागू करें।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "loan_amnt", "loan_amount", "loan_status", "gross_approval", "sba_guaranteed_approval",
                "initial_interest_rate", "revolver_status", "collateral_ind", "int_rate", "dti",
                "fico", "credit_score", "not_fully_paid", "chargeoff", "charged_off", "disbursement_gross",
            ),
        )
        or ("default" in toks and not _has_word_signal(norm_cols, toks, joined, ("machine_failure", "torque", "browser", "endpoint")))
        or ("exited" in toks and _has_word_signal(norm_cols, toks, joined, ("credit_score", "balance", "estimated_salary", "num_of_products", "numofproducts")))
    ):
        grain = "FINANCIAL_CREDIT_ACCOUNT"
        playbook_id = "fintech_credit_lending"
        entity_en, entity_hi = "credit/banking accounts", "बैंकिंग / लोन खाते"
        allowed = ["risk_based_pricing_tier", "dti_limit_guardrail", "early_delinquency_restructure", "relationship_retention_bundle"]
        forbidden = ["demographic_redlining", "treat_customer_salary_as_bank_cash_loss"]
        guard_en = "Balance credit loss prevention against lost NIM interest from over-rejecting performing borrowers; never redline demographics."
        guard_hi = "डिफ़ॉल्ट रोकते समय सही लोन ग्राहकों को रिजेक्ट होने से बचाएँ और किसी भी डेमोग्राफिक आधार पर भेदभाव न करें।"
    elif _has_word_signal(norm_cols, toks, joined, ("dep_delay", "arr_delay", "tailnum", "dropoff_borough", "pickup_borough", "origin_hub", "freight")):
        grain = "LOGISTICS_TRIP_OR_SHIPMENT"
        playbook_id = "logistics_3pl_fleet"
        entity_en, entity_hi = "trips/shipments", "ट्रिप / शिपमेंट"
        allowed = ["turnaround_buffer_padding", "carrier_hub_reallocation", "digital_payment_incentive"]
        forbidden = ["post_arrival_leakage_targeting"]
        guard_en = "Use upstream schedule/dispatch buffers and hub routing — never post-arrival delay flags."
        guard_hi = "डिस्पैच और शेड्यूल बफ़र सुधारें — यात्रा पूरी होने के बाद वाले कॉलम से भविष्यवाणी न करें।"
    elif bool(re.search(r"\b(?:rto|is_rto|courier|cod|is_cod|awb|reverse_shipping)\b", joined)):
        grain = "D2C_SHIPMENT_ORDER"
        playbook_id = "d2c_marketplace"
        entity_en, entity_hi = "orders", "ई-कॉमर्स ऑर्डर"
        allowed = ["surgical_cod_verification", "upi_prepaid_nudge", "courier_sla_rerouting", "coupon_cap"]
        forbidden = ["blanket_nationwide_cod_shutdown"]
        guard_en = "Use surgical COD verification + UPI nudges on high-RTO cohorts rather than blanket COD shutdowns."
        guard_hi = "पूरे देश में COD बंद करने के बजाय सिर्फ़ हाई-RTO पिनकोड/कूरियर पर वेरिफिकेशन व प्रीपेड छूट लगाएँ।"
    elif _has_word_signal(norm_cols, toks, joined, ("upc", "tpr_only", "base_price", "avg_weekly_baskets", "sales_area_size", "sales_area_size_num", "store_num", "store_id")) or ({"store", "item", "sales"} <= toks):
        grain = "RETAIL_SKU_STORE_WEEK"
        playbook_id = "retail_pos_inventory"
        entity_en, entity_hi = "SKU-store weeks", "SKU-स्टोर बिक्री रिकॉर्ड्स"
        allowed = ["feature_display_promo_pairing", "slow_mover_sku_rationalization", "tpr_margin_guardrail", "store_tier_planogram_localization"]
        forbidden = ["unfeatured_silent_price_cut_tpr", "d2c_whatsapp_otp_checkout"]
        guard_en = "Pair price promotions with circular feature + end-cap display instead of margin-eroding silent TPR cuts; localize planograms by store tier."
        guard_hi = "चुपचाप कीमत घटाने (TPR) के बजाय ऑफर को फीचर व एंड-कैप डिस्प्ले के साथ चलाएँ और स्टोर टियर के हिसाब से शेल्फ प्लानोग्राम सुधारें।"
    elif (
        _has_word_signal(
            norm_cols, toks, joined,
            (
                "sub_category", "subcategory", "profit", "discount", "quantity", "invoiceno", "unit_price",
                "net_item_earnings", "gross_bill_amt", "promo_rebate_pct", "shuddh_munafa", "kul_bikri", "chhoot_dar",
            ),
        )
        or retail_val_hits >= 2
    ):
        grain = "TRANSACTION_ORDER_LINE"
        playbook_id = "retail_pos_inventory"
        entity_en, entity_hi = "order lines", "बिल / ऑर्डर लाइन्स"
        allowed = ["hard_discount_ceiling", "minimum_order_bundle_gate", "loss_sku_repricing"]
        forbidden = ["blind_volume_discounting_below_cost"]
        guard_en = "Enforce hard discount ceilings and bundle gates where unit margin turns negative; factor in price-elasticity walk-away."
        guard_hi = "जहाँ ज़्यादा छूट से प्रति-ऑर्डर घाटा हो रहा है वहाँ हार्ड डिस्काउंट कैप लगाएँ और ग्राहक वॉक-अवे असर गिनें।"
    else:
        grain = "GENERAL_BUSINESS_RECORD"
        playbook_id = "general_enterprise_operations"
        entity_en, entity_hi = "records", "रिकॉर्ड्स"
        allowed = ["targeted_priority_queue", "process_sla_standardization", "controlled_ab_pilot"]
        forbidden = ["unverified_blanket_capex", "demographic_redlining"]
        guard_en = "Schema-agnostic table — validate any policy threshold or cohort split via a 14-day controlled holdout pilot before full rollout."
        guard_hi = "सामान्य डेटा तालिका — बिना पक्के प्रमाण के बड़े बदलाव न करें; पहले 14 दिन का कंट्रोल्ड होल्डआउट ट्रायल चलाएँ।"

    return {
        "entity_grain": grain,
        "playbook_id": playbook_id,
        "entity_label_en": entity_en,
        "entity_label_hi": entity_hi,
        "allowed_action_channels": allowed,
        "forbidden_action_channels": forbidden,
        "channel_guardrail_en": guard_en,
        "channel_guardrail_hi": guard_hi,
        "playbook": DOMAIN_PLAYBOOK_CATALOG.get(playbook_id, GENERAL_OPERATIONS_FALLBACK_PLAYBOOK),
    }


# =============================================================================
# 4-STAGE COLUMN CAUSAL TIMELINE CLASSIFIER
# =============================================================================
_STAGE_0_IMMUTABLE = {
    "month", "day", "dayofweek", "day_of_week", "weekend", "special_day", "specialday",
    "quarter", "year", "season", "holiday", "age", "year_birth", "birth_year",
    "gender", "sex", "marital_status", "race", "ethnicity", "pregnancies",
    "geography", "country", "state", "region", "ocean_proximity", "latitude", "longitude",
}

_STAGE_2_IN_SESSION = {
    "page_values", "pagevalues", "exit_rates", "exitrates", "bounce_rates", "bouncerates",
    "product_related_duration", "productrelated_duration", "administrative_duration",
    "informational_duration", "product_related", "productrelated", "cart_additions",
    "checkout_initiated", "session_duration", "time_on_site",
}

_STAGE_3_POST_OUTCOME = {
    "duration", "call_duration", "reservation_status", "reservation_status_date",
    "return_reason", "cancellation_reason", "rejection_reason", "chargeoff_date",
}


def classify_column_causal_timeline(
    df: pd.DataFrame,
    target_col: Optional[str] = None,
    entity_grain: str = "GENERAL_BUSINESS_RECORD",
) -> Dict[str, Dict[str, Any]]:
    """Classifies every feature column into STAGE_0 .. STAGE_3 relative to decision timing."""
    out: Dict[str, Dict[str, Any]] = {}
    t_norm = _norm_col(target_col or "")
    for c in df.columns:
        cn = _norm_col(c)
        if cn == t_norm or cn == "is_target_event":
            continue
        if cn in _STAGE_3_POST_OUTCOME or (cn == "arr_delay" and t_norm == "dep_delay"):
            out[str(c)] = {
                "stage": "STAGE_3_POST_OUTCOME_LEAKAGE",
                "action_scope": "BLOCK_FROM_PREDICTIVE_TARGETING",
                "note_en": f"`{c}` only becomes known AFTER the outcome occurs — blocked from targeting.",
            }
        elif cn in _STAGE_2_IN_SESSION:
            out[str(c)] = {
                "stage": "STAGE_2_IN_FLIGHT_BEHAVIORAL",
                "action_scope": "LIVE_IN_SESSION_TRIGGER_ONLY",
                "note_en": (
                    f"`{c}` materializes mid-session during live browsing/cart activity — "
                    f"valid for real-time on-site UX/exit-intent rescue, INVALID for pre-click paid ad targeting."
                ),
                "note_hi": f"`{c}` लाइव वेबसाइट ब्राउज़िंग के दौरान बनता है — इसे सिर्फ़ ऑन-साइट पॉपअप/कार्ट रेस्क्यू में लगाएँ, प्री-क्लिक विज्ञापन में नहीं।",
            }
        elif cn in _STAGE_0_IMMUTABLE:
            out[str(c)] = {
                "stage": "STAGE_0_IMMUTABLE_CONTEXT",
                "action_scope": "BUDGET_AND_CAPACITY_PACING_ONLY",
                "note_en": f"`{c}` is calendar/context/demographic — pace budget or staffing around it; you cannot 'convert' one calendar month or demographic into another.",
                "note_hi": f"`{c}` कैलेंडर/लोकेशन/डेमोग्राफिक संदर्भ है — इसके हिसाब से बजट व क्षमता शिफ़्ट करें, ग्राहक को बदलने की कोशिश न करें।",
            }
        else:
            out[str(c)] = {
                "stage": "STAGE_1_PRE_DECISION_UPSTREAM",
                "action_scope": "SAFE_FOR_UPSTREAM_TARGETING_AND_POLICY",
                "note_en": f"`{c}` is known upstream prior to outcome — safe for targeting, pricing, and policy rules.",
            }
    return out


# =============================================================================
# EMPIRICAL REAL-WORLD PARADOX DETECTOR
# =============================================================================
def detect_domain_paradoxes(
    df: pd.DataFrame,
    binary_target: pd.Series,
    target_polarity: str = "ADVERSE_FAILURE",
    cost_col: Optional[str] = None,
    entity_grain: str = "GENERAL_BUSINESS_RECORD",
) -> List[Dict[str, Any]]:
    """Scans physical dataset for classic domain traps where naive statistics gives dead-wrong business advice."""
    paradoxes: List[Dict[str, Any]] = []
    if df is None or df.empty or binary_target is None or len(binary_target) != len(df):
        return paradoxes

    y = pd.to_numeric(binary_target, errors="coerce").fillna(0).astype(int).values
    n_tot = len(df)
    base_rate = float(y.mean()) * 100.0
    is_pos = str(target_polarity or "").upper() == "POSITIVE_CONVERSION"

    # Locate unit revenue / charge column if present (e.g. MonthlyCharges, ADR, Sales, Fare)
    rev_col = None
    for c in df.columns:
        cn = _norm_col(c)
        if cn in ("monthly_charges", "monthlycharges", "adr", "avg_price_per_room", "sales", "fare", "premium", "bill_amount") and pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            rev_col = c
            break
    if rev_col is None and cost_col and cost_col in df.columns:
        ccn = _norm_col(cost_col)
        if ccn not in ("income", "estimated_salary", "estimatedsalary", "salary", "z_cost_contact", "z_revenue"):
            rev_col = cost_col

    # 1. Flagship High-ARPU Churn Paradox (e.g. Telco Fiber Optic: highest churn AND highest ARPU!)
    if not is_pos and rev_col is not None:
        rev_s = pd.to_numeric(df[rev_col], errors="coerce")
        overall_arpu = float(rev_s.mean()) if rev_s.notna().any() else 0.0
        if overall_arpu > 0:
            for c in df.columns:
                cn = _norm_col(c)
                if c == rev_col or cn in _STAGE_0_IMMUTABLE or cn in _STAGE_3_POST_OUTCOME:
                    continue
                if not (2 <= df[c].nunique(dropna=True) <= 8):
                    continue
                for seg, grp_idx in df.groupby(c, dropna=True).groups.items():
                    if len(grp_idx) < max(50, int(0.05 * n_tot)):
                        continue
                    mask = df.index.isin(grp_idx)
                    seg_rate = float(y[mask].mean()) * 100.0
                    rest_rate = float(y[~mask].mean()) * 100.0 if int((~mask).sum()) > 0 else base_rate
                    seg_arpu = float(rev_s[mask].mean())
                    rest_arpu = float(rev_s[~mask].mean()) if int((~mask).sum()) > 0 else overall_arpu
                    if seg_rate >= rest_rate * 1.35 and (seg_rate - rest_rate) >= 8.0 and seg_arpu >= rest_arpu * 1.25:
                        paradoxes.append({
                            "paradox_id": "HIGH_ARPU_FLAGSHIP_CHURN_PARADOX",
                            "dimension": str(c),
                            "segment": str(seg),
                            "adverse_rate_pct": round(seg_rate, 2),
                            "rest_rate_pct": round(rest_rate, 2),
                            "segment_unit_value": round(seg_arpu, 2),
                            "rest_unit_value": round(rest_arpu, 2),
                            "value_col": str(rev_col),
                            "galat_wrong_conclusion_en": f"WRONG: Stop selling or downgrade `{c} = {seg}` because its churn/failure rate is {seg_rate:.1f}%.",
                            "sahi_veteran_diagnosis_en": (
                                f"RIGHT: `{c} = {seg}` is your premium flagship revenue engine (avg `{rev_col}` = {seg_arpu:,.2f} vs {rest_arpu:,.2f} rest, "
                                f"{seg_arpu / max(rest_arpu, 0.01):.2f}× higher!). High churn ({seg_rate:.1f}%) reflects price-to-experience / onboarding friction — "
                                f"fix service QoS, early-tenure onboarding, and annual contract lock-in while PROTECTING flagship sales."
                            ),
                            "sahi_veteran_diagnosis_hi": (
                                f"सही समझ: `{c} = {seg}` आपका सबसे ज़्यादा कमाई देने वाला प्रीमियम सेगमेंट है (औसत `{rev_col}` {seg_arpu:,.2f} बनाम बाकी {rest_arpu:,.2f})! "
                                f"यहाँ {seg_rate:.1f}% चर्न देखकर इसे बेचना बंद न करें — सर्विस क्वालिटी, शुरुआती ऑनबोर्डिंग और वार्षिक कॉन्ट्रैक्ट लॉक-इन सुधारें।"
                            ),
                        })
                        break
                if paradoxes:
                    break

    # 2. High-Intent In-Session Promo Cannibalization Paradox (e.g. Online Shoppers `PageValues > 0`)
    pv_col = next((c for c in df.columns if _norm_col(c) in ("page_values", "pagevalues")), None)
    ex_col = next((c for c in df.columns if _norm_col(c) in ("exit_rates", "exitrates")), None)
    if is_pos and pv_col is not None:
        pv_s = pd.to_numeric(df[pv_col], errors="coerce").fillna(0.0).values
        m_pv = pv_s > 0
        if int(m_pv.sum()) >= 50:
            pv_conv = float(y[m_pv].mean()) * 100.0
            zero_conv = float(y[~m_pv].mean()) * 100.0 if int((~m_pv).sum()) > 0 else 0.0
            if pv_conv >= 40.0:
                hesitant_info = ""
                if ex_col is not None:
                    ex_s = pd.to_numeric(df[ex_col], errors="coerce").fillna(0.0).values
                    med_ex = float(np.median(ex_s[m_pv]))
                    m_hes = m_pv & (ex_s > med_ex)
                    m_sure = m_pv & (ex_s <= med_ex)
                    if int(m_hes.sum()) >= 30 and int(m_sure.sum()) >= 30:
                        hes_r = float(y[m_hes].mean()) * 100.0
                        sure_r = float(y[m_sure].mean()) * 100.0
                        hesitant_info = (
                            f" Specifically, `{pv_col} > 0` with low `{ex_col} <= {med_ex:.3f}` already converts at **{sure_r:.1f}%** organically — "
                            f"restrict exit-intent incentives to the hesitating `{pv_col} > 0 AND {ex_col} > {med_ex:.3f}` slice ({int(m_hes.sum()):,} sessions, {hes_r:.1f}% conv)!"
                        )
                paradoxes.append({
                    "paradox_id": "IN_SESSION_PROMO_CANNIBALIZATION_TRAP",
                    "dimension": str(pv_col),
                    "segment": "> 0",
                    "adverse_rate_pct": round(pv_conv, 2),
                    "rest_rate_pct": round(zero_conv, 2),
                    "galat_wrong_conclusion_en": f"WRONG: Run pre-click ads on `{pv_col} > 0` or give a 10% coupon to all {int(m_pv.sum()):,} `{pv_col} > 0` sessions.",
                    "sahi_veteran_diagnosis_en": (
                        f"RIGHT: `{pv_col} > 0` is an IN-SESSION checkout-proximity signal ({pv_conv:.1f}% organic conversion vs {zero_conv:.1f}% when 0). "
                        f"Blanket coupons here subsidize {int(y[m_pv].sum()):,} organic buyers who would buy anyway!{hesitant_info}"
                    ),
                    "sahi_veteran_diagnosis_hi": (
                        f"सही समझ: `{pv_col} > 0` लाइव सेशन के दौरान बनता है जहाँ {pv_conv:.1f}% लोग बिना छूट के खुद खरीद लेते हैं। "
                        f"सबको कूपन देने से मुनाफ़ा घटेगा — कूपन सिर्फ़ उन सेशंस को दें जहाँ `{pv_col} > 0` के साथ ExitRate बढ़ रहा हो!"
                    ),
                })

    # 3. Returning vs New Visitor Window-Shopping Paradox
    vt_col = next((c for c in df.columns if _norm_col(c) in ("visitor_type", "visitortype")), None)
    if is_pos and vt_col is not None:
        vt_str = df[vt_col].astype(str).str.lower()
        m_new = vt_str.str.contains("new")
        m_ret = vt_str.str.contains("return")
        if int(m_new.sum()) >= 50 and int(m_ret.sum()) >= 50:
            r_new = float(y[m_new].mean()) * 100.0
            r_ret = float(y[m_ret].mean()) * 100.0
            if r_new >= r_ret * 1.35:
                paradoxes.append({
                    "paradox_id": "RETURNING_VISITOR_WINDOW_SHOPPING_PARADOX",
                    "dimension": str(vt_col),
                    "segment": "Returning_Visitor vs New_Visitor",
                    "adverse_rate_pct": round(r_new, 2),
                    "rest_rate_pct": round(r_ret, 2),
                    "galat_wrong_conclusion_en": f"WRONG: Assume Returning Visitors (`{r_ret:.1f}%`) are unloyal dead traffic compared to New Visitors (`{r_new:.1f}%`).",
                    "sahi_veteran_diagnosis_en": (
                        f"RIGHT: `New_Visitor` converts higher ({r_new:.1f}% vs {r_ret:.1f}%) because high-intent commercial searchers buy on Visit #1, "
                        f"while `Returning_Visitor` ({int(m_ret.sum()):,} sessions) pools undecided comparison-shoppers — unlock them via persistent cart reminders, price-drop alerts, and social proof."
                    ),
                    "sahi_veteran_diagnosis_hi": (
                        f"सही समझ: `New_Visitor` ({r_new:.1f}%) सीधे खरीदारी के इरादे से आते हैं जबकि `Returning_Visitor` ({r_ret:.1f}%) कीमत और विकल्पों की तुलना कर रहे होते हैं — इन्हें कार्ट रिमाइंडर और सोशल प्रूफ़ से कन्वर्ट करें।"
                    ),
                })

    # 4. Hotel Long Lead-Time Deposit vs OTA Ranking Paradox
    lt_col = next((c for c in df.columns if _norm_col(c) == "lead_time"), None)
    if entity_grain == "BOOKING_OR_RESERVATION" and lt_col is not None and not is_pos:
        lt_s = pd.to_numeric(df[lt_col], errors="coerce").fillna(0.0).values
        m_hi = lt_s > 90
        if int(m_hi.sum()) >= 50:
            r_hi = float(y[m_hi].mean()) * 100.0
            r_lo = float(y[~m_hi].mean()) * 100.0 if int((~m_hi).sum()) > 0 else base_rate
            if r_hi >= r_lo * 1.35:
                paradoxes.append({
                    "paradox_id": "OTA_NON_REFUNDABLE_CONVERSION_PARADOX",
                    "dimension": str(lt_col),
                    "segment": "> 90 days",
                    "adverse_rate_pct": round(r_hi, 2),
                    "rest_rate_pct": round(r_lo, 2),
                    "galat_wrong_conclusion_en": "WRONG: Force 100% strict Non-Refundable prepayment across all bookings to stop cancellations.",
                    "sahi_veteran_diagnosis_en": (
                        f"RIGHT: Bookings with `{lt_col} > 90d` cancel at {r_hi:.1f}% (vs {r_lo:.1f}% <=90d), but blanket Non-Refundable rules penalize OTA search visibility and cut booking volume by 25–35%. "
                        f"Use tiered 15–20% refundable-to-credit deposits ONLY on `lead_time > 90d` OTA/Group segments + calibrated overbooking buffers."
                    ),
                    "sahi_veteran_diagnosis_hi": (
                        f"सही समझ: `{lt_col} > 90` दिन वाली बुकिंग में {r_hi:.1f}% कैंसलेशन है, लेकिन सब पर 100% नॉन-रिफंडेबल नियम लगाने से नई OTA बुकिंग गिर जाती है — केवल >90 दिन वाली बुकिंग पर आंशिक डिपॉज़िट और स्मार्ट ओवरबुकिंग बफ़र लगाएँ।"
                    ),
                })

    return paradoxes


def build_domain_world_model(
    df: pd.DataFrame,
    binary_target: pd.Series,
    target_col: Optional[str] = None,
    target_polarity: str = "ADVERSE_FAILURE",
    cost_col: Optional[str] = None,
) -> Dict[str, Any]:
    """Single-call builder returning the complete V15 Domain Causal World-Model."""
    grain_meta = classify_entity_grain_and_channels(df, target_col=target_col)
    col_timeline = classify_column_causal_timeline(
        df, target_col=target_col, entity_grain=grain_meta["entity_grain"]
    )
    paradoxes = detect_domain_paradoxes(
        df,
        binary_target=binary_target,
        target_polarity=target_polarity,
        cost_col=cost_col,
        entity_grain=grain_meta["entity_grain"],
    )
    in_flight_cols = [c for c, m in col_timeline.items() if m["stage"] == "STAGE_2_IN_FLIGHT_BEHAVIORAL"]
    immutable_cols = [c for c, m in col_timeline.items() if m["stage"] == "STAGE_0_IMMUTABLE_CONTEXT"]
    upstream_cols = [c for c, m in col_timeline.items() if m["stage"] == "STAGE_1_PRE_DECISION_UPSTREAM"]

    op_model = resolve_business_operating_model(
        df,
        playbook_id=grain_meta["playbook_id"],
        target_col=target_col,
        cost_col=cost_col,
    )
    # Consensus sync: if row grain stayed generic while BOKG matched a clear domain vertical, adopt its playbook
    if grain_meta["playbook_id"] == "general_enterprise_operations" and op_model.get("vertical_id") not in (None, "", "general_enterprise_operations"):
        for linked_pb in (op_model.get("linked_playbooks") or []):
            if linked_pb in DOMAIN_PLAYBOOK_CATALOG:
                grain_meta["playbook_id"] = linked_pb
                grain_meta["playbook"] = DOMAIN_PLAYBOOK_CATALOG[linked_pb]
                break
    vc_audit = map_dataset_to_value_chain(df, op_model, top_driver_col=upstream_cols[0] if upstream_cols else None)

    return {
        "schema_version": "16.0",
        "entity_grain": grain_meta["entity_grain"],
        "playbook_id": grain_meta["playbook_id"],
        "entity_label_en": grain_meta["entity_label_en"],
        "entity_label_hi": grain_meta["entity_label_hi"],
        "allowed_action_channels": grain_meta["allowed_action_channels"],
        "forbidden_action_channels": grain_meta["forbidden_action_channels"],
        "channel_guardrail_en": grain_meta["channel_guardrail_en"],
        "channel_guardrail_hi": grain_meta["channel_guardrail_hi"],
        "playbook": grain_meta["playbook"],
        "column_causal_timeline": col_timeline,
        "in_flight_behavioral_columns": in_flight_cols,
        "immutable_context_columns": immutable_cols,
        "upstream_actionable_columns": upstream_cols,
        "domain_paradoxes": paradoxes,
        "operating_model_id": op_model.get("vertical_id"),
        "operating_model_title_en": op_model.get("title_en"),
        "operating_model_title_hi": op_model.get("title_hi"),
        "sourcing_and_supply_origin_en": op_model.get("sourcing_and_supply_origin_en"),
        "sourcing_and_supply_origin_hi": op_model.get("sourcing_and_supply_origin_hi"),
        "value_chain_stages": op_model.get("value_chain_stages"),
        "cash_conversion_physics": op_model.get("cash_conversion_physics"),
        "benchmark_ranges": op_model.get("benchmark_ranges"),
        "hidden_operational_leaks": op_model.get("hidden_operational_leaks"),
        "human_behavior_mechanics": op_model.get("human_behavior_mechanics"),
        "supply_chain_ripple_rules": op_model.get("supply_chain_ripple_rules"),
        "value_chain_audit": vc_audit,
    }
