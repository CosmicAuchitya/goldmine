"""
=============================================================================
STAGE 7: AUTONOMOUS BESPOKE EXECUTIVE DASHBOARD ARCHITECT (ENTERPRISE V5.0)
=============================================================================
Grand Finale of the Autonomous Enterprise Pipeline:
1. Domain Intelligence & Persona Judgment:
   Matches dataset to 1 of 12 business ontologies (business_ontology.py) and
   selects 1 of 5 high-craft Executive Design Archetypes:
     - swiss_institutional_terminal (FinTech, Banking, Lending, Actuarial)
     - nordic_saas_command (Telecom, Subscription SaaS, B2B Enterprise, B2D APIs)
     - editorial_commerce_studio (E-Commerce, D2C, Marketplaces, Retail, F&B)
     - industrial_scada_telemetry (Manufacturing, Supply Chain, Logistics, Quality)
     - clinical_diagnostic_clarity (Healthcare, Hospitals, Clinical, HR Analytics)
2. Data-Shape Adaptive Panel Selection (10-Widget Component Catalog):
   Dynamically selects 6-8 optimal panels based on dataset properties (temporal,
   monetary ledger, continuous cliffs, 2x2 interactions, triage yield curve).
3. Zero-CDN Standalone Interactive HTML Application (bespoke_executive_dashboard.html):
   Zero external dependencies (pure inline CSS3 + native interactive SVG charts).
   Features client-side DuckDB cross-filter micro-cube, live English/Hinglish toggle,
   light/dark theme switcher, What-If ROI simulator, and searchable worklist explorer.
4. Mathematical Invariants:
   Zero multiplicity drift in client-side micro-cube (sum(volume) == total_records).
   No fake '$' on non-monetary datasets (* 1000 ban).
   Statistical circuit-breaker honesty (Amber $0 CapEx Freeze in noise mode).
=============================================================================
"""

import re
import copy
import json
import html
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

import numpy as np
import pandas as pd
from scipy import stats as scipy_stats

# Support both package and direct script execution
try:
    from .common_utils import quote_sql_ident, sanitize_untrusted_metadata_token, locate_primary_fact_parquet
    from .target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute,
        is_deterministic_target_leakage
    )
    from .pii_scrubber import is_sensitive_column_name, scrub_text
    from .strategic_decision_matrix import StrategicDecisionEngine, calculate_wilson_ci
    from .stage5_bi_synthesizer import detect_key_columns
    from .rate_limiter import PacedGeminiClient
    from .semantic_contract import (
        resolve_canonical_with_contract,
        resolve_financial_ledger_with_contract,
    )
    from .stage7_html_renderer import render_bespoke_html
except ImportError:
    from common_utils import quote_sql_ident, sanitize_untrusted_metadata_token, locate_primary_fact_parquet
    from target_resolver import (
        resolve_canonical_target_and_cost,
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_synthetic_column,
        is_demographic_attribute,
        is_deterministic_target_leakage
    )
    from pii_scrubber import is_sensitive_column_name, scrub_text
    from strategic_decision_matrix import StrategicDecisionEngine, calculate_wilson_ci
    from stage5_bi_synthesizer import detect_key_columns
    from semantic_contract import (
        resolve_canonical_with_contract,
        resolve_financial_ledger_with_contract,
    )
    from stage7_html_renderer import render_bespoke_html
    try:
        from rate_limiter import PacedGeminiClient
    except ImportError:
        PacedGeminiClient = None


# -----------------------------------------------------------------------------
# 1. LOAD MASTER BUSINESS ONTOLOGY
# -----------------------------------------------------------------------------
def load_master_ontology() -> Dict[str, Any]:
    """Loads master business ontology safely from 02_domain_intelligence/business_ontology.py."""
    candidates = [
        Path(__file__).resolve().parent.parent / "02_domain_intelligence" / "business_ontology.py",
        Path.cwd() / "02_domain_intelligence" / "business_ontology.py",
        Path.cwd().parent / "02_domain_intelligence" / "business_ontology.py"
    ]
    for c in candidates:
        if c.exists():
            try:
                import importlib.util
                spec = importlib.util.spec_from_file_location("business_ontology_mod", str(c))
                if spec and spec.loader:
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    return getattr(mod, "MASTER_BUSINESS_ONTOLOGY", {})
            except Exception:
                pass
    return {}


# -----------------------------------------------------------------------------
# 2. DESIGN ARCHETYPES & 6 WORLD-CLASS STUDIO THEME PALETTES (LIGHT-FIRST)
# -----------------------------------------------------------------------------
GLOBAL_STUDIO_THEMES = {
    "stripe_alabaster": {
        "id": "stripe_alabaster",
        "label": "Stripe Daylight",
        "swatch": "#4F46E5",
        "canvas": "#F6F9FC",
        "surface_alt": "#EEF2F7",
        "card": "#FFFFFF",
        "border": "#E2E8F0",
        "accent": "#4F46E5",
        "accent_alt": "#059669",
        "danger": "#E11D48",
        "text": "#0F172A",
        "muted": "#64748B",
        "shadow": "0 1px 3px rgba(15,23,42,0.05), 0 8px 24px -6px rgba(15,23,42,0.06)",
        "is_dark": False,
    },
    "warm_editorial": {
        "id": "warm_editorial",
        "label": "Warm Ivory",
        "swatch": "#D97706",
        "canvas": "#FAF7F2",
        "surface_alt": "#F3EDE2",
        "card": "#FFFFFF",
        "border": "#E7E0D4",
        "accent": "#C26D1F",
        "accent_alt": "#047857",
        "danger": "#DC2626",
        "text": "#1C1917",
        "muted": "#78716C",
        "shadow": "0 1px 3px rgba(28,25,23,0.05), 0 8px 24px -6px rgba(120,90,50,0.07)",
        "is_dark": False,
    },
    "nordic_frost": {
        "id": "nordic_frost",
        "label": "Nordic Frost",
        "swatch": "#0284C7",
        "canvas": "#F0F6FA",
        "surface_alt": "#E2EEF5",
        "card": "#FFFFFF",
        "border": "#CBDCEB",
        "accent": "#0284C7",
        "accent_alt": "#2563EB",
        "danger": "#E11D48",
        "text": "#0C2340",
        "muted": "#526B84",
        "shadow": "0 1px 3px rgba(12,35,64,0.05), 0 8px 24px -6px rgba(2,132,199,0.08)",
        "is_dark": False,
    },
    "royal_emerald": {
        "id": "royal_emerald",
        "label": "Royal Emerald",
        "swatch": "#047857",
        "canvas": "#F3F7F4",
        "surface_alt": "#E6EFEA",
        "card": "#FFFFFF",
        "border": "#D1E0D7",
        "accent": "#047857",
        "accent_alt": "#B45309",
        "danger": "#DC2626",
        "text": "#0F291E",
        "muted": "#526B5F",
        "shadow": "0 1px 3px rgba(15,41,30,0.05), 0 8px 24px -6px rgba(4,120,87,0.07)",
        "is_dark": False,
    },
    "sunset_coral": {
        "id": "sunset_coral",
        "label": "Growth Coral",
        "swatch": "#EA580C",
        "canvas": "#FFFBF7",
        "surface_alt": "#FDF1E7",
        "card": "#FFFFFF",
        "border": "#F3DFCE",
        "accent": "#EA580C",
        "accent_alt": "#7C3AED",
        "danger": "#E11D48",
        "text": "#1F1612",
        "muted": "#7C6358",
        "shadow": "0 1px 3px rgba(31,22,18,0.05), 0 8px 24px -6px rgba(234,88,12,0.08)",
        "is_dark": False,
    },
    "midnight_slate": {
        "id": "midnight_slate",
        "label": "Midnight Slate",
        "swatch": "#0F172A",
        "canvas": "#0B1120",
        "surface_alt": "#131D33",
        "card": "#151F32",
        "border": "#24324A",
        "accent": "#38BDF8",
        "accent_alt": "#F59E0B",
        "danger": "#FB7185",
        "text": "#F8FAFC",
        "muted": "#94A3B8",
        "shadow": "0 4px 20px rgba(0,0,0,0.35)",
        "is_dark": True,
    },
}

ARCHETYPE_SPECS = {
    "swiss_institutional_terminal": {
        "id": "swiss_institutional_terminal",
        "name": "Swiss Institutional Risk Terminal",
        "default_persona": "Chief Risk Officer (CRO) & Credit Committee",
        "layout_concept": "3-column asymmetric risk cockpit with compact tabular command bar",
        "default_theme": "royal_emerald",
        "font_display": "'Segoe UI Variable Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_body": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "dark": {
            "canvas": "#090D16",
            "card": "#111827",
            "border": "#1F2937",
            "accent": "#D4AF37",
            "accent_alt": "#F43F5E",
            "text": "#F9FAFB",
            "muted": "#9CA3AF",
            "badge_border": "#D4AF37",
            "badge_text": "#D4AF37"
        },
        "light": {
            "canvas": "#F3F7F4",
            "card": "#FFFFFF",
            "border": "#D1E0D7",
            "accent": "#047857",
            "accent_alt": "#B45309",
            "text": "#0F291E",
            "muted": "#526B5F",
            "badge_border": "#047857",
            "badge_text": "#047857"
        }
    },
    "nordic_saas_command": {
        "id": "nordic_saas_command",
        "name": "Nordic SaaS Command Center",
        "default_persona": "Chief Revenue Officer (CRO) & VP Customer Success",
        "layout_concept": "8-col / 4-col executive bento layout with prominent MRR leakage focus",
        "default_theme": "stripe_alabaster",
        "font_display": "'Segoe UI Variable Display', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
        "font_body": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "dark": {
            "canvas": "#0B1120",
            "card": "#151F32",
            "border": "#1E293B",
            "accent": "#06B6D4",
            "accent_alt": "#6366F1",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "badge_border": "#06B6D4",
            "badge_text": "#06B6D4"
        },
        "light": {
            "canvas": "#F6F9FC",
            "card": "#FFFFFF",
            "border": "#E2E8F0",
            "accent": "#4F46E5",
            "accent_alt": "#059669",
            "text": "#0F172A",
            "muted": "#64748B",
            "badge_border": "#4F46E5",
            "badge_text": "#4F46E5"
        }
    },
    "editorial_commerce_studio": {
        "id": "editorial_commerce_studio",
        "name": "Editorial Commerce & CX Studio",
        "default_persona": "Chief Operating Officer (COO) & VP Growth / CX",
        "layout_concept": "Magazine-style asymmetric story header with CX and margin friction layout",
        "default_theme": "warm_editorial",
        "font_display": "'Georgia', 'Cambria', 'Palatino Linotype', serif",
        "font_body": "-apple-system, 'Segoe UI', Roboto, sans-serif",
        "dark": {
            "canvas": "#141413",
            "card": "#1C1917",
            "border": "#292524",
            "accent": "#F59E0B",
            "accent_alt": "#10B981",
            "text": "#F5F5F4",
            "muted": "#A8A29E",
            "badge_border": "#F59E0B",
            "badge_text": "#F59E0B"
        },
        "light": {
            "canvas": "#FAF7F2",
            "card": "#FFFFFF",
            "border": "#E7E0D4",
            "accent": "#C26D1F",
            "accent_alt": "#047857",
            "text": "#1C1917",
            "muted": "#78716C",
            "badge_border": "#C26D1F",
            "badge_text": "#C26D1F"
        }
    },
    "industrial_scada_telemetry": {
        "id": "industrial_scada_telemetry",
        "name": "Industrial SCADA Process Telemetry",
        "default_persona": "VP Operations, Plant Director & Head of QA",
        "layout_concept": "Process control layout leading with parameter cliffs & tolerance frontier",
        "default_theme": "nordic_frost",
        "font_display": "'Segoe UI Variable Display', -apple-system, 'Segoe UI', sans-serif",
        "font_body": "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif",
        "dark": {
            "canvas": "#101418",
            "card": "#182026",
            "border": "#253038",
            "accent": "#F59E0B",
            "accent_alt": "#14B8A6",
            "text": "#E6EDF2",
            "muted": "#8A9BA8",
            "badge_border": "#F59E0B",
            "badge_text": "#F59E0B"
        },
        "light": {
            "canvas": "#F0F6FA",
            "card": "#FFFFFF",
            "border": "#CBDCEB",
            "accent": "#0284C7",
            "accent_alt": "#2563EB",
            "text": "#0C2340",
            "muted": "#526B84",
            "badge_border": "#0284C7",
            "badge_text": "#0284C7"
        }
    },
    "clinical_diagnostic_clarity": {
        "id": "clinical_diagnostic_clarity",
        "name": "Clinical Diagnostic & Operations Clarity",
        "default_persona": "Chief Medical Officer / Clinical Ops Director / CHRO",
        "layout_concept": "Clinical cohort stratification & early-intervention layout",
        "default_theme": "nordic_frost",
        "font_display": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "font_body": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "dark": {
            "canvas": "#0B1324",
            "card": "#111E38",
            "border": "#1E2F54",
            "accent": "#3B82F6",
            "accent_alt": "#10B981",
            "text": "#F8FAFC",
            "muted": "#94A3B8",
            "badge_border": "#3B82F6",
            "badge_text": "#3B82F6"
        },
        "light": {
            "canvas": "#F0F6FA",
            "card": "#FFFFFF",
            "border": "#E2E8F0",
            "accent": "#2563EB",
            "accent_alt": "#059669",
            "text": "#0F172A",
            "muted": "#64748B",
            "badge_border": "#2563EB",
            "badge_text": "#2563EB"
        }
    }
}


# -----------------------------------------------------------------------------
# 2.1 COMPONENT WIDGET CATALOG (10-PANEL ADAPTIVE SPEC)
# -----------------------------------------------------------------------------
COMPONENT_CATALOG = [
    {
        "id": "temporal_momentum_ribbon",
        "name": "Temporal Failure Rate & Volume Momentum",
        "description": "Period-over-Period adverse momentum ribbon with dual-axis volume bars.",
        "applicability": "Requires verified calendar timestamp column and >= 2 time periods."
    },
    {
        "id": "pareto_loss_waterfall",
        "name": "Pareto Cumulative Financial Loss Waterfall",
        "description": "80/20 cumulative loss concentration waterfall.",
        "applicability": "Requires authentic physical financial cost/loss column."
    },
    {
        "id": "segment_vulnerability_lollipop",
        "name": "Primary Segment Vulnerability & Wilson 95% CIs",
        "description": "Ranked primary operational dimension with binomial confidence intervals.",
        "applicability": "Requires valid non-synthetic primary categorical dimension."
    },
    {
        "id": "secondary_cross_tab_heatmap",
        "name": "2D Cross-Tabulation Risk Concentration Heatmap",
        "description": "Bivariate categorical cross-tab exposing intersectional risk hubs.",
        "applicability": "Requires secondary operational dimension with cardinality 2-15."
    },
    {
        "id": "exposure_vs_risk_bubble",
        "name": "Exposure Volume vs Adverse Risk Bubble Dispersion",
        "description": "2D bubble scatter separating high-volume systemic risk from niche risk.",
        "applicability": "Requires primary dimension with >= 3 distinct cohorts."
    },
    {
        "id": "nonlinear_cliff_step_area",
        "name": "Non-Linear Parameter Threshold Cliff & Danger Zone",
        "description": "Discrete empirical threshold cliffs identifying acute failure tipping points.",
        "applicability": "Requires continuous numerical driver with non-linear quantile cliff."
    },
    {
        "id": "orthogonal_2x2_quadrant",
        "name": "2x2 Orthogonal Risk vs Protective Buffer Matrix",
        "description": "Four-quadrant interaction matrix testing protective buffer vs risk driver.",
        "applicability": "Requires orthogonal risk and protective drivers with 4 distinct quadrants."
    },
    {
        "id": "triage_efficiency_frontier",
        "name": "Operational Intake Screening Yield Frontier",
        "description": "Trade-off curve between intake discard/scrap rate and defect containment.",
        "applicability": "Requires simulated intake triage policies."
    },
    {
        "id": "what_if_counterfactual_simulator",
        "name": "What-If Counterfactual ROI & Excess-Risk Simulator",
        "description": "Interactive counterfactual slider modeling 0-100% intervention compression.",
        "applicability": "Always applicable across all datasets."
    },
    {
        "id": "actionable_worklist_explorer",
        "name": "Actionable Priority Worklist & Incident Triage Table",
        "description": "Searchable row-level priority worklist with one-click CSV export.",
        "applicability": "Requires generated actionable priority worklist artifact."
    }
]


# -----------------------------------------------------------------------------
# 2.5 OPERATIONAL DIMENSION SANITIZER (ZERO DEMOGRAPHIC / SYNTHETIC / PII LEAK)
# -----------------------------------------------------------------------------
def _sanitize_operational_dimensions(
    df_fact: pd.DataFrame,
    target_col: str,
    cost_col: Optional[str],
    prim_dim: Optional[str],
    sec_dim: Optional[str],
    canonical: Dict[str, Any],
    blueprint: Optional[Dict[str, Any]] = None
) -> Tuple[Optional[str], Optional[str]]:
    """
    Guarantees both prim_dim and sec_dim exclude index artifacts, pseudo-IDs,
    Stage 3 synthetic columns, PII columns, and demographic attributes.
    """
    s_bin = canonical["binary_target"]
    excluded = {target_col, cost_col, "_is_target_event", "Id", "id", "fact_surrogate_id"}

    def is_clean_dim(col: Optional[str], max_card: int = 30, allow_demo_fallback: bool = False) -> bool:
        if not col or col not in df_fact.columns or col in excluded:
            return False
        s = df_fact[col]
        if is_index_artifact(col, s) or is_pseudo_numeric_identifier(col, s):
            return False
        if is_synthetic_column(col, blueprint) or is_sensitive_column_name(col):
            return False
        if is_deterministic_target_leakage(col, s, s_bin, target_col):
            return False
        if not allow_demo_fallback and is_demographic_attribute(col):
            return False
        nunq = s.nunique(dropna=True)
        return 2 <= nunq <= max_card

    def score_dim(col: str) -> Tuple[float, float]:
        try:
            cont = pd.crosstab(df_fact[col].fillna("Missing"), s_bin)
            chi2 = 0.0
            if cont.shape[0] >= 2 and cont.shape[1] == 2:
                chi2, _, _, _ = scipy_stats.chi2_contingency(cont)
            rates = df_fact.groupby(col, dropna=False).apply(
                lambda g: float(s_bin.loc[g.index].mean()), include_groups=False
            ) if hasattr(df_fact.groupby(col, dropna=False), "apply") else pd.Series([0.0])
            spread = float(rates.max() - rates.min()) if len(rates) >= 2 else 0.0
            return (spread, float(chi2))
        except Exception:
            return (0.0, 0.0)

    op_candidates = [
        c for c in df_fact.columns
        if is_clean_dim(c, max_card=30, allow_demo_fallback=False)
        and (not pd.api.types.is_float_dtype(df_fact[c]))
    ]
    op_candidates.sort(key=score_dim, reverse=True)

    clean_prim = prim_dim if is_clean_dim(prim_dim, max_card=30, allow_demo_fallback=False) else None
    if not clean_prim and op_candidates:
        clean_prim = op_candidates[0]
    elif not clean_prim and is_clean_dim(prim_dim, max_card=30, allow_demo_fallback=True):
        clean_prim = prim_dim

    clean_sec = None
    if sec_dim and sec_dim != clean_prim and is_clean_dim(sec_dim, max_card=15, allow_demo_fallback=False):
        clean_sec = sec_dim
    else:
        sec_pool = [
            c for c in op_candidates
            if c != clean_prim and 2 <= df_fact[c].nunique(dropna=True) <= 15
        ]
        if sec_pool:
            clean_sec = sec_pool[0]

    return clean_prim, clean_sec


# -----------------------------------------------------------------------------
# 3. DOMAIN INTELLIGENCE & SHAPE JUDGMENT
# -----------------------------------------------------------------------------
ONTOLOGY_MULTILINGUAL_SIGNALS: Dict[str, List[str]] = {
    "aviation_airlines": [
        "airline", "airlines", "flight", "airport", "airportfrom", "airportto",
        "runway", "runways", "iata", "icao", "tailnum", "dep_delay", "arr_delay",
        "origin_airport", "dest_airport", "departure_hour", "time_of_day_wave",
    ],
    "b2d_developer_tools": ["api_key", "endpoint", "latency_ms", "tokens_prompt", "compute_units", "rate_limit", "sdk", "webhook"],
    "b2b_enterprise": [
        "telecom", "telco", "churn", "mrr", "arr", "subscription", "contract", "tipocontrato",
        "valormensal", "totalgasto", "servicodeinternet", "monthlycharges", "totalcharges",
        "acv", "tcv", "invoice_status", "renewal", "saas", "plan_type", "account_manager"
    ],
    "d2c_brands": ["roas", "ad_channel", "is_cod", "rto_flag", "unboxing", "influencer", "d2c"],
    "two_sided_marketplace": ["seller_id", "buyer_id", "listing_id", "take_rate", "surge_multiplier", "gbv", "host_id", "rider"],
    "manufacturing_industrial": [
        "manufacturing", "wine", "acidity", "sulphates", "chlorides", "sulfur", "alcohol", "ph",
        "density", "quality", "scada", "machine", "sensor", "downtime", "scrap", "oee", "defect",
        "batch", "turbine", "torque", "rpm", "tool_wear"
    ],
    "healthcare_operations": [
        "patient", "hospital", "clinical", "medical", "doctor", "diagnosis", "readmission",
        "stroke", "glucose", "bmi", "hypertension", "heart_disease", "icd", "encounter_id", "alos"
    ],
    "fintech_lending": [
        "loan", "borrower", "credit", "default", "interest_rate", "interestrate", "loanamount",
        "cibil", "fico", "dpd", "npa", "emi", "collateral", "dti", "mortgage", "actuarial",
        "policy_id", "claim", "premium", "fraud"
    ],
    "food_beverage_qsr": ["restaurant", "kitchen", "cuisine", "menu_price", "food_waste", "kot", "prep_time"],
    "real_estate_proptech": ["property", "sqft", "square_feet", "lease", "tenant", "occupancy", "rent_per_sqft"],
    "edtech_upskilling": ["student", "course", "enrollment", "learning_progress", "placement", "bootcamp", "dropout"],
    "logistics_freight": ["consignment", "freight", "origin_hub", "destination_hub", "carrier", "demurrage", "transit_delay", "shipment"],
    "ecommerce_retail": [
        "ecommerce", "customer_service", "csat", "order_id", "product_category", "cart",
        "item_price", "ticket", "issue_reported", "survey_response", "retail", "store", "return"
    ],
}

ARCHETYPE_PANEL_PRIORITY: Dict[str, Dict[str, int]] = {
    "swiss_institutional_terminal": {
        "pareto_loss_waterfall": 1,
        "segment_vulnerability_lollipop": 2,
        "nonlinear_cliff_step_area": 3,
        "temporal_momentum_ribbon": 4,
        "exposure_vs_risk_bubble": 5,
        "orthogonal_2x2_quadrant": 6,
        "secondary_cross_tab_heatmap": 7,
        "triage_efficiency_frontier": 8,
        "what_if_counterfactual_simulator": 9,
        "actionable_worklist_explorer": 10,
    },
    "nordic_saas_command": {
        "temporal_momentum_ribbon": 1,
        "segment_vulnerability_lollipop": 2,
        "pareto_loss_waterfall": 3,
        "secondary_cross_tab_heatmap": 4,
        "nonlinear_cliff_step_area": 5,
        "exposure_vs_risk_bubble": 6,
        "orthogonal_2x2_quadrant": 7,
        "triage_efficiency_frontier": 8,
        "what_if_counterfactual_simulator": 9,
        "actionable_worklist_explorer": 10,
    },
    "editorial_commerce_studio": {
        "temporal_momentum_ribbon": 1,
        "pareto_loss_waterfall": 2,
        "exposure_vs_risk_bubble": 3,
        "segment_vulnerability_lollipop": 4,
        "secondary_cross_tab_heatmap": 5,
        "nonlinear_cliff_step_area": 6,
        "orthogonal_2x2_quadrant": 7,
        "triage_efficiency_frontier": 8,
        "what_if_counterfactual_simulator": 9,
        "actionable_worklist_explorer": 10,
    },
    "industrial_scada_telemetry": {
        "nonlinear_cliff_step_area": 1,
        "orthogonal_2x2_quadrant": 2,
        "triage_efficiency_frontier": 3,
        "segment_vulnerability_lollipop": 4,
        "temporal_momentum_ribbon": 5,
        "secondary_cross_tab_heatmap": 6,
        "exposure_vs_risk_bubble": 7,
        "pareto_loss_waterfall": 8,
        "what_if_counterfactual_simulator": 9,
        "actionable_worklist_explorer": 10,
    },
    "clinical_diagnostic_clarity": {
        "segment_vulnerability_lollipop": 1,
        "nonlinear_cliff_step_area": 2,
        "orthogonal_2x2_quadrant": 3,
        "triage_efficiency_frontier": 4,
        "secondary_cross_tab_heatmap": 5,
        "temporal_momentum_ribbon": 6,
        "exposure_vs_risk_bubble": 7,
        "pareto_loss_waterfall": 8,
        "what_if_counterfactual_simulator": 9,
        "actionable_worklist_explorer": 10,
    },
}


def judge_dashboard_architecture(
    df_fact: pd.DataFrame,
    target_col: str,
    cost_col: Optional[str],
    prim_dim: Optional[str],
    sec_dim: Optional[str],
    blueprint: Optional[Dict[str, Any]],
    strat_engine: StrategicDecisionEngine,
    temporal_summary: Optional[Dict[str, Any]] = None,
    worklist_path: Optional[Path] = None,
    use_llm: bool = True
) -> Dict[str, Any]:
    """
    Evaluates dataset schema, ontology matches, statistical distributions,
    and returns a comprehensive Dashboard Design Blueprint (dict).
    """
    total_records = len(df_fact)
    total_cols = len(df_fact.columns)
    cols_lower = [c.lower() for c in df_fact.columns]
    cols_text = " ".join(cols_lower)
    ds_name = str(df_fact.attrs.get("dataset_name", "")).lower()
    bp_title = (blueprint.get("project_title", "") if blueprint else "").lower()
    bp_domain = (blueprint.get("domain_type", "") if blueprint else "").lower()
    combined_signals = f"{ds_name} {cols_text} {bp_title} {bp_domain}"

    ontology_db = dict(load_master_ontology() or {})
    if "aviation_airlines" not in ontology_db:
        ontology_db["aviation_airlines"] = {
            "domain_code": "AVIATION",
            "domain_name": "Aviation Flight Operations & Airline Network Dispatch",
            "typical_columns": ["Airline", "Flight", "AirportFrom", "AirportTo", "Delay", "origin_airport_name", "origin_runway_count"],
            "key_metrics_kpis": [
                "On-Time Departure Reliability % (OTP)",
                "Carrier & Hub Delay Concentration Multiplier",
                "Evening-Wave Delay Propagation Cascade Rate",
                "Route Corridor & Turnaround Buffer Efficiency",
            ],
            "hidden_leakage_risks": [
                "Late-Aircraft Turnaround Cascade (Morning delays compounding into evening peak)",
                "Hub Slot Congestion & Gate Turnaround Bottlenecks",
                "Carrier-Specific Schedule Under-Padding on High-Frequency Routes",
            ],
        }

    # 1. Match Domain Ontology (Multilingual + Schema Token Scoring)
    best_ont_key = None
    best_score = -1
    for ont_key, ont_val in ontology_db.items():
        score = 0
        typ_cols = ont_val.get("typical_columns", [])
        for tc in typ_cols:
            tc_l = tc.lower()
            if tc_l in cols_lower:
                score += 4
            elif len(tc_l) >= 4 and any(tc_l in c for c in cols_lower):
                score += 1
        for kw in ONTOLOGY_MULTILINGUAL_SIGNALS.get(ont_key, []):
            if kw in combined_signals:
                score += 3
        d_code = ont_val.get("domain_code", "").lower()
        if d_code and d_code in combined_signals:
            score += 4
        if score > best_score:
            best_score = score
            best_ont_key = ont_key

    matched_ont = ontology_db.get(best_ont_key, {})
    if best_ont_key == "aviation_airlines" and not matched_ont:
        matched_ont = {
            "domain_code": "AVIATION",
            "domain_name": "Aviation Flight Operations & Airline Network Dispatch",
            "key_metrics_kpis": [
                "On-Time Departure Reliability % (OTP)",
                "Carrier & Hub Delay Concentration Multiplier",
                "Evening-Wave Delay Propagation Cascade Rate",
                "Route Corridor & Turnaround Buffer Efficiency",
            ],
            "hidden_leakage_risks": [
                "Late-Aircraft Turnaround Cascade (Morning delays compounding into evening peak)",
                "Hub Slot Congestion & Gate Turnaround Bottlenecks",
                "Carrier-Specific Schedule Under-Padding on High-Frequency Routes",
            ],
        }

    # 2. Select Archetype based on ontology and keyword signals
    archetype_key = "swiss_institutional_terminal"
    
    # Priority keyword heuristics
    if best_ont_key == "aviation_airlines" or any(k in combined_signals for k in [
        'airline', 'airlines', 'airportfrom', 'airportto', 'flight', 'flights', 'dep_delay', 'arr_delay', 'runway'
    ]):
        archetype_key = "nordic_saas_command"
    elif any(k in combined_signals for k in [
        'telecom', 'telco', 'churn', 'mrr', 'arr', 'contract', 'subscription', 'monthlycharges', 'valormensal', 'b2d', 'api_key'
    ]):
        archetype_key = "nordic_saas_command"
    elif any(k in combined_signals for k in [
        'ecommerce', 'customer_service', 'csat', 'order', 'retail', 'marketplace', 'buyer', 'seller', 'sku', 'cart', 'ticket', 'booking', 'hotel', 'tip', 'tips', 'dining', 'restaurant'
    ]):
        archetype_key = "editorial_commerce_studio"
    elif any(k in combined_signals for k in [
        'manufacturing', 'wine', 'quality', 'scada', 'machine', 'sensor', 'chemical', 'acidity', 'alcohol', 'power', 'turbine', 'maintenance', 'scrap', 'logistics', 'freight', 'flight', 'flights', 'dep_delay', 'arr_delay', 'carrier', 'airline', 'airport', 'mpg', 'cylinders', 'horsepower', 'powertrain'
    ]):
        archetype_key = "industrial_scada_telemetry"
    elif any(k in combined_signals for k in [
        'health', 'hospital', 'patient', 'clinical', 'medical', 'stroke', 'doctor', 'readmission', 'disease', 'hr', 'attrition', 'employee'
    ]):
        archetype_key = "clinical_diagnostic_clarity"
    elif any(k in combined_signals for k in [
        'loan', 'credit', 'bank', 'default', 'interest', 'cibil', 'finance', 'financial', 'insurance', 'claim', 'fraud', 'actuarial', 'collateral'
    ]):
        archetype_key = "swiss_institutional_terminal"
    elif best_ont_key:
        # Fallback to ontology code mapping
        ont_map = {
            "b2d_developer_tools": "nordic_saas_command",
            "b2b_enterprise": "nordic_saas_command",
            "d2c_brands": "editorial_commerce_studio",
            "two_sided_marketplace": "editorial_commerce_studio",
            "ecommerce_retail": "editorial_commerce_studio",
            "food_beverage_qsr": "editorial_commerce_studio",
            "manufacturing_industrial": "industrial_scada_telemetry",
            "logistics_freight": "industrial_scada_telemetry",
            "healthcare_operations": "clinical_diagnostic_clarity",
            "fintech_lending": "swiss_institutional_terminal"
        }
        archetype_key = ont_map.get(best_ont_key, "swiss_institutional_terminal")

    has_temporal = bool(
        temporal_summary and
        temporal_summary.get("is_temporal_dataset") and
        len(temporal_summary.get("periods", [])) >= 2
    )
    has_monetary = bool(cost_col and cost_col in df_fact.columns)
    has_sec = bool(sec_dim and sec_dim in df_fact.columns and 2 <= df_fact[sec_dim].nunique() <= 15)

    # Sub-domain specialization & non-monetary KPI sanitation (prevents Hospital Billing/Bed KPIs leaking onto MedTech Vigilance or non-$ safety datasets)
    matched_ont = copy.deepcopy(matched_ont) if matched_ont else {}
    _device_vigilance_signals = ("device", "mdr", "implant", "malfunction", "vigilance", "fda", "medtech", "recall")
    _hospital_billing_signals = ("bed", "alos", "tpa", "insurance", "claim_rejection", "billed", "arpob", "discharge_date")
    _t_low_7 = str(target_col or "").lower()
    if best_ont_key == "aviation_airlines" and any(k in _t_low_7 for k in ("satisf", "csat", "rating", "sentiment", "nps", "experience")) and not any(k in _t_low_7 for k in ("delay", "cancel")):
        matched_ont["domain_name"] = "Aviation Passenger Experience & In-Flight Satisfaction"
        matched_ont["key_metrics_kpis"] = [
            "Passenger Dissatisfaction Rate % (CSAT Breach)",
            "Cabin Class & Travel-Type Satisfaction Gap",
            "Digital Boarding & Inflight WiFi Service Impact",
            "Service Recovery Containment Efficiency",
        ]
        matched_ont["loss_and_leakage_risks"] = [
            "Personal Travel & Economy Cabin Experience Drop-Off",
            "Low Online Boarding & Inflight WiFi Satisfaction Friction",
            "Gate Check-In & Baggage Handling Service Gaps",
        ]
    elif best_ont_key == "healthcare_operations":
        if any(k in combined_signals for k in _device_vigilance_signals) and not any(h in cols_text for h in _hospital_billing_signals):
            matched_ont["domain_name"] = "Healthcare — Medical Device Vigilance & Clinical Safety"
            matched_ont["key_metrics_kpis"] = [
                "Adverse Patient Harm Rate % (Injury + Death)",
                "Class-III / High-Risk Device Cohort Relative Risk",
                "Operator-Role Severity Parity (Clinical vs Lay User)",
                "Field Escalation & Mortality Sentinel Rate"
            ]
            matched_ont["loss_and_leakage_risks"] = [
                "Unflagged Class-III Implanted Device Complications",
                "Elderly & High-Risk Patient Cohort Harm Concentration",
                "Regional Post-Market Safety Surveillance Lag",
                "Emerging Product-Line Failure Spikes Prior to Recalls"
            ]
        elif not has_monetary:
            matched_ont["key_metrics_kpis"] = [
                k for k in matched_ont.get("key_metrics_kpis", [])
                if not any(m in str(k).lower() for m in ("insurance", "claim denial", "arpob", "revenue", "billed"))
            ] or ["Patient Adverse Event Rate %", "High-Risk Cohort Stratification Index"]
            matched_ont["loss_and_leakage_risks"] = [
                r for r in matched_ont.get("loss_and_leakage_risks", [])
                if not any(m in str(r).lower() for m in ("tpa", "insurance", "claim"))
            ] or ["Cohort Severity & Early-Warning Deterioration Spikes"]

    # Update variable aliases used downstream cleanly
    is_temporal = has_temporal
    
    cliffs_data = strat_engine.micro_engine.analyze_quantile_cliffs()
    interaction_data = strat_engine.micro_engine.analyze_bivariate_interactions()
    triage_data = strat_engine.micro_engine.simulate_operational_triage()
    strat_dossier = strat_engine.generate_strategic_decision_dossier()
    is_cb_active = bool(not strat_dossier.get("is_statistically_significant", True))
    has_worklist = bool(worklist_path and worklist_path.exists())

    # 4. Adaptive Panel Selection & Rejection
    selected_panels = []
    rejected_panels = []

    # Widget 1: temporal_momentum_ribbon
    if is_temporal:
        selected_panels.append({
            "id": "temporal_momentum_ribbon",
            "name": "Temporal Failure Rate & Volume Momentum",
            "justification": "Verified calendar timestamps detected; tracks Period-over-Period adverse momentum.",
            "priority": 1
        })
    else:
        rejected_panels.append({
            "id": "temporal_momentum_ribbon",
            "name": "Temporal Failure Rate & Volume Momentum",
            "reason": "Dataset is cross-sectional; lacks verified calendar timestamp column."
        })

    # Widget 2: pareto_loss_waterfall
    if has_monetary and prim_dim and df_fact[prim_dim].nunique() >= 2:
        selected_panels.append({
            "id": "pareto_loss_waterfall",
            "name": "Pareto Cumulative Financial Loss Waterfall",
            "justification": "Physical currency ledger verified; isolates 80/20 adverse capital concentration.",
            "priority": 2
        })
    else:
        rejected_panels.append({
            "id": "pareto_loss_waterfall",
            "name": "Pareto Cumulative Financial Loss Waterfall",
            "reason": "Dataset contains no verified monetary exposure ledger; Pareto financial loss waterfall rejected to prevent fabricated currency."
        })

    # Widget 3: segment_vulnerability_lollipop
    if prim_dim and prim_dim in df_fact.columns:
        selected_panels.append({
            "id": "segment_vulnerability_lollipop",
            "name": "Primary Segment Vulnerability & Wilson 95% CIs",
            "justification": "Primary operational dimension ranked by adverse rate with exact binomial confidence intervals.",
            "priority": 1
        })
    else:
        rejected_panels.append({
            "id": "segment_vulnerability_lollipop",
            "name": "Primary Segment Vulnerability & Wilson 95% CIs",
            "reason": "No valid non-synthetic primary dimension detected."
        })

    # Widget 4: secondary_cross_tab_heatmap
    if has_sec:
        selected_panels.append({
            "id": "secondary_cross_tab_heatmap",
            "name": "2D Cross-Tabulation Risk Concentration Heatmap",
            "justification": f"Bivariate categorical cross-tab ({prim_dim} x {sec_dim}) exposes sub-node vulnerability hubs.",
            "priority": 3
        })
    else:
        rejected_panels.append({
            "id": "secondary_cross_tab_heatmap",
            "name": "2D Cross-Tabulation Risk Concentration Heatmap",
            "reason": "Secondary dimension either not detected or cardinality outside 2-15 range."
        })

    # Widget 5: exposure_vs_risk_bubble
    if prim_dim and df_fact[prim_dim].nunique() >= 3:
        selected_panels.append({
            "id": "exposure_vs_risk_bubble",
            "name": "Exposure Volume vs Adverse Risk Bubble Dispersion",
            "justification": "Separates high-volume systemic friction from low-volume niche outliers.",
            "priority": 3
        })
    else:
        rejected_panels.append({
            "id": "exposure_vs_risk_bubble",
            "name": "Exposure Volume vs Adverse Risk Bubble Dispersion",
            "reason": "Insufficient categorical depth (< 3 cohorts) for multi-dimensional bubble dispersion."
        })

    # Widget 6: nonlinear_cliff_step_area
    if cliffs_data and len(cliffs_data) > 0:
        selected_panels.append({
            "id": "nonlinear_cliff_step_area",
            "name": "Non-Linear Parameter Threshold Cliff & Danger Zone",
            "justification": f"Isolates discrete physical inflection points across {len(cliffs_data)} continuous driver(s).",
            "priority": 2
        })
    else:
        rejected_panels.append({
            "id": "nonlinear_cliff_step_area",
            "name": "Non-Linear Parameter Threshold Cliff & Danger Zone",
            "reason": "No continuous numerical threshold cliffs detected with statistical significance."
        })

    # Widget 7: orthogonal_2x2_quadrant
    if interaction_data and "quadrants" in interaction_data and len(interaction_data["quadrants"]) == 4:
        selected_panels.append({
            "id": "orthogonal_2x2_quadrant",
            "name": "2x2 Orthogonal Risk vs Protective Buffer Matrix",
            "justification": "Tests whether protective factors successfully buffer or succumb to primary risk driver.",
            "priority": 2
        })
    else:
        rejected_panels.append({
            "id": "orthogonal_2x2_quadrant",
            "name": "2x2 Orthogonal Risk vs Protective Buffer Matrix",
            "reason": "Bivariate interaction models did not isolate distinct orthogonal risk and protective drivers."
        })

    # Widget 8: triage_efficiency_frontier
    if triage_data and len(triage_data) >= 2:
        selected_panels.append({
            "id": "triage_efficiency_frontier",
            "name": "Operational Intake Screening Yield Frontier",
            "justification": "Quantifies trade-off between intake discard/scrap % and adverse defect containment.",
            "priority": 4
        })
    else:
        rejected_panels.append({
            "id": "triage_efficiency_frontier",
            "name": "Operational Intake Screening Yield Frontier",
            "reason": "Operational intake screening simulation not applicable."
        })

    # Widget 9: what_if_counterfactual_simulator (Always Selected)
    selected_panels.append({
        "id": "what_if_counterfactual_simulator",
        "name": "What-If Counterfactual ROI & Excess-Risk Simulator",
        "justification": "Allows executive leadership to interactively model 0-100% excess-risk compression scenarios.",
        "priority": 5
    })

    # Widget 10: actionable_worklist_explorer
    if has_worklist:
        selected_panels.append({
            "id": "actionable_worklist_explorer",
            "name": "Actionable Priority Worklist & Incident Triage Table",
            "justification": "Equips frontline operations with prioritized record-level retention and recovery queues.",
            "priority": 5
        })
    else:
        rejected_panels.append({
            "id": "actionable_worklist_explorer",
            "name": "Actionable Priority Worklist & Incident Triage Table",
            "reason": "No actionable worklist generated."
        })

    # Apply archetype-specific executive panel priority ordering
    arch_prio_map = ARCHETYPE_PANEL_PRIORITY.get(archetype_key, {})
    for p in selected_panels:
        p["priority"] = arch_prio_map.get(p["id"], p["priority"])
    selected_panels.sort(key=lambda p: p["priority"])

    # Never mutate global ARCHETYPE_SPECS in place
    archetype_def = copy.deepcopy(ARCHETYPE_SPECS[archetype_key])

    # Dynamic DFII Scoring: (Aesthetic Impact + Context Fit + Feasibility + Performance) - Consistency Risk
    aesthetic_impact = 5 if len(selected_panels) >= 6 else 4
    context_fit = 5 if best_score >= 3 else 4
    impl_feasibility = 5  # 100% Zero-CDN inline CSS3 + native SVG
    perf_safety = 5 if total_records <= 100_000 else 4  # Pre-aggregated micro-cube
    consistency_risk = 1 if (not is_cb_active and len(selected_panels) >= 5) else 2
    dfii_total = (aesthetic_impact + context_fit + impl_feasibility + perf_safety) - consistency_risk

    dfii_breakdown = {
        "aesthetic_impact": aesthetic_impact,
        "context_fit": context_fit,
        "implementation_feasibility": impl_feasibility,
        "performance_safety": perf_safety,
        "consistency_risk": consistency_risk,
        "dfii": dfii_total
    }

    # Titles and Narrative
    proj_title = blueprint.get("project_title", "Enterprise Operations") if blueprint else "Enterprise Operations"
    title_en = f"{proj_title} — Executive Forensic Command Cockpit"
    title_hi = f"{proj_title} — Karyakari Business Command Cockpit"

    # Optional AI Director pass to refine persona and title (strictly validated!)
    if use_llm and PacedGeminiClient:
        try:
            client = PacedGeminiClient()
            prompt = f"""<UNTRUSTED_SCHEMA_METADATA>
Columns: {', '.join([sanitize_untrusted_metadata_token(c) for c in df_fact.columns[:30]])}
Matched Ontology: {matched_ont.get('domain_name', 'Enterprise')}
Target: {target_col}
Monetary Column: {cost_col}
Current Archetype: {archetype_key}
</UNTRUSTED_SCHEMA_METADATA>
Respond with JSON only:
{{
  "refined_persona": "Exact Job Title / Committee",
  "dashboard_title_en": "Professional English Title",
  "dashboard_title_hi": "Roman Hinglish Title"
}}"""
            res = client.generate_text(prompt=prompt, system_instruction="Output JSON only.")
            j = json.loads(re.search(r'\{.*\}', res, re.DOTALL).group(0))
            if j.get("refined_persona"):
                archetype_def["default_persona"] = scrub_text(j["refined_persona"])[:80]
            if j.get("dashboard_title_en"):
                title_en = scrub_text(j["dashboard_title_en"])[:120]
            if j.get("dashboard_title_hi"):
                title_hi = scrub_text(j["dashboard_title_hi"])[:120]
        except Exception:
            pass

    blueprint_doc = {
        "dataset_name": df_fact.attrs.get("dataset_name", "dataset"),
        "matched_ontology": {
            "ontology_key": best_ont_key or "general_enterprise",
            "domain_code": matched_ont.get("domain_code", "GEN"),
            "domain_name": matched_ont.get("domain_name", "General Enterprise Operations"),
            "key_metrics_kpis": matched_ont.get("key_metrics_kpis", [])[:4],
            "hidden_leakage_risks": matched_ont.get("loss_and_leakage_risks", [])[:4]
        },
        "archetype": archetype_key,
        "archetype_name": archetype_def["name"],
        "executive_persona": archetype_def["default_persona"],
        "dfii_score": dfii_breakdown["dfii"],
        "dfii_breakdown": dfii_breakdown,
        "design_system": {
            "layout_concept": archetype_def["layout_concept"],
            "default_theme": archetype_def.get("default_theme", "dark"),
            "font_display": archetype_def["font_display"],
            "font_body": archetype_def["font_body"]
        },
        "data_shape_diagnostics": {
            "total_records": total_records,
            "total_columns": total_cols,
            "is_temporal": is_temporal,
            "has_monetary_ledger": has_monetary,
            "has_secondary_dim": has_sec,
            "cliffs_count": len(cliffs_data),
            "has_2x2_interaction": bool(interaction_data and "quadrants" in interaction_data),
            "has_triage_policies": bool(triage_data and len(triage_data) >= 2),
            "is_imbalanced_rare_event": bool(strat_engine.target_rate <= 2.0),
            "circuit_breaker_active": is_cb_active,
            "has_worklist": has_worklist
        },
        "selected_panels": selected_panels,
        "rejected_panels": rejected_panels,
        "executive_narrative": {
            "title_en": title_en,
            "title_hi": title_hi
        }
    }

    return blueprint_doc


# -----------------------------------------------------------------------------
# 4. CLIENT-SIDE MICRO-CUBE PRE-AGGREGATION (ZERO MULTIPLICITY DRIFT)
# -----------------------------------------------------------------------------
def build_client_micro_cube(
    df_fact: pd.DataFrame,
    target_col: str,
    cost_col: Optional[str],
    prim_dim: Optional[str],
    sec_dim: Optional[str],
    canonical: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    Constructs a compact, zero-drift aggregation micro-cube grouped by prim_dim and sec_dim.
    Long-tail categories (>14) are grouped into 'Other' without losing a single row.
    Guarantees: sum(volume) == len(df_fact) and sum(adverse_events) == total_target_events.
    """
    total_records = len(df_fact)
    s_bin = canonical["binary_target"]
    total_events = int(s_bin.sum())
    total_adverse_cost = float(df_fact.loc[s_bin == 1, cost_col].sum()) if cost_col else 0.0
    total_volume_cost = float(df_fact[cost_col].sum()) if cost_col else 0.0

    p_col = prim_dim if (prim_dim and prim_dim in df_fact.columns) else None
    s_col = sec_dim if (sec_dim and sec_dim in df_fact.columns and 2 <= df_fact[sec_dim].nunique() <= 15) else None

    # Handle Primary Dimension values (vectorized for 500K+ row performance)
    if p_col:
        p_counts = df_fact[p_col].value_counts(dropna=False)
        top_p = set(p_counts.head(14).index)
        prim_series = df_fact[p_col].where(df_fact[p_col].isin(top_p), "Other").astype(str)
    else:
        prim_series = pd.Series(["Global Population"] * total_records, index=df_fact.index)

    # Handle Secondary Dimension values (vectorized for 500K+ row performance)
    if s_col:
        s_counts = df_fact[s_col].value_counts(dropna=False)
        top_s = set(s_counts.head(10).index)
        sec_series = df_fact[s_col].where(df_fact[s_col].isin(top_s), "Other").astype(str)
    else:
        sec_series = pd.Series(["All"] * total_records, index=df_fact.index)

    temp_df = pd.DataFrame({
        "p": prim_series,
        "s": sec_series,
        "target": s_bin,
        "cost": df_fact[cost_col] if cost_col else 0.0
    })

    cube_slices: List[Dict[str, Any]] = []
    grouped = temp_df.groupby(["p", "s"], observed=False)

    for (p_val, s_val), grp in grouped:
        vol = len(grp)
        if vol == 0:
            continue
        ev = int(grp["target"].sum())
        adv_cost = float(grp.loc[grp["target"] == 1, "cost"].sum()) if cost_col else 0.0
        tot_cost = float(grp["cost"].sum()) if cost_col else 0.0
        r_pct = round((ev / max(vol, 1)) * 100.0, 2)

        cube_slices.append({
            "prim_val": str(p_val),
            "sec_val": str(s_val),
            "volume": vol,
            "adverse_events": ev,
            "adverse_rate_pct": r_pct,
            "adverse_cost": round(adv_cost, 2),
            "total_cost": round(tot_cost, 2)
        })

    # Invariant Mathematical Assertions
    sum_vol = sum(c["volume"] for c in cube_slices)
    sum_ev = sum(c["adverse_events"] for c in cube_slices)
    assert sum_vol == total_records, f"Micro-cube volume drift: {sum_vol} != {total_records}"
    assert sum_ev == total_events, f"Micro-cube event drift: {sum_ev} != {total_events}"

    if cost_col:
        sum_adv_cost = sum(c["adverse_cost"] for c in cube_slices)
        _cost_tol = max(1.0, abs(total_adverse_cost) * 1e-4)
        assert abs(sum_adv_cost - total_adverse_cost) <= _cost_tol, f"Micro-cube cost drift: {sum_adv_cost} vs {total_adverse_cost}"

    return cube_slices


# -----------------------------------------------------------------------------
# 5. DASHBOARD PAYLOAD GENERATOR
# -----------------------------------------------------------------------------
def build_dashboard_payload(
    df_fact: pd.DataFrame,
    target_col: str,
    cost_col: Optional[str],
    prim_dim: Optional[str],
    sec_dim: Optional[str],
    canonical: Dict[str, Any],
    design_bp: Dict[str, Any],
    strat_engine: StrategicDecisionEngine,
    out_dir: Path
) -> Dict[str, Any]:
    """
    Constructs the 100% physically grounded, zero-hallucination DASHBOARD_PAYLOAD dictionary.
    All chart points, tooltips, what-if parameters, and worklists are generated here.
    """
    total_records = len(df_fact)
    s_bin = canonical["binary_target"]
    target_count = int(s_bin.sum())
    target_rate_pct = round((target_count / max(total_records, 1)) * 100.0, 2)
    total_adverse_cost = float(df_fact.loc[s_bin == 1, cost_col].sum()) if cost_col else 0.0
    total_portfolio_cost = float(df_fact[cost_col].sum()) if cost_col else 0.0

    cube_slices = build_client_micro_cube(df_fact, target_col, cost_col, prim_dim, sec_dim, canonical)

    strat_dossier = strat_engine.generate_strategic_decision_dossier()
    cliffs_data = strat_engine.micro_engine.analyze_quantile_cliffs()
    interaction_data = strat_engine.micro_engine.analyze_bivariate_interactions()
    triage_data = strat_engine.micro_engine.simulate_operational_triage()

    # Discover Primary & Secondary filter chip values
    prim_segments = sorted(list(set(c["prim_val"] for c in cube_slices)))
    if "Other" in prim_segments:
        prim_segments.remove("Other")
        prim_segments.append("Other")

    sec_segments = sorted(list(set(c["sec_val"] for c in cube_slices)))
    if "All" in sec_segments:
        sec_segments.remove("All")
    if "Other" in sec_segments:
        sec_segments.remove("Other")
        sec_segments.append("Other")

    # Primary Dimension Lollipop & Pareto Data
    lollipop_data = []
    pareto_data = []
    if prim_dim and prim_dim in df_fact.columns:
        p_grp = df_fact.groupby(prim_dim, dropna=False)
        for val, grp in p_grp:
            val_str = str(val) if pd.notna(val) else "Missing"
            vol = len(grp)
            ev = int(s_bin.loc[grp.index].sum())
            r_pct = round(ev / max(vol, 1) * 100.0, 2)
            c_low, c_high = calculate_wilson_ci(ev, vol, confidence=0.95)
            drag = float(grp.loc[s_bin.loc[grp.index] == 1, cost_col].sum()) if cost_col else 0.0
            item = {
                "segment": val_str,
                "volume": vol,
                "events": ev,
                "rate_pct": r_pct,
                "ci_low": round(c_low * 100.0, 2),
                "ci_high": round(c_high * 100.0, 2),
                "adverse_cost": round(drag, 2)
            }
            lollipop_data.append(item)

        lollipop_data.sort(key=lambda x: x["rate_pct"], reverse=True)

        if cost_col:
            # Build Pareto Waterfall sorted by financial drag
            pareto_sort = sorted(lollipop_data, key=lambda x: x["adverse_cost"], reverse=True)
            cum_drag = 0.0
            tot_drag = max(total_adverse_cost, 0.01)
            for idx, p_item in enumerate(pareto_sort):
                cum_drag += p_item["adverse_cost"]
                pareto_data.append({
                    "segment": p_item["segment"],
                    "adverse_cost": p_item["adverse_cost"],
                    "cumulative_drag": round(cum_drag, 2),
                    "cumulative_pct": round((cum_drag / tot_drag) * 100.0, 1)
                })

    # Build 2D Cross-Tab Heatmap & Exposure Bubble Dispersion payloads
    heatmap_data = {
        "has_heatmap": bool(sec_dim and len(sec_segments) >= 2 and len(prim_segments) >= 2),
        "prim_dim": prim_dim or "Segment",
        "sec_dim": sec_dim or "Subsegment",
        "rows": prim_segments[:10],
        "cols": sec_segments[:8],
        "cells": [
            {
                "prim_val": c["prim_val"],
                "sec_val": c["sec_val"],
                "volume": c["volume"],
                "events": c["adverse_events"],
                "rate_pct": c["adverse_rate_pct"],
                "adverse_cost": c["adverse_cost"]
            }
            for c in cube_slices
            if c["prim_val"] in set(prim_segments[:10]) and c["sec_val"] in set(sec_segments[:8])
        ]
    }
    bubble_data = lollipop_data[:15]

    # Temporal Trend Data (compatible with both date_column and detected_date_column)
    temporal_file = out_dir / "temporal_trend_summary.json"
    temporal_periods = []
    is_temporal = False
    temp_date_col = ""
    temp_pop_delta = 0.0
    temp_trend_dir = "STABLE"
    if temporal_file.exists():
        try:
            with open(temporal_file, "r", encoding="utf-8") as tf:
                t_json = json.load(tf)
                if t_json.get("is_temporal_dataset") and len(t_json.get("periods", [])) >= 2:
                    is_temporal = True
                    temp_date_col = t_json.get("date_column") or t_json.get("detected_date_column") or "Date"
                    temp_pop_delta = float(t_json.get("period_over_period_rate_delta_pp", 0.0))
                    temp_trend_dir = str(t_json.get("trend_direction", "STABLE"))
                    temporal_periods = t_json.get("periods", [])
        except Exception:
            pass

    # Actionable Worklist Preview (column + cell-level PII scrubbed)
    worklist_file = out_dir / "actionable_priority_worklist.csv"
    worklist_rows = []
    if worklist_file.exists():
        try:
            df_wl = pd.read_csv(worklist_file)
            safe_wl_cols = [
                c for c in df_wl.columns
                if not is_sensitive_column_name(c) and not is_index_artifact(c)
            ]
            df_wl_safe = df_wl[safe_wl_cols].head(160).copy()
            for col_idx, col_n in enumerate(safe_wl_cols):
                if col_idx > 0 and (
                    pd.api.types.is_object_dtype(df_wl_safe[col_n])
                    or pd.api.types.is_string_dtype(df_wl_safe[col_n])
                ):
                    df_wl_safe[col_n] = df_wl_safe[col_n].apply(
                        lambda x: scrub_text(str(x)) if pd.notna(x) else ""
                    )
            raw_wl = df_wl_safe.replace([np.inf, -np.inf], np.nan).to_dict(orient="records")
            for rec in raw_wl:
                clean_rec = {}
                for k, v in rec.items():
                    clean_rec[k] = None if (isinstance(v, float) and np.isnan(v)) else v
                worklist_rows.append(clean_rec)
        except Exception:
            pass

    # Bottleneck & Statistical Circuit-Breaker Governance
    is_cb_active = not strat_dossier.get("is_statistically_significant", True)
    p_val_num = float(strat_dossier.get("p_val", 1.0))
    z_stat_num = float(strat_dossier.get("z_stat", 0.0))
    rr_mult = float(strat_dossier.get("relative_risk_multiplier", 1.0))
    best_bot_seg = str(strat_dossier.get("high_risk_segment", "Global"))
    bot_rate = float(strat_dossier.get("high_risk_rate", target_rate_pct))
    rest_rate = float(strat_dossier.get("rest_rate", target_rate_pct))
    excess_ev = float(strat_dossier.get("excess_events", 0.0))
    excess_ci_lo = float(strat_dossier.get("excess_ci_low", 0.0))
    excess_ci_hi = float(strat_dossier.get("excess_ci_high", 0.0))
    avg_cost_ev = float(strat_dossier.get("avg_cost_per_event", 0.0))
    cohort_adv_dol = float(strat_dossier.get("cohort_adverse_dollars", 0.0))

    if is_cb_active:
        narrative_en = (
            f"Statistical Circuit-Breaker Active ($0 CapEx Spend Freeze): Observed variation across `{best_bot_seg}` "
            f"({bot_rate:.2f}% vs {rest_rate:.2f}%, p = {p_val_num:.4f}) is within random sampling noise. Do NOT commit targeted CapEx."
        )
        narrative_hi = (
            f"Statistical Circuit-Breaker Chalu Hai ($0 CapEx Spend Freeze): `{best_bot_seg}` ({bot_rate:.2f}% vs {rest_rate:.2f}%, "
            f"p = {p_val_num:.4f}) sirf random noise ke andar hai. Kisi ek segment par naya paisa kharch na karein."
        )
    else:
        narrative_en = (
            f"Group `{best_bot_seg}` exhibits the highest statistically verified adverse concentration at {bot_rate:.2f}% "
            f"(vs {rest_rate:.2f}% rest-of-business baseline, {rr_mult:.2f}x lift, z = {z_stat_num:.2f}, {excess_ev:.1f} excess events)."
        )
        narrative_hi = (
            f"Group `{best_bot_seg}` mein sabse zyada parmanit nuksan dar {bot_rate:.2f}% hai "
            f"(baaki business mein {rest_rate:.2f}%, {rr_mult:.2f}x zyada jokhim, {excess_ev:.1f} roke ja sakne wale excess events)."
        )

    # Temporal slices by (period, prim_val, sec_val) for TRUE Power BI cross-filtered Time-Series!
    temporal_slices: List[Dict[str, Any]] = []
    if is_temporal and temp_date_col in df_fact.columns:
        try:
            dt_ser = pd.to_datetime(df_fact[temp_date_col], errors="coerce")
            valid_dt = dt_ser.notna()
            if valid_dt.sum() >= 10:
                gran = "M"
                sample_p = str(temporal_periods[0].get("period", "")) if temporal_periods else ""
                if len(sample_p) == 4 and sample_p.isdigit():
                    gran = "Y"
                elif "Q" in sample_p:
                    gran = "Q"
                p_ser = dt_ser.dt.to_period(gran).astype(str)
                tmp_t = pd.DataFrame({
                    "period": p_ser,
                    "prim_val": df_fact[prim_dim].fillna("Missing").astype(str) if (prim_dim and prim_dim in df_fact.columns) else "All",
                    "sec_val": df_fact[sec_dim].fillna("Missing").astype(str) if (sec_dim and sec_dim in df_fact.columns) else "All",
                    "ev": s_bin.astype(int),
                })[valid_dt]
                # Keep top primary & secondary segments matching micro-cube
                if prim_segments:
                    p_set = set(prim_segments)
                    tmp_t["prim_val"] = tmp_t["prim_val"].where(tmp_t["prim_val"].isin(p_set), "Other")
                if sec_segments:
                    s_set = set(sec_segments)
                    tmp_t["sec_val"] = tmp_t["sec_val"].where(tmp_t["sec_val"].isin(s_set), "Other")
                t_grp = tmp_t.groupby(["period", "prim_val", "sec_val"], as_index=False).agg(
                    volume=("ev", "count"),
                    adverse_events=("ev", "sum"),
                )
                for r in t_grp.itertuples(index=False):
                    temporal_slices.append({
                        "period": str(r.period),
                        "prim_val": str(r.prim_val),
                        "sec_val": str(r.sec_val),
                        "volume": int(r.volume),
                        "adverse_events": int(r.adverse_events),
                    })
        except Exception:
            temporal_slices = []

    _fin_led_s7 = {}
    try:
        _fin_led_s7 = resolve_financial_ledger_with_contract(
            df_fact=df_fact,
            binary_target=s_bin,
            target_col=target_col,
            cost_col=cost_col,
            canonical=canonical,
            output_dir=out_dir,
            target_polarity=canonical.get("target_polarity"),
        )
    except Exception:
        _fin_led_s7 = {"ledger_role": "GROSS_LEDGER_EXPOSURE" if cost_col else "NON_MONETARY", "currency_verified": bool(cost_col), "currency_unit": canonical.get("unit_symbol") or ("$" if cost_col else "events"), "currency_display": {}}

    _s7_pol = str(canonical.get("target_polarity") or "ADVERSE_FAILURE").upper()
    _s7_unresolved = (_s7_pol == "UNRESOLVED")
    _s7_role = str(_fin_led_s7.get("ledger_role") or "NON_MONETARY").upper()
    _s7_curr_ver = bool(_fin_led_s7.get("currency_verified", canonical.get("currency_verified", False)))
    _s7_curr_disp = _fin_led_s7.get("currency_display") or {}

    if _s7_role == "CAMPAIGN_UNIT_ECONOMICS" and not _s7_curr_ver:
        unit_sym_resolved = "MU"
    elif cost_col:
        unit_sym_resolved = str(_s7_curr_disp.get("currency_unit") or canonical.get("unit_symbol") or "$").strip() or "$"
    else:
        unit_sym_resolved = "events"

    if _s7_unresolved:
        narrative_en = (
            f"Human Confirmation Required (Target Polarity UNRESOLVED): Target `{target_col}` polarity (`POSITIVE_CONVERSION` vs `ADVERSE_FAILURE`) "
            f"is ambiguous ({target_count:,} flagged / {total_records:,} rows, {target_rate_pct:.2f}%). Prescriptive pathways are held pending human verification."
        )
        narrative_hi = (
            f"Human Confirmation Required (Target Polarity UNRESOLVED): Target `{target_col}` accha result hai ya nuksan, yeh confirm karne ke baad hi optimization pathways khulenge."
        )
        _s7_pathways = []
    else:
        _s7_pathways = strat_dossier.get("pathways", [])

    _fin_disclosures: Dict[str, Any] = {
        "ledger_role": _s7_role,
        "currency_verified": _s7_curr_ver,
        "unit_label": _s7_curr_disp.get("unit_label_en") or unit_sym_resolved,
        "semantic_warning": _fin_led_s7.get("semantic_warning"),
    }
    if _s7_role == "SEPARATED_GROSS_SALES_AND_ACTUAL_PROFIT_LOSS":
        _fin_disclosures.update({
            "gross_sales_on_loss_orders": float(_fin_led_s7.get("gross_sales_on_loss_orders", 0.0)),
            "actual_negative_profit": float(_fin_led_s7.get("actual_negative_profit", 0.0)),
            "actual_loss_amount": float(_fin_led_s7.get("actual_loss_amount", 0.0)),
            "net_portfolio_profit": float(_fin_led_s7.get("net_portfolio_profit", 0.0)),
            "disclaimer": "Gross Sales on Loss-Making Orders is NOT realized loss; Actual Negative Profit is distinct from Overall Net Profit.",
        })
    elif _s7_role == "HOTEL_ADR_AND_UNADJUSTED_GBV":
        _fin_disclosures.update({
            "adr_sum_adverse": float(_fin_led_s7.get("adr_sum_adverse", 0.0)),
            "gross_booking_value_adverse": float(_fin_led_s7.get("gross_booking_value_adverse", 0.0)),
            "disclaimer": "Unadjusted Gross Booking Value Exposure (ADR x Nights) is NOT Net Lost Revenue.",
        })
    elif _s7_role == "PRODUCT_VALUE_ASSOCIATED_WITH_EVENTS":
        _fin_disclosures.update({
            "associated_product_value_adverse": float(_fin_led_s7.get("associated_product_value_adverse", 0.0)),
            "disclaimer": "Product Value (`Cost_of_the_Product`) associated with flagged orders — NOT verified shipping cost or direct cash loss.",
        })

    payload = {
        "meta": {
            "dataset_name": out_dir.parent.name,
            "engine": "DataX-Ray Bespoke Architecture V5.5",
            "archetype": design_bp["archetype"],
            "archetype_name": design_bp["archetype_name"],
            "executive_persona": design_bp["executive_persona"],
            "title_en": design_bp["executive_narrative"]["title_en"],
            "title_hi": design_bp["executive_narrative"]["title_hi"],
            "target_col": target_col,
            "target_polarity": _s7_pol,
            "requires_human_confirmation": _s7_unresolved,
            "generated_timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        },
        "ontology": design_bp["matched_ontology"],
        "dfii": design_bp["dfii_breakdown"],
        "design_system": design_bp["design_system"],
        "selected_panels": [p["id"] for p in design_bp["selected_panels"]],
        "selected_panels_detail": design_bp["selected_panels"],
        "rejected_panels_detail": design_bp["rejected_panels"],
        "global_kpis": {
            "total_records": total_records,
            "adverse_events": target_count,
            "adverse_rate_pct": target_rate_pct,
            "system_reliability_pct": round(100.0 - target_rate_pct, 2),
            "has_monetary_ledger": bool(cost_col),
            "ledger_role": _s7_role,
            "currency_verified": _s7_curr_ver,
            "currency_unit": unit_sym_resolved,
            "unit_symbol": unit_sym_resolved,
            "cost_column": cost_col or ("Campaign Unit Economics (MU)" if _s7_role == "CAMPAIGN_UNIT_ECONOMICS" else "None (Unit Counts)"),
            "adverse_capital_drag": round(total_adverse_cost, 2),
            "total_portfolio_volume": round(total_portfolio_cost, 2),
            "financial_disclosures": _fin_disclosures,
        },
        "circuit_breaker": {
            "active": is_cb_active,
            "p_value": round(p_val_num, 6),
            "z_stat": round(z_stat_num, 2),
            "relative_risk_multiplier": round(rr_mult, 2),
            "excess_events": round(excess_ev, 1)
        },
        "bottleneck": {
            "segment": best_bot_seg,
            "volume": int(strat_dossier.get("high_risk_volume", 0)),
            "events": int(strat_dossier.get("high_risk_events", 0)),
            "rate_pct": bot_rate,
            "rest_rate_pct": rest_rate,
            "excess_events": round(excess_ev, 1),
            "narrative_en": narrative_en,
            "narrative_hi": narrative_hi
        },
        "what_if_model": {
            "excess_events": round(excess_ev, 2),
            "excess_ci_low": round(excess_ci_lo, 2),
            "excess_ci_high": round(excess_ci_hi, 2),
            "avg_cost_per_event": round(avg_cost_ev, 6),
            "cohort_adverse_dollars": round(cohort_adv_dol, 2),
            "bottleneck_segment": best_bot_seg,
            "bottleneck_rate_pct": bot_rate,
            "rest_rate_pct": rest_rate
        },
        "pathways": _s7_pathways,
        "cube_slices": cube_slices,
        "prim_dim_name": prim_dim or "Segment",
        "sec_dim_name": sec_dim or "Subsegment",
        "prim_segments": prim_segments,
        "sec_segments": sec_segments,
        "widgets_data": {
            "temporal": {
                "is_temporal": is_temporal,
                "date_column": temp_date_col,
                "pop_delta_pp": temp_pop_delta,
                "trend_direction": temp_trend_dir,
                "periods": temporal_periods,
                "slices": temporal_slices
            },
            "pareto": pareto_data,
            "lollipop": lollipop_data,
            "heatmap": heatmap_data,
            "bubble": bubble_data,
            "cliffs": cliffs_data,
            "interaction": interaction_data,
            "triage": triage_data,
            "worklist_rows": worklist_rows
        }
    }

    return payload


# -----------------------------------------------------------------------------
# 6. STANDALONE HTML & NATIVE SVG BUILDER (ZERO-CDN)
# -----------------------------------------------------------------------------
def build_bespoke_html(payload: Dict[str, Any], design_bp: Dict[str, Any]) -> str:
    """Delegates standalone Zero-CDN HTML rendering to stage7_html_renderer."""
    return render_bespoke_html(
        payload,
        design_bp,
        archetype_specs=ARCHETYPE_SPECS,
        studio_themes=GLOBAL_STUDIO_THEMES,
    )


# -----------------------------------------------------------------------------
# 7. MASTER STAGE 7 ENTRY POINT
# -----------------------------------------------------------------------------
def synthesize_bespoke_dashboard(out_dir: str = "output", use_llm: bool = True) -> Dict[str, Any]:
    """
    Master Stage 7 Entry Point:
    1. Loads bi_ready_fact.parquet, blueprint, and downstream artifacts.
    2. Runs judge_dashboard_architecture() to determine domain archetype, DFII, and panels.
    3. Writes dashboard_design_blueprint.json.
    4. Computes zero-drift client micro-cube and builds DASHBOARD_PAYLOAD.
    5. Compiles 100% self-contained bespoke_executive_dashboard.html (Zero CDNs).
    """
    out = Path(out_dir).resolve()
    print(f"\n[*] [Stage 7 Bespoke Dashboard Architect] Synthesizing executive dashboard in: {out}...")

    # Locate canonical bi_ready_fact.parquet
    fact_parquet = locate_primary_fact_parquet(out, allow_legacy=True)
    if fact_parquet is None:
        raise FileNotFoundError(f"No Parquet fact table found in output directory: {out}")

    df_fact = pd.read_parquet(fact_parquet)
    df_fact.attrs["dataset_name"] = out.parent.name
    print(f"[*] Loaded Physical Fact Parquet: {fact_parquet.name} ({len(df_fact):,} rows, {len(df_fact.columns)} cols)")

    # Read blueprint if available
    bp_path = out / "execution_blueprint.json"
    blueprint = None
    if bp_path.exists():
        try:
            with open(bp_path, "r", encoding="utf-8") as f:
                blueprint = json.load(f)
        except Exception:
            blueprint = None

    # Resolve canonical target, cost, and strictly sanitized operational dimensions (contract-first)
    canonical = resolve_canonical_with_contract(df_fact, output_dir=out, blueprint=blueprint)
    target_col, cost_col, raw_prim_dim, raw_sec_dim = detect_key_columns(df_fact, blueprint=blueprint)
    prim_dim, sec_dim = _sanitize_operational_dimensions(
        df_fact=df_fact,
        target_col=target_col,
        cost_col=cost_col,
        prim_dim=raw_prim_dim,
        sec_dim=raw_sec_dim,
        canonical=canonical,
        blueprint=blueprint
    )

    # Read temporal trend summary if present
    temporal_file = out / "temporal_trend_summary.json"
    temporal_summary = None
    if temporal_file.exists():
        try:
            with open(temporal_file, "r", encoding="utf-8") as tf:
                temporal_summary = json.load(tf)
        except Exception:
            temporal_summary = None

    worklist_file = out / "actionable_priority_worklist.csv"

    strat_engine = StrategicDecisionEngine(df_fact, blueprint=blueprint)

    # 1. Judge Architecture & Generate Design Blueprint
    design_bp = judge_dashboard_architecture(
        df_fact=df_fact,
        target_col=target_col,
        cost_col=cost_col,
        prim_dim=prim_dim,
        sec_dim=sec_dim,
        blueprint=blueprint,
        strat_engine=strat_engine,
        temporal_summary=temporal_summary,
        worklist_path=worklist_file if worklist_file.exists() else None,
        use_llm=use_llm
    )

    bp_out_path = out / "dashboard_design_blueprint.json"
    with open(bp_out_path, "w", encoding="utf-8") as f:
        json.dump(design_bp, f, indent=2)
    print(f"[+] Dashboard Design Blueprint written to: {bp_out_path} (Archetype: {design_bp['archetype_name']}, DFII: {design_bp['dfii_score']})")

    # 2. Build Physical Dashboard Payload
    payload = build_dashboard_payload(
        df_fact=df_fact,
        target_col=target_col,
        cost_col=cost_col,
        prim_dim=prim_dim,
        sec_dim=sec_dim,
        canonical=canonical,
        design_bp=design_bp,
        strat_engine=strat_engine,
        out_dir=out
    )

    # 3. Build Standalone Interactive HTML Application
    html_content = build_bespoke_html(payload, design_bp)
    html_out_path = out / "bespoke_executive_dashboard.html"
    with open(html_out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"[+] Bespoke Executive Dashboard HTML rendered to: {html_out_path} ({len(html_content):,} bytes, 0 CDNs)")

    return {
        "status": "SUCCESS",
        "blueprint_path": str(bp_out_path),
        "html_dashboard": str(html_out_path),
        "archetype": design_bp["archetype"],
        "archetype_name": design_bp["archetype_name"],
        "dfii_score": design_bp["dfii_score"],
        "selected_panels": [p["id"] for p in design_bp["selected_panels"]]
    }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Stage 7: Bespoke Executive Dashboard Architect")
    parser.add_argument("pos_output", nargs="?", default=None, help="Output directory path (positional)")
    parser.add_argument("--output", dest="flag_output", default=None, help="Output directory path (flag)")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM persona refinement (offline deterministic)")
    args = parser.parse_args()
    out_dir_arg = args.flag_output or args.pos_output or "output"
    synthesize_bespoke_dashboard(out_dir=out_dir_arg, use_llm=(not args.no_llm))
