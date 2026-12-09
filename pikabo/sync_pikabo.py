"""
====================================================================================================
PIKABO SYNCHRONIZER & AST CODEBASE COMPILER (V15.1 ENTERPRISE GRADE)
====================================================================================================
Automatically discovers the complete DataX-Ray Core Engine dependency graph from
`autonomous_engine/` via Python AST analysis (including V8–V15.1, Phase 1–1.7,
and modular Steps 1–10 core modules), topologically sorts all core modules with
strict zero-cycle verification, resolves internal & aliased sibling imports cleanly,
prevents private helper name collisions, and compiles a self-contained monolith
(`pikabo/pikabo.py`).

Guarantees:
1. AST-Derived Zero-Drift Discovery: Automatically tracks every core engine module
   reachable from core pipeline, Q&A, Guard, Stage 7, and Stage 8/9 entrypoints
   (no stale hardcoded module list).
2. Strict Topological Compilation: Kahn's topological sort guarantees every helper
   and base module is defined BEFORE downstream stages, rejecting cycles loudly.
3. 100% Standalone Importable & Isolated Self-Test: Handles `from .mod`,
   `from autonomous_engine.mod`, `from mod`, and `as alias` bindings cleanly outside
   the repository (`cwd=tmp_path`, `PYTHONPATH=""`), and executes `tests/test_engine_statistics.py`
   via `--test`.
====================================================================================================
"""

from __future__ import annotations

import ast
import io
import os
import re
import sys
import tokenize
from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = REPO_ROOT / "autonomous_engine"

# Entrypoints that define the complete DataX-Ray autonomous analytics & forensic core
CORE_ENTRYPOINTS: List[str] = [
    "master_orchestrator",
    "anti_hallucination_guard",
    "conversational_qa_engine",
    "stage7_bespoke_dashboard_architect",
    "loop_fix_engine",
    "decision_prediction_engine",
    "boardroom_decision_judge",
    "side_by_side_comparator",
    "goal_pace_tracker",
    "historical_drift_radar",
]

# Non-core SaaS web/API/cloud/UI/benchmark/test/shim modules excluded from the core engine monolith
EXCLUDED_NON_CORE_MODULES: Set[str] = {
    "__init__",
    "api_server",
    "app_dashboard",
    "build_web_client",
    "cloud_preflight_verifier",
    "worker_entry",
    "queue_backend",
    "storage_backend",
    "tenant_auth",
    "billing_manager",
    "oauth_connectors",
    "live_connectors",
    "alert_dispatcher",
    "action_ledger",
    "decision_outcome_tracker",
    "pulse_payload_builder",
    "global_i18n_engine",
    "dynamic_etl_runner",
    # Relocated benchmark & test shims (K-11)
    "kaggle_harvester",
    "ten_year_blind_audit",
    "realtime_business_certification",
    "accuracy_benchmark_grader",
    "test_engine_statistics",
}

# Friendly metadata catalog for core modules (new AST-discovered modules auto-populate cleanly)
_KNOWN_AGENT_METADATA: Dict[str, Tuple[str, str, str, str]] = {
    "common_utils": ("SHARED_COMMON_UTILS", "CORE 0.1: Enterprise Common Utilities & Guards", "Core Shared Infrastructure", "Shared AST security gate, ZIP guard, SQL quoting, and helper routines."),
    "logger": ("SHARED_LOGGER", "CORE 0.2: Dual-Stream Structured Enterprise Logger", "Core Shared Infrastructure", "Rotating structured file logging + clean console output."),
    "safe_math_and_json_guard": ("SHARED_SAFE_MATH", "CORE 0.3: Safe Math, Outlier & Atomic JSON Guard", "Core Shared Infrastructure", "Safe division, inf/nan sanitization, bool-safe JSON serialization."),
    "atomic_windows_io": ("SHARED_ATOMIC_IO", "CORE 0.4: Enterprise Atomic Windows File I/O Guard", "Core Shared Infrastructure", "Atomic file writes with exponential backoff retry defeating WinError 32."),
    "content_hash_cache": ("SHARED_CONTENT_CACHE", "CORE 0.5: Content-Hash Dataset Caching Engine", "Core Shared Infrastructure", "Deterministic SHA-256 fingerprinting for dataset cache isolation."),
    "db_adapter": ("SHARED_DB_ADAPTER", "CORE 0.5B: Dual SQLite WAL / PostgreSQL Database Adapter", "Core Shared Infrastructure", "Unified database adapter isolating sqlite3 and supporting Cloud Postgres 16."),
    "duckdb_engine": ("SHARED_DUCKDB_ENGINE", "CORE 0.6: Enterprise DuckDB Vectorized Relational Engine", "Core Shared Infrastructure", "Out-of-core streaming SQL execution engine bypassing pandas memory limits."),
    "duckdb_streaming_engine": ("SHARED_DUCKDB_STREAMING", "CORE 0.6B: DuckDB Out-of-Core Streaming & Compaction", "Core Shared Infrastructure", "Streams 500k+ row CSVs directly to ZSTD Parquet with lossless downcasting."),
    "accounting_cleaners": ("SHARED_ACCOUNTING_CLEANERS", "CORE 0.6C: Leaf Accounting Number & Subtotal Cleaners", "Core Shared Infrastructure", "Dependency-free numeric currency and subtotal row cleaners."),
    "tally_pdf_ingestion": ("SHARED_TALLY_PDF_INGESTION", "CORE 0.6D: Tally/Marg Ledger Flattener & PDF Extractor", "Core Shared Infrastructure", "Flattens hierarchical Indian Tally ledgers and extracts multi-page PDF tables."),
    "robust_csv_sniffer": ("SHARED_CSV_SNIFFER", "CORE 0.7: Robust CSV Sniffer & Encoding Detector", "Core Shared Infrastructure", "Multi-encoding sniffer and delimiter/European-decimal detector."),
    "robust_excel_scanner": ("SHARED_EXCEL_SCANNER", "CORE 0.8: Robust Excel Scanner & Header Row Detector", "Core Shared Infrastructure", "Multi-sheet Excel scanner with entropy-based header row detection."),
    "domain_invariant_audit": ("SHARED_INVARIANT_AUDIT", "CORE 0.9: Domain Invariant & Row Drift Auditor", "Core Shared Infrastructure", "Mathematical invariant assertions: zero drift, PK uniqueness, referential integrity."),
    "certification_status": ("SHARED_CERTIFICATION_STATUS", "CORE 0.9B: Canonical Certification Status Taxonomy", "Core Shared Infrastructure", "Normalizes Layer-1 physical vs Layer-2 logical certification statuses."),
    "run_manager": ("SHARED_RUN_MANAGER", "CORE 0.10: Pipeline Run Manager & Unified DB Catalog", "Core Shared Infrastructure", "Manages isolated execution runs, telemetry, and immutable run manifests."),
    "key_sanitizer": ("SHARED_KEY_SANITIZER", "CORE 0.11: Deterministic Join-Key Normalizer", "Core Shared Infrastructure", "Canonicalizes cross-table identifier keys prior to relational joins."),
    "fuzzy_entity_matcher": ("SHARED_FUZZY_MATCHER", "CORE 0.12: Bounded Similarity Entity Matcher", "Core Shared Infrastructure", "Optional cardinality-safe fuzzy entity linkage defense."),
    "sentinel_and_outlier_guard": ("SHARED_SENTINEL_GUARD", "CORE 0.13: P&L-Safe Sentinel & Outlier Cleaner", "Core Shared Infrastructure", "Detects sentinel placeholders while strictly preserving legitimate P&L negatives."),
    "pii_scrubber": ("AGENT_1_PII_SCRUBBER", "AGENT 1.1: Local Privacy & PII Scrubbing Specialist", "Stage 1 - Privacy & Topology", "Detects and masks sensitive PII locally before LLM schema transmission."),
    "composite_key_detector": ("AGENT_1_KEY_DETECTOR", "AGENT 1.2: Composite & Foreign Key Discovery Agent", "Stage 1 - Privacy & Topology", "Identifies composite candidate keys and foreign key links across raw tables."),
    "cardinality_and_bridge_detector": ("AGENT_1_CARDINALITY_SCANNER", "AGENT 1.3: Cardinality & Multiplicity Defense Scanner", "Stage 1 - Privacy & Topology", "Scans 1:1, 1:N, N:M cardinality hazards to stop Cartesian explosions."),
    "stage1_topology_profiler": ("AGENT_1_TOPOLOGY_PROFILER", "AGENT 1.4: Schema Topology Profiler & Sanitizer", "Stage 1 - Privacy & Topology", "Profiles raw CSV/Excel/Parquet directories into schema_topology.json."),
    "rate_limiter": ("AGENT_2_RATE_LIMITER", "AGENT 2.1: Multi-Key API Pool & Rate Limiter Manager", "Stage 2 - Blueprint Formulation", "Manages multi-key API rate limiting and token usage ledger."),
    "stage2_ai_blueprint": ("AGENT_2_BLUEPRINT_ARCHITECT", "AGENT 2.2: Star-Schema Blueprint Architect", "Stage 2 - Blueprint Formulation", "Synthesizes star-schema design, join defenses, and assertion gates."),
    "column_semantic_profiler": ("AGENT_SEM_PROFILER", "CORE SEMANTIC 1: Column Semantic & Monetary Profiler", "Core Semantic Truth & Resolution", "Unified semantic classifier blocking ID/geo/leakage columns from monetary ledgers."),
    "financial_semantic_ledger": ("AGENT_FIN_LEDGER", "CORE SEMANTIC 2: Financial & P&L Semantic Ledger", "Core Semantic Truth & Resolution", "Computes authentic financial flows, P&L signs, and net margin ledgers."),
    "feature_governance": ("AGENT_FEAT_GOV", "CORE SEMANTIC 3: Feature & Leakage Governance Registry", "Core Semantic Truth & Resolution", "Prevents post-event, spatial, and constant noise leakage."),
    "target_resolver": ("AGENT_5_TARGET_RESOLVER", "CORE SEMANTIC 4: Canonical Ground-Truth Target & Cost Resolver", "Core Semantic Truth & Resolution", "Single source of truth for binary target polarity and authentic exposure."),
    "semantic_contract": ("AGENT_SEM_CONTRACT", "CORE SEMANTIC 5: Immutable Post-ETL Semantic Contract", "Core Semantic Truth & Resolution", "Locks semantic_contract.json at Stage 4.5 for downstream harmony."),
    "stage3_ai_code_generator": ("AGENT_3_CODE_GENERATOR", "AGENT 3: Vectorized Python ETL Synthesizer", "Stage 3 - Code Generation", "Generates ETL scripts with strict assertion gates and 1:N pre-aggregation."),
    "templated_dag_runner": ("AGENT_4_DAG_FALLBACK", "AGENT 4.1: Deterministic Out-of-Core DAG Runner", "Stage 4 - Sandbox Execution", "Executes deterministic relational DAG ETL with zero drift."),
    "self_healing_supervisor": ("AGENT_4_SELF_HEALING_SUPERVISOR", "AGENT 4.2: Multi-Tier Self-Healing Supervisor", "Stage 4 - Sandbox Execution", "Tier-0 micro-healer and closed-loop logical/structural healer."),
    "stage4_sandbox_executor": ("AGENT_4_SANDBOX_EXECUTOR", "AGENT 4.3: Sandbox Executor & AST Self-Healing Compiler", "Stage 4 - Sandbox Execution", "Runs dynamic ETL under AST security gate and env scrubbing."),
    "imbalance_aware_engine": ("AGENT_5_IMBALANCE_AUDITOR", "AGENT 5.2: Rare-Event & Class Imbalance Auditor", "Stage 5 - BI & Forensics", "Protects against severe class imbalance and misleading accuracy."),
    "strategic_decision_matrix": ("AGENT_5_MICRO_FORENSIC_ENGINE", "AGENT 5.3: Micro-Forensic Inquiry & Strategic Matrix", "Stage 5 - BI & Forensics", "Quartile cliffs, 2x2 matrices, Wilson CIs, and Simpson defenses."),
    "business_action_exporter": ("AGENT_5_ACTION_EXPORTER", "AGENT 5.4: Priority Worklist & Bilingual Summary Exporter", "Stage 5 - BI & Forensics", "Exports two-queue worklists, temporal trends, and EN/Hinglish briefs."),
    "growth_inventory_engine": ("AGENT_5_GROWTH_INVENTORY", "AGENT 5.4B: Sales, Profit, Forecast & Reorder Engine", "Stage 5 - BI & Forensics", "Computes ABC Pareto, negative-margin leaks, demand forecasts, and ROP."),
    "business_category_registry": ("AGENT_5_CATEGORY_REGISTRY", "AGENT 5.4C: Business Category Registry", "Stage 5 - BI & Forensics", "3-layer taxonomy detector with honest abstain and mismatch defense."),
    "category_intelligence_engine": ("AGENT_5_CATEGORY_INTELLIGENCE", "AGENT 5.4D: Category Economics & Statistics Engine", "Stage 5 - BI & Forensics", "Column-gated KPI economics across 10 canonical business categories."),
    "intelligent_date_normalizer": ("AGENT_5_DATE_NORMALIZER", "AGENT 5.4E: Intelligent Date & Excel Serial Normalizer", "Stage 5 - BI & Forensics", "Normalizes mixed UK/US strings and Excel serial dates to ISO dates."),
    "proactive_anomaly_radar": ("AGENT_5_PROACTIVE_ANOMALY_RADAR", "AGENT 5.4F: Proactive Anomaly & Cohort Acceleration Radar", "Stage 5 - BI & Forensics", "Detects EWMA/MAD time-series spikes and BH-FDR validated cohort shifts."),
    "voice_brief_synthesizer": ("AGENT_5_VOICE_BRIEF_SYNTHESIZER", "AGENT 5.4G: Voice Brief & Boardroom Print Pack", "Stage 5 - BI & Forensics", "60s EN/HI voice scripts, WhatsApp share packs, and A4 boardroom HTML."),
    "excel_multisheet_cleaner": ("AGENT_5_EXCEL_MULTISHEET_CLEANER", "AGENT 5.4H: Multi-Sheet Excel Auto-Merger & Cleaner", "Stage 5 - BI & Forensics", "Merges homogeneous tabs, strips subtotals, and writes audit receipts."),
    "cashflow_udhaar_engine": ("AGENT_5_CASHFLOW_UDHAAR", "AGENT 5.4I: Receivables Aging & Cashflow Recovery Radar", "Stage 5 - BI & Forensics", "0-30/31-60/61-90/90+ day aging buckets and party collection lists."),
    "side_by_side_comparator": ("AGENT_5_SIDE_BY_SIDE_COMPARATOR", "AGENT 5.4J: Side-by-Side Period & Branch Comparator", "Stage 5 - BI & Forensics", "Instant vectorized A-vs-B period or segment statistical diffs."),
    "goal_pace_tracker": ("AGENT_5_GOAL_PACE_TRACKER", "AGENT 5.4K: Target & Run-Rate Pace Tracker", "Stage 5 - BI & Forensics", "Tracks revenue goals, breach ceilings, and daily run-rate projections."),
    "historical_drift_radar": ("AGENT_5_HIST_DRIFT", "AGENT 5.4L: Historical Drift Radar", "Stage 5 - BI & Forensics", "Cross-run trajectory drift detection for recurring tenant workspaces."),
    "canonical_evidence_graph": ("AGENT_V9_EVIDENCE_GRAPH", "CORE BRAIN V9.1: Canonical Evidence Graph", "V9-V15.1 Cognitive Intelligence Stack", "Unifies verified numerical facts into a tamper-evident evidence graph."),
    "omni_leak_scanner": ("AGENT_V9_OMNI_SCANNER", "CORE BRAIN V9.2: Omni-Leak Scanner", "V9-V15.1 Cognitive Intelligence Stack", "Exhaustive multi-dimensional leakage and anomaly scanner."),
    "ranked_leak_synthesizer": ("AGENT_V9_RANKED_LEAKS", "CORE BRAIN V9.3: Ranked Leak Synthesizer", "V9-V15.1 Cognitive Intelligence Stack", "Ranks leaks by excess-risk impact, statistical power, and exposure."),
    "universal_200_questions_engine": ("AGENT_V9_200Q", "CORE BRAIN V9.4: Universal 200-Question Forensic Bank", "V9-V15.1 Cognitive Intelligence Stack", "Evaluates domain-adapted boardroom questions grounded in DuckDB."),
    "human_analyst_narrator": ("AGENT_V9_NARRATOR", "CORE BRAIN V9.5: Bilingual Principal Analyst Narrator", "V9-V15.1 Cognitive Intelligence Stack", "Synthesizes executive findings in plain English and Hinglish."),
    "universal_business_strategist": ("AGENT_V10_STRATEGIST", "CORE BRAIN V10: Universal Business Strategist", "V9-V15.1 Cognitive Intelligence Stack", "Formulates multi-lever strategic turnaround plans."),
    "mastermind_cognitive_brain": ("AGENT_V11_MASTERMIND", "CORE BRAIN V11: Mastermind Cognitive Brain", "V9-V15.1 Cognitive Intelligence Stack", "Cross-checks hypotheses and defends against noise and confounders."),
    "profit_loss_human_mind": ("AGENT_V12_PL_MIND", "CORE BRAIN V12: Profit & Loss Human Mind", "V9-V15.1 Cognitive Intelligence Stack", "Models gross/net P&L levers and operational unit economics."),
    "adversarial_profit_critic": ("AGENT_V13_PROFIT_CRITIC", "CORE BRAIN V13: Adversarial Profit & Stress Critic", "V9-V15.1 Cognitive Intelligence Stack", "Stress-tests strategy ROI assumptions against downside risk."),
    "campaign_unit_economics": ("AGENT_V14_CAMPAIGN_ECON", "CORE BRAIN V14: Campaign & Channel Unit Economics", "V9-V15.1 Cognitive Intelligence Stack", "Computes CAC, ROAS, contribution margin, and campaign payback."),
    "domain_sanity_judge": ("AGENT_V15_SANITY_JUDGE", "CORE BRAIN V15.1: Domain Sanity Judge", "V9-V15.1 Cognitive Intelligence Stack", "Blocks domain-nonsensical targets, features, and POS artifacts."),
    "multivariate_causal_engine": ("AGENT_V15_CAUSAL_ENGINE", "CORE BRAIN V15.2: Multivariate Causal Inference Engine", "V9-V15.1 Cognitive Intelligence Stack", "Estimates adjusted treatment effects controlling for confounders."),
    "action_reaction_simulator": ("AGENT_V15_REACTION_SIM", "CORE BRAIN V15.3: Action-Reaction Intervention Simulator", "V9-V15.1 Cognitive Intelligence Stack", "Simulates second-order operational reactions to strategic actions."),
    "domain_causal_world_model": ("AGENT_V15_WORLD_MODEL", "CORE BRAIN V15.4: Domain Causal World Model", "V9-V15.1 Cognitive Intelligence Stack", "Synthesizes domain causal pathways and downstream shock effects."),
    "autonomous_feature_forge": ("AGENT_V17_FEATURE_FORGE", "CORE BRAIN V17.1: Autonomous Feature Forge Cortex", "V17 Cognitive Neuron Architecture", "100% offline leak-proof synthesis of date-diffs, geo Haversine, past entity history & log stabilization."),
    "decision_prediction_engine": ("AGENT_STAGE8_PREDICT", "CORE BRAIN V15.5: Predictive Decision Lab (Stage 8)", "V9-V15.1 Cognitive Intelligence Stack", "Scores forward-looking intervention probabilities and uplift."),
    "boardroom_decision_judge": ("AGENT_STAGE9_JUDGE", "CORE BRAIN V15.6: AI Boardroom Decision Judge (Stage 9)", "V9-V15.1 Cognitive Intelligence Stack", "Simulates multi-persona executive debate and consensus synthesis."),
    "stage5_bi_synthesizer": ("AGENT_5_BI_SYNTHESIZER", "AGENT 5.5: Enterprise BI & 15-Step Forensic Synthesizer", "Stage 5 - BI & Forensics", "Executes 15-step flat BI orchestration and executive dossier export."),
    "stage6_semantic_viz_synthesizer": ("AGENT_6_SEMANTIC_VIZ_SYNTHESIZER", "AGENT 6.1: Power BI TMDL, Semantic Manifest & Vega-Lite Synthesizer", "Stage 6 - Semantic Model & Visuals", "Generates TMDL semantic model, metrics manifest, Vega specs, and checklist."),
    "conversational_qa_engine": ("AGENT_6_CONVERSATIONAL_QA", "AGENT 6.2: Grounded Conversational Business Q&A Engine", "Stage 6 - Semantic Model & Visuals", "Executes read-only DuckDB SQL queries in English/Hinglish."),
    "stage7_html_renderer": ("AGENT_7_HTML_RENDERER", "AGENT 7.1: Zero-CDN Bespoke Interactive HTML/SVG Renderer", "Stage 7 - Bespoke Dashboard Architecture", "Renders air-gapped Zero-CDN interactive executive HTML dashboard."),
    "stage7_bespoke_dashboard_architect": ("AGENT_7_BESPOKE_DASHBOARD", "AGENT 7.2: Bespoke Executive Dashboard Architect", "Stage 7 - Bespoke Dashboard Architecture", "Selects persona archetype, builds zero-drift micro-cube, compiles HTML."),
    "guard_checks_physics": ("AGENT_AUDIT_PHYSICS", "AUDIT GATE PART 1: Physical DuckDB Ground-Truth Checks (1-8)", "Governance & Verification", "Verifies row counts, events, monetary totals, and DuckDB truth."),
    "guard_checks_semantic_bi": ("AGENT_AUDIT_SEMANTIC_BI", "AUDIT GATE PART 2: Semantic BI, Worklist & Stage 7 Checks (9-20)", "Governance & Verification", "Audits TMDL, Vega specs, checklists, Stage 7 HTML, and worklists."),
    "guard_checks_cognitive_closure": ("AGENT_AUDIT_COGNITIVE", "AUDIT GATE PART 3: V9-V15.1 Cognitive Closure Checks (21-26)", "Governance & Verification", "Verifies causal simulation, leakage bans, and executive dossier harmony."),
    "anti_hallucination_guard": ("AGENT_AUDIT_ANTI_HALLUCINATION", "AUDIT AGENT 1: 26-Check Deterministic Anti-Hallucination Guard", "Governance & Verification", "Orchestrates Checks 1-26 against physical Parquet ground truth."),
    "loop_fix_engine": ("AGENT_AUDIT_LOOP_FIX", "AUDIT AGENT 2: Continuous Multi-Dataset Regression Engine", "Governance & Verification", "Continuously validates zero drift and invariants across benchmarks."),
    "master_orchestrator": ("MASTER_ORCHESTRATOR", "AGENT 0: Master Autonomous Pipeline Orchestrator", "Stage 0 - Master Orchestration", "Coordinates Stages 1-7, V9-V15.1 cognitive brains, self-healing, and Guard."),
}


def discover_all_engine_module_names(engine_dir: Optional[Path] = None) -> Set[str]:
    """Returns all Python module stems currently present in `autonomous_engine/`."""
    eng = Path(engine_dir) if engine_dir is not None else ENGINE_DIR
    return {p.stem for p in eng.glob("*.py") if p.stem != "__init__"}


def _extract_module_internal_deps(mod: str, eng: Path, all_mods: Set[str], excluded: Set[str]) -> Set[str]:
    path = eng / f"{mod}.py"
    if not path.exists():
        return set()
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    deps: Set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            top = (node.module or "").split(".")[0]
            if node.level > 0 and top in all_mods:
                deps.add(top)
            elif top == "autonomous_engine":
                parts = (node.module or "").split(".")
                if len(parts) > 1 and parts[1] in all_mods:
                    deps.add(parts[1])
                elif not (len(parts) > 1):
                    for a in node.names:
                        if a.name in all_mods:
                            deps.add(a.name)
            elif top in all_mods:
                deps.add(top)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                parts = alias.name.split(".")
                if parts[0] == "autonomous_engine" and len(parts) > 1 and parts[1] in all_mods:
                    deps.add(parts[1])
                elif parts[0] in all_mods:
                    deps.add(parts[0])
    deps.discard(mod)
    return {d for d in deps if d not in excluded}


def discover_core_modules_ast(engine_dir: Optional[Path] = None) -> List[str]:
    """
    Traces all core modules reachable from `CORE_ENTRYPOINTS` via AST and returns
    them in strict bottom-up topological dependency order (raising on any cycle).
    """
    eng = Path(engine_dir) if engine_dir is not None else ENGINE_DIR
    all_mods = discover_all_engine_module_names(eng)

    visited: Set[str] = set()
    graph: Dict[str, Set[str]] = {}
    queue: deque = deque([m for m in CORE_ENTRYPOINTS if m in all_mods])

    while queue:
        mod = queue.popleft()
        if mod in visited or mod in EXCLUDED_NON_CORE_MODULES:
            continue
        visited.add(mod)
        deps = _extract_module_internal_deps(mod, eng, all_mods, EXCLUDED_NON_CORE_MODULES)
        graph[mod] = deps
        for dep in sorted(deps):
            if dep not in visited:
                queue.append(dep)

    indeg: Dict[str, int] = {m: 0 for m in visited}
    rev: Dict[str, List[str]] = defaultdict(list)
    for mod, deps in graph.items():
        for dep in deps:
            if dep in visited:
                indeg[mod] += 1
                rev[dep].append(mod)

    ready = sorted(m for m, deg in indeg.items() if deg == 0)
    topo_order: List[str] = []
    while ready:
        # Keep master_orchestrator near the very end of independent entrypoints
        if "master_orchestrator" in ready and len(ready) > 1:
            ready.remove("master_orchestrator")
            ready.append("master_orchestrator")
        cur = ready.pop(0)
        topo_order.append(cur)
        for nxt in rev[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                ready.append(nxt)
        # Re-sort keeping master_orchestrator deferred among zero-indegree roots
        non_orch = sorted(m for m in ready if m != "master_orchestrator")
        ready = non_orch + (["master_orchestrator"] if "master_orchestrator" in ready else [])

    cycles = [m for m, deg in indeg.items() if deg > 0]
    if cycles:
        raise RuntimeError(f"Circular dependency detected among core modules: {sorted(cycles)}")
    return topo_order


def build_agents_config(engine_dir: Optional[Path] = None) -> List[Dict[str, str]]:
    """Builds the ordered compilation manifest from the live AST dependency graph."""
    eng = Path(engine_dir) if engine_dir is not None else ENGINE_DIR
    rel_dir = eng.name
    ordered_mods = discover_core_modules_ast(eng)
    cfg: List[Dict[str, str]] = []
    for mod in ordered_mods:
        meta = _KNOWN_AGENT_METADATA.get(mod)
        if meta is not None:
            agent_id, agent_name, stage, desc = meta
        else:
            pretty = mod.replace("_", " ").title()
            agent_id = f"CORE_{mod.upper()}"
            agent_name = f"CORE MODULE: {pretty}"
            stage = "Core Discovered Extension"
            desc = f"AST-discovered core module from {rel_dir}/{mod}.py."
        cfg.append({
            "agent_id": agent_id,
            "agent_name": agent_name,
            "file": f"{rel_dir}/{mod}.py",
            "module_stem": mod,
            "stage": stage,
            "description": desc,
        })

    # Append relocated unit/invariant test suite (K-11) at the bottom after all core modules
    cfg.append({
        "agent_id": "ENTERPRISE_TEST_SUITE",
        "agent_name": "AGENT 9: Enterprise Statistical & Invariant Test Suite",
        "file": "tests/test_engine_statistics.py",
        "module_stem": "test_engine_statistics",
        "stage": "Verification & Testing Gate",
        "description": "Automated unit tests validating Wilson CIs, z-tests, AST security, PII & invariants.",
    })
    return cfg


def _is_internal_import_node(node: ast.AST, internal_modules: Set[str]) -> bool:
    if isinstance(node, ast.ImportFrom):
        mod = (node.module or "").split(".")[0]
        if node.level > 0 and (mod in internal_modules or node.module is None):
            return True
        if mod == "autonomous_engine":
            parts = (node.module or "").split(".")
            return (len(parts) > 1 and parts[1] in internal_modules) or any(a.name in internal_modules for a in node.names)
        return mod in internal_modules
    if isinstance(node, ast.Import):
        return any(
            a.name.split(".")[0] == "autonomous_engine" or a.name.split(".")[0] in internal_modules
            for a in node.names
        )
    return False


def _build_monolith_fallback_body(node: ast.AST, indent: str) -> List[str]:
    """Generates clean fallback lines binding aliased internal imports in monolith globals()."""
    if isinstance(node, ast.ImportFrom):
        binds = []
        for alias in node.names:
            if alias.asname and alias.name != "*":
                binds.append(
                    f"{indent}    if '{alias.name}' in globals(): {alias.asname} = globals()['{alias.name}']"
                )
        if binds:
            return binds
    return [f"{indent}    pass"]


def patch_internal_imports_for_monolith(
    code: str,
    internal_modules: Optional[Set[str]] = None,
) -> str:
    """
    AST-precisely wraps internal package/sibling imports so they never raise
    ModuleNotFoundError when `pikabo.py` executes standalone outside the repo,
    while preserving `as alias` bindings in `globals()`.
    """
    mods = internal_modules if internal_modules is not None else discover_all_engine_module_names()
    lines = code.splitlines()
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code

    # Collect minimal non-overlapping statement line spans bottom-up
    spans: List[Tuple[int, int, str, ast.AST]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)) and _is_internal_import_node(node, mods):
            start_ln = int(getattr(node, "lineno", 0))
            end_ln = int(getattr(node, "end_lineno", start_ln))
            if start_ln <= 0:
                continue
            first_line = lines[start_ln - 1]
            # Skip already single-line semicolon-joined statements safely
            if ";" in first_line and start_ln == end_ln:
                continue
            indent = first_line[: len(first_line) - len(first_line.lstrip(" \t"))]
            spans.append((start_ln, end_ln, indent, node))

    # Deduplicate / sort strictly descending so line offsets stay exact
    spans.sort(key=lambda item: (item[0], item[1]), reverse=True)
    seen_lines: Set[int] = set()
    for start_ln, end_ln, indent, node in spans:
        span_range = set(range(start_ln, end_ln + 1))
        if span_range & seen_lines:
            continue
        seen_lines.update(span_range)
        orig_slice = lines[start_ln - 1 : end_ln]
        fallback_lines = _build_monolith_fallback_body(node, indent)
        replacement = (
            [f"{indent}try:"]
            + [f"    {ln}" if ln.strip() else ln for ln in orig_slice]
            + [f"{indent}except (ImportError, ModuleNotFoundError):"]
            + fallback_lines
        )
        lines[start_ln - 1 : end_ln] = replacement

    return "\n".join(lines) + ("\n" if code.endswith("\n") else "")


def _mangle_colliding_private_helpers(code: str, mod_stem: str, colliding_names: Set[str]) -> str:
    """
    Token-safely renames module-scoped colliding private helper functions (not dot attributes)
    so distinct modules defining `_norm` or `_fmt_money` with different signatures never clash.
    """
    if not colliding_names:
        return code
    rename_map = {name: f"_mod_{mod_stem}__{name.lstrip('_')}" for name in colliding_names}
    lines = code.splitlines(keepends=True)
    if not lines:
        return code

    edits: List[Tuple[int, int, int, int, str]] = []
    prev_tok_str = ""
    prev_tok_type = -1
    try:
        toks = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except tokenize.TokenError:
        return code

    for tok in toks:
        if tok.type == tokenize.NAME and tok.string in rename_map:
            is_attr_access = (prev_tok_type == tokenize.OP and prev_tok_str == ".")
            if not is_attr_access:
                s_row, s_col = tok.start
                e_row, e_col = tok.end
                edits.append((s_row, s_col, e_row, e_col, rename_map[tok.string]))
        if tok.type not in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
            prev_tok_type = tok.type
            prev_tok_str = tok.string

    # Apply replacements bottom-up on line strings
    edits.sort(key=lambda e: (e[0], e[1]), reverse=True)
    for s_row, s_col, e_row, e_col, new_name in edits:
        if s_row == e_row:
            ln = lines[s_row - 1]
            lines[s_row - 1] = ln[:s_col] + new_name + ln[e_col:]
    return "".join(lines)


def _find_colliding_private_defs(agents_cfg: List[Dict[str, str]]) -> Dict[str, Set[str]]:
    defs_by_name: Dict[str, List[str]] = defaultdict(list)
    for agent in agents_cfg:
        mod_stem = agent.get("module_stem") or ""
        if not mod_stem or mod_stem == "test_engine_statistics":
            continue
        src_path = REPO_ROOT / agent["file"]
        if not src_path.exists():
            continue
        try:
            tree = ast.parse(src_path.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("_") and not node.name.startswith("__"):
                defs_by_name[node.name].append(mod_stem)

    per_module_colliding: Dict[str, Set[str]] = defaultdict(set)
    for fn_name, mods in defs_by_name.items():
        if len(mods) > 1:
            for mod_stem in mods:
                per_module_colliding[mod_stem].add(fn_name)
    return per_module_colliding


INTERNAL_MODULES: Set[str] = discover_all_engine_module_names()
AGENTS_CONFIG: List[Dict[str, str]] = build_agents_config()


def sync_pikabo_codebase(output_path: Optional[Path] = None) -> Path:
    if output_path is None:
        output_path = REPO_ROOT / "pikabo" / "pikabo.py"

    output_path.parent.mkdir(parents=True, exist_ok=True)
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    internal_mods = discover_all_engine_module_names()
    agents_cfg = build_agents_config()
    colliding_private = _find_colliding_private_defs(agents_cfg)

    header_lines = [
        '"""',
        "=" * 100,
        "PIKABO -- UNIFIED ENTERPRISE AUTONOMOUS AI DATA ENGINE (MONOLITHIC CONSOLIDATION)",
        "=" * 100,
        f"Generated At : {timestamp_str}",
        "Purpose      : AST-derived single-source reference monolith containing all core DataX-Ray modules.",
        "Usage Scope  : Cross-checking, portable verification, and standalone `--test` execution.",
        "Core Engine  : DataX-Ray Autonomous Enterprise Engine (V15.1 AST-Auto-Synced Core)",
        "=" * 100,
        "",
        "INDEX OF SPECIALIZED MODULES CONSOLIDATED IN THIS FILE:",
    ]

    for idx, agent in enumerate(agents_cfg, 1):
        header_lines.append(f"  [{idx:02d}] {agent['agent_name']} ({agent['stage']})")
        header_lines.append(f"       Source: {agent['file']}")
        header_lines.append(f"       Role  : {agent['description']}")

    header_lines.extend([
        "",
        "=" * 100,
        '"""',
        "",
        "# This file is AST-compiled from autonomous_engine/ + tests/test_engine_statistics.py.",
        "# Production pipelines run via: python autonomous_engine/master_orchestrator.py",
        "",
        "from __future__ import annotations",
        "",
        "import sys",
        "import os",
        "import re",
        "import json",
        "import time",
        "import logging",
        "",
    ])

    compiled_chunks: List[str] = ["\n".join(header_lines) + "\n"]

    for idx, agent in enumerate(agents_cfg, 1):
        src_path = REPO_ROOT / agent["file"]
        banner = [
            "",
            "#" * 100,
            f"# SECTION {idx:02d} // {agent['agent_name'].upper()}",
            f"# STAGE      : {agent['stage']}",
            f"# SOURCE FILE: {agent['file']}",
            f"# DESCRIPTION: {agent['description']}",
            "#" * 100,
            "",
        ]
        compiled_chunks.append("\n".join(banner) + "\n")

        if src_path.exists():
            code_text = src_path.read_text(encoding="utf-8")
            code_text = re.sub(r"(?m)^\s*from\s+__future__\s+import\s+[^\n]+\n?", "", code_text)
            mod_stem = agent.get("module_stem", "")
            code_text = _mangle_colliding_private_helpers(code_text, mod_stem, colliding_private.get(mod_stem, set()))
            patched_code = patch_internal_imports_for_monolith(code_text, internal_modules=internal_mods)
            guarded_code = re.sub(
                r'if\s+__name__\s*==\s*[\'"]__main__[\'"]\s*:',
                'if False and __name__ == "__main__":  # Section CLI preserved for reference',
                patched_code,
            )
            compiled_chunks.append(guarded_code + "\n")
            if agent["agent_id"] == "SHARED_LOGGER":
                compiled_chunks.append("\n# Active Enterprise Logging: route all prints to structured logger\nprint = log_print\n\n")
        else:
            compiled_chunks.append(f"# [WARNING] Source file not found: {src_path}\n")

    compiled_chunks.append(
        """
# ====================================================================================================
# UNIFIED MASTER CLI ENTRY POINT FOR PIKABO MONOLITH
# ====================================================================================================
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="PIKABO Unified Autonomous Enterprise Engine")
    parser.add_argument("--data", default="raw_data", help="Path to raw data directory")
    parser.add_argument("--output", default="output", help="Path to deliverables output directory")
    parser.add_argument("--cache", default="cache", help="Path to parquet cache directory")
    parser.add_argument("--mode", default="ai", choices=["ai", "dag"], help="Execution mode ('ai' or 'dag')")
    parser.add_argument("--provider", default="gemini", choices=["gemini", "nemotron", "openrouter"], help="LLM provider")
    parser.add_argument("--test", action="store_true", help="Execute built-in self-contained invariant and statistical test suite")
    args = parser.parse_args()

    if args.test:
        print("[*] [PIKABO Monolith] Executing internal self-contained invariant and statistical test suite...")
        import unittest
        loader = unittest.TestLoader()
        suite = loader.loadTestsFromTestCase(TestEngineStatisticsAndGuards)
        runner = unittest.TextTestRunner(verbosity=2)
        result = runner.run(suite)
        if result.wasSuccessful():
            print("[+] [PIKABO Monolith] 100% ALL STATISTICAL AND INVARIANT TESTS PASSED!")
            sys.exit(0)
        else:
            print("[!] [PIKABO Monolith] Test failures detected!")
            sys.exit(1)

    os.environ["LLM_PROVIDER"] = args.provider
    print(f"[*] [PIKABO Monolith] Launching Master Autonomous Pipeline on: {args.data}...")
    success = run_master_pipeline(data_dir=args.data, output_dir=args.output, cache_dir=args.cache, mode=args.mode)
    sys.exit(0 if success else 1)
"""
    )

    compiled_content = "".join(compiled_chunks)
    tmp_path = output_path.parent / f".{output_path.name}.tmp_{os.getpid()}"
    with open(tmp_path, "w", encoding="utf-8") as f:
        f.write(compiled_content)
    os.replace(tmp_path, output_path)

    line_count = len(compiled_content.splitlines())
    size_kb = len(compiled_content.encode("utf-8")) / 1024

    print("[+] PIKABO Monolithic File Compiled Successfully!")
    print(f"    - Destination : {output_path.resolve()}")
    print(f"    - Total Agents: {len(agents_cfg)}")
    print(f"    - Total Lines : {line_count:,} lines")
    print(f"    - File Size   : {size_kb:.2f} KB")
    return output_path


if __name__ == "__main__":
    sync_pikabo_codebase()
