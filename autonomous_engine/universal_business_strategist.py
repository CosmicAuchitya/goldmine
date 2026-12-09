"""
=============================================================================
V10.0 NEURO-SYMBOLIC UNIVERSAL BUSINESS STRATEGIST (DataX-Ray V10.0)
=============================================================================
Solves ANY business problem in the world — not limited to 12 hardcoded templates —
with ZERO mathematical hallucination:

  1. Universal Operational Physics Classifier (6 First-Principles Archetypes):
     - QUEUING_AND_CASCADE_BOTTLENECK
     - ADVERSE_SELECTION_AND_RISK_CONCENTRATION
     - PROCESS_AND_QUALITY_TOLERANCE_CLIFF
     - RETENTION_AND_ENGAGEMENT_CLIFF
     - UNIT_ECONOMICS_AND_MARGIN_BLEED
     - CAPACITY_AND_ALLOCATION_IMBALANCE
  2. Math-Locked Principal Strategist (Optional Gemini Deep Reasoning via
     PacedGeminiClient, reading ONLY PII-scrubbed DuckDB-verified
     `canonical_evidence_graph.json` + optional founder context & unit cost)
  3. Zero-Hallucination Claim & Number Verifier (Rejects fake currency,
     immutable geo/ID advice, or wrong-domain copy; falls back cleanly to
     verified Operational Physics Playbook when offline or guarded)
  4. Missing-Data Diagnostic & User Unit-Cost ROI Calculator
=============================================================================
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# -----------------------------------------------------------------------------
# 1. SIX UNIVERSAL OPERATIONAL PHYSICS ARCHETYPES
# -----------------------------------------------------------------------------

PHYSICS_ARCHETYPES: Dict[str, Dict[str, Any]] = {
    "QUEUING_AND_CASCADE_BOTTLENECK": {
        "code": "QUEUING_AND_CASCADE_BOTTLENECK",
        "label_en": "Queuing & Cascade Bottleneck",
        "label_hi": "क्यूइंग और चेन-रिएक्शन (Cascade) बॉटलनेक",
        "core_mechanism_en": (
            "Congestion or tight turnaround cycles in peak operational windows trigger cascading delays — "
            "a single early bottleneck propagates downstream across subsequent shifts, legs, or queues."
        ),
        "core_mechanism_hi": (
            "पीक समय में भीड़ और कम टर्नअराउंड बफ़र की वजह से एक शुरुआती देरी आगे की कई शिफ्ट्स/स्लॉट्स "
            "में चेन-रिएक्शन (cascade) की तरह फैलती चली जाती है।"
        ),
        "levers": {
            "phase1_en": "Deploy priority resource pre-staging & fast-track turnaround strictly on the Top-10% highest-risk peak cohort ({cohort} + {mechanism})",
            "phase1_hi": "सिर्फ़ सबसे ज़्यादा जोखिम वाले Top-10% पीक स्लॉट ({cohort} + {mechanism}) पर प्रायोरिटी टीम प्री-स्टेजिंग और तेज़ टर्नअराउंड लागू करें",
            "phase1_tradeoff_en": "Modest peak-shift overtime (+3–6% labor cost on flagged windows); monitor unit labor cost vs delay minutes saved.",
            "phase1_tradeoff_hi": "पीक शिफ्ट में थोड़ा ओवरटाइम (+3–6%) बढ़ सकता है; प्रति बचाए गए केस पर स्टाफ लागत ट्रैक करें।",
            "phase1_guardrail": "Peak-wave turnaround time vs frontline overtime cost %",
            "phase2_en": "Insert 10–15% schedule firebreak buffers before the peak cliff ({mechanism}) and enforce first-wave on-time discipline inside {cohort}",
            "phase2_hi": "पीक क्लिफ़ ({mechanism}) से पहले 10–15% शेड्यूल फ़ायरब्रेक बफ़र जोड़ें और {cohort} की शुरुआती वेव को समय पर लॉक करें",
            "phase2_tradeoff_en": "Slightly lowers peak asset utilization (2–4%); apply strictly to routes/slots exceeding 1.3× baseline failure rate.",
            "phase2_tradeoff_hi": "एसेट यूटिलाइज़ेशन 2–4% घट सकता है; इसे सिर्फ़ हाई-रिस्क स्लॉट्स पर ही लागू करें।",
            "phase2_guardrail": "Asset utilization % vs cascade propagation rate",
            "phase3_en": "Re-architect peak-hour capacity banks, backup asset/crew positioning & hub slot allocation to bring {cohort} to network parity",
            "phase3_hi": "पीक-आवर कैपेसिटी बैंक, बैकअप स्टाफ/एसेट पोज़िशनिंग और हब स्लॉट्स को री-डिज़ाइन कर {cohort} को सामान्य स्तर पर लाएँ",
            "phase3_tradeoff_en": "Requires multi-quarter schedule & capacity investment with 90–180 day payback.",
            "phase3_tradeoff_hi": "शुरुआती कैपेसिटी निवेश और 90–180 दिन का समय लगेगा।",
            "phase3_guardrail": "Network-wide OTP / SLA reliability vs CapEx payback ratio",
        },
        "missing_data": [
            ("Asset / Unit Rotation ID (e.g., tailnum, vehicle_id, bay_id)", "Traces exact multi-leg delay propagation chain per physical asset"),
            ("Actual Turnaround / Queue Wait Duration", "Pinpoints exact minutes lost between arrival and next service start"),
            ("Controllable vs External Cause Code (e.g., Ops vs Weather/ATC)", "Separates internal fixable bottlenecks from uncontrollable external shocks"),
        ],
    },
    "ADVERSE_SELECTION_AND_RISK_CONCENTRATION": {
        "code": "ADVERSE_SELECTION_AND_RISK_CONCENTRATION",
        "label_en": "Adverse Selection & Risk Concentration",
        "label_hi": "हाई-रिस्क सेलेक्शन और नुकसान केंद्रीकरण",
        "core_mechanism_en": (
            "Failure risk is heavily concentrated in specific intake channels, payment methods, underwriting tiers, "
            "or repeat-abuser cohorts — while the rest of the business remains structurally healthy."
        ),
        "core_mechanism_hi": (
            "नुकसान कुछ ख़ास चैनलों, पेमेंट तरीकों, अंडरराइटिंग टियर या बार-बार फेल होने वाले खातों में केंद्रित है — "
            "जबकि बाकी बिज़नेस बिल्कुल स्वस्थ चल रहा है।"
        ),
        "levers": {
            "phase1_en": "Enable automated pre-commitment verification (OTP / document / eligibility gate) strictly on the Top-10% highest-risk intake queue in {cohort}",
            "phase1_hi": "{cohort} के Top-10% हाई-रिस्क केसों पर ऑटोमेटेड प्री-वेरिफिकेशन (OTP / डॉक्यूमेंट / एलिजिबिलिटी चेक) लागू करें",
            "phase1_tradeoff_en": "Adds slight friction to legitimate buyers/applicants in the flagged slice (1–3% conversion drop); keep unaffected cohorts friction-free.",
            "phase1_tradeoff_hi": "फ़्लैग किए गए हिस्से में 1–3% कन्वर्ज़न घट सकता है; सुरक्षित ग्रुप्स पर कोई रुकावट न डालें।",
            "phase1_guardrail": "Approval/checkout conversion % vs adverse event reduction %",
            "phase2_en": "Enforce risk-based terms (partial deposit, stricter tier cutoff, or blocking toxic promo+risk stacking) on {cohort} × {mechanism}",
            "phase2_hi": "{cohort} × {mechanism} पर रिस्क-आधारित शर्तें (एडवांस डिपॉज़िट, सख़्त कट-ऑफ या टॉक्सिक कूपन-स्टैकिंग रोक) लागू करें",
            "phase2_tradeoff_en": "Reduces gross top-line volume in unprofitable risk pockets while raising net profit & portfolio quality.",
            "phase2_tradeoff_hi": "घाटे वाले हाई-रिस्क वॉल्यूम में कमी आएगी, लेकिन नेट मुनाफ़ा और क्वालिटी मज़बूत होगी।",
            "phase2_guardrail": "Net contribution margin & risk-adjusted yield vs gross volume",
            "phase3_en": "Embed real-time multivariate risk scoring at intake/checkout with automated blocklists for serial repeat offenders",
            "phase3_hi": "इनटेक/चेकआउट पर रियल-टाइम मल्टीवेरिएट रिस्क स्कोरिंग और रिपीट ऑफेंडर्स के लिए ऑटो-ब्लॉक नियम बनाएँ",
            "phase3_tradeoff_en": "Requires engineering integration & periodic model recalibration to prevent drift.",
            "phase3_tradeoff_hi": "टेक इंटीग्रेशन और समय-समय पर मॉडल री-कैलिब्रेशन की ज़रूरत होगी।",
            "phase3_guardrail": "False-decline rate on good accounts vs net loss ratio",
        },
        "missing_data": [
            ("Customer / Applicant Verification Signal (OTP, KYC, bureau score)", "Separates genuine buyers from fraudulent/low-intent risk at intake"),
            ("Historical Repeat-Entity Identifier (customer_id / phone_hash)", "Detects serial repeat offenders across cycles before new exposure"),
            ("Unit Cost of Acquisition & Recovery Expense", "Quantifies exact net-profit break-even threshold for rejecting risky intake"),
        ],
    },
    "PROCESS_AND_QUALITY_TOLERANCE_CLIFF": {
        "code": "PROCESS_AND_QUALITY_TOLERANCE_CLIFF",
        "label_en": "Process & Physical Tolerance Cliff",
        "label_hi": "प्रोसेस और क्वालिटी टॉलरेंस क्लिफ़",
        "core_mechanism_en": (
            "Performance degrades non-linearly once a measurable physical, clinical, or operational parameter "
            "crosses a hard tolerance boundary — indicating a threshold failure mode rather than gradual drift."
        ),
        "core_mechanism_hi": (
            "जैसे ही कोई भौतिक, क्लिनिकल या ऑपरेशनल पैरामीटर एक ख़ास सुरक्षित सीमा पार करता है, "
            "समस्या अचानक तेज़ी से बढ़ जाती है — यह साफ़ टॉलरेंस ब्रीच का संकेत है।"
        ),
        "levers": {
            "phase1_en": "Configure automated pre-breach warning alerts 10–15% BEFORE the danger cliff ({mechanism}) on {cohort} batches/units",
            "phase1_hi": "{cohort} में ख़तरे की सीमा ({mechanism}) पार होने से 10–15% पहले ही ऑटोमेटेड अर्ली-वार्निंग अलर्ट सेट करें",
            "phase1_tradeoff_en": "Increases preventive inspection workload on borderline batches; calibrate alerts using Top-10% risk queue.",
            "phase1_tradeoff_hi": "बॉर्डरलाइन बैच की जाँच का काम थोड़ा बढ़ेगा; Top-10% क्यू से अलर्ट ट्यून करें।",
            "phase1_guardrail": "False-alarm inspection % vs defect/spoilage escape rate",
            "phase2_en": "Tighten standard operating tolerances, preventive maintenance/calibration intervals & vendor/partner SLAs for {cohort}",
            "phase2_hi": "{cohort} के लिए SOP टॉलरेंस सीमा सख़्त करें और प्रिवेंटिव मेंटेनेंस व वेंडर SLA लागू करें",
            "phase2_tradeoff_en": "Higher preventive maintenance or expedited-handling cost upfront to avoid catastrophic downstream scrap/rework.",
            "phase2_tradeoff_hi": "शुरुआती मेंटेनेंस/हैंडलिंग खर्च बढ़ेगा, लेकिन बड़ा स्क्रैप/नुकसान बचेगा।",
            "phase2_guardrail": "Preventive cost per unit vs scrap/failure yield improvement",
            "phase3_en": "Deploy inline automated sensor/QC interlocks and redesign root-cause process stage driving {cohort} breaches",
            "phase3_hi": "इनलाइन ऑटोमेटेड सेंसर/क्वालिटी लॉक लगाएँ और {cohort} की जड़ वाले प्रोसेस स्टेज को अपग्रेड करें",
            "phase3_tradeoff_en": "Capital equipment / engineering lead time of 90–180 days.",
            "phase3_tradeoff_hi": "इक्विपमेंट अपग्रेड और इंजीनियरिंग में 90–180 दिन लगेंगे।",
            "phase3_guardrail": "First-pass yield % vs capital payback period",
        },
        "missing_data": [
            ("Timestamped Pre-Failure Sensor / Stage Logs", "Shows exact lead-time minutes/hours before tolerance breach occurs"),
            ("Machine / Shift / Supplier Lot Identifier", "Isolates whether defects stem from raw input lot, equipment wear, or shift execution"),
            ("Unit Scrap / Rework / Warranty Cost", "Calculates exact ROI of tighter tolerance gates vs false scrap"),
        ],
    },
    "RETENTION_AND_ENGAGEMENT_CLIFF": {
        "code": "RETENTION_AND_ENGAGEMENT_CLIFF",
        "label_en": "Retention & Engagement Cliff",
        "label_hi": "रिटेंशन और ग्राहक/स्टाफ टिकाव क्लिफ़",
        "core_mechanism_en": (
            "Attrition/churn clusters sharply inside low-commitment tiers, early lifecycle windows, or "
            "overloaded segments where perceived value drops below switching friction."
        ),
        "core_mechanism_hi": (
            "ग्राहकों या कर्मचारियों का छोड़ना (churn/attrition) कम-कमिटमेंट वाले प्लान, शुरुआती महीनों "
            "या ज़्यादा दबाव वाले सेगमेंट में अचानक बढ़ता है।"
        ),
        "levers": {
            "phase1_en": "Launch proactive human check-ins / stay-interviews 30 days ahead of renewal/exit windows for Top-10% highest-risk accounts in {cohort}",
            "phase1_hi": "{cohort} के Top-10% हाई-रिस्क खातों/कर्मचारियों के साथ 30 दिन पहले ही प्रोएक्टिव चेक-इन और स्टे-कॉल शुरू करें",
            "phase1_tradeoff_en": "Concentrates CSM/HR bandwidth on at-risk cohort; avoid blanket discounts to non-risk accounts.",
            "phase1_tradeoff_hi": "टीम का समय हाई-रिस्क पर लगेगा; सुरक्षित खातों को बेवजह डिस्काउंट न दें।",
            "phase1_guardrail": "Retention lift % vs incentive/CSM cost per saved account",
            "phase2_en": "Introduce structured commitment-upgrade incentives (annual lock-in / milestone onboarding / workload rebalancing) specifically for {cohort}",
            "phase2_hi": "{cohort} के लिए लॉन्ग-टर्म प्लान अपग्रेड, बेहतर ऑनबोर्डिंग या वर्कलोड बैलेंसिंग स्कीम लागू करें",
            "phase2_tradeoff_en": "Upfront incentive margin concession (5–10%) traded for 2–3× longer lifetime tenure.",
            "phase2_tradeoff_hi": "शुरुआती 5–10% इंसेंटिव लागत लगेगी, लेकिन लाइफटाइम वैल्यू 2–3× बढ़ेगी।",
            "phase2_guardrail": "Net revenue retention (NRR) & payback months vs upfront discount cost",
            "phase3_en": "Redesign core onboarding, product stickiness / role architecture & automated early-health scoring across {cohort}",
            "phase3_hi": "ऑनबोर्डिंग, प्रोडक्ट स्टिकीनेस / रोल स्ट्रक्चर और ऑटोमेटेड हेल्थ स्कोरिंग को मूल रूप से सुधारें",
            "phase3_tradeoff_en": "Cross-functional product/ops execution over 90–180 days.",
            "phase3_tradeoff_hi": "90–180 दिन का क्रॉस-टीम प्रोजेक्ट रहेगा।",
            "phase3_guardrail": "90-day cohort survival curve & LTV/CAC ratio",
        },
        "missing_data": [
            ("Weekly Usage / Engagement Velocity Trend", "Detects silent drop-off 4–8 weeks before formal cancellation/exit"),
            ("Support Ticket / Complaint & NPS History", "Pinpoints exact service failures triggering departure"),
            ("Structured Exit / Cancellation Reason Code", "Separates price sensitivity from product/service dissatisfaction"),
        ],
    },
    "UNIT_ECONOMICS_AND_MARGIN_BLEED": {
        "code": "UNIT_ECONOMICS_AND_MARGIN_BLEED",
        "label_en": "Unit Economics & Margin Bleed",
        "label_hi": "यूनिट इकोनॉमिक्स और मार्जिन लीकेज",
        "core_mechanism_en": (
            "Gross volume masks silent profit destruction: deep discounts, toxic promo codes, reverse logistics, "
            "or underpriced high-friction cohorts create negative contribution margin per unit."
        ),
        "core_mechanism_hi": (
            "ऊपरी बिक्री अच्छी दिखती है, लेकिन भारी डिस्काउंट, नुकसानदेह कूपन और वापसी खर्च की वजह से "
            "प्रति यूनिट असली मुनाफ़ा निगेटिव जा रहा है।"
        ),
        "levers": {
            "phase1_en": "Immediately place margin-floor guardrails & disable toxic discount stacking inside {cohort} + {mechanism}",
            "phase1_hi": "{cohort} + {mechanism} पर तुरंत मिनिमम मार्जिन फ़्लोर लागू करें और घाटे वाला डिस्काउंट-स्टैकिंग बंद करें",
            "phase1_tradeoff_en": "May trim 3–7% of unprofitable bargain-hunter orders while immediately lifting net cash profit.",
            "phase1_tradeoff_hi": "घाटे वाले सस्ते ऑर्डर 3–7% कम हो सकते हैं, पर नकद मुनाफ़ा तुरंत बढ़ेगा।",
            "phase1_guardrail": "Net contribution margin ₹/$ vs net order volume",
            "phase2_en": "Reprice high-friction cohorts, introduce minimum-value thresholds & shift {cohort} to lower-cost fulfillment/channels",
            "phase2_hi": "हाई-फ़्रिक्शन सेगमेंट की प्राइसिंग सुधारें, मिनिमम ऑर्डर वैल्यू लगाएँ और सस्ते/तेज़ चैनल पर शिफ्ट करें",
            "phase2_tradeoff_en": "Requires careful A/B price elasticity testing to protect high-LTV whale segments.",
            "phase2_tradeoff_hi": "VIP ग्राहकों को बचाते हुए प्राइस इलास्टिसिटी टेस्टिंग करनी होगी।",
            "phase2_guardrail": "Gross margin % & repeat buyer rate in core profitable segments",
            "phase3_en": "Rebuild dynamic contribution-margin pricing, automated promo ROI gates & vendor cost renegotiation",
            "phase3_hi": "डायनेमिक मार्जिन-आधारित प्राइसिंग, ऑटोमेटेड कूपन ROI गेट और वेंडर कॉस्ट री-नेगोशिएशन लागू करें",
            "phase3_tradeoff_en": "Requires finance + commercial governance alignment across 90–180 days.",
            "phase3_tradeoff_hi": "फ़ाइनेंस और सेल्स टीम के बीच 90–180 दिन का स्ट्रक्चरल बदलाव लगेगा।",
            "phase3_guardrail": "EBITDA / Contribution Margin % & zero negative-margin leakage",
        },
        "missing_data": [
            ("Customer Acquisition Cost (CAC) by Channel/Promo", "Computes true fully-loaded first-order & LTV profitability"),
            ("Granular COGS + Packaging + Reverse Logistics Cost", "Exposes exact per-SKU cash bleed before scaling promotions"),
            ("Price Elasticity / Competitor Benchmark Data", "Quantifies safe room for price adjustments without losing share"),
        ],
    },
    "CAPACITY_AND_ALLOCATION_IMBALANCE": {
        "code": "CAPACITY_AND_ALLOCATION_IMBALANCE",
        "label_en": "Capacity & Resource Allocation Imbalance",
        "label_hi": "कैपेसिटी और संसाधन असंतुलन",
        "core_mechanism_en": (
            "Performance losses concentrate where operational demand outstrips localized capacity, inventory, "
            "or specialist coverage — creating preventable regional or segment-level degradation."
        ),
        "core_mechanism_hi": (
            "नुकसान वहाँ केंद्रित है जहाँ लोकल डिमांड के मुकाबले कैपेसिटी, इन्वेंटरी या स्टाफ कम पड़ रहा है — "
            "जिससे ख़ास क्षेत्रों या सेगमेंट में प्रदर्शन गिरता है।"
        ),
        "levers": {
            "phase1_en": "Reallocate flexible staff/capacity toward the Top-10% highest-pressure slice inside {cohort}",
            "phase1_hi": "लचीले स्टाफ और संसाधनों को तुरंत {cohort} के सबसे ज़्यादा दबाव वाले Top-10% हिस्से में शिफ्ट करें",
            "phase1_tradeoff_en": "Temporarily tightens slack in low-risk segments; monitor healthy baseline to ensure no spillover.",
            "phase1_tradeoff_hi": "कम-रिस्क हिस्सों में बफ़र थोड़ा कम होगा; वहाँ गिरावट न हो इस पर नज़र रखें।",
            "phase1_guardrail": "Healthy-segment baseline rate vs bottleneck recovery rate",
            "phase2_en": "Establish dynamic capacity buffers, tiered SLA routing & demand-smoothing rules across {cohort} + {mechanism}",
            "phase2_hi": "{cohort} + {mechanism} में डायनेमिक कैपेसिटी बफ़र और टियर-आधारित रूटिंग नियम बनाएँ",
            "phase2_tradeoff_en": "Moderate operating buffer expense required ahead of peak demand cycles.",
            "phase2_tradeoff_hi": "पीक सीज़न से पहले मॉडरेट बफ़र खर्च करना होगा।",
            "phase2_guardrail": "Buffer utilization % vs SLA breach reduction",
            "phase3_en": "Expand structural localized capacity & predictive demand-capacity rebalancing to eliminate chronic bottlenecks in {cohort}",
            "phase3_hi": "स्थायी लोकल कैपेसिटी विस्तार और प्रेडिक्टिव डिमांड-कैपेसिटी बैलेंसिंग से {cohort} की समस्या जड़ से मिटाएँ",
            "phase3_tradeoff_en": "Higher fixed CapEx commitment with 90–180 day deployment horizon.",
            "phase3_tradeoff_hi": "स्थायी CapEx और 90–180 दिन का डिप्लॉयमेंट समय लगेगा।",
            "phase3_guardrail": "Return on Invested Capital (ROIC) & regional parity index",
        },
        "missing_data": [
            ("Localized Capacity / Staffing / Inventory Limit per Node", "Pinpoints exact utilization % where service begins collapsing"),
            ("Calendar Timestamp / Demand Forecast Horizon", "Enables proactive pre-peak capacity staging 2–4 weeks early"),
            ("Unit Margin & Cost of Missed Service / Stockout", "Prioritizes highest-ROI capacity investments first"),
        ],
    },
    "CONVERSION_AND_GROWTH_TARGETING": {
        "code": "CONVERSION_AND_GROWTH_TARGETING",
        "label_en": "Positive Conversion & Campaign ROI Targeting",
        "label_hi": "कन्वर्ज़न ग्रोथ और टारगेटेड कैंपेन ROI",
        "core_mechanism_en": (
            "Conversion propensity is steeply concentrated in high-intent repeat responders and heavy-basket "
            "segments, while blanket mass outreach burns contact cost on low-intent segments below break-even."
        ),
        "core_mechanism_hi": (
            "खरीदारी/कन्वर्ज़न कुछ ख़ास हाई-इंटेंट और पुराने रिस्पॉन्डर ग्राहकों में केंद्रित है, जबकि पूरे डेटाबेस पर "
            "अंधाधुंध कैंपेन चलाने से ब्रेक-ईवन से कम कन्वर्ज़न वाले सेगमेंट में फालतू पैसा डूबता है।"
        ),
        "levers": {
            "phase1_en": "Replace blanket blasts immediately with propensity-scored cherry-picking strictly on the Top-10%/break-even cohort led by {cohort}",
            "phase1_hi": "पूरे बेस पर अंधाधुंध कैंपेन तुरंत बंद करें और केवल {cohort} व Top-10%/ब्रेक-ईवन से ऊपर वाले हाई-प्रॉपेंसिटी ग्राहकों को टारगेट करें",
            "phase1_tradeoff_en": "Lower gross reach/impressions, but cuts wasted contact spend by 70–90% and flips negative campaign ROI into immediate profit.",
            "phase1_tradeoff_hi": "कुल मैसेज/कॉल संख्या कम होगी, पर फालतू कैंपेन खर्च 70–90% घटकर सीधा नेट मुनाफ़ा तुरंत पॉजिटिव हो जाएगा।",
            "phase1_guardrail": "Campaign Net Profit & Incremental Conversion Rate vs Contact Cost Spend",
            "phase2_en": "Double down on proven high-conversion triggers ({cohort} + {mechanism}) with personalized bundles while excluding dead sub-break-even cohorts",
            "phase2_hi": "सबसे ज़्यादा कन्वर्ज़न देने वाले संकेतों ({cohort} + {mechanism}) पर प्रीमियम बंडल बढ़ाएँ और डेड सेगमेंट को कॉस्टली चैनलों से बाहर रखें",
            "phase2_tradeoff_en": "Requires tiered creative/offer personalization rather than single one-size-fits-all mass blasts.",
            "phase2_tradeoff_hi": "एक ही जनरल ऑफ़र की जगह सेगमेंट के हिसाब से अलग ऑफ़र/बंडल बनाने होंगे।",
            "phase2_guardrail": "Segment Contribution Profit vs Offer/Discount Cost %",
            "phase3_en": "Embed automated CRM propensity scoring (above break-even cutoff) + data hygiene/outlier scrubbing before every campaign dispatch",
            "phase3_hi": "हर कैंपेन से पहले ऑटोमेटेड CRM प्रॉपेंसिटी स्कोरिंग (ब्रेक-ईवन कटऑफ) और डेटा आउटलायर क्लीनिंग सिस्टम लागू करें",
            "phase3_tradeoff_en": "Requires periodic model recalibration against seasonality and campaign fatigue.",
            "phase3_tradeoff_hi": "सीज़न और कैंपेन थकान के हिसाब से हर तिमाही स्कोरिंग मॉडल री-ट्यून करना होगा।",
            "phase3_guardrail": "Campaign ROAS / Net Contribution Margin & Model AUC Stability",
        },
        "missing_data": [
            ("Variable Acquisition / Channel Cost by Touchpoint", "Separates true email/SMS/catalog marginal cost per channel"),
            ("Order-Level Gross Margin & Repeat LTV Horizon", "Measures 12-month repeat profit beyond single-campaign conversion"),
            ("Clean Holdout Control Group Flag (A/B Uplift)", "Isolates true incremental lift vs organic buyers who would purchase anyway"),
        ],
    },
}


def classify_operational_physics(
    evidence_graph: Dict[str, Any],
    omni_report: Optional[Dict[str, Any]] = None,
    cliffs: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[str, Optional[str]]:
    """
    Deterministically classifies ANY dataset in the world into 1 of 6
    first-principles Operational Physics Archetypes (+ optional secondary archetype).
    """
    dom_key = str((evidence_graph.get("unified_domain") or {}).get("domain_key", "general_operations"))
    sem = evidence_graph.get("semantic_column_summary") or {}
    mv = evidence_graph.get("multivariate_causal") or {}
    chain = mv.get("causal_chain") or {}
    pnl = (omni_report or {}).get("pnl_and_coupons") or {}
    ent = (omni_report or {}).get("entities_and_skus") or {}

    scores: Dict[str, float] = {k: 0.0 for k in PHYSICS_ARCHETYPES}

    # 0. V11.0 / V14.0 TARGET-INTENT & POLARITY PRECEDENCE
    scope = evidence_graph.get("dataset_scope") or {}
    t_low = str(scope.get("target_col") or "").lower()
    t_pol = str(scope.get("target_polarity") or "ADVERSE_FAILURE").upper()
    if t_pol == "POSITIVE_CONVERSION":
        scores["CONVERSION_AND_GROWTH_TARGETING"] += 12.0
    if any(k in t_low for k in ("churn", "exited", "exit", "attrition", "cancel", "left", "resign", "unsub", "lapse")):
        scores["RETENTION_AND_ENGAGEMENT_CLIFF"] += 7.5
    elif any(k in t_low for k in ("profit", "margin", "loss", "net_income", "ebitda")):
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 7.5
    elif t_low in ("units", "units_sold", "sold_qty", "quantity", "qty", "spend", "total_spend", "sales", "revenue"):
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 6.5
        scores["CAPACITY_AND_ALLOCATION_IMBALANCE"] += 3.5
    elif any(k in t_low for k in ("delay", "late", "on_time", "reached", "sla", "turnaround")):
        scores["QUEUING_AND_CASCADE_BOTTLENECK"] += 6.5
    elif any(k in t_low for k in ("failure", "defect", "fault", "machine", "stroke", "heart", "diabetes", "disease", "death", "mortality", "readmit", "cut")):
        scores["PROCESS_AND_QUALITY_TOLERANCE_CLIFF"] += 6.5
    elif any(k in t_low for k in ("default", "fraud", "claim", "delinquen", "chargeback", "bad_loan")):
        scores["ADVERSE_SELECTION_AND_RISK_CONCENTRATION"] += 6.5
    elif any(k in t_low for k in ("satisfaction", "csat", "nps", "rating", "review")):
        scores["RETENTION_AND_ENGAGEMENT_CLIFF"] += 6.0

    # 1. Queuing & Cascade signals (time-of-day, evening peak, delay, aviation, logistics, SLA)
    time_cols = sem.get("time_encoded_cols") or {}
    if any(v in ("minutes_since_midnight", "hour_of_day") for v in time_cols.values()):
        scores["QUEUING_AND_CASCADE_BOTTLENECK"] += 4.0
    if dom_key in ("aviation", "logistics_freight"):
        scores["QUEUING_AND_CASCADE_BOTTLENECK"] += 3.5
    sec_mech = chain.get("secondary_mechanism") or {}
    if any(k in str(sec_mech.get("dimension", "")).lower() for k in ("time", "wave", "hour", "dispatch", "transit")):
        scores["QUEUING_AND_CASCADE_BOTTLENECK"] += 2.5

    # 2. Adverse Selection & Risk Concentration (COD/payment, credit/lending, insurance, serial abusers)
    if dom_key in ("fintech_banking", "insurance"):
        scores["ADVERSE_SELECTION_AND_RISK_CONCENTRATION"] += 4.5
    if dom_key == "d2c_ecommerce":
        scores["ADVERSE_SELECTION_AND_RISK_CONCENTRATION"] += 3.0
    prim_d = str((chain.get("primary_independent_driver") or {}).get("dimension", "")).lower()
    if any(k in prim_d for k in ("payment", "gateway", "credit", "grade", "tier", "fraud", "claim", "borrower", "channel")):
        scores["ADVERSE_SELECTION_AND_RISK_CONCENTRATION"] += 3.0
    if int(ent.get("serial_offender_count", 0) or 0) >= 5:
        scores["ADVERSE_SELECTION_AND_RISK_CONCENTRATION"] += 2.0

    # 3. Unit Economics & Margin Bleed (negative margin orders, toxic coupons, discount cliffs, retail POS velocity/promos)
    if dom_key == "retail_pos":
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 5.0
        scores["CAPACITY_AND_ALLOCATION_IMBALANCE"] += 3.0
    if pnl.get("has_margin_ledger") and int(pnl.get("negative_margin_order_count", 0) or 0) > 0:
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 4.0
    if pnl.get("has_coupon_audit") and (pnl.get("toxic_coupons") or []):
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 3.0
    if any(k in prim_d for k in ("discount", "coupon", "promo", "markdown", "tpr", "feature", "display", "category", "manufacturer", "sub_category")):
        scores["UNIT_ECONOMICS_AND_MARGIN_BLEED"] += 4.0

    # 4. Process & Quality Tolerance Cliff (significant continuous physical cliffs, manufacturing/healthcare)
    if dom_key in ("manufacturing_industrial", "healthcare"):
        scores["PROCESS_AND_QUALITY_TOLERANCE_CLIFF"] += 4.5
    sig_cliffs = [c for c in (cliffs or []) if c.get("is_significant") and float(c.get("max_delta", 0.0)) >= 0.08]
    if sig_cliffs and dom_key not in ("retail_pos", "d2c_ecommerce", "fintech_banking", "saas_telecom", "hospitality_travel", "insurance"):
        scores["PROCESS_AND_QUALITY_TOLERANCE_CLIFF"] += 2.0

    # 5. Retention & Engagement Cliff (SaaS, telecom, HR, hospitality cancel)
    if dom_key in ("saas_telecom", "hr_workforce", "hospitality_travel"):
        scores["RETENTION_AND_ENGAGEMENT_CLIFF"] += 4.5
    if any(k in prim_d for k in ("contract", "tenure", "subscription", "jobrole", "overtime", "lead_time", "stockoption", "isactivemember", "numofproducts")):
        scores["RETENTION_AND_ENGAGEMENT_CLIFF"] += 3.0

    # 6. Capacity & Allocation Imbalance (real estate, regional/warehouse/hub imbalance)
    if dom_key == "real_estate":
        scores["CAPACITY_AND_ALLOCATION_IMBALANCE"] += 4.5
    if any(k in prim_d for k in ("warehouse", "region", "hub", "branch", "proximity", "state", "city")):
        scores["CAPACITY_AND_ALLOCATION_IMBALANCE"] += 2.0

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    primary = ranked[0][0] if ranked[0][1] > 0 else "CAPACITY_AND_ALLOCATION_IMBALANCE"
    secondary = ranked[1][0] if len(ranked) > 1 and ranked[1][1] >= 2.5 else None
    return primary, secondary


def _extract_unit_roi(
    excess_events: float,
    unit_failure_cost: Optional[float],
    unit_symbol: str = "$",
    entity_en: str = "events",
) -> Optional[Dict[str, Any]]:
    if unit_failure_cost is None or unit_failure_cost <= 0 or excess_events <= 0:
        return None
    sym = unit_symbol if unit_symbol in ("$", "₹", "€", "£", "¥") else "$"
    p1_ev = max(1, int(round(excess_events * 0.25)))
    p2_ev = max(1, int(round(excess_events * 0.60)))
    p3_ev = max(1, int(round(excess_events * 1.00)))
    return {
        "user_supplied_unit_cost": round(float(unit_failure_cost), 2),
        "currency_symbol": sym,
        "basis_label": f"User-Supplied Unit Cost Simulation ({sym}{unit_failure_cost:,.2f} per adverse {entity_en})",
        "phase1_25pct_savings": round(p1_ev * unit_failure_cost, 2),
        "phase2_60pct_savings": round(p2_ev * unit_failure_cost, 2),
        "phase3_100pct_savings": round(p3_ev * unit_failure_cost, 2),
        "phase1_events": p1_ev,
        "phase2_events": p2_ev,
        "phase3_events": p3_ev,
    }


def _get_domain_adapted_levers(primary_arch: str, dom_key: str) -> Dict[str, str]:
    """
    Returns domain-pure operational levers so deterministic fallbacks NEVER
    leak SaaS jargon (CSM/NRR/LTV) onto HR Workforce or intake OTP onto Bank Churn.
    """
    base_lv = dict(PHYSICS_ARCHETYPES[primary_arch]["levers"])
    if primary_arch == "RETENTION_AND_ENGAGEMENT_CLIFF":
        if dom_key == "hr_workforce":
            return {
                "phase1_en": "Launch proactive manager stay-interviews & workload/overtime audits strictly for the Top-10% highest-attrition employees in {cohort}",
                "phase1_hi": "{cohort} के Top-10% हाई-अट्रिशन कर्मचारियों के साथ तुरंत मैनेजर स्टे-इंटरव्यू और ओवरटाइम/वर्कलोड ऑडिट शुरू करें",
                "phase1_tradeoff_en": "Focuses HRBP & manager coaching time on at-risk teams; avoid blanket raises to low-risk bands.",
                "phase1_tradeoff_hi": "HRBP और मैनेजर का समय हाई-रिस्क टीमों पर लगेगा; बेवजह सभी बैंड्स में सैलरी हाइक न करें।",
                "phase1_guardrail": "Regrettable attrition % vs retention program cost per saved employee",
                "phase2_en": "Rebalance compensation/equity bands (stock/bonus eligibility), cap chronic overtime & accelerate milestone career-pathing for {cohort} × {mechanism}",
                "phase2_hi": "{cohort} × {mechanism} के लिए कंपनसेशन/इक्विटी बैंड, ओवरटाइम कैप और स्पष्ट प्रमोशन-पाथ लागू करें",
                "phase2_tradeoff_en": "Targeted payroll/equity adjustment (3–6%) traded against far costlier 1.5–2× replacement hiring & ramp-up loss.",
                "phase2_tradeoff_hi": "टारगेटेड सैलरी/इक्विटी निवेश (3–6%) करना होगा, जो नए हायरिंग और ट्रेनिंग खर्च से कहीं सस्ता है।",
                "phase2_guardrail": "12-month employee retention rate & eNPS vs incremental payroll %",
                "phase3_en": "Redesign role onboarding, manager effectiveness scorecards & continuous pulse-risk alerts so {cohort} reaches company baseline parity",
                "phase3_hi": "रोल ऑनबोर्डिंग, मैनेजर स्कोरकार्ड और अर्ली-वार्निंग एट्रिशन अलर्ट सिस्टम बनाकर {cohort} को सामान्य स्तर पर लाएँ",
                "phase3_tradeoff_en": "Cross-functional People Ops + line-leadership rollout over 90–180 days.",
                "phase3_tradeoff_hi": "People Ops और टीम लीडर्स के साथ 90–180 दिन का स्ट्रक्चरल बदलाव रहेगा।",
                "phase3_guardrail": "Annual voluntary turnover % & internal mobility rate",
            }
        if dom_key == "fintech_banking":
            return {
                "phase1_en": "Trigger proactive Relationship Manager outreach & dormant-account reactivation campaigns strictly on the Top-10% at-risk account holders in {cohort}",
                "phase1_hi": "{cohort} के Top-10% हाई-रिस्क खाताधारकों के लिए रिलेशनशिप मैनेजर कॉल और डॉर्मेंट अकाउंट री-एक्टिवेशन अभियान चलाएँ",
                "phase1_tradeoff_en": "Concentrates RM & digital retention budget on flagged dormant/high-risk accounts without eroding healthy fee margins.",
                "phase1_tradeoff_hi": "RM टीम और ऑफ़र बजट सिर्फ़ हाई-रिस्क खातों पर लगेगा; स्वस्थ खातों के मार्जिन पर असर नहीं पड़ेगा।",
                "phase1_guardrail": "90-day account retention % & active-balance recovery vs campaign cost",
                "phase2_en": "Rationalize over-bundled/high-friction product tiers & offer tailored loyalty/fee-waiver bundles specifically for {cohort} × {mechanism}",
                "phase2_hi": "{cohort} × {mechanism} में जटिल प्रोडक्ट बंडल सरल करें और कस्टमाइज़्ड लॉयल्टी/फीस-राहत पैकेज दें",
                "phase2_tradeoff_en": "Modest fee-waiver concession traded for preserving high-balance deposits & multi-year relationship value.",
                "phase2_tradeoff_hi": "हल्की फीस-छूट देनी होगी, लेकिन बड़े डिपॉज़िट और लंबे समय के ग्राहक सुरक्षित रहेंगे।",
                "phase2_guardrail": "Net deposit/AUM retention % vs fee-waiver cost ratio",
                "phase3_en": "Embed real-time dormancy early-warning triggers, simplified 2-product core bundles & regional service-parity upgrades across {cohort}",
                "phase3_hi": "रियल-टाइम डॉर्मेंसी अर्ली-वार्निंग अलर्ट, सरल 2-प्रोडक्ट कोर बंडल और रीजनल सर्विस सुधार लागू करें",
                "phase3_tradeoff_en": "Requires core banking CRM integration & regional product redesign over 90–180 days.",
                "phase3_tradeoff_hi": "बैंकिंग CRM इंटीग्रेशन और प्रोडक्ट री-डिज़ाइन में 90–180 दिन लगेंगे।",
                "phase3_guardrail": "Annual account survival rate & net deposit growth vs baseline",
            }
        if dom_key == "hospitality_travel":
            return {
                "phase1_en": "Enforce targeted booking re-confirmation & partial advance-deposit rules strictly for the Top-10% highest-cancellation reservations in {cohort}",
                "phase1_hi": "{cohort} की Top-10% हाई-कैंसिलेशन बुकिंग्स पर प्री-कंफर्मेशन और आंशिक एडवांस डिपॉज़िट नियम लागू करें",
                "phase1_tradeoff_en": "Slight friction on speculative zero-commitment bookings (1–3% gross volume dip) while protecting realized room nights.",
                "phase1_tradeoff_hi": "कमज़ोर बुकिंग्स 1–3% घट सकती हैं, लेकिन असली रूम ऑक्यूपेंसी और रेवेन्यू सुरक्षित होगा।",
                "phase1_guardrail": "Net realized occupancy % & RevPAR vs direct booking conversion rate",
                "phase2_en": "Deploy tiered non-refundable early-bird discounts & room-category upgrade incentives on {cohort} × {mechanism}",
                "phase2_hi": "{cohort} × {mechanism} के लिए टियर्ड नॉन-रिफंडेबल अर्ली-बर्ड ऑफ़र और स्मार्ट रूम अपग्रेड लागू करें",
                "phase2_tradeoff_en": "Modest ADR concession (3–5%) traded for dramatically lower last-minute unsold room spoilage.",
                "phase2_tradeoff_hi": "ADR में 3–5% छूट लगेगी, लेकिन आखिरी समय के खाली कमरों का नुकसान बचेगा।",
                "phase2_guardrail": "Net RevPAR & realized cancellation rate vs baseline",
                "phase3_en": "Integrate predictive overbooking buffers & automated pre-arrival guest engagement into the Property Management System for {cohort}",
                "phase3_hi": "PMS में प्रिडिक्टिव ओवरबुकिंग बफ़र और ऑटोमेटेड प्री-अराइवल गेस्ट एंगेजमेंट इंटीग्रेट करें",
                "phase3_tradeoff_en": "Requires PMS workflow integration and careful walk-risk monitoring during peak occupancy.",
                "phase3_tradeoff_hi": "PMS इंटीग्रेशन और पीक सीज़न में ओवरबुकिंग कंट्रोल की निगरानी ज़रूरी होगी।",
                "phase3_guardrail": "Property-wide realized RevPAR & guest satisfaction score",
            }
    return base_lv


def _filter_missing_unlocks(
    unlocks: List[Dict[str, str]],
    existing_columns: List[str],
    fallback_pool: Optional[List[Tuple[str, str]]] = None,
) -> List[Dict[str, str]]:
    """Strips any missing-data unlock request that already exists in `existing_columns`."""
    try:
        try:
            from .mastermind_cognitive_brain import unlock_overlaps_existing_columns
        except ImportError:
            from mastermind_cognitive_brain import unlock_overlaps_existing_columns
    except Exception:
        return unlocks[:3]

    kept: List[Dict[str, str]] = []
    seen_names: set = set()
    for u in unlocks:
        cname = str(u.get("column_needed") or "").strip()
        if not cname or cname.lower() in seen_names:
            continue
        if unlock_overlaps_existing_columns(cname, existing_columns) is None:
            kept.append({"column_needed": cname, "why_it_unlocks_10x_value": str(u.get("why_it_unlocks_10x_value") or "").strip()})
            seen_names.add(cname.lower())
        if len(kept) >= 3:
            break

    # Backfill from safe non-overlapping pool if fewer than 3 remain
    generic_safe_pool = list(fallback_pool or []) + [
        ("Structured Root-Cause / Exit Reason Tag", "Separates price/policy friction from uncontrollable external causes"),
        ("Customer / Staff NPS or Post-Interaction CSAT Score", "Measures leading sentiment deterioration weeks before adverse event"),
        ("Exact Intervention & Recovery Unit Cost Ledger", "Calculates exact net-profit ROI break-even for every operational lever"),
        ("Timestamped Pre-Event Stage / Touchpoint Log", "Reveals the exact lead-time window where risk flips from safe to critical"),
    ]
    for cname, why in generic_safe_pool:
        if len(kept) >= 3:
            break
        if cname.lower() in seen_names:
            continue
        if unlock_overlaps_existing_columns(cname, existing_columns) is None:
            kept.append({"column_needed": cname, "why_it_unlocks_10x_value": why})
            seen_names.add(cname.lower())
    return kept[:3]


def _build_deterministic_physics_playbook(
    evidence_graph: Dict[str, Any],
    primary_arch: str,
    secondary_arch: Optional[str],
    strat_dossier: Optional[Dict[str, Any]] = None,
    omni_report: Optional[Dict[str, Any]] = None,
    business_context: Optional[str] = None,
    unit_failure_cost: Optional[float] = None,
) -> Dict[str, Any]:
    """Builds a 100% deterministic, zero-hallucination Operational Physics Strategy Playbook."""
    arch = PHYSICS_ARCHETYPES[primary_arch]
    scope = evidence_graph.get("dataset_scope") or {}
    dom = evidence_graph.get("unified_domain") or {}
    dom_key = str(dom.get("domain_key", "general_operations"))
    vocab = dom.get("vocab") or {}
    mv = evidence_graph.get("multivariate_causal") or {}
    chain = mv.get("causal_chain") or {}
    triage = mv.get("capacity_triage_curve") or []
    t10 = next((t for t in triage if t.get("top_pct_capacity") == 10), triage[0] if triage else None)
    existing_cols = list(scope.get("existing_columns") or [])
    is_pos_conv = str(scope.get("target_polarity") or "ADVERSE_FAILURE").upper() == "POSITIVE_CONVERSION"
    camp_econ = evidence_graph.get("campaign_unit_economics") or {}
    hygiene = evidence_graph.get("recommendation_safe_hygiene_anomalies")
    if hygiene is None:
        hygiene = evidence_graph.get("data_hygiene_anomalies") or {}
        _fg_det_cols = list((evidence_graph.get("feature_governance") or {}).get("forbidden_column_names") or [])
        if _fg_det_cols:
            try:
                try:
                    from .feature_governance import sanitize_hygiene_anomalies_for_recommendations
                except ImportError:
                    from feature_governance import sanitize_hygiene_anomalies_for_recommendations
                hygiene = sanitize_hygiene_anomalies_for_recommendations(hygiene, _fg_det_cols) or {}
            except Exception:
                pass

    ent_en = vocab.get("entity_en", "records")
    ent_sg_en = vocab.get("entity_sg_en", "record")
    ent_hi = vocab.get("entity_hi", "रिकॉर्ड्स")
    owner_role = vocab.get("action_owner_en", "Operations Leadership").title()
    is_fin = bool(scope.get("is_financial", False))
    sym = scope.get("unit_symbol") or "$"

    prim_ind = chain.get("primary_independent_driver") or {}
    sec_ind = chain.get("secondary_mechanism") or {}
    proxy_shield = chain.get("top_confounded_proxy")
    prot_bench = chain.get("top_protective_benchmark")

    if prim_ind:
        _op1 = "" if prim_ind.get("feature_type") == "numeric_cliff" else "= "
        cohort_str = f"{prim_ind.get('dimension')} {_op1}{prim_ind.get('segment')}".strip()
        cohort_rate = float(prim_ind.get("unadjusted_rate_pct", 0.0))
        rest_rate = float(prim_ind.get("rest_rate_pct", 0.0))
        adj_or = float(prim_ind.get("adjusted_odds_ratio", 1.0))
        excess_ev = float(prim_ind.get("excess_events_est", 0.0))
    else:
        cohort_str = str((strat_dossier or {}).get("high_risk_segment") or "Top Risk Segment")
        cohort_rate = float((strat_dossier or {}).get("high_risk_rate", 0.0))
        rest_rate = float((strat_dossier or {}).get("rest_rate", 0.0))
        adj_or = float((strat_dossier or {}).get("relative_risk_multiplier", 1.0))
        excess_ev = float((strat_dossier or {}).get("excess_events", 0.0))

    # ONLY override excess_ev from strat_dossier when the dossier targets the EXACT SAME segment (fixes HR 21 vs 92 mismatch!)
    _sd_seg = str((strat_dossier or {}).get("high_risk_segment") or "").strip().lower()
    _prim_seg = str(prim_ind.get("segment") or "").strip().lower()
    _cohort_matches_dossier = bool(not prim_ind or (_sd_seg and _prim_seg and _sd_seg == _prim_seg))
    if _cohort_matches_dossier and strat_dossier and float(strat_dossier.get("excess_events", 0.0)) > 0:
        excess_ev = float(strat_dossier["excess_events"])

    if sec_ind:
        _op2 = "" if sec_ind.get("feature_type") == "numeric_cliff" else "= "
        mech_str = f"{sec_ind.get('dimension')} {_op2}{sec_ind.get('segment')}".strip()
    else:
        mech_str = "peak vulnerability threshold"

    unit_roi = _extract_unit_roi(excess_ev, unit_failure_cost, sym, ent_sg_en)

    # Impact formatting strictly grounded in physical events of the EXACT active target_cohort
    p_list = (strat_dossier or {}).get("strategic_pathways") or []
    def _phase_imp(idx: int, pct: float) -> Tuple[str, str]:
        if _cohort_matches_dossier and idx < len(p_list) and p_list[idx].get("projected_friction_reduction"):
            raw = str(p_list[idx]["projected_friction_reduction"])
            if unit_roi and not is_fin:
                u_key = ("phase1_25pct_savings", "phase2_60pct_savings", "phase3_100pct_savings")[idx]
                raw_en = f"{raw} (~{unit_roi['currency_symbol']}{unit_roi[u_key]:,.0f} user-supplied unit cost impact)"
                return raw_en, raw_en
            return raw, raw
        ev_k = max(1, int(round(excess_ev * pct)))
        if unit_roi and not is_fin:
            u_key = ("phase1_25pct_savings", "phase2_60pct_savings", "phase3_100pct_savings")[idx]
            s_val = f"~{ev_k:,} {ent_en} prevented (~{unit_roi['currency_symbol']}{unit_roi[u_key]:,.0f} at user unit cost)"
            return s_val, s_val
        return f"~{ev_k:,} avoidable {ent_en} prevented ({int(pct*100)}% excess-risk compression)", f"लगभग {ev_k:,} अतिरिक्त {ent_hi} बचाए जा सकते हैं ({int(pct*100)}% कमी)"

    imp1_en, imp1_hi = _phase_imp(0, 0.25)
    imp2_en, imp2_hi = _phase_imp(1, 0.60)
    imp3_en, imp3_hi = _phase_imp(2, 1.00)

    # Executive diagnosis
    t10_bit_en = (
        f" Focusing exclusively on the Top-10% joint-propensity queue (~{t10['flagged_records_est']:,} {ent_en}) yields "
        f"{t10['precision_pct']:.1f}% conversion ({t10['lift_vs_baseline']:.2f}× lift)."
        if (t10 and is_pos_conv)
        else (
            f" Focusing exclusively on the Top-10% joint-risk queue (~{t10['flagged_records_est']:,} {ent_en}) yields "
            f"{t10['precision_pct']:.1f}% precision ({t10['lift_vs_baseline']:.2f}× lift)."
            if t10
            else ""
        )
    )
    t10_bit_hi = (
        f" सिर्फ़ Top-10% हाई-प्रॉपेंसिटी {ent_hi} (~{t10['flagged_records_est']:,}) को टारगेट करने से "
        f"{t10['precision_pct']:.1f}% कन्वर्ज़न ({t10['lift_vs_baseline']:.2f}× लिफ़्ट) मिलता है।"
        if (t10 and is_pos_conv)
        else (
            f" सिर्फ़ Top-10% हाई-रिस्क क्यू (~{t10['flagged_records_est']:,} {ent_hi}) पर फोकस करने से "
            f"{t10['precision_pct']:.1f}% सटीकता ({t10['lift_vs_baseline']:.2f}× लिफ़्ट) मिलती है।"
            if t10
            else ""
        )
    )
    if is_pos_conv:
        prot_bit_en = (
            f" Meanwhile, dead cohort `{prot_bench['dimension']} = {prot_bench['segment']}` converts at just {prot_bench['unadjusted_rate_pct']:.1f}% (Adjusted OR {prot_bench['adjusted_odds_ratio']:.2f}×) — stop spending outreach budget there."
            if prot_bench
            else ""
        )
        be_bit_en = (
            f" Exact break-even requires {camp_econ['breakeven_conversion_rate_pct']:.2f}% conversion (pilot blanket blast lost {camp_econ['pilot_net_profit']:+,.0f})."
            if isinstance(camp_econ, dict) and camp_econ.get("has_unit_economics")
            else ""
        )
        diag_en = (
            f"{arch['core_mechanism_en']} In your data, winning cohort `{cohort_str}` achieves {cohort_rate:.1f}% conversion vs {rest_rate:.1f}% rest "
            f"(Adjusted OR {adj_or:.2f}×) and compounds with `{mech_str}`.{t10_bit_en}{be_bit_en}{prot_bit_en}"
        )
        diag_hi = (
            f"{arch['core_mechanism_hi']} आपके डेटा में सबसे कामयाब सेगमेंट `{cohort_str}` {cohort_rate:.1f}% कन्वर्ज़न देता है (बाकी {rest_rate:.1f}%; "
            f"Adjusted OR {adj_or:.2f}×) और `{mech_str}` के साथ और तेज़ नतीजे देता है।{t10_bit_hi}"
        )
    else:
        prot_bit_en = (
            f" Meanwhile, `{prot_bench['dimension']} = {prot_bench['segment']}` proves what works ({prot_bench['unadjusted_rate_pct']:.1f}% rate; Adjusted OR {prot_bench['adjusted_odds_ratio']:.2f}×)."
            if prot_bench
            else ""
        )
        diag_en = (
            f"{arch['core_mechanism_en']} In your data, `{cohort_str}` ({cohort_rate:.1f}% vs {rest_rate:.1f}% rest; "
            f"Adjusted OR {adj_or:.2f}×) compounds with `{mech_str}`.{t10_bit_en}{prot_bit_en}"
        )
        diag_hi = (
            f"{arch['core_mechanism_hi']} आपके डेटा में `{cohort_str}` ({cohort_rate:.1f}% vs बाकी {rest_rate:.1f}%; "
            f"Adjusted OR {adj_or:.2f}×) और `{mech_str}` मिलकर सबसे बड़ा नुकसान पैदा कर रहे हैं।{t10_bit_hi}"
        )

    hygiene_note_en = ""
    hygiene_note_hi = ""
    if isinstance(hygiene, dict) and hygiene.get("summary_en") and hygiene.get("anomalies") and is_pos_conv:
        hygiene_note_en = f" Data Hygiene Alert: {hygiene['anomalies'][0]['detail_en'].replace('**', '')}"
        hygiene_note_hi = f" डेटा सफ़ाई अलर्ट: {hygiene['anomalies'][0]['detail_hi'].replace('**', '')}"

    if proxy_shield:
        conf_en = (
            f"Do NOT over-react to `{proxy_shield['dimension']} = {proxy_shield['segment']}` in isolation: "
            f"while it looks elevated unadjusted ({proxy_shield['unadjusted_rate_pct']:.1f}%), multivariate control drops its "
            f"independent Adjusted OR to {proxy_shield['adjusted_odds_ratio']:.2f}× — fix `{cohort_str}` first.{hygiene_note_en}"
        )
        conf_hi = (
            f"`{proxy_shield['dimension']} = {proxy_shield['segment']}` को अकेले ब्लॉक न करें: ऊपर से यह "
            f"{proxy_shield['unadjusted_rate_pct']:.1f}% दिखता है, लेकिन अन्य कारक कंट्रोल करने पर इसका स्वतंत्र असर "
            f"सिर्फ़ {proxy_shield['adjusted_odds_ratio']:.2f}× रह जाता है — पहले `{cohort_str}` सुधारें।{hygiene_note_hi}"
        )
    elif is_pos_conv and prot_bench:
        conf_en = (
            f"Stop blanket blasting dead sub-break-even cohorts such as `{prot_bench['dimension']} = {prot_bench['segment']}` ({prot_bench['unadjusted_rate_pct']:.1f}% conversion); "
            f"concentrate outreach strictly on `{cohort_str}` and the Top-10% propensity queue.{hygiene_note_en}"
        )
        conf_hi = (
            f"`{prot_bench['dimension']} = {prot_bench['segment']}` ({prot_bench['unadjusted_rate_pct']:.1f}% कन्वर्ज़न) जैसे कमज़ोर ग्रुप्स पर फालतू खर्च बंद करें; "
            f"बजट केवल `{cohort_str}` और Top-10% हाई-प्रॉपेंसिटी क्यू पर लगाएँ।{hygiene_note_hi}"
        )
    else:
        conf_en = f"Avoid blanket changes on low-leverage dimensions; concentrate interventions strictly on `{cohort_str}` and the Top-10% joint-risk queue.{hygiene_note_en}"
        conf_hi = f"कम असर वाले कॉलम पर बजट बर्बाद न करें; सीधा `{cohort_str}` और Top-10% हाई-रिस्क क्यू पर कार्रवाई करें।{hygiene_note_hi}"

    lv = _get_domain_adapted_levers(primary_arch, dom_key)
    roadmap = [
        {
            "phase": "Phase 1: Quick Win (Week 1–2)",
            "title_en": "Propensity Cherry-Picking & Break-Even Cutoff" if is_pos_conv else "Targeted Top-10% Pilot & Containment",
            "title_hi": "प्रॉपेंसिटी टारगेटिंग व ब्रेक-ईवन कटऑफ" if is_pos_conv else "Top-10% फोकस पायलट और तुरंत रोकथाम",
            "owner_role": owner_role,
            "target_cohort": cohort_str,
            "concrete_action_en": lv["phase1_en"].format(cohort=cohort_str, mechanism=mech_str),
            "concrete_action_hi": lv["phase1_hi"].format(cohort=cohort_str, mechanism=mech_str),
            "why_it_works_en": (
                f"Concentrates outreach strictly on highest-propensity responders (`{cohort_str}` + `{mech_str}`) above break-even while eliminating wasted spend on low-intent contacts."
                if is_pos_conv
                else f"Attacks the exact verified hotspot (`{cohort_str}` + `{mech_str}`) without disrupting the healthy {100.0 - float(scope.get('baseline_rate_pct', 0.0)):.1f}% baseline."
            ),
            "why_it_works_hi": (
                f"कमज़ोर ग्राहकों पर खर्च रोककर सीधा सबसे ज़्यादा खरीदने वाले `{cohort_str}` + `{mech_str}` पर फोकस करता है।"
                if is_pos_conv
                else f"बाकी सुरक्षित बिज़नेस को छेड़े बिना सीधे असली हॉटस्पॉट (`{cohort_str}` + `{mech_str}`) पर असर करता है।"
            ),
            "second_order_tradeoff_en": lv["phase1_tradeoff_en"],
            "second_order_tradeoff_hi": lv["phase1_tradeoff_hi"],
            "guardrail_kpi": lv["phase1_guardrail"],
            "expected_impact_en": (
                f"Flip negative blanket ROI into positive net profit by capturing top responders in `{cohort_str}` (+{int(round(excess_ev * 0.4)):,} targeted wins)"
                if is_pos_conv
                else imp1_en
            ),
            "expected_impact_hi": (
                f"फ़ालतू खर्च बंद कर `{cohort_str}` से तुरंत नेट प्रॉफ़िट उछाल (~{int(round(excess_ev * 0.4)):,} हाई-प्रॉपेंसिटी कन्वर्ज़न)"
                if is_pos_conv
                else imp1_hi
            ),
        },
        {
            "phase": "Phase 2: Operational Lever (Day 30–45)",
            "title_en": "High-Intent Scaling & Dead-Cohort Exclusion" if is_pos_conv else "Process, Buffer & Policy Calibration",
            "title_hi": "हाई-इंटेंट स्केलिंग व डेड-सेगमेंट बहिष्कार" if is_pos_conv else "प्रोसेस, बफ़र और नियम सुधार",
            "owner_role": f"{owner_role} + Finance Partner",
            "target_cohort": f"{cohort_str} × {mech_str}",
            "concrete_action_en": lv["phase2_en"].format(cohort=cohort_str, mechanism=mech_str),
            "concrete_action_hi": lv["phase2_hi"].format(cohort=cohort_str, mechanism=mech_str),
            "why_it_works_en": (
                f"Scales high-margin repeat responders (`{cohort_str}` × `{mech_str}`) while excluding unprofitable cohorts below break-even."
                if is_pos_conv
                else f"Eliminates the primary causal amplifier (`{mech_str}`), targeting 60% compression of avoidable excess risk."
            ),
            "why_it_works_hi": (
                f"`{cohort_str}` × `{mech_str}` के विजेताओं को बढ़ाकर घाटे वाले सेगमेंट से बजट बाहर निकालता है।"
                if is_pos_conv
                else f"समस्या को बढ़ाने वाले मुख्य कारण (`{mech_str}`) को नियंत्रित कर 60% अतिरिक्त जोखिम घटाता है।"
            ),
            "second_order_tradeoff_en": lv["phase2_tradeoff_en"],
            "second_order_tradeoff_hi": lv["phase2_tradeoff_hi"],
            "guardrail_kpi": lv["phase2_guardrail"],
            "expected_impact_en": (
                f"Unlock +{int(round(excess_ev * 0.6)):,} high-ROI conversions while pruning chronic negative-ROI cohorts"
                if is_pos_conv
                else imp2_en
            ),
            "expected_impact_hi": (
                f"+{int(round(excess_ev * 0.6)):,} अतिरिक्त लाभदायक कन्वर्ज़न और निगेटिव-ROI खर्च की पूर्ण बचत"
                if is_pos_conv
                else imp2_hi
            ),
        },
        {
            "phase": "Phase 3: Structural Transformation (Day 90–180)",
            "title_en": "Automated Propensity Scoring & Data Hygiene" if is_pos_conv else "Systemic Redesign to Baseline Parity",
            "title_hi": "ऑटोमेटेड प्रॉपेंसिटी स्कोरिंग व डेटा हाइजीन" if is_pos_conv else "स्थायी स्ट्रक्चरल बदलाव",
            "owner_role": dom.get("executive_persona", "Executive Leadership / COO"),
            "target_cohort": cohort_str,
            "concrete_action_en": lv["phase3_en"].format(cohort=cohort_str, mechanism=mech_str),
            "concrete_action_hi": lv["phase3_hi"].format(cohort=cohort_str, mechanism=mech_str),
            "why_it_works_en": (
                f"Institutionalizes pre-dispatch break-even scoring and outlier scrubbing so every campaign remains net profitable."
                if is_pos_conv
                else f"Eliminates structural vulnerability so `{cohort_str}` converges to the {rest_rate:.1f}% healthy rest-of-business parity."
            ),
            "why_it_works_hi": (
                f"हर कैंपेन से पहले ऑटोमेटेड स्कोरिंग और डेटा सफ़ाई से स्थायी सकारात्मक ROI सुनिश्चित होता है।"
                if is_pos_conv
                else f"जड़ से सिस्टम सुधार कर `{cohort_str}` को बाकी बिज़नेस के सामान्य {rest_rate:.1f}% स्तर पर लाता है।"
            ),
            "second_order_tradeoff_en": lv["phase3_tradeoff_en"],
            "second_order_tradeoff_hi": lv["phase3_tradeoff_hi"],
            "guardrail_kpi": lv["phase3_guardrail"],
            "expected_impact_en": (
                "Permanent transition from blanket-blast cash burn to disciplined positive-ROI lifecycle targeting"
                if is_pos_conv
                else imp3_en
            ),
            "expected_impact_hi": (
                "अंधाधुंध मार्केटिंग घाटे से निकलकर स्थायी मुनाफ़ेदार टारगेटिंग सिस्टम की स्थापना"
                if is_pos_conv
                else imp3_hi
            ),
        },
    ]

    raw_missing = [
        {"column_needed": col_n, "why_it_unlocks_10x_value": why_u}
        for col_n, why_u in arch["missing_data"]
    ]
    missing_unlocks = _filter_missing_unlocks(raw_missing, existing_cols)

    return {
        "schema_version": "11.0",
        "synthesis_mode": "OPERATIONAL_PHYSICS_DETERMINISTIC",
        "audited_fact_records": int(scope.get("total_rows", 0)),
        "is_financial": is_fin,
        "inferred_industry_and_model": dom.get("domain_name", "Enterprise Operations"),
        "business_context_supplied": str(business_context).strip() if business_context else None,
        "operational_physics_archetype": primary_arch,
        "operational_physics_label_en": arch["label_en"],
        "operational_physics_label_hi": arch["label_hi"],
        "secondary_physics_archetype": secondary_arch,
        "executive_diagnosis_en": diag_en,
        "executive_diagnosis_hi": diag_hi,
        "confounder_action_rule_en": conf_en,
        "confounder_action_rule_hi": conf_hi,
        "execution_roadmap": roadmap,
        "missing_data_unlocks": missing_unlocks,
        "unit_cost_roi_simulation": unit_roi,
        "grounding_verified": True,
        "grounding_notes": ["100% deterministic Operational Physics synthesis grounded in Canonical Evidence Graph & Mastermind Brain"],
    }


def verify_strategy_grounding(
    strategy: Dict[str, Any],
    evidence_graph: Dict[str, Any],
    unit_failure_cost: Optional[float] = None,
) -> Tuple[bool, List[str]]:
    """
    Zero-Hallucination Claim & Number Lock (shared by V10/V11 Strategist and Guard Check 21).
    Ensures strategies NEVER fabricate currency on non-financial data, NEVER suggest
    modifying immutable geo/ID columns, NEVER leak wrong-domain jargon, and NEVER
    ask for missing_data_unlocks that ALREADY exist in the dataset!
    """
    violations: List[str] = []
    scope = evidence_graph.get("dataset_scope") or {}
    dom = evidence_graph.get("unified_domain") or {}
    dom_key = str(dom.get("domain_key", ""))
    t_low = str(scope.get("target_col") or "").lower()
    existing_cols = list(scope.get("existing_columns") or [])
    is_fin = bool(scope.get("is_financial", False))
    camp_econ = evidence_graph.get("campaign_unit_economics") or {}
    has_camp_econ = bool(isinstance(camp_econ, dict) and camp_econ.get("has_unit_economics"))
    allow_currency = is_fin or has_camp_econ or (unit_failure_cost is not None and unit_failure_cost > 0)

    # 1. Structural completeness (allow safety-halt structure when target_polarity == UNRESOLVED)
    if str(strategy.get("polarity_status") or "").upper() == "UNRESOLVED" or strategy.get("requires_human_confirmation") is True:
        if any(str(ph.get("phase") or "").startswith("Phase ") for ph in (strategy.get("execution_roadmap") or [])):
            violations.append("UNRESOLVED polarity safety breach: prescriptive Phase 1/2/3 roadmap MUST NOT be emitted.")
        return (len(violations) == 0), violations

    roadmap = strategy.get("execution_roadmap") or []
    if len(roadmap) < 3:
        violations.append(f"Incomplete execution_roadmap: expected 3 phases, got {len(roadmap)}.")
    for idx, ph in enumerate(roadmap[:3], 1):
        for req_k in ("owner_role", "concrete_action_en", "second_order_tradeoff_en", "guardrail_kpi"):
            if not str(ph.get(req_k) or "").strip():
                violations.append(f"Phase {idx} missing required field '{req_k}'.")

    # 2. Scan all prose for banned advice, wrong-domain jargon, or fabricated currency
    blob_parts = [
        str(strategy.get("executive_diagnosis_en") or ""),
        str(strategy.get("executive_diagnosis_hi") or ""),
        str(strategy.get("confounder_action_rule_en") or ""),
        str(strategy.get("confounder_action_rule_hi") or ""),
    ]
    for ph in roadmap:
        for k in (
            "title_en", "title_hi", "target_cohort",
            "concrete_action_en", "concrete_action_hi",
            "why_it_works_en", "why_it_works_hi",
            "second_order_tradeoff_en", "second_order_tradeoff_hi",
            "expected_impact_en", "expected_impact_hi", "guardrail_kpi",
        ):
            blob_parts.append(str(ph.get(k) or ""))
    full_blob = " \n ".join(blob_parts)
    low_blob = full_blob.lower()

    # Deterministic Forbidden Post-Event Feature Governance Check
    _fg_reg = evidence_graph.get("feature_governance") or {}
    if _fg_reg.get("forbidden_post_event_features"):
        try:
            try:
                from .feature_governance import audit_text_for_forbidden_features
            except ImportError:
                from feature_governance import audit_text_for_forbidden_features
            fg_hits = audit_text_for_forbidden_features(
                full_blob,
                _fg_reg,
                artifact_name="universal_strategy_playbook.json",
                strict_recommendation_zone=True,
            )
            for hit in fg_hits:
                violations.append(
                    f"Forbidden post-event feature '{hit['feature']}' referenced in recommendation "
                    f"({hit['artifact']}): '{hit['snippet']}'."
                )
        except Exception:
            pass

    # Check immutable geo/ID control advice
    for bad_geo in ("longitude", "latitude", "heading_deg", "displaced_threshold", "airport_ref", "le_ident", "he_ident"):
        if re.search(rf"(?:reduce|lower|keep|change|adjust|move|cap)\s+[^.\n]{{0,30}}{re.escape(bad_geo)}", low_blob):
            violations.append(f"Uncontrollable geo/ID advice detected referencing '{bad_geo}'.")

    # Check wrong-domain D2C WhatsApp copy on non-commerce
    if dom_key not in ("d2c_ecommerce", "general_operations"):
        if "whatsapp customer now to confirm order" in low_blob or "confirm order & prevent return" in low_blob:
            violations.append(f"Wrong-domain D2C copy leaked onto '{dom_key}' strategy.")

    # Check wrong-domain SaaS jargon on HR Workforce
    if dom_key == "hr_workforce":
        for bad_saas in ("ltv/cac", "net revenue retention", "(nrr)", "csm/hr", "renewal/exit windows"):
            if bad_saas in low_blob:
                violations.append(f"Wrong-domain SaaS jargon ('{bad_saas}') leaked onto HR Workforce strategy.")

    # Check wrong-intent intake OTP gate on Customer/Employee Churn
    if any(k in t_low for k in ("churn", "exited", "attrition")):
        if "otp / document / eligibility gate" in low_blob:
            violations.append(f"Wrong-intent intake OTP/document gate recommended on existing-entity retention target '{scope.get('target_col')}'.")

    # Check redundant missing_data_unlocks asking for columns ALREADY present in dataset
    if existing_cols:
        try:
            try:
                from .mastermind_cognitive_brain import unlock_overlaps_existing_columns
            except ImportError:
                from mastermind_cognitive_brain import unlock_overlaps_existing_columns
            for u in (strategy.get("missing_data_unlocks") or []):
                cn = str(u.get("column_needed") or "").strip()
                hit = unlock_overlaps_existing_columns(cn, existing_cols)
                if hit:
                    violations.append(f"Redundant missing_data_unlock '{cn}' already exists in dataset as '{hit}'.")
        except Exception:
            pass

    # Check fabricated currency on non-financial dataset OR unverified currency ($) leaks
    _fin_led_st = evidence_graph.get("financial_semantic_ledger") or {}
    _curr_ver_st = bool(_fin_led_st.get("currency_verified", scope.get("currency_verified", is_fin)))
    if not allow_currency:
        if re.search(r"(?:\$|₹|€|£)\s*\d[\d,\.]*", full_blob):
            violations.append("Fabricated currency figure detected on non-financial dataset without user unit cost.")
    elif (not _curr_ver_st) and (unit_failure_cost is None or unit_failure_cost <= 0):
        _scrubbed_st = re.sub(r"\$0(?:\.0+)?\s*(?:CapEx|Spend Advisory)", "", full_blob, flags=re.IGNORECASE)
        if re.search(r"(?<![A-Za-z0-9_\\])\$\s*[1-9]\d*(?:,\d+)*(?:\.\d+)?", _scrubbed_st) or re.search(r"\bUSD\b", _scrubbed_st):
            violations.append("Unverified-currency violation in strategy: emitted '$' or 'USD' when currency_verified=False (must use 'MU' / 'monetary units (MU)').")

    # Check row count fidelity
    rep_rows = int(strategy.get("audited_fact_records", -1))
    true_rows = int(scope.get("total_rows", 0))
    if rep_rows >= 0 and true_rows > 0 and rep_rows != true_rows:
        violations.append(f"Row count drift in strategy: {rep_rows:,} != {true_rows:,}.")

    return (len(violations) == 0), violations


def _try_llm_universal_synthesis(
    evidence_graph: Dict[str, Any],
    base_playbook: Dict[str, Any],
    mastermind_graph: Optional[Dict[str, Any]] = None,
    business_context: Optional[str] = None,
    unit_failure_cost: Optional[float] = None,
) -> Optional[Dict[str, Any]]:
    """
    Calls our rate-limited Gemini pool on ONLY the PII-scrubbed, DuckDB-verified
    Evidence Graph + V11.0 Principal Mastermind Cognitive Graph to generate
    domain-authentic, first-principles McKinsey/COO strategy for ANY business.
    """
    # Respect explicit offline / test opt-out flags cleanly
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
    mv = evidence_graph.get("multivariate_causal") or {}
    _fg_llm = evidence_graph.get("feature_governance") or {}
    _forb_cols_set = {str(c).lower().strip() for c in (_fg_llm.get("forbidden_column_names") or []) if c}
    _raw_existing = list(scope.get("existing_columns") or [])
    existing_cols = [c for c in _raw_existing if str(c).lower().strip() not in _forb_cols_set]
    _hyg_for_llm = evidence_graph.get("recommendation_safe_hygiene_anomalies") or evidence_graph.get("data_hygiene_anomalies")
    if _forb_cols_set:
        try:
            try:
                from .feature_governance import sanitize_hygiene_anomalies_for_recommendations
            except ImportError:
                from feature_governance import sanitize_hygiene_anomalies_for_recommendations
            _hyg_for_llm = sanitize_hygiene_anomalies_for_recommendations(_hyg_for_llm, list(_forb_cols_set))
        except Exception:
            pass
    _fin_led_llm = evidence_graph.get("financial_semantic_ledger") or {}
    _curr_ver_llm = bool(_fin_led_llm.get("currency_verified", scope.get("currency_verified", False)))
    _curr_disp_llm = _fin_led_llm.get("currency_display") or {}

    compact_packet = {
        "dataset_scope": {k: v for k, v in scope.items() if k != "existing_columns"},
        "existing_columns_ALREADY_IN_DATASET": existing_cols,
        "forbidden_post_event_features_DO_NOT_RECOMMEND": [
            {"column": e.get("column"), "reason": e.get("reason")}
            for e in (_fg_llm.get("forbidden_post_event_features") or [])
        ],
        "detected_domain": (evidence_graph.get("unified_domain") or {}).get("domain_name"),
        "operational_physics_archetype": base_playbook["operational_physics_archetype"],
        "secondary_physics_archetype": base_playbook["secondary_physics_archetype"],
        "synthesized_features": evidence_graph.get("synthesized_features", []),
        "independent_drivers_unified": (mv.get("independent_drivers") or [])[:6],
        "independent_numeric_cliffs": (mv.get("independent_numeric_drivers") or [])[:4],
        "nonlinear_paradoxes": (mv.get("nonlinear_paradoxes") or [])[:3],
        "protective_benchmarks_what_works": (mv.get("protective_benchmarks") or [])[:3],
        "confounded_proxies": (mv.get("confounded_proxies") or [])[:3],
        "causal_chain": mv.get("causal_chain"),
        "capacity_triage_curve": mv.get("capacity_triage_curve", []),
        "mastermind_hypotheses_H1_to_H5": (mastermind_graph or {}).get("mind_3_data_scientist_hypotheses", []),
        "mastermind_linked_trace": (mastermind_graph or {}).get("mind_4_problem_solver_trace", []),
        "unit_cost_roi_simulation": base_playbook.get("unit_cost_roi_simulation"),
        "target_polarity": scope.get("target_polarity", "ADVERSE_FAILURE"),
        "currency_verified": _curr_ver_llm,
        "currency_unit_label": _curr_disp_llm.get("unit_label_en") or ("monetary units (MU)" if not _curr_ver_llm else scope.get("unit_symbol")),
        "campaign_unit_economics": evidence_graph.get("campaign_unit_economics"),
        "data_hygiene_anomalies": _hyg_for_llm,
        "domain_world_model": {
            k: (evidence_graph.get("domain_world_model") or {}).get(k)
            for k in (
                "entity_grain", "allowed_action_channels", "forbidden_action_channels",
                "channel_guardrail_en", "in_flight_behavioral_columns", "domain_paradoxes",
                "operating_model_title_en", "sourcing_and_supply_origin_en",
                "cash_conversion_physics", "hidden_operational_leaks",
                "human_behavior_mechanics", "supply_chain_ripple_rules",
            )
        } | ({
            "value_chain_audit": {
                k: ((evidence_graph.get("domain_world_model") or {}).get("value_chain_audit") or {}).get(k)
                for k in ("observed_stages", "blind_spot_stages", "value_chain_coverage_pct")
            }
        } if isinstance((evidence_graph.get("domain_world_model") or {}).get("value_chain_audit"), dict) else {}),
        "founder_business_context": business_context or "Not provided — infer business model from verified column semantics.",
    }

    sys_instr = (
        "You are a combined Principal Data Scientist, Senior Business Analyst, and McKinsey COO Mastermind. "
        "You will receive a 100% DuckDB-verified JSON evidence packet + 4-Mind Cognitive Hypotheses (H1-H5) from ANY business in the world. "
        "STRICT RULES:\n"
        "1. NEVER invent any number, percentage, or multiplier not in the JSON packet.\n"
        "2. Check `target_polarity` FIRST: if `target_polarity == POSITIVE_CONVERSION` (e.g. Response=1, Subscribed=yes, Purchased=1), high-rate segments are WINNERS to target/scale and low-rate segments (`protective_benchmarks`) are DEAD cohorts to stop blasting — NEVER invert them! If `campaign_unit_economics.has_unit_economics` is true, cite exact break-even conversion rate (`C/R`) and pilot vs targeted net profit.\n"
        "3. Check `domain_world_model`: (a) NEVER recommend `forbidden_action_channels` (e.g. NO manual/outbound call queues on `ANONYMOUS_WEB_SESSION`!); (b) For `in_flight_behavioral_columns` (`PageValues`, `ExitRates`), explicitly separate Track A (Pre-Click Acquisition) from Track B (Live In-Session UX Trigger) and warn against blanket coupon cannibalization on organic buyers; (c) Honor every `domain_paradoxes` rule (NEVER say 'stop selling' a high-ARPU flagship tier like `Fiber optic` — fix QoS & annual contract retention instead!); (d) Reason across the full supply chain (`sourcing_and_supply_origin_en`, `human_behavior_mechanics`, `supply_chain_ripple_rules`) and explicitly note any unobserved supply-chain stages listed in `value_chain_audit.blind_spot_stages`.\n"
        "4. STRICT FORBIDDEN POST-EVENT FEATURE LOCK: NEVER recommend, target, filter, threshold, or winsorize ANY feature in `forbidden_post_event_features_DO_NOT_RECOMMEND` (either directly or indirectly — e.g. NEVER recommend call `duration` winsorization, `talk time`, or `call length` rules when `duration` is forbidden!).\n"
        "5. ALWAYS weave together BOTH categorical independent drivers AND continuous numeric cliffs AND non-linear paradoxes.\n"
        "6. NEVER request a column in `missing_data_unlocks` that ALREADY EXISTS in `existing_columns_ALREADY_IN_DATASET` (or is a synonym of one)!\n"
        "7. Currency truth lock: If `currency_verified` is false and `campaign_unit_economics.has_unit_economics` is true, format ALL monetary values as `MU` (`monetary units (MU)`) and NEVER emit `$` or `USD`. If dataset_scope.is_financial is false AND unit_cost_roi_simulation is null AND campaign_unit_economics.has_unit_economics is not true, NEVER write any currency symbol ($/₹/€/£) or dollar estimates.\n"
        "8. NEVER recommend changing immutable geographic coordinates (latitude/longitude/heading) or IDs, and NEVER mix wrong-domain jargon (no SaaS CSM/NRR on HR; no OTP intake on customer churn).\n"
        "9. Return ONLY valid JSON matching the exact requested keys — no markdown fences, no commentary."
    )

    user_prompt = (
        "Generate a deep, execution-ready Mastermind Business Strategy JSON grounded STRICTLY in this verified evidence:\n"
        f"{json.dumps(compact_packet, ensure_ascii=False)}\n\n"
        "Return JSON with EXACT keys:\n"
        "{\n"
        '  "inferred_industry_and_model": "Specific real-world industry & operating model",\n'
        '  "executive_diagnosis_en": "2-4 crisp sentences connecting the #1 independent driver, continuous cliff / non-linear paradox, compound hotspot, and protective benchmark using exact verified numbers",\n'
        '  "executive_diagnosis_hi": "Same diagnosis in natural, easy business Hinglish (Devanagari or Roman Hindi with English business terms)",\n'
        '  "confounder_action_rule_en": "Explicit rule on what NOT to over-react to based on confounded_proxies (or low-leverage dims)",\n'
        '  "confounder_action_rule_hi": "Same confounder rule in natural Hinglish",\n'
        '  "execution_roadmap": [\n'
        '    {"phase": "Phase 1: Quick Win (Week 1-2)", "title_en": "...", "title_hi": "...", "owner_role": "...", "target_cohort": "...", "concrete_action_en": "...", "concrete_action_hi": "...", "why_it_works_en": "...", "why_it_works_hi": "...", "second_order_tradeoff_en": "...", "second_order_tradeoff_hi": "...", "guardrail_kpi": "...", "expected_impact_en": "...", "expected_impact_hi": "..."},\n'
        '    {"phase": "Phase 2: Operational Lever (Day 30-45)", ...},\n'
        '    {"phase": "Phase 3: Structural Transformation (Day 90-180)", ...}\n'
        "  ],\n"
        '  "missing_data_unlocks": [\n'
        '    {"column_needed": "TRULY missing column NOT in existing_columns_ALREADY_IN_DATASET", "why_it_unlocks_10x_value": "..."},\n'
        '    {"column_needed": "...", "why_it_unlocks_10x_value": "..."},\n'
        '    {"column_needed": "...", "why_it_unlocks_10x_value": "..."}\n'
        "  ]\n"
        "}"
    )

    try:
        client = PacedGeminiClient(quiet=True)
        if not getattr(client, "api_keys", None):
            return None
        raw_text = client.generate_content_tiered(
            contents=user_prompt,
            system_instruction=sys_instr,
            tier="fast",
            max_retries=3,
        )
        if not raw_text:
            return None
        # Strip accidental markdown code fences
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(raw_text).strip(), flags=re.IGNORECASE)
        m_json = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
        if not m_json:
            return None
        parsed = json.loads(m_json.group(0))
        if not isinstance(parsed, dict) or not isinstance(parsed.get("execution_roadmap"), list):
            return None

        merged = dict(base_playbook)
        for k in (
            "inferred_industry_and_model",
            "executive_diagnosis_en",
            "executive_diagnosis_hi",
            "confounder_action_rule_en",
            "confounder_action_rule_hi",
            "execution_roadmap",
            "missing_data_unlocks",
        ):
            if parsed.get(k):
                merged[k] = parsed[k]

        # Backfill any missing minor phase fields from base_playbook so transient 1-key omissions never force full fallback
        if isinstance(merged.get("execution_roadmap"), list) and len(merged["execution_roadmap"]) >= 3:
            for idx in range(3):
                ph_m = merged["execution_roadmap"][idx]
                ph_b = base_playbook["execution_roadmap"][idx]
                if isinstance(ph_m, dict):
                    for req_k in ("phase", "title_en", "title_hi", "owner_role", "target_cohort", "concrete_action_en", "concrete_action_hi", "why_it_works_en", "why_it_works_hi", "second_order_tradeoff_en", "second_order_tradeoff_hi", "guardrail_kpi", "expected_impact_en", "expected_impact_hi"):
                        if not str(ph_m.get(req_k) or "").strip():
                            ph_m[req_k] = ph_b.get(req_k, "")

        # Auto-filter any LLM missing_data_unlocks that redundantly overlap existing_columns!
        if existing_cols and isinstance(merged.get("missing_data_unlocks"), list):
            merged["missing_data_unlocks"] = _filter_missing_unlocks(
                merged["missing_data_unlocks"],
                existing_cols,
                fallback_pool=PHYSICS_ARCHETYPES[base_playbook["operational_physics_archetype"]]["missing_data"],
            )

        merged["schema_version"] = "11.0"
        merged["synthesis_mode"] = "NEURO_SYMBOLIC_GEMINI_GROUNDED"

        ok, violations = verify_strategy_grounding(merged, evidence_graph, unit_failure_cost=unit_failure_cost)
        if ok:
            merged["grounding_verified"] = True
            merged["grounding_notes"] = ["V11.0 Mastermind Gemini Strategist output passed 100% of Zero-Hallucination Claim, Domain, Currency & Feature Governance Locks"]
            return merged
        else:
            # Retry once with explicit violation feedback before clean deterministic fallback
            print(f"    [!] V11 Strategist Critic rejected LLM draft ({len(violations)} issues: {violations[:2]}) -> retrying once with strict rejection feedback.")
            retry_prompt = (
                user_prompt
                + "\n\nCRITICAL CORRECTION REQUIRED — YOUR PREVIOUS DRAFT FAILED DETERMINISTIC GOVERNANCE AUDIT WITH THESE VIOLATIONS:\n"
                + "\n".join(f"- {v}" for v in violations)
                + "\nRegenerate valid JSON fixing ALL violations above completely."
            )
            raw_retry = client.generate_content_tiered(
                contents=retry_prompt,
                system_instruction=sys_instr,
                tier="fast",
                max_retries=2,
            )
            if raw_retry:
                cleaned_r = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(raw_retry).strip(), flags=re.IGNORECASE)
                m_r = re.search(r"\{.*\}", cleaned_r, flags=re.DOTALL)
                if m_r:
                    parsed_r = json.loads(m_r.group(0))
                    if isinstance(parsed_r, dict) and isinstance(parsed_r.get("execution_roadmap"), list):
                        merged_r = dict(base_playbook)
                        for k in ("inferred_industry_and_model", "executive_diagnosis_en", "executive_diagnosis_hi", "confounder_action_rule_en", "confounder_action_rule_hi", "execution_roadmap", "missing_data_unlocks"):
                            if parsed_r.get(k):
                                merged_r[k] = parsed_r[k]
                        if isinstance(merged_r.get("execution_roadmap"), list) and len(merged_r["execution_roadmap"]) >= 3:
                            for idx in range(3):
                                ph_m = merged_r["execution_roadmap"][idx]
                                ph_b = base_playbook["execution_roadmap"][idx]
                                if isinstance(ph_m, dict):
                                    for req_k in ("phase", "title_en", "title_hi", "owner_role", "target_cohort", "concrete_action_en", "concrete_action_hi", "why_it_works_en", "why_it_works_hi", "second_order_tradeoff_en", "second_order_tradeoff_hi", "guardrail_kpi", "expected_impact_en", "expected_impact_hi"):
                                        if not str(ph_m.get(req_k) or "").strip():
                                            ph_m[req_k] = ph_b.get(req_k, "")
                        if _raw_existing and isinstance(merged_r.get("missing_data_unlocks"), list):
                            merged_r["missing_data_unlocks"] = _filter_missing_unlocks(
                                merged_r["missing_data_unlocks"],
                                _raw_existing,
                                fallback_pool=PHYSICS_ARCHETYPES[base_playbook["operational_physics_archetype"]]["missing_data"],
                            )
                        merged_r["schema_version"] = "11.0"
                        merged_r["synthesis_mode"] = "NEURO_SYMBOLIC_GEMINI_GROUNDED"
                        ok_r, viols_r = verify_strategy_grounding(merged_r, evidence_graph, unit_failure_cost=unit_failure_cost)
                        if ok_r:
                            merged_r["grounding_verified"] = True
                            merged_r["grounding_notes"] = ["V11.0 Mastermind Gemini Strategist passed retry governance verification"]
                            return merged_r
                        print(f"    [!] V11 Strategist Critic rejected retry ({viols_r[:2]}) -> clean Operational Physics fallback.")
            return None
    except Exception as exc:
        print(f"    [*] V11 Strategist offline/fallback ({type(exc).__name__}) -> using deterministic Operational Physics Playbook.")
        return None


def render_universal_strategy_markdown(strategy: Dict[str, Any]) -> Tuple[str, str]:
    """Renders crisp EN & Hinglish strategy sections for Plain Business Summary & Dossier."""
    en_lines = [
        "\n### 8. Universal Principal Business Strategist Playbook (V10.0 — Execution-Ready)",
        f"- **Operational Physics Archetype**: **{strategy.get('operational_physics_label_en')}** | *Business Model*: {strategy.get('inferred_industry_and_model')}",
        f"- **Real-World Operational Mechanism**: {strategy.get('executive_diagnosis_en')}",
        f"- **What NOT To Do (Confounder Guardrail)**: {strategy.get('confounder_action_rule_en')}",
    ]
    hi_lines = [
        "\n### 8. असली बिज़नेस सॉल्यूशन और एक्शन प्लेबुक (V10.0 Principal Strategist)",
        f"- **ऑपरेशनल पैटर्न**: **{strategy.get('operational_physics_label_hi')}** | *बिज़नेस मॉडल*: {strategy.get('inferred_industry_and_model')}",
        f"- **ज़मीनी कारण (Operational Mechanism)**: {strategy.get('executive_diagnosis_hi')}",
        f"- **क्या नहीं करना है (Confounder Guardrail)**: {strategy.get('confounder_action_rule_hi')}",
    ]

    def _clean_sent(text: Any) -> str:
        s = str(text or "").strip()
        if not s:
            return ""
        return s if s[-1] in ".।!?" else f"{s}."

    for ph in (strategy.get("execution_roadmap") or []):
        en_lines.append(
            f"- **{ph.get('phase')} — {ph.get('title_en')}** *(Owner: {ph.get('owner_role')})*: "
            f"{ph.get('concrete_action_en')} "
            f"**Impact**: {_clean_sent(ph.get('expected_impact_en'))} "
            f"*Trade-Off*: {ph.get('second_order_tradeoff_en')} "
            f"*Guardrail KPI*: `{ph.get('guardrail_kpi')}`."
        )
        hi_lines.append(
            f"- **{ph.get('phase')} — {ph.get('title_hi') or ph.get('title_en')}** *(ज़िम्मेदारी: {ph.get('owner_role')})*: "
            f"{ph.get('concrete_action_hi') or ph.get('concrete_action_en')} "
            f"**असर**: {_clean_sent(ph.get('expected_impact_hi') or ph.get('expected_impact_en'))} "
            f"*ट्रेड-ऑफ़*: {ph.get('second_order_tradeoff_hi') or ph.get('second_order_tradeoff_en')} "
            f"*गार्डरेल KPI*: `{ph.get('guardrail_kpi')}`."
        )

    unlocks = strategy.get("missing_data_unlocks") or []
    if unlocks:
        en_lines.append("- **Next-Level Data Unlocks (Add These Columns Next Time for 10× Deeper Causality)**:")
        hi_lines.append("- **अगली बार ये कॉलम जोड़ें (10× ज़्यादा सटीक रणनीति के लिए)**:")
        for u in unlocks[:3]:
            en_lines.append(f"  - `{u.get('column_needed')}`: {u.get('why_it_unlocks_10x_value')}")
            hi_lines.append(f"  - `{u.get('column_needed')}`: {u.get('why_it_unlocks_10x_value')}")

    return "\n".join(en_lines), "\n".join(hi_lines)


def build_and_persist_universal_strategy(
    evidence_graph: Dict[str, Any],
    out_dir: Path | str,
    strat_dossier: Optional[Dict[str, Any]] = None,
    omni_report: Optional[Dict[str, Any]] = None,
    cliffs: Optional[List[Dict[str, Any]]] = None,
    blueprint: Optional[Dict[str, Any]] = None,
    use_llm: bool = True,
) -> Dict[str, Any]:
    """
    Master V10.0 entry point: classifies operational physics, optionally runs
    math-locked Gemini Principal Strategist with Guard verification, and
    persists `universal_strategy_playbook.json` inside `out_dir`.
    """
    out_path = Path(out_dir).resolve()
    bp = dict(blueprint or {})
    # Auto-load optional founder context & unit failure cost sidecar submitted via Upload UI
    _uctx_path = out_path / "user_context.json"
    if _uctx_path.exists():
        try:
            _uctx = json.loads(_uctx_path.read_text(encoding="utf-8"))
            if isinstance(_uctx, dict):
                if _uctx.get("business_context") and not bp.get("business_context"):
                    bp["business_context"] = str(_uctx["business_context"])[:500]
                if _uctx.get("unit_failure_cost") and not bp.get("unit_failure_cost"):
                    bp["unit_failure_cost"] = _uctx["unit_failure_cost"]
        except Exception:
            pass
    business_context = bp.get("business_context")
    raw_uc = bp.get("unit_failure_cost")
    unit_failure_cost: Optional[float] = None
    if raw_uc is not None and str(raw_uc).strip() != "":
        try:
            v = float(raw_uc)
            if v > 0:
                unit_failure_cost = v
        except Exception:
            unit_failure_cost = None

    if str((evidence_graph.get("dataset_scope") or {}).get("target_polarity") or "").upper() == "UNRESOLVED":
        t_c = (evidence_graph.get("dataset_scope") or {}).get("target_col") or "target"
        dom_u = evidence_graph.get("unified_domain") or {}
        halted_strategy: Dict[str, Any] = {
            "schema_version": "11.0",
            "synthesis_mode": "HALTED_UNRESOLVED_POLARITY",
            "target_polarity": "UNRESOLVED",
            "polarity_status": "UNRESOLVED",
            "requires_human_confirmation": True,
            "audited_fact_records": int((evidence_graph.get("dataset_scope") or {}).get("total_rows", 0)),
            "is_financial": False,
            "inferred_industry_and_model": dom_u.get("domain_name", "Enterprise Operations"),
            "operational_physics_archetype": "UNRESOLVED_POLARITY_HOLD",
            "operational_physics_label_en": "Human Polarity Confirmation Required",
            "operational_physics_label_hi": "मानवीय पोलैरिटी पुष्टि आवश्यक",
            "executive_diagnosis_en": (
                f"Target `{t_c}` has UNRESOLVED polarity. Prescriptive actions are halted until a human confirms "
                f"whether `{t_c} == 1` represents POSITIVE_CONVERSION or ADVERSE_FAILURE."
            ),
            "executive_diagnosis_hi": (
                f"टारगेट `{t_c}` की पोलैरिटी UNRESOLVED है। मानवीय पुष्टि तक सभी सुधारात्मक या ग्रोथ कदम रोके गए हैं।"
            ),
            "confounder_action_rule_en": "Do NOT deploy directional interventions while target polarity is UNRESOLVED.",
            "confounder_action_rule_hi": "अपुष्ट पोलैरिटी पर कोई भी दिशात्मक निर्णय लागू न करें।",
            "execution_roadmap": [],
            "missing_data_unlocks": [],
            "grounding_verified": True,
            "strategy_markdown_en": f"### Human Confirmation Required\nTarget `{t_c}` polarity is **UNRESOLVED**; prescriptive roadmap halted.",
            "strategy_markdown_hi": f"### मानवीय पुष्टि ज़रूरी\nटारगेट `{t_c}` की पोलैरिटी **UNRESOLVED** है; रोडमैप रोका गया है।",
        }
        halted_mm: Dict[str, Any] = {
            "schema_version": "11.0",
            "polarity_status": "UNRESOLVED",
            "requires_human_confirmation": True,
            "audited_fact_records": int((evidence_graph.get("dataset_scope") or {}).get("total_rows", 0)),
            "is_financial": False,
            "causal_confidence_index": 0,
            "mind_3_data_scientist_hypotheses": [],
            "mind_4_problem_solver_trace": [],
            "mastermind_markdown_en": (
                f"### Human Confirmation Hold Notice — Target `{t_c}` Polarity UNRESOLVED\n"
                f"Causal cognitive hypotheses are halted until human confirmation specifies whether `{t_c} == 1` "
                f"represents POSITIVE_CONVERSION or ADVERSE_FAILURE."
            ),
            "mastermind_markdown_hi": (
                f"### मानवीय पुष्टि आवश्यक — टारगेट `{t_c}` की पोलैरिटी UNRESOLVED\n"
                f"मानवीय पुष्टि होने तक कारण-आधारित सिफ़ारिशें रोकी गई हैं।"
            ),
        }
        try:
            (out_path / "mastermind_cognitive_graph.json").write_text(json.dumps(halted_mm, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        try:
            (out_path / "universal_strategy_playbook.json").write_text(json.dumps(halted_strategy, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        return halted_strategy

    primary_arch, secondary_arch = classify_operational_physics(
        evidence_graph, omni_report=omni_report, cliffs=cliffs
    )

    # V11.0 Principal Mastermind Cognitive Brain (4-Mind Linked Investigation: BA + DA + DS + Problem Solver)
    mastermind_graph: Optional[Dict[str, Any]] = None
    try:
        try:
            from .mastermind_cognitive_brain import build_mastermind_cognitive_graph
        except ImportError:
            from mastermind_cognitive_brain import build_mastermind_cognitive_graph
        mastermind_graph = build_mastermind_cognitive_graph(
            evidence_graph=evidence_graph,
            out_dir=out_path,
            strat_dossier=strat_dossier,
            omni_report=omni_report,
            cliffs=cliffs,
            physics_archetype=primary_arch,
        )
    except Exception as mm_err:
        print(f"    [-] V11.0 Mastermind Cognitive Brain warning: {mm_err}")

    base_playbook = _build_deterministic_physics_playbook(
        evidence_graph=evidence_graph,
        primary_arch=primary_arch,
        secondary_arch=secondary_arch,
        strat_dossier=strat_dossier,
        omni_report=omni_report,
        business_context=business_context,
        unit_failure_cost=unit_failure_cost,
    )

    final_strategy = base_playbook
    if use_llm:
        llm_strategy = _try_llm_universal_synthesis(
            evidence_graph=evidence_graph,
            base_playbook=base_playbook,
            mastermind_graph=mastermind_graph,
            business_context=business_context,
            unit_failure_cost=unit_failure_cost,
        )
        if llm_strategy is not None:
            final_strategy = llm_strategy

    if mastermind_graph:
        final_strategy["mastermind_confidence_index"] = mastermind_graph.get("causal_confidence_index")
        final_strategy["mastermind_hypotheses"] = mastermind_graph.get("mind_3_data_scientist_hypotheses", [])
        final_strategy["mastermind_reasoning_trace"] = mastermind_graph.get("mind_4_problem_solver_trace", [])
        final_strategy["mastermind_markdown_en"] = mastermind_graph.get("mastermind_markdown_en", "")
        final_strategy["mastermind_markdown_hi"] = mastermind_graph.get("mastermind_markdown_hi", "")

    md_en, md_hi = render_universal_strategy_markdown(final_strategy)
    final_strategy["strategy_markdown_en"] = md_en
    final_strategy["strategy_markdown_hi"] = md_hi

    out_file = out_path / "universal_strategy_playbook.json"
    try:
        out_file.write_text(json.dumps(final_strategy, indent=2, ensure_ascii=False), encoding="utf-8")
        print(
            f"[+] V11.0 Mastermind Universal Strategist written to: {out_file} "
            f"(Physics: {primary_arch}, Mode: {final_strategy.get('synthesis_mode')})"
        )
    except Exception as exc:
        print(f"[!] Warning: Could not persist universal_strategy_playbook.json: {exc}")

    return final_strategy
