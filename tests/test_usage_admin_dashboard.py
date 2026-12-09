"""
================================================================================
LEAST-PRIVILEGE READ-ONLY API TOKEN USAGE DASHBOARD TESTS (`/admin-usage`)
================================================================================
Verifies:
1. Persistent UTC daily, 7-day, 30-day, monthly, and custom date-range aggregation
   across `prompt_tokens`, `output_tokens`, `thoughts_tokens`, `total_tokens`,
   `cost_usd`, `cost_inr`, `by_model`, and `by_key_slot`.
2. `rate_limiter._record_usage_metadata` persists real token metadata to
   `TokenUsageLedger` alongside in-memory summary without leaking raw API keys.
3. Strict least-privilege isolation:
   - Unauthenticated `/api/v1/usage-admin/summary` -> 401 (even if DATAXRAY_REQUIRE_AUTH=false).
   - Customer tenant JWT -> 403 Forbidden.
   - Valid `DATAXRAY_USAGE_VIEWER_KEY` login -> `dxu1.` HttpOnly SameSite=Strict cookie -> 200.
   - Viewer cookie / `X-Usage-Viewer-Key` / `Bearer` presenting viewer key on ANY
     admin/system/tenant/billing route -> strictly rejected (401/403).
   - 5+ wrong viewer key guesses -> 429 Too Many Requests.
   - Logout clears cookie -> subsequent summary calls return 401.
4. Zero-CDN `/admin-usage` HTML console renders cleanly with `noindex` & `no-store`
   and customer `web_client.html` contains zero references to `/admin-usage`.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from autonomous_engine import api_server
from autonomous_engine.tenant_auth import TenantAuthManager
from autonomous_engine.rate_limiter import _record_usage_metadata, get_token_usage_summary, reset_token_usage_ledger
from autonomous_engine.routers import usage_admin_router
from autonomous_engine.token_usage_ledger import (
    TokenUsageLedger,
    USAGE_VIEWER_COOKIE_NAME,
    ensure_env_usage_viewer_key,
)

WS = Path(__file__).resolve().parents[1]


def test_token_usage_ledger_daily_7d_monthly_and_custom_range(tmp_path: Path):
    db_file = tmp_path / "usage_test.db"
    ledger = TokenUsageLedger(db_path=db_file, database_url="")

    ref_now = datetime(2026, 12, 15, 10, 0, 0, tzinfo=timezone.utc)
    ts_today = ref_now.timestamp()
    ts_3d_ago = (ref_now - timedelta(days=3)).timestamp()
    ts_12d_ago = (ref_now - timedelta(days=12)).timestamp()
    ts_prev_month = datetime(2026, 11, 20, 12, 0, 0, tzinfo=timezone.utc).timestamp()

    ledger.record_call(
        provider="gemini",
        model="gemini-3.5-flash-lite",
        prompt_tokens=1000,
        output_tokens=200,
        thoughts_tokens=50,
        total_tokens=1250,
        cost_usd=0.000925,
        cost_inr=0.0786,
        latency_sec=0.45,
        key_slot="key_0",
        timestamp_utc=ts_today,
    )
    ledger.record_call(
        provider="gemini",
        model="gemini-2.5-flash",
        prompt_tokens=2000,
        output_tokens=500,
        thoughts_tokens=0,
        total_tokens=2500,
        cost_usd=0.00185,
        cost_inr=0.1573,
        latency_sec=0.60,
        key_slot="key_1",
        timestamp_utc=ts_3d_ago,
    )
    ledger.record_call(
        provider="openrouter",
        model="nvidia/nemotron-3-ultra-550b-a55b:free",
        prompt_tokens=4000,
        output_tokens=800,
        thoughts_tokens=0,
        total_tokens=4800,
        cost_usd=0.0,
        cost_inr=0.0,
        latency_sec=1.20,
        key_slot="openrouter",
        timestamp_utc=ts_12d_ago,
    )
    ledger.record_call(
        provider="gemini",
        model="gemini-2.5-pro",
        prompt_tokens=3000,
        output_tokens=1000,
        thoughts_tokens=200,
        total_tokens=4200,
        cost_usd=0.01575,
        cost_inr=1.3388,
        latency_sec=1.80,
        key_slot="key_0",
        timestamp_utc=ts_prev_month,
    )

    sum_7d = ledger.get_dashboard_summary(preset="7d", now_utc=ref_now)
    assert sum_7d["quick_cards"]["today"]["total_tokens"] == 1250
    assert sum_7d["quick_cards"]["today"]["prompt_tokens"] == 1000
    assert sum_7d["quick_cards"]["today"]["output_tokens"] == 200
    assert sum_7d["quick_cards"]["today"]["thoughts_tokens"] == 50

    assert sum_7d["quick_cards"]["last_7_days"]["total_tokens"] == 1250 + 2500
    assert sum_7d["quick_cards"]["last_7_days"]["calls"] == 2
    assert sum_7d["quick_cards"]["this_month"]["total_tokens"] == 1250 + 2500 + 4800
    assert sum_7d["quick_cards"]["all_time"]["total_tokens"] == 1250 + 2500 + 4800 + 4200
    assert len(sum_7d["daily_series"]) == 7

    months = {m["usage_month"]: m for m in sum_7d["monthly_series"]}
    assert months["2026-12"]["total_tokens"] == 8550
    assert months["2026-11"]["total_tokens"] == 4200

    custom = ledger.get_dashboard_summary(
        preset="custom",
        start_date="2026-11-15",
        end_date="2026-12-05",
        now_utc=ref_now,
    )
    assert custom["selected_totals"]["total_tokens"] == 4800 + 4200
    assert all(slot["key_slot"].startswith(("key_", "openrouter")) for slot in custom["by_key_slot"])


def test_rate_limiter_persists_usage_to_ledger(tmp_path: Path):
    reset_token_usage_ledger()
    db_file = tmp_path / "rate_limit_ledger.db"
    mock_resp = SimpleNamespace(
        usage_metadata=SimpleNamespace(
            prompt_token_count=1500,
            candidates_token_count=350,
            thoughts_token_count=100,
            total_token_count=1950,
        )
    )
    _record_usage_metadata(
        "gemini-2.5-flash",
        mock_resp,
        0.75,
        key_slot="key_1",
        provider="gemini",
        ledger_db_path=db_file,
    )
    mem = get_token_usage_summary()
    assert mem["total_tokens"] >= 1950

    ledger = TokenUsageLedger(db_path=db_file, database_url="")
    snap = ledger.get_dashboard_summary(preset="today")
    assert snap["quick_cards"]["today"]["prompt_tokens"] == 1500
    assert snap["quick_cards"]["today"]["output_tokens"] == 350
    assert snap["quick_cards"]["today"]["thoughts_tokens"] == 100
    assert snap["quick_cards"]["today"]["total_tokens"] == 1950
    assert snap["by_key_slot"][0]["key_slot"] == "key_1"


def test_least_privilege_isolation_and_customer_block(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    viewer_key = "dx_usage_ro_test_only_key_9f8e7d6c5b4a3210"
    admin_key = "dx_super_admin_secret_000111222333"
    test_db = tmp_path / "router_usage.db"
    test_ledger = TokenUsageLedger(db_path=test_db, database_url="")
    test_ledger.record_call(
        provider="gemini",
        model="gemini-3.5-flash-lite",
        prompt_tokens=600,
        output_tokens=150,
        thoughts_tokens=0,
        total_tokens=750,
        cost_usd=0.000555,
        cost_inr=0.0472,
        latency_sec=0.33,
        key_slot="key_0",
    )

    monkeypatch.setenv("DATAXRAY_USAGE_VIEWER_KEY", viewer_key)
    monkeypatch.setenv("DATAXRAY_API_KEY", admin_key)
    monkeypatch.setenv("DATAXRAY_REQUIRE_AUTH", "true")
    monkeypatch.setattr(api_server, "usage_ledger", test_ledger)
    monkeypatch.setattr(api_server, "auth_manager", TenantAuthManager(state_dir=tmp_path / "auth_state"))

    # Test isolated client with fail bucket cleared
    usage_admin_router._clear_login_failures("testclient")
    try:
        client = TestClient(api_server.app, raise_server_exceptions=False)

        # 1. Unauthenticated access must fail closed -> 401
        assert client.get("/api/v1/usage-admin/summary").status_code == 401

        # 2. Even if DATAXRAY_REQUIRE_AUTH=false, summary STILL rejects unauthenticated callers -> 401
        monkeypatch.setenv("DATAXRAY_REQUIRE_AUTH", "false")
        assert client.get("/api/v1/usage-admin/summary").status_code == 401
        monkeypatch.setenv("DATAXRAY_REQUIRE_AUTH", "true")

        # 3. Logged-in customer tenant JWT must get 403 Forbidden (never see owner telemetry!)
        cust_email = f"cust_iso_{int(time.time() * 1000)}@example.com"
        reg = client.post(
            "/api/v1/auth/register",
            json={"email": cust_email, "password": "StrongPassword!123", "workspace_name": "cust_iso_ws"},
        )
        assert reg.status_code == 201
        cust_jwt = reg.json()["access_token"]
        r_cust = client.get(
            "/api/v1/usage-admin/summary",
            headers={"Authorization": f"Bearer {cust_jwt}"},
        )
        assert r_cust.status_code == 403

        # 4. Valid viewer key login sets HttpOnly SameSite=Strict cookie and unlocks ONLY read-only summary
        r_login = client.post("/api/v1/usage-admin/login", json={"viewer_key": viewer_key})
        assert r_login.status_code == 200
        assert r_login.json()["scope"] == "usage_telemetry_readonly"
        set_cookie_hdr = r_login.headers.get("set-cookie", "")
        assert USAGE_VIEWER_COOKIE_NAME in set_cookie_hdr
        assert "httponly" in set_cookie_hdr.lower()
        assert "samesite=strict" in set_cookie_hdr.lower()

        r_sum = client.get("/api/v1/usage-admin/summary?preset=7d")
        assert r_sum.status_code == 200
        payload = r_sum.json()
        assert payload["quick_cards"]["today"]["total_tokens"] == 750
        assert payload["by_model"][0]["model"] == "gemini-3.5-flash-lite"

        # 5. Anti-Escalation Guarantee: viewer session / viewer key MUST fail on ALL admin/system/billing/tenant routes!
        for method, path in (
            ("GET", "/api/v1/system/db-health"),
            ("POST", "/api/v1/system/db-backup"),
            ("GET", "/api/v1/billing/status"),
            ("GET", "/api/v1/auth/me"),
            ("GET", "/api/v1/team/members"),
        ):
            r_cookie_only = client.request(method, path)
            assert r_cookie_only.status_code in (401, 403), (path, r_cookie_only.status_code)
            r_hdr_esc = client.request(
                method,
                path,
                headers={"X-API-Key": viewer_key, "Authorization": f"Bearer {viewer_key}"},
            )
            assert r_hdr_esc.status_code in (401, 403), (path, r_hdr_esc.status_code)

        # 6. Logout destroys cookie and immediately locks summary again
        assert client.post("/api/v1/usage-admin/logout").status_code == 200
        assert client.get("/api/v1/usage-admin/summary").status_code == 401

        # 7. Brute-force protection: 5 wrong logins trigger 429 on 6th attempt
        for _ in range(5):
            r_bad = client.post("/api/v1/usage-admin/login", json={"viewer_key": "wrong_key"})
            assert r_bad.status_code == 401
        r_throttled = client.post("/api/v1/usage-admin/login", json={"viewer_key": "wrong_key"})
        assert r_throttled.status_code == 429
    finally:
        usage_admin_router._clear_login_failures("testclient")


def test_admin_usage_html_zero_cdn_and_customer_web_client_invisible(tmp_path: Path):
    client = TestClient(api_server.app, raise_server_exceptions=False)
    r_page = client.get("/admin-usage")
    assert r_page.status_code == 200
    assert "noindex" in r_page.headers.get("x-robots-tag", "").lower()
    assert "no-store" in r_page.headers.get("cache-control", "").lower()
    html = r_page.text
    assert "API Token Usage Console" in html
    assert not re.search(r"<script[^>]+src=|href=[\"']https?://", html, re.IGNORECASE)
    scripts = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", html, re.S)
    assert scripts
    import shutil, subprocess
    if shutil.which("node"):
        js_f = tmp_path / "usage_admin.js"
        js_f.write_text("\n;\n".join(scripts), encoding="utf-8")
        res = subprocess.run(["node", "--check", str(js_f)], capture_output=True, text=True, timeout=30)
        assert res.returncode == 0, f"usage_admin JS syntax error:\n{res.stderr}"

    # Customer-facing web_client.html must remain 100% unaware of /admin-usage
    web_client_src = (WS / "autonomous_engine" / "web_client.html").read_text(encoding="utf-8")
    assert "admin-usage" not in web_client_src
    assert "usage-admin" not in web_client_src

    # Verify helper atomic .env key provisioner preserves other keys cleanly
    mock_env = tmp_path / ".env"
    mock_env.write_text("GEMINI_API_KEY=keep_me\n", encoding="utf-8")
    k1, created1 = ensure_env_usage_viewer_key(mock_env)
    assert created1 is True
    assert k1.startswith("dx_usage_ro_")
    k2, created2 = ensure_env_usage_viewer_key(mock_env)
    assert created2 is False
    assert k2 == k1
    assert "GEMINI_API_KEY=keep_me" in mock_env.read_text(encoding="utf-8")
