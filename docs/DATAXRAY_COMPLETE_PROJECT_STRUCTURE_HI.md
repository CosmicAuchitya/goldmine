# DataX-Ray 360 — Complete Project Architecture & Internal Systems Report

> [!NOTE]
> यह रिपोर्ट पूरे repository workspace (`c:/Users/91945/OneDrive/Desktop/XXX/Ai aotumation learning`) के **हर बड़े और छोटे subsystem** का complete structural blueprint है। इसमें मुख्य **DataX-Ray 360** platform ([`autonomous_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine)), portable compiler ([`pikabo/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/pikabo)), sibling projects, historical prototypes (`01_`–`06_`), और हर 113-file internal module के काम करने का तरीका आसान Hindi/Hinglish में दिया गया है।

---

## 1. पूरे Repository का नक्शा (Top-Level Workspace Map)

इस workspace में मुख्य रूप से **DataX-Ray 360 Autonomous Enterprise Data Engine** रहता है, लेकिन इसके साथ-साथ portable bundler (`pikabo/`), पुराने evolutionary prototypes (`01_` से `06_`), और 3 अलग sibling projects (`ai_coding_agent/`, `cricket_intelligence_platform/`, `luck_max_engine/`) भी इसी root folder में organized हैं।

```mermaid
flowchart TD
    Root["Workspace Root (Ai aotumation learning)"] --> Core["Core Flagship: autonomous_engine/ (113 files, 97 .py)"]
    Root --> Bundler["Portable Compiler: pikabo/ (sync_pikabo.py -> pikabo.py)"]
    Root --> Siblings["Sibling Sub-Projects"]
    Root --> Evolution["Evolution History (01_ to 06_ Prototypes)"]
    Root --> QA["Testing, Benchmarks & Shadow Audits"]
    Root --> Ops["Deploy, Docker, CI/CD & Docs"]

    Siblings --> Agent["ai_coding_agent/ (41 .py via main.py / cli.py)"]
    Siblings --> Cricket["cricket_intelligence_platform/ (10,392 files, 77 .py)"]
    Siblings --> Luck["luck_max_engine/ (20 files, 15 .py)"]

    QA --> Tests["tests/ (61 .py test suites)"]
    QA --> Kaggle["kaggle_benchmarks/ (1,559 files)"]
    QA --> HumanBM["human_vs_dataxray_benchmarks/ (445 files)"]
    QA --> Arena["adversarial_sparring_arena/ (73 files)"]
    QA --> Artifacts["artifacts/ (780 files - Shadow Audits)"]
    QA --> Runs["runs/ (5,673 files - Isolated Execution Workspaces)"]
```

### Root Directories & Core Entrypoints Inventory

| Category | Directory / File | Size / Counts | काम और Role (Purpose) |
| :--- | :--- | :--- | :--- |
| **Core Engine** | [`autonomous_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine) | 113 files (97 `.py`) | DataX-Ray 360 का मुख्य 7-stage autonomous data, semantic, forensic, BI और SaaS backend/frontend engine। |
| **Portable Bundler** | [`pikabo/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/pikabo) | `pikabo.py`, `pikaboo 2.0.py`, `sync_pikabo.py` | Bottom-up compiler जो 40+ [`autonomous_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine) modules को single portable Python file (`pikabo.py`) में bundle करता है। |
| **Test Suite** | [`tests/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/tests) | 61 `.py` files | Unit, invariant, adversarial security, Phase 1/1.5/1.6/1.7 regression और business product test suites। |
| **Sibling: Coding Agent** | [`ai_coding_agent/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/ai_coding_agent) | 41 `.py` files | अलग AI coding assistant (`AutonomousAgentEngine`, `OllamaClient`, `ApprovalManager`, `SQLiteMemory`)। |
| **Desktop / CLI Launchers** | [`main.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/main.py) / [`cli.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/cli.py) | 35L (`main.py`), 70L (`cli.py`) | `ai_coding_agent` के entrypoints: `main.py` PySide6 Desktop GUI चलाता है और `cli.py` headless terminal mode। |
| **Sibling: Cricket** | [`cricket_intelligence_platform/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/cricket_intelligence_platform) | 10,392 files (77 `.py`) | अलग sports/cricket analytics workspace। |
| **Sibling: Luck Max** | [`luck_max_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/luck_max_engine) | 20 files (15 `.py`) | अलग experimental engine sub-project। |
| **Evolution (`01_`–`06_`)** | [`01_data_analytics_automation/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/01_data_analytics_automation) ... [`06_enterprise_v3_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/06_enterprise_v3_engine) | 6 folders | DataX-Ray बनने की step-by-step history (basic profiler से लेकर v4 resilient engine तक)। |
| **Benchmarks & Datasets** | [`kaggle_benchmarks/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/kaggle_benchmarks), [`human_vs_dataxray_benchmarks/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/human_vs_dataxray_benchmarks), [`enterprise_showcase_data/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/enterprise_showcase_data), [`user_test_datasets/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/user_test_datasets), [`datasets/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/datasets) | 1,559 + 445 + 100 + 192 + 8 files | 100 enterprise benchmarks, human-vs-AI comparison suites और test datasets। |
| **Shadow Audits & Sparring** | [`artifacts/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/artifacts), [`adversarial_sparring_arena/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/adversarial_sparring_arena) | 780 files (7 `.py`) + 73 files | Phase 1.5/1.6/1.7 shadow audits, diagnostic reports और adversarial stress tests। |
| **Runtime Workspaces** | [`runs/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/runs) | 5,673 files (54 `.py`) | हर run के isolated `runs/<run_id>/artifacts/` outputs, logs और SQLite operational stores। |
| **Scripts, Docs & Deploy** | [`scripts/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/scripts), [`docs/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/docs), [`deploy/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/deploy), [`.github/workflows/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/.github/workflows) | 9 scripts, runbooks, `ci_release_gate.yml` | Stress/E2E scripts, deployment runbook, architecture docs और automated CI Release Gate। |
| **Config & Containers** | [`Dockerfile`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/Dockerfile), `docker-compose*.yml`, [`Caddyfile`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/Caddyfile), `requirements*.txt/lock` | `Dockerfile` (48L), `Caddyfile` (22L), etc. | Non-root container packaging, reverse proxy TLS routing और locked dependencies। |
| **Legacy / Misc Labs** | `lab_experiments/` (84 files), `scratch/` (50 files), `temp_meta/` (8 files), `uncensored_agent_ui/` (7 files), `us_bypass_extension/` (10 files) | Experimental | R&D sandbox, scratch files और पुराने UI/extension experiments। |
| **Core Guides** | [`AGENTS.md`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/AGENTS.md), [`README.md`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/README.md) | 337L (`AGENTS.md`), 109L (`README.md`) | AI operational directives, 100/100 benchmark history और project overview। |

---

## 2. `autonomous_engine/` — Complete 7-Layer Deep Dive (हर छोटा-बड़ा System कैसे काम करता है)

[`autonomous_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine) के अंदर कुल **113 files (97 Python modules + Frontend sources + SQLite DBs)** हैं। इसे समझने के लिए पूरा engine **7 functional layers** में बाँटा जा सकता है: पहले data safely clean और join होता है, फिर semantic polarity और money ledger तय होता है, उसके बाद forensic/causal brains असली drivers निकालते हैं, फिर dashboards और business tools बनते हैं, और अंत में [`anti_hallucination_guard.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/anti_hallucination_guard.py) हर claim को physical DuckDB SQL से verify करता है।

### End-to-End 7-Stage Pipeline Flow

```mermaid
flowchart LR
    Input["Raw Data (CSV / Excel / Parquet / PDF)"] --> L1["Layer 1: Ingestion, PII Scrubbing & Key Guards"]
    L1 --> S1["Stage 1: stage1_topology_profiler.py"]
    S1 --> S2["Stage 2: stage2_ai_blueprint.py + rate_limiter.py"]
    S2 --> S3["Stage 3: stage3_ai_code_generator.py (AST Check)"]
    S3 --> S4["Stage 4: stage4_sandbox_executor.py (Self-Heal / DAG Fallback)"]
    S4 --> L3["Layer 3: Target Polarity, Ledger & Feature Governance"]
    L3 --> S5["Stage 5: stage5_bi_synthesizer.py + Layer 4 Forensic Brains"]
    S5 --> S6["Stage 6: stage6_semantic_viz_synthesizer.py (TMDL / Vega-Lite)"]
    S6 --> S7["Stage 7: stage7_bespoke_dashboard_architect.py (Zero-CDN HTML)"]
    S5 --> L5["Layer 5: Business Products (200-Q, Worklists, Q&A, i18n)"]
    S7 --> L6["Layer 6: anti_hallucination_guard.py (DuckDB SQL Audits)"]
    L5 --> L6
```

---

### Layer 1: Ingestion, Data Cleaning, Key Protection & Core Infrastructure (19 Modules)

यह layer कच्चे और गंदे enterprise files को अंदर लेती है और **शुरुआती data corruption, PII leakage, Cartesian join explosion और Windows file locks** से बचाती है।

| Module | Lines | Exact Role (छोटे से छोटा Guard क्या बचाता है?) |
| :--- | :--- | :--- |
| [`robust_csv_sniffer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/robust_csv_sniffer.py) | 235L | Broken CSV delimiters, UTF-8/BOM encodings और ragged lines को safely detect व parse करता है। |
| [`robust_excel_scanner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/robust_excel_scanner.py) | 224L | Excel workbooks में असली header row और merged/dirty data regions ढूँढता है। |
| [`excel_multisheet_cleaner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/excel_multisheet_cleaner.py) | 307L | Multi-sheet Excel files को clean tabular structure में normalize करता है। |
| [`tally_pdf_ingestion.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/tally_pdf_ingestion.py) | 348L | Indian Tally / accounting PDF exports से structured ledgers और tables extract करता है। |
| [`pii_scrubber.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/pii_scrubber.py) | 193L | **100% local PII guard**: emails, phones, tokens और tracebacks को LLM पर जाने से पहले scrub करता है। |
| [`intelligent_date_normalizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/intelligent_date_normalizer.py) | 116L | Mixed date formats (`DD/MM/YY`, `YYYY-MM-DD`, timestamps) को एक uniform format में लाता है। |
| [`sentinel_and_outlier_guard.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/sentinel_and_outlier_guard.py) | 100L | `-999`, `999999`, या placeholder sentinel numbers को real averages/sums बिगाड़ने से रोकता है। |
| [`key_sanitizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/key_sanitizer.py) | 87L | Join करने से पहले IDs से trailing spaces, case mismatch और hidden chars हटाकर silent join failures रोकता है। |
| [`composite_key_detector.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/composite_key_detector.py) | 101L | जब single ID unique न हो, तो multi-column composite primary keys पहचानता है। |
| [`cardinality_and_bridge_detector.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/cardinality_and_bridge_detector.py) | 120L | Join से पहले `1:1`, `1:N` और `N:M` cardinality detect करता है ताकि Cartesian row explosion (`multiplicity drift`) न हो। |
| [`fuzzy_entity_matcher.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/fuzzy_entity_matcher.py) | 146L | थोड़ी spelling difference वाले category/entity नामों को match करता है। |
| [`common_utils.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/common_utils.py) | 287L | पूरे engine में shared string, path, column और normalization helper utilities। |
| [`atomic_windows_io.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/atomic_windows_io.py) | 94L | Windows OS पर atomic file write/replace करता है ताकि concurrent reads से file lock या partial corruption न हो। |
| [`safe_math_and_json_guard.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/safe_math_and_json_guard.py) | 120L | `NaN`, `Infinity`, division-by-zero और broken JSON serialization crashes को रोकता है। |
| [`content_hash_cache.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/content_hash_cache.py) | 104L | File content hash के आधार पर caching करता है ताकि एक ही unchanged data दोबारा process न हो। |
| [`logger.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/logger.py) | 121L | Dual-stream structured rotating logging (`runs/logs/enterprise_pipeline.log`) चलाता है। |
| [`run_manager.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/run_manager.py) | 190L | हर execution को अलग `runs/<run_id>/artifacts/` folder में isolate करता है और zip-slip / workspace traversal रोकता है। |
| [`rate_limiter.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/rate_limiter.py) | 489L | Multi-key Gemini API pool (28 RPM pacing + model fallback) manage करता है ताकि quota errors से pipeline न रुके। |
| [`kaggle_harvester.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/kaggle_harvester.py) | 139L | Benchmark testing के लिए Kaggle datasets download और organize करता है। |

---

### Layer 2: 7-Stage Pipeline Orchestration & Self-Healing Execution (15 Files)

यह DataX-Ray की **रीढ़ (backbone)** है। [`master_orchestrator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/master_orchestrator.py) Stages 1 से 7 को क्रम में चलाता है, self-healing supervisor के ज़रिए runtime errors खुद ठीक करता है, और अगर AI code फेल हो तो deterministic DAG fallback पर आ जाता है।

| Module / File | Lines | Exact Role |
| :--- | :--- | :--- |
| [`master_orchestrator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/master_orchestrator.py) | 619L | Stages 1–7, `RunManager`, `templated_dag_runner`, `LoopFixVerifier` और `self_healing_supervisor` को एक साथ wire करता है। |
| [`stage1_topology_profiler.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage1_topology_profiler.py) | 557L | **Stage 1**: सभी tables को scan कर schema, composite keys और cardinality (`1:1`, `1:N`, `N:M`) निकालकर [`schema_topology.json`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/schema_topology.json) बनाता है। |
| [`stage2_ai_blueprint.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage2_ai_blueprint.py) | 517L | **Stage 2**: LLM + untrusted schema boundaries के साथ Star-Schema modeling (`primary_fact` व dimensions) कर [`execution_blueprint.json`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/execution_blueprint.json) बनाता है और prompt injection sanitize करता है। |
| [`stage3_ai_code_generator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage3_ai_code_generator.py) | 174L | **Stage 3**: Vectorized ETL code ([`dynamic_etl_runner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/dynamic_etl_runner.py)) generate करता है जिसमें `len(final_fact) == len(initial_fact)` और 1:N pre-aggregation invariant gates होते हैं। |
| [`stage4_sandbox_executor.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage4_sandbox_executor.py) | 409L | **Stage 4**: Generated ETL को static AST security validation और least-privilege sanitized env के साथ sandbox subprocess में timeout guard के साथ चलाता है। |
| [`self_healing_supervisor.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/self_healing_supervisor.py) | 624L | Runtime exceptions पकड़कर AST level पर ETL code को auto-patch करता है; retry budget खत्म होने पर [`templated_dag_runner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/templated_dag_runner.py) चालू करता है। |
| [`templated_dag_runner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/templated_dag_runner.py) | 1051L | **Deterministic Fallback Engine**: AI code fail होने पर बिना AI के 100% deterministic relational Star-Schema ETL व `0` Cartesian drift गारंटी देता है। |
| [`duckdb_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/duckdb_engine.py) | 236L | In-process DuckDB analytical SQL engine जो `bi_ready_fact.parquet` और dimensional CSVs पर fast queries चलाता है। |
| [`duckdb_streaming_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/duckdb_streaming_engine.py) | 177L | Memory limit के अंदर बड़े files को streaming mode में DuckDB से process करता है। |
| [`stage5_bi_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage5_bi_synthesizer.py) | 1171L | **Stage 5**: Normalized `bi_dim_*.csv`, `bi_ready_fact.parquet`, `POWERBI_TABLEAU_MEASURE_GUIDE.md` (DAX/Tableau guide) और micro-forensic reports बनाता है। |
| [`stage6_semantic_viz_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage6_semantic_viz_synthesizer.py) | 1380L | **Stage 6**: Power BI/Fabric TMDL (`semantic_model/`), MetricFlow/Cube-compatible `semantic_metrics_manifest.json`, Vega-Lite v5 charts, interactive HTML और `CERTIFICATION_AUDIT_CHECKLIST.md` बनाता है। |
| [`stage7_bespoke_dashboard_architect.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage7_bespoke_dashboard_architect.py) | 3827L | **Stage 7**: Domain ontology (12 ontologies × 5 archetypes) चुनकर 10-widget catalog से adaptive panels, DuckDB zero-drift micro-cube cross-filtering, English/Hinglish + Light/Dark toggle, ROI simulator और Zero-CDN `bespoke_executive_dashboard.html` बनाता है। |
| [`dynamic_etl_runner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/dynamic_etl_runner.py) | 262L | Stage 3 द्वारा बनाया गया runnable ETL script artifact। |
| [`execution_blueprint.json`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/execution_blueprint.json) / [`schema_topology.json`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/schema_topology.json) | 37L / 182L | Stage 2 blueprint और Stage 1 topology के latest/template JSON snapshots। |

---

### Layer 3: Semantic Integrity, Target Polarity & Financial Truth (7 Modules)

यह layer उन असली bugs को खत्म करने के लिए बनी है जहाँ AI **"अच्छे conversion को गलती से नुकसान मान ले"** या **"किसी ID/count/unverified number को \$ पैसा मान ले"**:

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`target_resolver.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/target_resolver.py) | 1485L | Target column की **3 स्पष्ट states** resolve करता है: `POSITIVE_CONVERSION`, `ADVERSE_FAILURE`, या `UNRESOLVED` (ambiguous targets पर जबरदस्ती गलत assumption नहीं बनाता)। साथ ही spatial `x`/`y`/`z` collision से भी बचाता है। |
| [`column_semantic_profiler.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/column_semantic_profiler.py) | 1136L | हर column का असली semantic role पहचानता है (identifier, metric, category, datetime, spatial, text) ताकि कोई column गलत category में न जाए। |
| [`financial_semantic_ledger.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/financial_semantic_ledger.py) | 452L | पैसों से जुड़े metrics के लिए strict ledger roles तय करता है — ताकि unverified currency को `\$` न दिखाया जाए और non-monetary columns को revenue/loss न माना जाए। |
| [`feature_governance.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/feature_governance.py) | 281L | Post-event target leakage features (जैसे call के बाद पता चलने वाला `duration`, `reservation_status`, `HDF`/`OSF` sub-flags, `arr_delay`) को drivers व recommendations से block करता है। |
| [`imbalance_aware_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/imbalance_aware_engine.py) | 117L | Rare failure events (`<1%` या imbalanced targets) पर naive accuracy के बजाय सही statistical handling लागू करता है। |
| [`domain_invariant_audit.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/domain_invariant_audit.py) | 102L | Domain-level physical और logical invariants (जैसे rates `0–100%`, non-negative counts) चेक करता है। |
| [`certification_status.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/certification_status.py) | 61L | Strict certification state enum/helper जो semantic flaws होने पर output को `CERTIFIED` मानने के बजाय `STILL INCORRECT` / blocked mark करता है। |

---

### Layer 4: Forensic, Causal & Cognitive Decision Brains (11 Modules)

यह engine सिर्फ macro correlations नहीं बताता; यह **micro-level forensic math** से असली root causes, threshold cliffs और P&L impact निकालता है:

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`strategic_decision_matrix.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/strategic_decision_matrix.py) | 1996L | **MicroForensicEngine**: Decile threshold cliffs, 2×2 interaction matrices, compound tail risk (worst 5%), operational triage policies, Wilson/Newcombe 95% CIs, pooled z-tests, Simpson's Paradox checks और Statistical Circuit-Breaker ($p \ge 0.05$ noise पर `\$0` CapEx freeze)। |
| [`multivariate_causal_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/multivariate_causal_engine.py) | 786L | Confounders को control करते हुए multivariate causal relationships और adjusted effects निकालता है। |
| [`canonical_evidence_graph.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/canonical_evidence_graph.py) | 364L | हर claim को exact physical DuckDB evidence nodes से जोड़कर एक unified evidence graph बनाता है ताकि cross-report contradiction न हो। |
| [`mastermind_cognitive_brain.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/mastermind_cognitive_brain.py) | 495L | Multi-angle reasoning कर cross-module insights को executive thesis में synthesize करता है। |
| [`universal_business_strategist.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/universal_business_strategist.py) | 1407L | Conservative, Surgical और Structural action pathways बनाता है (honest pros, cons और collateral friction के साथ)। |
| [`profit_loss_human_mind.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/profit_loss_human_mind.py) | 1459L | Technical metrics को CFO/owner-level P&L, margin और cash impact में अनुवाद करता है। |
| [`adversarial_profit_critic.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/adversarial_profit_critic.py) | 793L | Proposed strategies पर खुद हमला कर flaws, fake savings और over-optimistic ROI claims को काटता है। |
| [`campaign_unit_economics.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/campaign_unit_economics.py) | 415L | Marketing/growth datasets के लिए CAC, LTV और cohort unit economics का audit करता है। |
| [`domain_causal_world_model.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/domain_causal_world_model.py) | 653L | Industry-specific causal priors व domain rules (Healthcare, Banking, Retail, SCADA, Logistics आदि) लागू करता है। |
| [`action_reaction_simulator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/action_reaction_simulator.py) | 257L | किसी business action को बदलने पर expected second-order reactions (risk vs scrap/volume trade-off) simulate करता है। |
| [`domain_sanity_judge.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/domain_sanity_judge.py) | 250L | Domain classification (`_classify_domain`) और output recommendations की real-world sanity जांचता है। |

---

### Layer 5: Business Intelligence Products, 200-Q Engine, Q&A & i18n (20 Modules)

यह layer technical outputs को **non-coder founders, CXOs और frontline teams** के इस्तेमाल लायक ready-to-use products में बदलती है:

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`universal_200_questions_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/universal_200_questions_engine.py) | 3344L | 200 तक granular micro-forensic और domain-specific business questions खुद formulate व answer करता है। |
| [`omni_leak_scanner.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/omni_leak_scanner.py) | 1643L | पूरे dataset में revenue leaks, process bottlenecks, churn pockets और operational friction को scan करता है। |
| [`ranked_leak_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/ranked_leak_synthesizer.py) | 1455L | मिले हुए leaks को verifiable impact और statistical significance के हिसाब से rank करता है। |
| [`business_action_exporter.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/business_action_exporter.py) | 1366L | Frontline teams के लिए दो-queue **row-level `actionable_priority_worklist.csv`** और zero-jargon **`PLAIN_BUSINESS_SUMMARY.md`** निर्यात करता है। |
| [`human_analyst_narrator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/human_analyst_narrator.py) | 1033L | Dry statistical numbers को clear executive storytelling और bilingual English + Roman-Hinglish brief में लिखता है। |
| [`growth_inventory_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/growth_inventory_engine.py) | 1350L | Inventory bottlenecks, stockout/overstock risk और growth levers detect करता है। |
| [`business_category_registry.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/business_category_registry.py) | 987L | Supported enterprise industries और उनके ontologies/KPI definitions का central registry। |
| [`category_intelligence_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/category_intelligence_engine.py) | 1039L | Product category / SKU-level margin, velocity और defect intelligence निकालता है। |
| [`proactive_anomaly_radar.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/proactive_anomaly_radar.py) | 719L | Data में छिपे unexpected spikes, silent failures और operational anomalies का radar scan चलाता है। |
| [`historical_drift_radar.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/historical_drift_radar.py) | 225L | Genuine calendar Period-over-Period drift और temporal shifts (`temporal_trend_summary.json`) track करता है। |
| [`voice_brief_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/voice_brief_synthesizer.py) | 545L | C-level executives के लिए concise audio/voice-ready summary script तैयार करता है। |
| [`cashflow_udhaar_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/cashflow_udhaar_engine.py) | 337L | Receivables, overdue balances (`udhaar`), payment delays और working capital drag का हिसाब लगाता है। |
| [`side_by_side_comparator.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/side_by_side_comparator.py) | 341L | दो periods, branches, या cohorts की side-by-side तुलना करता है। |
| [`goal_pace_tracker.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/goal_pace_tracker.py) | 270L | Targets के मुकाबले current run-rate और required pace calculate करता है। |
| [`decision_prediction_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/decision_prediction_engine.py) | 2807L | Predictive modeling, risk scoring और decision simulation endpoints के पीछे का engine। |
| [`decision_outcome_tracker.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/decision_outcome_tracker.py) | 450L | लिए गए decisions के actual real-world outcomes को SQLite (`decision_outcomes.sqlite`) में track करता है। |
| [`action_ledger.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/action_ledger.py) | 381L | Tracked actions और team commitments का persistent audit log (`action_ledger.sqlite`) रखता है। |
| [`boardroom_decision_judge.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/boardroom_decision_judge.py) | 1019L | Boardroom-ready options को risk, ROI और statistical evidence के आधार पर evaluate करता है। |
| [`conversational_qa_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/conversational_qa_engine.py) | 2627L | Read-only DuckDB sandbox में **English / Hinglish natural-language Q&A** चलाता है — सीधे physical data से verified उत्तर देता है। |
| [`global_i18n_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/global_i18n_engine.py) | 831L | UI और reports के लिए multi-language (i18n) translation व localization engine। |

---

### Layer 6: Deterministic Verification, Anti-Hallucination & Regression Gates (6 Modules)

DataX-Ray की सबसे खास ताकत यह है कि AI जो कुछ लिखता है, उस पर **आँख मूँदकर भरोसा नहीं किया जाता** — Layer 6 हर claim को physical SQL और deterministic checks से verify करती है:

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`anti_hallucination_guard.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/anti_hallucination_guard.py) | 1747L | **Checks 1–26**: Physical DuckDB Parquet tables के खिलाफ हर LLM claim cross-verify करता है — Cartesian drift check, column existence, SQL formula execution, cross-wired rate audit, Check 11 Bespoke Dashboard (XSS/Zero-CDN/micro-cube drift), Check 24 Currency Governance आदि। |
| [`loop_fix_engine.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/loop_fix_engine.py) | 197L | Historical benchmarks पर regression verification (`LoopFixVerifier`) चलाकर पुराने bugs को वापस आने से रोकता है। |
| [`accuracy_benchmark_grader.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/accuracy_benchmark_grader.py) | 500L | Engine outputs को human ground-truth benchmarks के खिलाफ grade करता है। |
| [`realtime_business_certification.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/realtime_business_certification.py) | 797L | Production run के समय real-time semantic + numerical certification gate चलाता है। |
| [`ten_year_blind_audit.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/ten_year_blind_audit.py) | 748L | Unseen/blind longitudinal stress audit suite चलाकर long-horizon stability जांचता है। |
| [`test_engine_statistics.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/test_engine_statistics.py) | 179L | Confidence intervals, z-tests और chi-square जैसे statistical primitives को verify करता है। |

---

### Layer 7: Frontend UI, FastAPI Backend, Cloud Scale & State Stores (29 Files + DBs)

यह layer पूरे DataX-Ray को एक **self-serve web application, REST API और multi-tenant cloud worker architecture** में बदलती है:

#### 7A. Modular Web Frontend (`frontend_src/` $\rightarrow$ `web_client.html`)
- [`frontend_src/shell_head.html`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/shell_head.html) (7L) + [`frontend_src/body.html`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/body.html) (2000L) + [`frontend_src/styles.css`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/styles.css) (4267L) + [`frontend_src/shell_foot.html`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/shell_foot.html) (3L)
- Modular JS files:
  - [`01_i18n_and_state.js`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/js/01_i18n_and_state.js) (1372L): Client-side localization और application state।
  - [`02_upload_and_pulse.js`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/js/02_upload_and_pulse.js) (2035L): Drag-and-drop dataset upload और executive pulse metrics।
  - [`03_leaks_qa_and_workspace.js`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/frontend_src/js/03_leaks_qa_and_workspace.js) (3460L): Ranked leaks, interactive Q&A, workspace switcher और views।
- [`build_web_client.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/build_web_client.py) (180L) इन सभी source files को जोड़कर single-file compiled [`web_client.html`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/web_client.html) (13,144L) में build करता है।

#### 7B. API Server, Routers & Portal

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`api_server.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/api_server.py) | 3594L | Main FastAPI REST backend server जो authentication, file upload, job triggers, connectors, Q&A और dashboard endpoints serve करता है। |
| [`app_dashboard.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/app_dashboard.py) | 1193L | Self-serve drag-and-drop web portal launcher। |
| [`pulse_payload_builder.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/pulse_payload_builder.py) | 1109L | Frontend के "Executive Pulse" views के लिए verified JSON payload compile करता है। |
| [`routers/__init__.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/__init__.py) | 29L | Dual package/direct-script `import_engine_module` helper और router exports। |
| [`routers/predict_router.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/predict_router.py) | 222L | Prediction और simulation endpoints। |
| [`routers/boardroom_router.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/boardroom_router.py) | 124L | Boardroom decision endpoints। |
| [`routers/i18n_router.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/i18n_router.py) | 125L | Multi-language translation API endpoints। |
| [`routers/system_router.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/system_router.py) | 53L | Healthcheck व system status endpoints। |
| [`routers/v8_features_router.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/routers/v8_features_router.py) | 285L | V8 business command suite endpoints (anomaly radar, cashflow/udhaar, comparator, goal pace आदि)। |

#### 7C. Connectors, Auth, Billing & Cloud Persistence Adapters

| Module | Lines | Exact Role |
| :--- | :--- | :--- |
| [`live_connectors.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/live_connectors.py) | 1891L | Live databases/SaaS sources से data sync connectors। |
| [`oauth_connectors.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/oauth_connectors.py) | 913L | OAuth tokens और third-party integrations को `oauth_vault.sqlite` के साथ manage करता है। |
| [`alert_dispatcher.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/alert_dispatcher.py) | 340L | High-severity anomalies या metric breaches पर notifications/alerts भेजता है। |
| [`tenant_auth.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/tenant_auth.py) | 512L | Multi-tenant user authentication और session verification (`auth_users.sqlite`)। |
| [`billing_manager.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/billing_manager.py) | 735L | Subscription plans, usage limits और quota checks (`billing_plans.sqlite`)। |
| [`db_adapter.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/db_adapter.py) | 697L | Local SQLite से production Postgres पर seamless migration व dual compatibility देता है। |
| [`storage_backend.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/storage_backend.py) | 370L | Local filesystem बनाम cloud object storage abstraction। |
| [`queue_backend.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/queue_backend.py) | 286L | Background job queue abstraction (`jobs.sqlite` / cloud queue)। |
| [`worker_entry.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/worker_entry.py) | 249L | Queued pipeline jobs को asynchronously execute करने वाला cloud worker process। |
| [`cloud_preflight_verifier.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/cloud_preflight_verifier.py) | 377L | Cloud/production deploy से पहले environment, secrets, adapters और build readiness check करता है। |

> [!TIP]
> Runtime state stores (`auth_users.sqlite`, `billing_plans.sqlite`, `jobs.sqlite`, `oauth_vault.sqlite`, `action_ledger.sqlite`, `decision_outcomes.sqlite`) `runs/` के अंदर persist होते हैं ताकि SaaS mode बिना external DB के भी local machine पर चल सके, और ज़रूरत पड़ने पर `scripts/migrate_sqlite_to_postgres.py` + `db_adapter.py` से Postgres पर जा सके।

---

## 3. Supporting Ecosystems, Sibling Sub-Projects & CI/CD

### A. `pikabo/` — Portable Monolith Compiler
[`pikabo/sync_pikabo.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/pikabo/sync_pikabo.py) एक bottom-up compiler है जो 40+ [`autonomous_engine/`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine) modules की dependency tree को जोड़कर single standalone script [`pikabo/pikabo.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/pikabo/pikabo.py) (जिसमें `python pikabo/pikabo.py --test` built-in test CLI भी है) और `pikaboo 2.0.py` में compile करता है।

### B. Sibling Sub-Projects (DataX-Ray के बाहर, लेकिन इसी Root में)
1. **`ai_coding_agent/`** (41 `.py` files): एक स्वतंत्र local coding assistant (`AutonomousAgentEngine`, `OllamaClient`, `ApprovalManager`, `SQLiteMemory`) जिसे [`main.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/main.py) (PySide6 Desktop UI) या [`cli.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/cli.py) (Headless CLI) से चलाया जाता है।
2. **`cricket_intelligence_platform/`** (10,392 files, 77 `.py`): अलग cricket analytics project।
3. **`luck_max_engine/`** (20 files, 15 `.py`): अलग experimental engine।

### C. Evolution Folders (`01_` से `06_`)
यह folders दिखाते हैं कि DataX-Ray कैसे develop हुआ:
- `01_data_analytics_automation/` (`01_understand_dataset.py`, `02_automated_query_engine.py`, `03_smart_metadata_profiler.py`)
- `02_domain_intelligence/` (`business_ontology.py`, `domain_classifier.py`, `test_any_business.py`)
- `03_impact_aware_data_engineering/` (`impact_healer.py` + `quarantined_records.csv`)
- `04_autonomous_dashboard_and_insights/` (`stage1_dashboard_generator.py`, `stage2_insight_extractor.py`, `run_visual_intelligence_pipeline.py`)
- `05_autonomous_master_agent/` (`master_agent.py`, `universal_file_loader.py`)
- `06_enterprise_v3_engine/` (`universal_semantic_agent.py`, `universal_v4_resilient_engine.py`)

### D. DevOps, Containerization & Automated Release Gates
- **Containers & Reverse Proxy**: [`Dockerfile`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/Dockerfile) (48L non-root deployment), `docker-compose.yml` (38L), `docker-compose.prod.yml` (56L), `docker-compose.cloud.yml` (117L), [`Caddyfile`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/Caddyfile) (22L), `requirements*.txt` / `.lock` और [`deploy/DEPLOYMENT_RUNBOOK.md`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/deploy/DEPLOYMENT_RUNBOOK.md)।
- **CI/CD Gate**: [`.github/workflows/ci_release_gate.yml`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/.github/workflows/ci_release_gate.yml) automated build, cloud preflight, release gate और pytest suites चलाता है।
- **Verification Scripts (`scripts/`)**: 9 Python utility scripts जैसे `adversarial_brain_sparring_gym.py`, `chaos_torture_grinder.py`, `live_e2e_http_audit.py` और `migrate_sqlite_to_postgres.py`।

---

## 4. Runtime Output Cheat-Sheet (`runs/<run_id>/artifacts/` में क्या-क्या बनता है?)

जब DataX-Ray किसी dataset को Stage 1 से Stage 7 तक सफलतापूर्वक process करता है, तो isolated workspace में ये मुख्य enterprise deliverables तैयार होते हैं:

| Generated Artifact | कौन Stage / Module बनाता है? | Business / Technical उपयोग |
| :--- | :--- | :--- |
| `schema_topology.json` & `execution_blueprint.json` | Stage 1 & Stage 2 | Raw schema, keys, cardinality (`1:1`, `1:N`, `N:M`) और Star-Schema plan। |
| `bi_ready_fact.parquet` & `bi_dim_*.csv` | Stage 4 / Stage 5 | Zero-Cartesian-drift clean fact parquet और normalized dimension CSV tables। |
| `POWERBI_TABLEAU_MEASURE_GUIDE.md` | [`stage5_bi_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage5_bi_synthesizer.py) | Power BI और Tableau के लिए ready DAX measures और semantic formulas। |
| `semantic_model/` (`model.tmdl`, `tables/`, `relationships.tmdl`) | [`stage6_semantic_viz_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage6_semantic_viz_synthesizer.py) | Microsoft Power BI / Fabric के लिए native TMDL semantic model। |
| `semantic_metrics_manifest.json` & `vega_lite_dashboard_spec.json` | [`stage6_semantic_viz_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage6_semantic_viz_synthesizer.py) | Machine-readable metric definitions (MetricFlow/Cube compatible) और Vega-Lite v5 specs। |
| `enterprise_interactive_dashboard.html` | [`stage6_semantic_viz_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage6_semantic_viz_synthesizer.py) | Stage 6 interactive HTML report। |
| `CERTIFICATION_AUDIT_CHECKLIST.md` | [`stage6_semantic_viz_synthesizer.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage6_semantic_viz_synthesizer.py) | Human sign-off और semantic audit checklist। |
| `dashboard_design_blueprint.json` & `bespoke_executive_dashboard.html` | [`stage7_bespoke_dashboard_architect.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/stage7_bespoke_dashboard_architect.py) | Zero-CDN standalone interactive C-suite app (English/Hinglish switch, Light/Dark theme, DuckDB micro-cube filters, ROI simulator, worklist explorer)। |
| `PLAIN_BUSINESS_SUMMARY.md` & `actionable_priority_worklist.csv` | [`business_action_exporter.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/business_action_exporter.py) | Zero-jargon bilingual executive brief और frontline teams के लिए two-queue row-level priority CSV। |
| `temporal_trend_summary.json` | [`historical_drift_radar.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/historical_drift_radar.py) | Genuine calendar Period-over-Period trend summary। |
| `runs/logs/enterprise_pipeline.log` | [`logger.py`](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/autonomous_engine/logger.py) | Complete structured rotating pipeline execution log। |
