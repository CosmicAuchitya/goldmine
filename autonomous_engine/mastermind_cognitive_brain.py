"""
=============================================================================
V11.0 PRINCIPAL MASTERMIND COGNITIVE BRAIN (DataX-Ray V11.0)
=============================================================================
Links 4 expert cognitive disciplines into ONE mathematically verified,
end-to-end reasoning loop (`mastermind_cognitive_graph.json`):

  1. Business Analyst Mind (Problem Framing & Goal Lock)
     - Unit of observation, domain & target intent, financial truth boundary,
       and complete existing-column inventory (prevents asking for data we already have).
  2. Data Analyst Mind (Surface Signals, Threshold Cliffs & Non-Linear Paradoxes)
     - Baseline pain, continuous numerical cliffs (e.g. Discount > 0.20,
       lead_time > 100), and U-shaped / J-shaped discrete paradoxes (e.g. NumOfProducts).
  3. Data Scientist Mind (5-Hypothesis Empirical Verification Tree: H1..H5)
     - H1: Primary Independent Driver (survives joint multivariate control)
     - H2: Continuous Numeric Threshold Cliff (decision-stump + Adjusted OR/SD)
     - H3: 2-Way Compound Interaction Multiplier (exact joint physical rate)
     - H4: Simpson's Paradox / Confounder Shield (debunks false-alarm proxies)
     - H5: Positive Deviance / Protective Blueprint (what WORKS inside the business)
  4. First-Principles Problem Solver Mind (Linked Reasoning Trace & True Data Gaps)
     - Connects Symptom -> Root Cause -> Cliff/Amplifier -> Interaction Hotspot
       -> False-Alarm Shield -> Protective Benchmark -> Operational Lever
     - Computes Mastermind Causal Confidence Index (0-100) and strictly filters
       missing-data asks against existing columns (zero redundant asks!).
=============================================================================
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple


_STOP_TOKENS = {
    "id", "code", "flag", "pct", "percent", "rate", "ratio", "num", "number",
    "count", "total", "avg", "mean", "per", "of", "the", "and", "or", "to",
    "in", "by", "for", "from", "prior", "history", "historical", "customer",
    "guest", "user", "client", "employee", "order", "record", "data", "tier",
    "level", "score", "status", "type", "days", "date", "time", "value",
}


def _extract_stem_tokens(name: str) -> set:
    """Extracts meaningful root tokens from a column or unlock name for overlap checking."""
    # Split camelCase + snake_case + punctuation
    spaced = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name or ""))
    raw_toks = re.findall(r"[a-z0-9]+", spaced.lower())
    stems = set()
    for t in raw_toks:
        if len(t) <= 2 or t in _STOP_TOKENS:
            continue
        # Light plural/suffix normalization
        if t.endswith("ies") and len(t) > 4:
            t = t[:-3] + "y"
        elif t.endswith("ing") and len(t) > 5:
            t = t[:-3]
        elif t.endswith("ed") and len(t) > 4:
            t = t[:-2]
        elif t.endswith("s") and len(t) > 4 and not t.endswith("ss"):
            t = t[:-1]
        stems.add(t)
    return stems


def unlock_overlaps_existing_columns(
    unlock_col_name: str,
    existing_columns: Sequence[str],
) -> Optional[str]:
    """
    Returns the matching existing column name if `unlock_col_name` redundantly asks
    for a feature that ALREADY exists in the dataset, else None.
    """
    if not unlock_col_name or not existing_columns:
        return None
    u_low = re.sub(r"[^a-z0-9]+", "_", str(unlock_col_name).lower()).strip("_")
    u_stems = _extract_stem_tokens(unlock_col_name)

    # Known domain synonym families where asking for X when Y exists is redundant
    synonym_groups = [
        {"lead", "leadtime", "advance", "booking_window"},
        {"discount", "markdown", "rebate"},
        {"repeat", "repeated", "loyalty", "returning"},
        {"cancel", "cancellation", "canceled"},
        {"tenure", "longevity", "months_active"},
        {"overtime", "extra_hour"},
        {"age", "years_old"},
        {"balance", "account_balance"},
        {"salary", "income", "pay", "wage"},
        {"product", "numofproduct", "bundle"},
        {"active", "isactivemember", "activity"},
        {"delay", "late", "punctuality"},
        {"weight", "mass"},
        {"torque", "rotational", "rpm"},
        {"temperature", "temp"},
    ]

    for ec in existing_columns:
        ec_low = re.sub(r"[^a-z0-9]+", "_", str(ec).lower()).strip("_")
        if not ec_low:
            continue
        # Direct substring match (e.g. 'lead_time' inside 'lead_time_days_prior_to_arrival' or 'discount' inside 'customer_discount_pct')
        if len(ec_low) >= 4 and (ec_low in u_low or u_low in ec_low):
            return str(ec)
        ec_stems = _extract_stem_tokens(ec)
        # Direct strong stem match
        shared = u_stems & ec_stems
        if shared:
            # Any strong single-word operational concept match (discount, lead, tenure, overtime, loyalty, etc.)
            if len(shared) >= 2 or any(len(s) >= 6 for s in shared) or (len(ec_stems) == 1 and len(shared) == 1):
                return str(ec)
        # Synonym family match
        for grp in synonym_groups:
            if (u_stems & grp) and (ec_stems & grp):
                return str(ec)
    return None


def _fmt_driver_label(drv: Optional[Dict[str, Any]]) -> str:
    if not drv:
        return "N/A"
    dim = drv.get("dimension", "Unknown")
    seg = drv.get("segment", "Unknown")
    if drv.get("feature_type") == "numeric_cliff":
        return f"{dim} {seg}"
    return f"{dim} = {seg}"


def _infer_target_intent(target_col: Optional[str], domain_key: str) -> str:
    t = str(target_col or "").lower()
    if any(k in t for k in ("churn", "exited", "exit", "attrition", "cancel", "left", "resign", "unsub", "lapse")):
        return "RETENTION_CHURN_OR_EXIT"
    if any(k in t for k in ("profit", "margin", "loss", "net_income", "ebitda")):
        return "PROFITABILITY_AND_MARGIN"
    if any(k in t for k in ("delay", "late", "on_time", "reached", "sla", "turnaround")):
        return "ON_TIME_DELIVERY_AND_SLA"
    if any(k in t for k in ("default", "fraud", "claim", "delinquen", "chargeback", "risk", "bad_loan", "credit")):
        return "CREDIT_FRAUD_OR_RISK"
    if any(k in t for k in ("satisfaction", "csat", "nps", "rating", "review", "sentiment")):
        return "CUSTOMER_EXPERIENCE_AND_QUALITY"
    if any(k in t for k in ("failure", "defect", "fault", "machine", "scrap", "cut", "quality")):
        return "QUALITY_AND_RELIABILITY"
    if any(k in t for k in ("stroke", "heart", "diabetes", "disease", "death", "mortality", "readmit", "outcome", "clinical")):
        return "CLINICAL_RISK_AND_OUTCOMES"
    if any(k in t for k in ("subscribe", "response", "conversion", "deposit", "purchase", "converted", "y")):
        return "FUNNEL_CONVERSION_AND_GROWTH"
    return f"OPERATIONAL_OPTIMIZATION ({domain_key})"


def build_mastermind_cognitive_graph(
    evidence_graph: Dict[str, Any],
    out_dir: Optional[Path | str] = None,
    strat_dossier: Optional[Dict[str, Any]] = None,
    omni_report: Optional[Dict[str, Any]] = None,
    cliffs: Optional[List[Dict[str, Any]]] = None,
    physics_archetype: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Executes the 4-Mind Principal Mastermind Cognitive Loop on top of the verified
    Canonical Evidence Graph and persists `mastermind_cognitive_graph.json`.
    """
    scope = evidence_graph.get("dataset_scope") or {}
    dom = evidence_graph.get("unified_domain") or {}
    mv = evidence_graph.get("multivariate_causal") or {}
    chain = mv.get("causal_chain") or {}

    total_rows = int(scope.get("total_rows", 0))
    total_events = int(scope.get("total_adverse_events", 0))
    baseline_rate = float(scope.get("baseline_rate_pct", 0.0))
    target_col = scope.get("target_col")
    cost_col = scope.get("cost_col")
    is_fin = bool(scope.get("is_financial", False))
    existing_cols = list(scope.get("existing_columns") or [])
    dom_key = str(dom.get("domain_key", "general_operations"))
    vocab = dom.get("vocab") or {}
    entity_en = str(vocab.get("entity_en", "records"))
    entity_sg = str(vocab.get("entity_sg_en", "record"))

    ind_drivers = list(mv.get("independent_drivers") or [])
    ind_nums = list(mv.get("independent_numeric_drivers") or [])
    confounded = list(mv.get("confounded_proxies") or [])
    protective = list(mv.get("protective_benchmarks") or [])
    paradoxes = list(mv.get("nonlinear_paradoxes") or [])
    triage = list(mv.get("capacity_triage_curve") or [])
    model_auc = mv.get("model_auc")

    target_intent = _infer_target_intent(target_col, dom_key)

    # -------------------------------------------------------------------------
    # MIND 1: BUSINESS ANALYST (Problem Framing & Goal Lock)
    # -------------------------------------------------------------------------
    business_analyst_frame = {
        "unit_of_observation": f"1 row = 1 {entity_sg} ({total_rows:,} audited {entity_en})",
        "domain_key": dom_key,
        "domain_name": dom.get("domain_name", "Enterprise Operations"),
        "executive_persona": dom.get("executive_persona", "Executive Operations Leadership"),
        "target_column": target_col,
        "target_intent": target_intent,
        "baseline_adverse_rate_pct": baseline_rate,
        "total_adverse_events": total_events,
        "financial_scope": (
            f"Verified monetary ledger on `{cost_col}`"
            if is_fin and cost_col
            else f"Non-monetary physical volume (`{entity_en}` — zero fabricated currency)"
        ),
        "operational_physics": physics_archetype or "PENDING_CLASSIFICATION",
        "existing_columns_count": len(existing_cols),
        "existing_columns": existing_cols,
    }

    # -------------------------------------------------------------------------
    # MIND 2: DATA ANALYST (Surface Signals, Threshold Cliffs & Paradoxes)
    # -------------------------------------------------------------------------
    data_analyst_scan = {
        "controlled_categorical_dimensions": mv.get("controlled_dimensions") or [],
        "promoted_discrete_factors": mv.get("promoted_discrete_factors") or [],
        "controlled_numeric_drivers": mv.get("controlled_numeric_drivers") or [],
        "top_numeric_cliffs": [
            {
                "feature": n["dimension"],
                "cliff_rule": f"{n['dimension']} {n['segment']}",
                "risk_rate_pct": n["unadjusted_rate_pct"],
                "safe_rate_pct": n["rest_rate_pct"],
                "lift": n["unadjusted_lift"],
                "adjusted_or_per_sd": n.get("adjusted_or_per_plus_1sd", n["adjusted_odds_ratio"]),
                "excess_events": n["excess_events_est"],
            }
            for n in ind_nums[:4]
        ],
        "nonlinear_paradoxes": paradoxes,
    }

    # -------------------------------------------------------------------------
    # MIND 3: DATA SCIENTIST (5-Hypothesis Empirical Verification Tree H1..H5)
    # -------------------------------------------------------------------------
    hypotheses: List[Dict[str, Any]] = []

    prim = chain.get("primary_independent_driver") or (ind_drivers[0] if ind_drivers else None)
    sec = chain.get("secondary_mechanism") or (
        next((d for d in ind_drivers[1:] if prim and d["dimension"] != prim["dimension"]), None)
    )
    hotspot = chain.get("compound_hotspot")
    cp0 = confounded[0] if confounded else None
    pb0 = protective[0] if protective else None

    # H1: Primary Structural Root Cause
    if prim:
        hypotheses.append({
            "id": "H1",
            "mind": "Data Scientist",
            "question": f"Is `{_fmt_driver_label(prim)}` a true independent root cause after controlling for all other features?",
            "verdict": "PROVEN_INDEPENDENT",
            "evidence": (
                f"{prim['unadjusted_rate_pct']:.1f}% vs {prim['rest_rate_pct']:.1f}% rest "
                f"(Adjusted OR {prim['adjusted_odds_ratio']:.2f}×; ~{prim['excess_events_est']:,.0f} excess {entity_en})."
            ),
            "metric_value": prim["adjusted_odds_ratio"],
        })
    else:
        hypotheses.append({
            "id": "H1",
            "mind": "Data Scientist",
            "question": "Does a single dominant structural cohort drive excess risk?",
            "verdict": "UNIFORM_OR_DIFFUSE",
            "evidence": "No categorical or numeric factor exceeded independent multivariate threshold (OR >= 1.15×).",
            "metric_value": 1.0,
        })

    # H2: Continuous Numeric Threshold Cliff
    if ind_nums:
        n0 = ind_nums[0]
        hypotheses.append({
            "id": "H2",
            "mind": "Data Scientist + Data Analyst",
            "question": f"Does a continuous numeric threshold cliff in `{n0['dimension']}` trigger non-linear failure?",
            "verdict": "PROVEN_NUMERIC_CLIFF",
            "evidence": (
                f"`{n0['dimension']} {n0['segment']}` jumps to {n0['unadjusted_rate_pct']:.1f}% vs "
                f"{n0['rest_rate_pct']:.1f}% below cliff ({n0['unadjusted_lift']:.2f}× lift; "
                f"Adjusted OR {n0['adjusted_odds_ratio']:.2f}× per SD; ~{n0['excess_events_est']:,.0f} excess {entity_en})."
            ),
            "metric_value": n0["adjusted_odds_ratio"],
        })
    else:
        hypotheses.append({
            "id": "H2",
            "mind": "Data Scientist + Data Analyst",
            "question": "Is risk driven by a sharp continuous numerical breakpoint?",
            "verdict": "CATEGORICAL_DOMINATED",
            "evidence": "Primary variance is explained by discrete/categorical cohorts rather than a linear numeric threshold.",
            "metric_value": 1.0,
        })

    # H3: 2-Way Compound Interaction Multiplier (Link Everything!)
    if hotspot:
        hypotheses.append({
            "id": "H3",
            "mind": "Mastermind Linker",
            "question": f"When `{hotspot['driver_1']}` and `{hotspot['driver_2']}` combine, does risk compound beyond baseline?",
            "verdict": "PROVEN_COMPOUND_HOTSPOT",
            "evidence": (
                f"Joint slice ({hotspot['volume']:,} {entity_en}) spikes to {hotspot['compound_rate_pct']:.1f}% "
                f"({hotspot['lift_vs_baseline']:.2f}× vs {baseline_rate:.1f}% baseline)."
            ),
            "metric_value": hotspot["compound_rate_pct"],
        })
    elif paradoxes:
        px0 = paradoxes[0]
        hypotheses.append({
            "id": "H3",
            "mind": "Mastermind Linker",
            "question": f"Does `{px0['dimension']}` hide a non-linear paradox missed by simple averages?",
            "verdict": "PROVEN_NONLINEAR_PARADOX",
            "evidence": px0["explanation_en"],
            "metric_value": px0["worst_rate_pct"],
        })
    else:
        hypotheses.append({
            "id": "H3",
            "mind": "Mastermind Linker",
            "question": "Do multiple drivers compound synergistically?",
            "verdict": "SINGLE_AXIS_DOMINANT",
            "evidence": "Risk concentrates predominantly along the primary independent dimension.",
            "metric_value": baseline_rate,
        })

    # H4: Simpson's Paradox / Confounder False-Alarm Defense
    if cp0:
        hypotheses.append({
            "id": "H4",
            "mind": "Data Scientist (Confounder Shield)",
            "question": f"Is `{cp0['dimension']} = {cp0['segment']}` ({cp0['unadjusted_rate_pct']:.1f}% raw) a real cause or a confounded proxy?",
            "verdict": "DEBUNKED_CONFOUNDER",
            "evidence": (
                f"Apparent {cp0['unadjusted_lift']:.2f}× lift collapses to Adjusted OR {cp0['adjusted_odds_ratio']:.2f}× "
                f"({cp0.get('attenuation_pct', 0.0):.1f}% attenuation) once controlled — DO NOT waste CapEx blocking it in isolation."
            ),
            "metric_value": cp0["adjusted_odds_ratio"],
        })
    else:
        hypotheses.append({
            "id": "H4",
            "mind": "Data Scientist (Confounder Shield)",
            "question": "Are any elevated raw dimensions spurious proxy mirrors?",
            "verdict": "NO_MAJOR_PROXY_TRAP",
            "evidence": "Top observed dimensions retained consistent direction under joint multivariate control.",
            "metric_value": 1.0,
        })

    # H5: Positive Deviance / Protective Blueprint ("What WORKS?")
    if pb0:
        hypotheses.append({
            "id": "H5",
            "mind": "Problem Solver (Positive Deviance)",
            "question": f"Which cohort already proves high performance inside this business?",
            "verdict": "PROVEN_PROTECTIVE_BLUEPRINT",
            "evidence": (
                f"`{pb0['dimension']} = {pb0['segment']}` holds adverse rate down to {pb0['unadjusted_rate_pct']:.1f}% "
                f"(vs {pb0['rest_rate_pct']:.1f}% rest; protective Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×) — clone its operating model."
            ),
            "metric_value": pb0["adjusted_odds_ratio"],
        })
    else:
        hypotheses.append({
            "id": "H5",
            "mind": "Problem Solver (Positive Deviance)",
            "question": "Is there a clearly protective benchmark cohort to replicate?",
            "verdict": "BASELINE_PARITY_TARGET",
            "evidence": f"Use the healthy rest-of-business baseline ({baseline_rate:.1f}%) as the convergence parity benchmark.",
            "metric_value": baseline_rate,
        })

    # -------------------------------------------------------------------------
    # MIND 4: FIRST-PRINCIPLES PROBLEM SOLVER (Linked Trace & Confidence Index)
    # -------------------------------------------------------------------------
    t10 = next((t for t in triage if t.get("top_pct_capacity") == 10), triage[0] if triage else None)
    auc_f = float(model_auc) if model_auc is not None else 0.50
    lift10 = float(t10.get("lift_vs_baseline", 1.0)) if t10 else 1.0

    # Mastermind Causal Confidence Index (0–100): combines discriminative power, triage lift, and evidence breadth
    conf_score = 0.0
    conf_score += min(45.0, max(0.0, (auc_f - 0.50) * 100.0))  # up to 45 pts from ROC-AUC (0.95+ = 45)
    conf_score += min(25.0, max(0.0, (lift10 - 1.0) * 10.0))  # up to 25 pts from Top-10% lift
    conf_score += 10.0 if prim else 0.0
    conf_score += 10.0 if (ind_nums or paradoxes or hotspot) else 0.0
    conf_score += 5.0 if cp0 else 0.0
    conf_score += 5.0 if pb0 else 0.0
    causal_confidence_index = int(round(max(0.0, min(100.0, conf_score))))

    reasoning_links: List[Dict[str, str]] = [
        {
            "step": "1. OBSERVE (Business Analyst)",
            "link": f"Baseline pain is {baseline_rate:.2f}% ({total_events:,} adverse {entity_en} out of {total_rows:,}); intent = {target_intent}.",
        },
        {
            "step": "2. ISOLATE ROOT CAUSE (Data Scientist)",
            "link": (
                f"Primary independent driver is `{_fmt_driver_label(prim)}` "
                f"(Adjusted OR {prim['adjusted_odds_ratio']:.2f}×, {prim['unadjusted_rate_pct']:.1f}% vs {prim['rest_rate_pct']:.1f}% rest)."
                if prim
                else "No single dominant independent driver — diffuse baseline variance."
            ),
        },
        {
            "step": "3. LINK AMPLIFIER / CLIFF / PARADOX (Data Analyst)",
            "link": (
                f"Compounds with `{_fmt_driver_label(sec)}` -> joint hotspot reaches {hotspot['compound_rate_pct']:.1f}% across {hotspot['volume']:,} {entity_en}."
                if (sec and hotspot)
                else (
                    paradoxes[0]["explanation_en"]
                    if paradoxes
                    else (
                        ind_nums[0]["explanation_en"]
                        if ind_nums
                        else "Primary driver acts independently without a secondary cliff."
                    )
                )
            ),
        },
        {
            "step": "4. SHIELD FALSE ALARMS (Confounder Defense)",
            "link": (
                f"Ignore `{cp0['dimension']} = {cp0['segment']}` in isolation (raw {cp0['unadjusted_rate_pct']:.1f}% collapses to Adjusted OR {cp0['adjusted_odds_ratio']:.2f}×)."
                if cp0
                else "No major proxy trap detected; all top drivers remain directionally valid."
            ),
        },
        {
            "step": "5. CLONE WHAT WORKS (Positive Deviance)",
            "link": (
                f"Replicate `{pb0['dimension']} = {pb0['segment']}` ({pb0['unadjusted_rate_pct']:.1f}% adverse rate; Adjusted OR {pb0['adjusted_odds_ratio']:.2f}×)."
                if pb0
                else f"Converge bottleneck cohort toward rest-of-business healthy baseline."
            ),
        },
        {
            "step": "6. DEPLOY CAPACITY-CONSTRAINED LEVER (Problem Solver)",
            "link": (
                f"Deploy surgical intervention strictly on the Top-10% priority queue (~{t10['flagged_records_est']:,} {entity_en}) "
                f"for {t10['precision_pct']:.1f}% precision ({t10['lift_vs_baseline']:.2f}× lift, {t10['recall_pct']:.1f}% total recall)."
                if t10
                else "Deploy phased 30/60/90-day pilot with explicit guardrail KPIs."
            ),
        },
    ]

    # Render concise bilingual Mastermind Reasoning Trace Markdown
    md_en_lines = [
        "\n### 7B. Principal Mastermind Cognitive Reasoning Graph (V11.0 — 4-Mind Linked Investigation)",
        f"- **Mastermind Causal Confidence Index**: **{causal_confidence_index}/100** | *Target Intent*: `{target_intent}` | *Model ROC-AUC*: `{auc_f:.4f}`",
    ]
    for rl in reasoning_links:
        md_en_lines.append(f"- **{rl['step']}**: {rl['link']}")
    if paradoxes:
        for px in paradoxes[:2]:
            md_en_lines.append(f"- **Non-Linear Paradox Discovered**: {px['explanation_en']}")
    md_en_lines.append("- **Empirical Hypothesis Tests (H1–H5)**:")
    for h in hypotheses:
        md_en_lines.append(f"  - **{h['id']} [{h['verdict']}]** *({h['mind']})*: {h['question']} -> {h['evidence']}")

    md_hi_lines = [
        "\n### 7B. मास्टरमाइंड कॉग्निटिव ब्रेन — 4-माइंड जांच चेन (V11.0)",
        f"- **मास्टरमाइंड कॉज़ल कॉन्फ़िडेंस स्कोर**: **{causal_confidence_index}/100** | *लक्ष्य*: `{target_intent}` | *ROC-AUC*: `{auc_f:.4f}`",
    ]
    for h in hypotheses:
        md_hi_lines.append(f"- **{h['id']} [{h['verdict']}]**: {h['evidence']}")

    graph = {
        "schema_version": "11.0",
        "cognitive_architecture": "4_MIND_PRINCIPAL_MASTERMIND",
        "audited_fact_records": total_rows,
        "is_financial": is_fin,
        "causal_confidence_index": causal_confidence_index,
        "mind_1_business_analyst": business_analyst_frame,
        "mind_2_data_analyst": data_analyst_scan,
        "mind_3_data_scientist_hypotheses": hypotheses,
        "mind_4_problem_solver_trace": reasoning_links,
        "mastermind_markdown_en": "\n".join(md_en_lines),
        "mastermind_markdown_hi": "\n".join(md_hi_lines),
    }

    if out_dir is not None:
        out_path = Path(out_dir).resolve()
        out_file = out_path / "mastermind_cognitive_graph.json"
        try:
            out_file.write_text(json.dumps(graph, indent=2, ensure_ascii=False), encoding="utf-8")
            print(
                f"[+] V11.0 Principal Mastermind Cognitive Brain written to: {out_file} "
                f"(Confidence: {causal_confidence_index}/100, Cliffs: {len(ind_nums)}, Paradoxes: {len(paradoxes)})"
            )
        except Exception as exc:
            print(f"[!] Warning: Could not persist mastermind_cognitive_graph.json: {exc}")

    return graph
