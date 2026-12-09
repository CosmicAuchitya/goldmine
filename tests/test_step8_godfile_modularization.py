"""
Step 8 Modularization & Regression Gate (K-07 God-File Splits):
1. `api_server.py` (< 1,700L): 5 new routers extracted (`auth`, `billing`, `jobs`,
   `connectors`, `reports`), all 85 FastAPI route entries & OpenAPI schemas preserved,
   backward-compatible Pydantic re-exports preserved, and direct-script mode verified.
2. `stage7_bespoke_dashboard_architect.py` (< 1,800L): `stage7_html_renderer.py` (> 1,500L)
   renders byte-identical Zero-CDN HTML with zero reverse imports.
3. `anti_hallucination_guard.py` (< 350L): split cleanly across `guard_checks_physics.py`,
   `guard_checks_semantic_bi.py`, and `guard_checks_cognitive_closure.py` with intact
   `100.0% VERIFIED TRUTH` & certification output.
4. AST acyclic graph across all Step 8 modules + zero raw `sqlite3` imports outside `db_adapter.py`.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Set

import pandas as pd
from fastapi.testclient import TestClient

from autonomous_engine import api_server
from autonomous_engine.anti_hallucination_guard import EVIDENCE_PROFILES, run_anti_hallucination_audit
from autonomous_engine.routers.auth_router import AuthLoginRequest, AuthRegisterRequest
from autonomous_engine.routers.billing_router import BillingCheckoutRequest
from autonomous_engine.routers.connectors_router import ConnectorIngestRequest, OAuthStartRequest
from autonomous_engine.routers.reports_router import AlertDispatchRequest, AskRequest
from autonomous_engine.semantic_contract import resolve_canonical_with_contract
from autonomous_engine.stage7_bespoke_dashboard_architect import (
    ARCHETYPE_SPECS,
    GLOBAL_STUDIO_THEMES,
    build_bespoke_html,
    build_dashboard_payload,
    judge_dashboard_architecture,
)
from autonomous_engine.stage7_html_renderer import render_bespoke_html
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine

WS = Path(__file__).resolve().parents[1]
ENGINE_DIR = WS / "autonomous_engine"


def test_api_server_modularized_and_all_routes_preserved():
    api_lines = len((ENGINE_DIR / "api_server.py").read_text(encoding="utf-8").splitlines())
    assert api_lines < 1700, f"Expected api_server.py < 1700 lines, got {api_lines}"

    expected_routers = [
        "auth_router.py",
        "billing_router.py",
        "jobs_router.py",
        "connectors_router.py",
        "reports_router.py",
        "predict_router.py",
        "i18n_router.py",
        "boardroom_router.py",
        "system_router.py",
        "v8_features_router.py",
    ]
    for r_file in expected_routers:
        rp = ENGINE_DIR / "routers" / r_file
        assert rp.exists() and rp.stat().st_size > 500, f"Missing/empty router: {rp}"

    # Verify backward-compatible Pydantic model re-exports
    assert api_server.AuthRegisterRequest is AuthRegisterRequest
    assert api_server.AuthLoginRequest is AuthLoginRequest
    assert api_server.BillingCheckoutRequest is BillingCheckoutRequest
    assert api_server.AskRequest is AskRequest
    assert api_server.AlertDispatchRequest is AlertDispatchRequest
    assert api_server.ConnectorIngestRequest is ConnectorIngestRequest
    assert api_server.OAuthStartRequest is OAuthStartRequest

    client = TestClient(api_server.app, raise_server_exceptions=False)
    oa = client.get("/openapi.json")
    assert oa.status_code == 200
    paths = oa.json().get("paths", {})
    api_v1_ops = sum(
        1
        for p, ops in paths.items()
        if p.startswith("/api/v1/")
        for m in ops
        if m.lower() in {"get", "post", "put", "patch", "delete"}
    )
    assert api_v1_ops >= 70, f"Expected >= 70 /api/v1/ operations, got {api_v1_ops}"

    required_endpoints = [
        ("/api/v1/auth/register", "post"),
        ("/api/v1/auth/login", "post"),
        ("/api/v1/auth/me", "get"),
        ("/api/v1/team/members", "get"),
        ("/api/v1/team/invite", "post"),
        ("/api/v1/team/accept-invite", "post"),
        ("/api/v1/team/members/{user_id}/role", "patch"),
        ("/api/v1/team/members/{user_id}", "delete"),
        ("/api/v1/billing/plans", "get"),
        ("/api/v1/billing/status", "get"),
        ("/api/v1/billing/checkout", "post"),
        ("/api/v1/billing/webhooks/stripe", "post"),
        ("/api/v1/billing/webhooks/razorpay", "post"),
        ("/api/v1/jobs/submit", "post"),
        ("/api/v1/jobs/{job_id}", "get"),
        ("/api/v1/jobs/{job_id}/status", "get"),
        ("/api/v1/jobs/{job_id}/events", "get"),
        ("/api/v1/workspaces/{job_id}/purge", "delete"),
        ("/api/v1/analyze-upload", "post"),
        ("/api/v1/preview-intent", "post"),
        ("/api/v1/preview-multi-intent", "post"),
        ("/api/v1/connectors", "get"),
        ("/api/v1/connectors/ingest", "post"),
        ("/api/v1/connectors/live-providers", "get"),
        ("/api/v1/connectors/live-sync", "post"),
        ("/api/v1/schedules", "get"),
        ("/api/v1/schedules", "post"),
        ("/api/v1/schedules/{schedule_id}", "delete"),
        ("/api/v1/schedules/run-due", "post"),
        ("/api/v1/oauth/providers", "get"),
        ("/api/v1/oauth/connections", "get"),
        ("/api/v1/oauth/{provider}/start", "post"),
        ("/api/v1/oauth/{provider}/callback", "get"),
        ("/api/v1/oauth/{provider}/connect-manual", "post"),
        ("/api/v1/oauth/{provider}/sync", "post"),
        ("/api/v1/oauth/{provider}/disconnect", "delete"),
        ("/api/v1/ask", "post"),
        ("/api/v1/download/{run_id}/{artifact_name}", "get"),
        ("/api/v1/dashboard/{run_id}", "get"),
        ("/api/v1/worklist/action", "post"),
        ("/api/v1/roi-summary/{tenant_id}", "get"),
        ("/api/v1/worklist/actions/{tenant_id}", "get"),
        ("/api/v1/benchmarks", "get"),
        ("/api/v1/benchmarks/{benchmark_id}", "get"),
        ("/api/v1/runs/{run_id}", "get"),
        ("/api/v1/workspaces/{tenant_id}/runs", "get"),
        ("/api/v1/workspaces/{tenant_id}/compare", "get"),
        ("/api/v1/digest/{run_id}", "get"),
        ("/api/v1/digest/dispatch", "post"),
        ("/api/v1/report/{run_id}/printable", "get"),
        ("/api/v1/report/{run_id}/boardroom-brief", "get"),
        ("/api/v1/audit-proof/{run_id}", "get"),
        ("/api/v1/questions-200/{run_id}", "get"),
        ("/api/v1/ranked-leaks/{run_id}", "get"),
        ("/api/v1/alerts/dispatch/{run_id}", "post"),
        ("/api/v1/predict/overview/{run_id}", "get"),
        ("/api/v1/i18n/languages", "get"),
        ("/api/v1/boardroom/starters/{run_id}", "get"),
        ("/api/v1/system/db-health", "get"),
        ("/api/v1/v8/clean-excel", "post"),
    ]
    for path, method in required_endpoints:
        assert path in paths and method in paths[path], f"Missing {method.upper()} {path} in OpenAPI"

    # Direct-script import check from inside autonomous_engine/
    proc = subprocess.run(
        ["python", "-c", "import api_server; assert api_server.app is not None; assert len(api_server.app.routes) >= 80"],
        cwd=str(ENGINE_DIR),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"Direct-script import failed: {proc.stderr}"


def test_stage7_html_renderer_extracted_with_zero_cdn_parity(tmp_path: Path):
    s7_lines = len((ENGINE_DIR / "stage7_bespoke_dashboard_architect.py").read_text(encoding="utf-8").splitlines())
    html_ren_src = (ENGINE_DIR / "stage7_html_renderer.py").read_text(encoding="utf-8")
    ren_lines = len(html_ren_src.splitlines())
    assert s7_lines < 1800, f"Expected stage7_bespoke_dashboard_architect.py < 1800L, got {s7_lines}"
    assert ren_lines > 1500, f"Expected stage7_html_renderer.py > 1500L, got {ren_lines}"
    ren_tree = ast.parse(html_ren_src)
    ren_imports = {
        *(a.name for n in ast.walk(ren_tree) if isinstance(n, ast.Import) for a in n.names),
        *(n.module for n in ast.walk(ren_tree) if isinstance(n, ast.ImportFrom) and n.module),
    }
    assert not any("stage7_bespoke_dashboard_architect" in m for m in ren_imports), ren_imports

    df = pd.DataFrame({
        "order_id": [f"O{i}" for i in range(40)],
        "channel": (["COD", "Prepaid"] * 20),
        "region": (["North", "South", "East", "West"] * 10),
        "order_value": [1200.0 if i % 2 == 0 else 800.0 for i in range(40)],
        "is_returned": [1 if (i % 4 == 0) else 0 for i in range(40)],
    })
    bp = {"target_metric": "is_returned", "primary_id_column": "order_id", "cost_column": "order_value", "region_profile": "IN"}
    strat = StrategicDecisionEngine(df, blueprint=bp)
    design_bp = judge_dashboard_architecture(
        df_fact=df,
        target_col="is_returned",
        cost_col="order_value",
        prim_dim="channel",
        sec_dim="region",
        blueprint=bp,
        strat_engine=strat,
        use_llm=False,
    )
    canonical = resolve_canonical_with_contract(df, output_dir=tmp_path, blueprint=bp)
    payload = build_dashboard_payload(
        df_fact=df,
        target_col="is_returned",
        cost_col="order_value",
        prim_dim="channel",
        sec_dim="region",
        canonical=canonical,
        design_bp=design_bp,
        strat_engine=strat,
        out_dir=tmp_path,
    )
    via_arch = build_bespoke_html(payload, design_bp)
    via_ren = render_bespoke_html(
        payload,
        design_bp,
        archetype_specs=ARCHETYPE_SPECS,
        studio_themes=GLOBAL_STUDIO_THEMES,
    )
    assert via_arch == via_ren
    assert "<!DOCTYPE html>" in via_arch
    assert "DASHBOARD_PAYLOAD" in via_arch
    assert not re.search(r'<script\b[^>]*\bsrc\s*=\s*[\'"]https?://', via_arch, re.IGNORECASE)
    assert not re.search(r'<link\b[^>]*\bhref\s*=\s*[\'"]https?://', via_arch, re.IGNORECASE)


def test_anti_hallucination_guard_modularized_across_3_check_modules(tmp_path: Path):
    guard_lines = len((ENGINE_DIR / "anti_hallucination_guard.py").read_text(encoding="utf-8").splitlines())
    assert guard_lines < 350, f"Expected anti_hallucination_guard.py < 350L, got {guard_lines}"
    assert "production" in EVIDENCE_PROFILES

    for mod_name in (
        "guard_checks_physics.py",
        "guard_checks_semantic_bi.py",
        "guard_checks_cognitive_closure.py",
    ):
        mp = ENGINE_DIR / mod_name
        assert mp.exists() and mp.stat().st_size > 1000
        ast.parse(mp.read_text(encoding="utf-8"))

    df = pd.DataFrame({
        "txn_id": [f"T-{i}" for i in range(10)],
        "segment": ["A", "B"] * 5,
        "amount": [100.0 + i for i in range(10)],
        "is_default": [1 if i < 3 else 0 for i in range(10)],
    })
    df.to_parquet(tmp_path / "bi_ready_fact.parquet", index=False)
    bp_file = tmp_path / "execution_blueprint.json"
    bp_file.write_text(
        json.dumps({"target_metric": "is_default", "primary_id_column": "txn_id", "cost_column": "amount"}),
        encoding="utf-8",
    )

    res = run_anti_hallucination_audit(str(tmp_path), str(bp_file))
    assert res["grounding_confidence"] == "100.0% VERIFIED TRUTH", res
    assert res["layer1_status"] == "PASS"
    assert "certification_status" in res


def test_step8_zero_circular_imports_and_zero_raw_sqlite3():
    step8_files: Dict[str, Path] = {
        "api_server": ENGINE_DIR / "api_server.py",
        "stage7_bespoke_dashboard_architect": ENGINE_DIR / "stage7_bespoke_dashboard_architect.py",
        "stage7_html_renderer": ENGINE_DIR / "stage7_html_renderer.py",
        "anti_hallucination_guard": ENGINE_DIR / "anti_hallucination_guard.py",
        "guard_checks_physics": ENGINE_DIR / "guard_checks_physics.py",
        "guard_checks_semantic_bi": ENGINE_DIR / "guard_checks_semantic_bi.py",
        "guard_checks_cognitive_closure": ENGINE_DIR / "guard_checks_cognitive_closure.py",
    }
    for rp in sorted((ENGINE_DIR / "routers").glob("*.py")):
        mod_key = "routers" if rp.name == "__init__.py" else f"routers.{rp.stem}"
        step8_files[mod_key] = rp

    graph: Dict[str, Set[str]] = {k: set() for k in step8_files}
    for mod_name, path in step8_files.items():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for al in node.names:
                    tgt = al.name.replace("autonomous_engine.", "")
                    if tgt in graph:
                        graph[mod_name].add(tgt)
            elif isinstance(node, ast.ImportFrom) and node.module:
                base = node.module.replace("autonomous_engine.", "")
                if mod_name.startswith("routers.") and node.level == 1:
                    cand = f"routers.{base}" if base else "routers"
                    if cand in graph:
                        graph[mod_name].add(cand)
                elif base in graph:
                    graph[mod_name].add(base)

    # DFS cycle detection over Step 8 modules
    visiting: Set[str] = set()
    visited: Set[str] = set()

    def _has_cycle(u: str) -> List[str]:
        visiting.add(u)
        for v in graph.get(u, ()):
            if v in visiting:
                return [u, v]
            if v not in visited:
                cyc = _has_cycle(v)
                if cyc:
                    return cyc
        visiting.remove(u)
        visited.add(u)
        return []

    for node_name in graph:
        if node_name not in visited:
            cyc = _has_cycle(node_name)
            assert not cyc, f"Circular import cycle detected across Step 8 modules: {cyc}"

    # Verify zero raw sqlite3 imports outside db_adapter.py across ALL of autonomous_engine/
    sqlite_importers = []
    for py_f in sorted(ENGINE_DIR.rglob("*.py")):
        t = ast.parse(py_f.read_text(encoding="utf-8"))
        for n in ast.walk(t):
            if (isinstance(n, ast.Import) and any(a.name == "sqlite3" for a in n.names)) or (
                isinstance(n, ast.ImportFrom) and n.module == "sqlite3"
            ):
                sqlite_importers.append(py_f.relative_to(ENGINE_DIR).as_posix())
                break
    assert sqlite_importers == ["db_adapter.py"], sqlite_importers
