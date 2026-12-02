"""
P0 API Route Contract Stabilization Suite
Verifies runtime FastAPI route resolution, HTTP methods, request/response schemas,
authentication & RBAC authorization, direct-script router imports, and negative
status codes (401/403/404/405/422, zero 500s) across all modular router endpoints
and frontend-referenced API contracts.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from autonomous_engine import api_server
from autonomous_engine.master_orchestrator import run_master_pipeline

WS = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def seeded_tenant_run(tmp_path_factory):
    """Creates a clean, self-contained tenant run + JWT user for positive/negative API contract checks."""
    client = TestClient(api_server.app, raise_server_exceptions=False)
    email = f"p0_contract_{int(time.time() * 1000)}@test.local"
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "StrongPassword!123", "workspace_name": "p0_contract_ws"},
    )
    assert reg.status_code == 201, reg.text
    reg_body = reg.json()
    token = reg_body["access_token"]
    tenant_id = reg_body["user"]["tenant_id"]

    # Register second tenant for strict cross-tenant IDOR verification
    email2 = f"p0_other_{int(time.time() * 1000)}@test.local"
    reg2 = client.post(
        "/api/v1/auth/register",
        json={"email": email2, "password": "StrongPassword!123", "workspace_name": "p0_other_ws"},
    )
    assert reg2.status_code == 201
    token_other = reg2.json()["access_token"]

    run_id = f"run_p0_{int(time.time() * 1000)}"
    job_root = WS / "runs" / "tenants" / tenant_id / "jobs" / run_id
    raw_dir = job_root / "raw_data"
    out_dir = job_root / "output"
    cache_dir = job_root / "cache"
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(101)
    n = 160
    df = pd.DataFrame({
        "order_id": [f"ORD-{i:04d}" for i in range(n)],
        "order_date": pd.date_range("2025-01-01", periods=n, freq="D").strftime("%Y-%m-%d"),
        "courier": rng.choice(["BlueDart", "SlowExpress", "Delhivery"], size=n, p=[0.4, 0.3, 0.3]),
        "region": rng.choice(["North", "South", "West"], size=n),
        "amount": np.round(rng.uniform(400.0, 2500.0, size=n), 2),
        "is_returned": [1 if (c == "SlowExpress" and i % 2 == 0) else (1 if i % 15 == 0 else 0) for i, c in zip(range(n), rng.choice(["BlueDart", "SlowExpress", "Delhivery"], size=n, p=[0.4, 0.3, 0.3]))],
    })
    df.to_csv(raw_dir / "orders.csv", index=False)
    ok = run_master_pipeline(str(raw_dir), str(out_dir), str(cache_dir), mode="templated", region_profile="IN")
    assert ok is True

    try:
        yield {
            "client": client,
            "token": token,
            "token_other": token_other,
            "tenant_id": tenant_id,
            "run_id": run_id,
        }
    finally:
        shutil.rmtree(WS / "runs" / "tenants" / tenant_id, ignore_errors=True)


def test_all_13_modular_router_prefixes_registered_and_frontend_contract_matches():
    client = TestClient(api_server.app, raise_server_exceptions=False)
    oa_resp = client.get("/openapi.json")
    assert oa_resp.status_code == 200, f"OpenAPI endpoint failed: {oa_resp.status_code}"
    oa_paths = oa_resp.json().get("paths", {})
    be_routes = {
        path: {m.upper(): spec for m, spec in ops.items() if m.lower() in {"get", "post", "put", "patch", "delete"}}
        for path, ops in oa_paths.items()
        if path.startswith("/api/v1/")
    }
    expected_routes = [
        ("/api/v1/i18n/languages", "GET"),
        ("/api/v1/i18n/translate-ui", "POST"),
        ("/api/v1/i18n/translate-texts", "POST"),
        ("/api/v1/i18n/translate-run/{run_id}", "POST"),
        ("/api/v1/predict/overview/{run_id}", "GET"),
        ("/api/v1/predict/simulate/{run_id}", "POST"),
        ("/api/v1/predict/commitments", "GET"),
        ("/api/v1/predict/commitments", "POST"),
        ("/api/v1/predict/commitments/{commitment_id}/verify", "POST"),
        ("/api/v1/predict/commitments/{commitment_id}", "DELETE"),
        ("/api/v1/boardroom/starters/{run_id}", "GET"),
        ("/api/v1/boardroom/discuss/{run_id}", "POST"),
        ("/api/v1/v8/clean-excel", "POST"),
        ("/api/v1/v8/cashflow/{run_id}", "GET"),
        ("/api/v1/v8/compare/{run_id}/options", "GET"),
        ("/api/v1/v8/compare/{run_id}", "POST"),
        ("/api/v1/v8/goals/{run_id}", "GET"),
        ("/api/v1/v8/goals/{run_id}", "POST"),
        ("/api/v1/system/db-health", "GET"),
        ("/api/v1/system/db-backup", "POST"),
    ]
    for path, method in expected_routes:
        assert path in be_routes and method in be_routes[path], f"Missing {method} {path} in OpenAPI schema"
        assert "responses" in be_routes[path][method], f"Missing OpenAPI responses contract for {method} {path}"


def test_direct_script_mode_routers_do_not_raise_importerror():
    """Launching `import api_server` from inside autonomous_engine/ must resolve all modular router helpers."""
    code = (
        "import api_server; "
        "from fastapi.testclient import TestClient; "
        "c = TestClient(api_server.app, raise_server_exceptions=False); "
        "r = c.get('/api/v1/i18n/languages'); "
        "assert r.status_code == 200, (r.status_code, r.text); "
        "assert r.json()['count'] == 43"
    )
    proc = subprocess.run(
        ["python", "-c", code],
        cwd=str(WS / "autonomous_engine"),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"Direct-script mode failed:\nSTDOUT:{proc.stdout}\nSTDERR:{proc.stderr}"


def test_modular_routes_positive_and_negative_contracts(seeded_tenant_run, tmp_path: Path):
    client = seeded_tenant_run["client"]
    hdr = {"Authorization": f"Bearer {seeded_tenant_run['token']}"}
    hdr_other = {"Authorization": f"Bearer {seeded_tenant_run['token_other']}"}
    rid = seeded_tenant_run["run_id"]
    tid = seeded_tenant_run["tenant_id"]

    # 1. i18n routes (positive + 422 schema + 404 + 405)
    r_lang = client.get("/api/v1/i18n/languages")
    assert r_lang.status_code == 200 and r_lang.json()["count"] == 43
    assert client.post("/api/v1/i18n/languages").status_code == 405

    r_ui = client.post("/api/v1/i18n/translate-ui", json={"target_lang": "hi", "ui_dict": {"title": "Dashboard"}})
    assert r_ui.status_code == 200 and "ui_dict" in r_ui.json()
    assert client.post("/api/v1/i18n/translate-ui", json={"target_lang": "x"}).status_code == 422

    r_txt = client.post("/api/v1/i18n/translate-texts", headers=hdr, json={"target_lang": "hi", "texts": {"k": "Summary"}})
    assert r_txt.status_code == 200 and "texts" in r_txt.json()
    assert client.get("/api/v1/i18n/translate-texts").status_code == 405

    r_trun = client.post(f"/api/v1/i18n/translate-run/{rid}", headers=hdr, json={"target_lang": "hi", "ui_dict": {}})
    assert r_trun.status_code == 200
    assert client.post("/api/v1/i18n/translate-run/nonexistent_run_xyz_999", headers=hdr, json={"target_lang": "hi"}).status_code == 404

    # 2. Predict routes (overview, simulate, commitments GET/POST/verify/DELETE + 404/405/422)
    r_ov = client.get(f"/api/v1/predict/overview/{rid}", headers=hdr)
    assert r_ov.status_code == 200 and "presets" in r_ov.json()
    assert client.get("/api/v1/predict/overview/nonexistent_run_xyz_999", headers=hdr).status_code == 404
    assert client.post(f"/api/v1/predict/overview/{rid}", headers=hdr).status_code == 405

    r_sim = client.post(f"/api/v1/predict/simulate/{rid}", headers=hdr, json={"decision_text": "Replace SlowExpress with BlueDart"})
    assert r_sim.status_code == 200 and "prediction" in r_sim.json()
    assert client.post(f"/api/v1/predict/simulate/{rid}", headers=hdr, json={}).status_code == 400
    assert client.post(f"/api/v1/predict/simulate/{rid}", headers=hdr, json={"implementation_cost": -10}).status_code == 422

    r_com = client.post(
        "/api/v1/predict/commitments",
        headers=hdr,
        json={"baseline_run_id": rid, "simulation": r_sim.json(), "tenant_id": tid},
    )
    assert r_com.status_code == 201
    cid = r_com.json()["commitment_id"]

    r_list = client.get("/api/v1/predict/commitments", headers=hdr)
    assert r_list.status_code == 200 and any(c["commitment_id"] == cid for c in r_list.json().get("commitments", []))
    assert client.get(f"/api/v1/predict/commitments?tenant_id={tid}", headers=hdr_other).status_code == 403

    r_ver = client.post(f"/api/v1/predict/commitments/{cid}/verify", headers=hdr, json={"actual_run_id": rid})
    assert r_ver.status_code == 200
    assert client.post("/api/v1/predict/commitments/missing_cid_999/verify", headers=hdr, json={"actual_run_id": rid}).status_code == 404

    assert client.delete(f"/api/v1/predict/commitments/{cid}", headers=hdr).status_code == 200
    assert client.delete(f"/api/v1/predict/commitments/{cid}", headers=hdr).status_code == 404

    # 3. Boardroom routes (starters GET, discuss POST + 404/405/422)
    r_bs = client.get(f"/api/v1/boardroom/starters/{rid}", headers=hdr)
    assert r_bs.status_code == 200 and "starters" in r_bs.json()
    assert client.get("/api/v1/boardroom/starters/nonexistent_run_xyz_999", headers=hdr).status_code == 404

    r_bd = client.post(f"/api/v1/boardroom/discuss/{rid}", headers=hdr, json={"message": "Which courier has highest return rate?"})
    assert r_bd.status_code == 200 and "verdict" in r_bd.json()
    assert client.post(f"/api/v1/boardroom/discuss/{rid}", headers=hdr, json={"message": "a"}).status_code == 422
    assert client.get(f"/api/v1/boardroom/discuss/{rid}", headers=hdr).status_code == 405

    # 4. V8 routes (clean-excel POST, cashflow GET, compare options GET, compare POST, goals GET/POST)
    xl_p = tmp_path / "mini_v8.xlsx"
    with pd.ExcelWriter(xl_p, engine="openpyxl") as w:
        pd.DataFrame({"id": [1, 2], "amt": [100, 200]}).to_excel(w, sheet_name="Orders", index=False)
    with open(xl_p, "rb") as fh:
        r_xl = client.post("/api/v1/v8/clean-excel", headers=hdr, files={"file": ("mini_v8.xlsx", fh, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
    assert r_xl.status_code == 200 and r_xl.json()["status"] == "success"
    assert client.post("/api/v1/v8/clean-excel", headers=hdr, files={"file": ("bad.txt", b"hello", "text/plain")}).status_code == 400

    assert client.get(f"/api/v1/v8/cashflow/{rid}", headers=hdr).status_code == 200
    assert client.get("/api/v1/v8/cashflow/nonexistent_run_xyz_999", headers=hdr).status_code == 404

    r_opts = client.get(f"/api/v1/v8/compare/{rid}/options", headers=hdr)
    assert r_opts.status_code == 200
    assert client.post(f"/api/v1/v8/compare/{rid}/options", headers=hdr).status_code == 405

    r_cmp = client.post(
        f"/api/v1/v8/compare/{rid}",
        headers=hdr,
        json={"mode": "segment", "dimension": "courier", "value_a": "BlueDart", "value_b": "SlowExpress"},
    )
    assert r_cmp.status_code == 200 and "comparison" in r_cmp.json()
    assert client.post(f"/api/v1/v8/compare/{rid}", headers=hdr, json={"mode": "segment"}).status_code == 422

    assert client.get(f"/api/v1/v8/goals/{rid}", headers=hdr).status_code == 200
    r_gp = client.post(f"/api/v1/v8/goals/{rid}", headers=hdr, json={"sales_target": 250000.0, "horizon_days": 30})
    assert r_gp.status_code == 200 and "goals" in r_gp.json()
    assert client.post(f"/api/v1/v8/goals/{rid}", headers=hdr, json={"horizon_days": 1}).status_code == 422


def test_auth_and_public_benchmark_middleware_contracts(seeded_tenant_run, monkeypatch):
    monkeypatch.setenv("DATAXRAY_REQUIRE_AUTH", "true")
    monkeypatch.setenv("DATAXRAY_API_KEY", "p0-admin-secret-key")
    client = seeded_tenant_run["client"]
    rid = seeded_tenant_run["run_id"]
    hdr_admin = {"X-API-Key": "p0-admin-secret-key"}
    # Register fresh user after DATAXRAY_API_KEY is active so JWT secret matches active server config
    reg_other = client.post(
        "/api/v1/auth/register",
        json={"email": f"p0_auth_other_{int(time.time() * 1000)}@test.local", "password": "StrongPassword!123", "workspace_name": "p0_auth_other"},
    )
    assert reg_other.status_code == 201
    hdr_other = {"Authorization": f"Bearer {reg_other.json()['access_token']}"}

    # Unauthenticated private route -> 401
    assert client.get(f"/api/v1/predict/overview/{rid}").status_code == 401
    assert client.post(f"/api/v1/boardroom/discuss/{rid}", json={"message": "Who wins?"}).status_code == 401
    assert client.post(f"/api/v1/v8/compare/{rid}", json={"mode": "segment", "dimension": "courier", "value_a": "A", "value_b": "B"}).status_code == 401
    assert client.post(f"/api/v1/v8/goals/{rid}", json={"sales_target": 100}).status_code == 401
    assert client.get("/api/v1/system/db-health").status_code == 401
    assert client.post("/api/v1/system/db-backup").status_code == 401

    # Non-admin authenticated user on admin system endpoints -> 403
    assert client.get("/api/v1/system/db-health", headers=hdr_other).status_code == 403
    assert client.post("/api/v1/system/db-backup", headers=hdr_other).status_code == 403

    # Cross-tenant access -> 403
    assert client.get(f"/api/v1/predict/overview/{rid}", headers=hdr_other).status_code == 403
    assert client.post(f"/api/v1/boardroom/discuss/{rid}", headers=hdr_other, json={"message": "Who wins?"}).status_code == 403

    # Admin key succeeds on system endpoints -> 200
    assert client.get("/api/v1/system/db-health", headers=hdr_admin).status_code == 200

    # Public benchmark allowlist must NOT reject POST /boardroom/discuss, /v8/compare, /v8/goals with 401!
    for method, path, payload in [
        ("POST", "/api/v1/boardroom/discuss/nonexistent_public_test", {"message": "test"}),
        ("POST", "/api/v1/v8/compare/nonexistent_public_test", {"mode": "segment", "dimension": "d", "value_a": "a", "value_b": "b"}),
        ("POST", "/api/v1/v8/goals/nonexistent_public_test", {"sales_target": 100}),
    ]:
        assert client.request(method, path, json=payload).status_code == 401
    # Verify middleware passes public benchmark IDs past 401 gate (reaching 404 if showcase absent or 200 if present — never 401!)
    for method, path, payload in [
        ("POST", "/api/v1/boardroom/discuss/hotel_booking_cancellation", {"message": "Which hotel type cancels more?"}),
        ("POST", "/api/v1/v8/compare/nexura_lifestyle_brand", {"mode": "period", "value_a": "2023", "value_b": "2024"}),
        ("POST", "/api/v1/v8/goals/nexura_lifestyle_brand", {"sales_target": 100000}),
    ]:
        rc = client.request(method, path, json=payload).status_code
        assert rc in (200, 400, 404), f"Unexpected status {rc} on public benchmark POST {path}"


def test_every_api_endpoint_never_returns_500_or_invalid_method_acceptance():
    client = TestClient(api_server.app, raise_server_exceptions=False)
    oa_resp = client.get("/openapi.json")
    assert oa_resp.status_code == 200
    oa_paths = oa_resp.json().get("paths", {})
    api_paths = {p: ops for p, ops in oa_paths.items() if p.startswith("/api/v1/")}
    assert len(api_paths) >= 70, f"Unexpectedly few /api/v1/ OpenAPI routes: {len(api_paths)}"
    for path, ops in api_paths.items():
        methods = {m.upper() for m in ops.keys() if m.lower() in {"get", "post", "put", "patch", "delete"}}
        concrete = re.sub(r"\{[^}]+\}", "nonexistent_contract_id", path)
        for m in sorted(methods):
            kw = {"data": {}} if ("upload" in path or "submit" in path or "preview" in path or "clean-excel" in path or "live-sync" in path or "webhooks" in path) else ({"json": {}} if m in ("POST", "PATCH", "PUT") else {})
            resp = client.request(m, concrete, **kw)
            assert resp.status_code < 500, f"{m} {path} returned {resp.status_code}: {resp.text[:200]}"
        # Ensure undeclared HTTP method is rejected cleanly (never 2xx or 5xx)
        for invalid_m in ("PUT", "DELETE", "PATCH"):
            if invalid_m not in methods:
                r_bad = client.request(invalid_m, concrete)
                assert r_bad.status_code in (401, 403, 404, 405), f"Unexpected {r_bad.status_code} for undeclared {invalid_m} {path}"
                break
