# DataX-Ray V17: Neuro-Symbolic Autonomous Business Intelligence & Decision Engine

> **Zero-API Offline Cognitive Neurons • DuckDB-Audited Physical Grounding • Zero Cartesian Drift • Zero External CDNs (Air-Gapped) • Bilingual English & Roman Hinglish**

**DataX-Ray V17** is an autonomous Neuro-Symbolic Business Intelligence, Causal Forensics, and Counterfactual Decision Engine. It ingests raw business files (CSV, Excel, Parquet, ZIP, Google Sheets, or ERP/SaaS connectors like Shopify, Tally Prime, Razorpay, and Stripe), compiles clean Star-Schema Parquet fact tables with zero Cartesian drift, executes offline Cognitive Neurons (`AutonomousFeatureForge`, CMH Simpson's Paradox Cortex, 4-family calibrated Stage 8 ML, and Stage 9 Boardroom Decision Judge), and delivers executive dossiers, ranked priority worklists, Power BI TMDL semantic models, and zero-CDN interactive dashboards.

---

## 🧠 V17 Offline Cognitive Neurons & Verified Benchmark Highlights

DataX-Ray V17 upgrades the analytical brain with **100% offline, zero-API deterministic neurons** (`autonomous_engine/autonomous_feature_forge.py`, `strategic_decision_matrix.py`, `decision_prediction_engine.py`, `boardroom_decision_judge.py`, `stage2_ai_blueprint.py`, `target_resolver.py`, `pikabo/pikabo.py` — 77 agents / 59,004 lines):

- **Neuron 1 — Universal Target & Intent Cortex**: Automatically resolves adverse targets (`No-show`, `Delay`, `is_rto`, etc.) ahead of ambiguous flags (`Scholarship`), with strict polarity safety locks.
- **Neuron 2 — Leak-Proof Autonomous Feature Forge (`0` Y-Leakage)**: Synthesizes date-pair lead times (`AppointmentDay - ScheduledDay`), calendar decomposition, multi-table great-circle Geo Haversine distances/speed ratios (`dx_geo_distance_km`, `dx_geo_speed_ratio`), strictly-past entity history (`< t` via `np.searchsorted`), and skew stabilization.
- **Neuron 3 — Causal CMH Simpson's Paradox Cortex**: Runs Cochran-Mantel-Haenszel stratified chi-square audits across categorical and discretized continuous confounders to expose hidden sign reversals.
- **Neuron 4 — Calibrated 4-Family Stage 8 ML Stack (`120k` rows)**: 3-fold cross-fitted `HistGradientBoosting + LightGBM + ExtraTrees + LogisticRegression` with Brier-optimal Pareto blending, Platt calibration, `MissingIndicator` MNAR support, and Doubly-Robust AIPW counterfactual audits.
- **Neuron 5 & 6 — Honest Boardroom Decision Judge & Synapse Trace**: Explicitly refutes flat/demographic traps (`Gender`) and Simpson traps (`SMS_received`), and persists `cognitive_neuron_trace.json` for full transparency.

### Verified Benchmark Results (Before V16 → After V17 vs. External Human Baselines)

| Benchmark (Unseen Real Data) | Baseline / External Human | DataX-Ray V16 (Before) | **DataX-Ray V17 (After, Zero-Touch)** |
|---|---|---|---|
| **Brazilian Medical No-Shows** (`110,527` rows × `14` raw cols) | Human `yash9516`: Raw RF `0.6615`, H2O `0.7403`, Tuned LGBM `0.7609` (fell into SMS trap); Human `ialbaba`: caught SMS Simpson's Paradox | Raw target failed to `Scholarship`; override AUC `0.6193`, Lift `4.16×`, missed SMS reversal | Target **`No-show`** auto-locked, **`10`** forged features, **CMH Simpson caught** (`-9.79 pp` → **`+5.67 pp`**, $p = 7.72\times 10^{-14}$), Sealed AUC **`0.7506`** (**`+0.1313`**), `Acc 80.02%`, ECE **`0.42%`**, Top-20% Lift **`19.62×`**, Boardroom **`3/3`** |
| **US Airlines + Airports + Runways** (`518,556` rows, 3-table snowflake join) | Human Capstone (`HGB` + manual geo): Sealed AUC **`0.7081`** (`Acc 65.76%`) | Sealed AUC `0.6957` (`Acc 64.87%`, ECE `0.87%`, Lift `3.03×`), `0` fake `$` | **`0` drift (`518,556 → 518,556`)**, auto `dx_geo_distance_km` + `dx_geo_speed_ratio`, Sealed AUC **`0.7136`** (**beats Human Capstone**), `Acc 66.15%`, ECE **`0.55%`**, Top-20% Precision **`74.82%`** (`3.45×` Lift), `0` fake `$` |
| **5-Pillar Deep Anti-Overfitting Audit** (`benchmarks/anti_overfitting_deep_audit.py`) | Schema Obfuscation, Unseen Kaggle, Y-Scrambling, OOD/MNAR, SCM Causal | — | **P1 Schema `5/5`** (`|dAUC|=0.0061`) • **P2 Unseen Kaggle `5/5`** (Sealed AUC `0.8764`, Gap `0.0043`) • **P3 Y-Scrambling `3/3`** • **P4 MNAR AUC `0.8422`** • **P5 SCM `4/4`** |
| **Core Hardening & Monolith Gate** | Stress Audit (12), 10-Co Accuracy Grader, 360° Release Gate, Stage 8/V8–V15/V17, Pikabo | — | **37/37 Batch 2 & Release Gate Suites Passed** • **Pikabo Monolith: 77 Agents / 59,004 Lines / 7/7 Passed** |

> **Honest Limitations**: Out-of-distribution regime shifts and post-cutoff concept drift remain genuine statistical limits; external world scraping and custom 3D geospatial maps are not yet bundled; and Stage 5 `omni_leak`/playbook tables still read raw `bi_ready_fact.parquet` columns unless enriched upstream (while Stage 5 Micro-Forensics, Stage 8, and Stage 9 execute the full V17 Feature Forge + CMH cortex).

---

## 🚀 Quick Launch Guide

### 0. Reproducible Dependency Setup (Matches CI & Docker)
```bash
# Local / CI core setup (hash-verified transitive lockfile, Python 3.12+)
pip install --require-hashes -r requirements.lock

# Full Docker / cloud-driver setup (includes hash-verified psycopg, redis, rq, boto3)
pip install --require-hashes -r requirements-docker.lock

# Regenerate lockfiles deterministically after updating requirements.txt / requirements-cloud.txt:
# uv pip compile requirements.txt --universal --generate-hashes --python-version 3.12 -o requirements.lock
# uv pip compile requirements.txt requirements-cloud.txt --universal --generate-hashes --python-version 3.12 -o requirements-docker.lock
```

### CI Governance & Required `main` Branch Protection Checks
In GitHub Repository Settings → **Branches** → **Branch protection rules** for `main`, enable:
- **Require a pull request before merging**
- **Require status checks to pass before merging** (strict / up-to-date branch required):
  - `release-gate-360` (Frontend Parity, Cloud Preflight, Release Gate + P0 API Contracts, Mandatory V8–V15.1 Regression Matrix, Core Security & Hardening Suites with `-rs` skip visibility)
  - `fastapi-compatibility-lane` (OpenAPI Route Contracts & Auth verified against latest supported FastAPI)
- **Do not allow bypassing the above settings** (enforce on administrators)

### 1. SaaS Web Application (FastAPI + Zero-CDN Executive Console)
```bash
# Optional: copy .env.example to .env and configure GEMINI_API_KEY / DATAXRAY_API_KEY
cp .env.example .env

# Start the production FastAPI & Web Console server
uvicorn autonomous_engine.api_server:app --host 0.0.0.0 --port 8000 --workers 1
```
- **Web Console UI**: `http://localhost:8000/app`
- **Health Check**: `http://localhost:8000/api/v1/health`
- **OpenAPI Docs**: `http://localhost:8000/docs`

### 2. Docker & Docker Compose Production Deployment
```bash
docker compose up --build -d
```

### 3. Legacy Streamlit Compatibility Viewer (Deprecated)
> **Unified Web UI**: DataX-Ray's single canonical Live Web Console is the FastAPI + Zero-CDN `web_client.html` portal at `http://localhost:8000/app` (Section 1 above), and Stage 7 `bespoke_executive_dashboard.html` is the single canonical offline interactive dashboard. `app_dashboard.py` is retained solely as a read-only deprecation shim for legacy inspect workflows:
```bash
streamlit run autonomous_engine/app_dashboard.py
```

### 4. CLI 7-Stage Autonomous Pipeline
```bash
python autonomous_engine/master_orchestrator.py \
  --data "kaggle_benchmarks/hotel_booking_cancellation/raw_data" \
  --output "kaggle_benchmarks/hotel_booking_cancellation/output" \
  --mode dag
```

### 5. Run Automated Verification & Regression Suite
```bash
PYTHONPATH=. pytest -v tests/
```

---

## 🏛️ 7-Stage Autonomous Architecture + SaaS Product Layer

```mermaid
flowchart TD
    A["Raw Sources (CSV / Excel / Parquet / ZIP / ERP Connectors)"] --> B["Stage 1: Topology Profiler & Local PII Scrubber"]
    B --> C["Stage 2: Relational Star-Schema Blueprint Architect"]
    C --> D["Stage 3 & 4: Vectorized DAG / Self-Healing Sandbox Executor"]
    D --> E["Stage 5: BI Synthesizer, Strategic Matrix & Priority Worklist"]
    E --> F["Stage 6: Power BI TMDL, Semantic Manifest & Vega-Lite Specs"]
    F --> G["Stage 7: Bespoke Zero-CDN Executive HTML Dashboard"]
    G --> H["12-Gate DuckDB Anti-Hallucination & Cryptographic Truth Audit"]
    H --> I["SaaS Console: Executive Pulse, SQL Proof Drawer, Run Compare & Morning Digest"]
```

---

## ✨ Key Production Features

1. **Pre-Flight Intent Handshake (`/api/v1/preview-intent`, `/api/v1/preview-multi-intent`)**:
   - Instant schema, target metric, financial ledger, and multi-file Star-Schema join topology preview before running the pipeline.
2. **3-Card Executive Pulse & Priority Worklist**:
   - Surfaces **Sabse Bada Bottleneck**, **Khatre Ki Laxman Rekha (Red-Line Cliff)**, and **Aaj Ka SabseJaruri Kadam** in simple English and Roman Hinglish, backed by a 1-click actionable customer/order worklist and persistent ROI Action Ledger.
3. **Layer-3 Mathematical & SQL Proof Drawer (`/api/v1/audit-proof/{run_id}`)**:
   - Exposes exact DuckDB SQL verification queries, SHA-256 physical Parquet seals, and dynamic 12-Gate verification statuses (including automatic Uniform-Risk Statistical Circuit-Breaker holds).
4. **Workspace Run History & Period-over-Period Comparison (`/api/v1/workspaces/{tenant_id}/compare`)**:
   - Strict per-tenant workspace isolation with automatic currency-mismatch protection and trajectory delta analysis.
5. **1-Click Live Cloud/ERP Connectors & Morning Digest (`/api/v1/connectors/ingest`, `/api/v1/digest/{run_id}`)**:
   - Native ingestion adapters for Shopify, Tally Prime, Razorpay, Stripe, and Google Sheets, plus WhatsApp/Slack/Email-ready bilingual executive digests and printable boardroom PDF reports.

---

## 📂 Repository Structure

- `autonomous_engine/api_server.py` — FastAPI SaaS server, async job queue, API key guard, and REST endpoints
- `autonomous_engine/web_client.html` — Self-contained, zero-CDN SaaS Web Console
- `autonomous_engine/autonomous_feature_forge.py` — V17 leak-proof Date-Pair, Geo Haversine, Past Entity History & Skew Feature Forge
- `autonomous_engine/decision_prediction_engine.py` — Stage 8 calibrated 4-family ML ensemble, counterfactual Monte Carlo & AIPW causal audit
- `autonomous_engine/boardroom_decision_judge.py` — Stage 9 executive debate, Simpson's Paradox defense & anti-sycophancy judge
- `autonomous_engine/strategic_decision_matrix.py` — Micro-forensic quantile cliffs, 2×2 interactions & CMH Simpson's Paradox detector
- `autonomous_engine/master_orchestrator.py` — End-to-end 7-stage autonomous pipeline orchestrator
- `autonomous_engine/anti_hallucination_guard.py` — 12-Gate physical DuckDB truth verifier
- `pikabo/pikabo.py` — Compiled 77-agent single-file monolith (`59,004` lines) synced via `pikabo/sync_pikabo.py`
- `benchmarks/` — Reproducible 5-Pillar Anti-Overfitting, Medical No-Show (Human vs. V16 vs. V17), US Airlines, and Multi-Year audits
- `tests/` — Comprehensive unit, security, statistical, stress, release-gate, and V17 cognitive neuron regression tests
