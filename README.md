# DataX-Ray: AI-Powered Business Intelligence & Decision Support Platform

> **DuckDB-Audited Physical Grounding • Zero Cartesian Drift • Zero External CDNs (Air-Gapped) • Bilingual English & Roman Hinglish**

**DataX-Ray** is an AI-powered Business Intelligence and Decision Support Platform. It ingests raw business files (CSV, Excel, Parquet, ZIP, Google Sheets, or ERP/SaaS connectors like Shopify, Tally Prime, Razorpay, and Stripe), compiles clean Star-Schema Parquet fact tables, runs deterministic DuckDB verification gates, and delivers executive pulse briefings, ranked priority worklists, period-over-period comparisons, and bespoke interactive dashboards.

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

### 3. Streamlit Analyst Portal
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

- [`autonomous_engine/api_server.py`](file:///home/antigravity/goldmine/autonomous_engine/api_server.py) — FastAPI SaaS server, async job queue, API key guard, and REST endpoints
- [`autonomous_engine/web_client.html`](file:///home/antigravity/goldmine/autonomous_engine/web_client.html) — Self-contained, zero-CDN SaaS Web Console
- [`autonomous_engine/live_connectors.py`](file:///home/antigravity/goldmine/autonomous_engine/live_connectors.py) — ERP connectors, Morning Digest, Printable Audit Report, SQL Proof Dossier, and Run Comparison engine
- [`autonomous_engine/master_orchestrator.py`](file:///home/antigravity/goldmine/autonomous_engine/master_orchestrator.py) — End-to-end 7-stage pipeline orchestrator
- [`autonomous_engine/anti_hallucination_guard.py`](file:///home/antigravity/goldmine/autonomous_engine/anti_hallucination_guard.py) — 12-Gate physical DuckDB truth verifier
- [`02_domain_intelligence/business_ontology.py`](file:///home/antigravity/goldmine/02_domain_intelligence/business_ontology.py) — Master business ontologies across 12 industry verticals
- [`kaggle_benchmarks/`](file:///home/antigravity/goldmine/kaggle_benchmarks) — 20 pre-audited, 100% verified enterprise benchmark datasets
- [`tests/`](file:///home/antigravity/goldmine/tests) — Comprehensive unit, security, statistical, and end-to-end API regression tests
