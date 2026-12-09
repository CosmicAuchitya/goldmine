"""
Isolated FastAPI Router for Least-Privilege Read-Only API Token Usage Telemetry (`/admin-usage`).

Strict Security Guarantees:
  - Protected exclusively by dedicated `DATAXRAY_USAGE_VIEWER_KEY` (`dxu1.` HttpOnly cookie
    or `X-Usage-Viewer-Key` header).
  - Never falls back to open access even when `DATAXRAY_REQUIRE_AUTH=false`.
  - Rejects regular customer/tenant JWTs with `403 Forbidden`.
  - Read-only telemetry only: zero configuration settings, zero mutations, zero customer data.
  - Sliding-window brute-force limiter: max 5 failed logins per 300s per client IP.
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from typing import Any, Callable, Dict, Optional

from fastapi import APIRouter, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from . import import_engine_module

_LOGIN_FAIL_BUCKETS: Dict[str, deque] = defaultdict(deque)
_LOGIN_FAIL_LOCK = threading.Lock()
_MAX_LOGIN_FAILS = 5
_LOGIN_WINDOW_SEC = 300.0
_SESSION_TTL_SEC = 14400  # 4 hours


class UsageAdminLoginRequest(BaseModel):
    viewer_key: str = Field(..., min_length=1, max_length=256)


def _is_login_rate_limited(client_ip: str) -> bool:
    cutoff = time.time() - _LOGIN_WINDOW_SEC
    with _LOGIN_FAIL_LOCK:
        q = _LOGIN_FAIL_BUCKETS[client_ip]
        while q and q[0] < cutoff:
            q.popleft()
        return len(q) >= _MAX_LOGIN_FAILS


def _record_login_failure(client_ip: str) -> None:
    now = time.time()
    cutoff = now - _LOGIN_WINDOW_SEC
    with _LOGIN_FAIL_LOCK:
        if len(_LOGIN_FAIL_BUCKETS) > 1024:
            stale = [ip for ip, dq in list(_LOGIN_FAIL_BUCKETS.items()) if not dq or dq[-1] < cutoff]
            for ip in stale:
                _LOGIN_FAIL_BUCKETS.pop(ip, None)
        q = _LOGIN_FAIL_BUCKETS[client_ip]
        while q and q[0] < cutoff:
            q.popleft()
        q.append(now)


def _clear_login_failures(client_ip: str) -> None:
    with _LOGIN_FAIL_LOCK:
        _LOGIN_FAIL_BUCKETS.pop(client_ip, None)


def build_usage_admin_router(
    *,
    get_usage_ledger: Callable[[], Any],
) -> APIRouter:
    router = APIRouter()
    ledger_mod = import_engine_module("token_usage_ledger")
    html_mod = import_engine_module("usage_admin_html")

    def _authorize_viewer(request: Request) -> None:
        cookie_tok = request.cookies.get(ledger_mod.USAGE_VIEWER_COOKIE_NAME, "").strip()
        header_key = request.headers.get("X-Usage-Viewer-Key", "").strip()
        if cookie_tok and ledger_mod.verify_usage_viewer_session_token(cookie_tok) is not None:
            return
        if header_key and ledger_mod.is_valid_usage_viewer_key(header_key):
            return
        # Explicitly distinguish logged-in customer tenant JWT trying to access owner usage -> 403 Forbidden
        if getattr(request.state, "auth_tenant_id", None) is not None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Forbidden: Customer accounts cannot access the API Token Usage console.",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: Dedicated DATAXRAY_USAGE_VIEWER_KEY session required.",
        )

    @router.get("/admin-usage", tags=["Usage Telemetry (Read-Only)"], include_in_schema=False)
    def serve_usage_admin_page() -> HTMLResponse:
        return HTMLResponse(
            content=html_mod.render_usage_admin_html(),
            media_type="text/html",
            headers={
                "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
                "Pragma": "no-cache",
                "X-Robots-Tag": "noindex, nofollow",
                "Content-Security-Policy": (
                    "default-src 'self'; script-src 'unsafe-inline'; "
                    "style-src 'unsafe-inline'; img-src 'self' data:; "
                    "connect-src 'self'; frame-ancestors 'none'"
                ),
            },
        )

    @router.post("/api/v1/usage-admin/login", tags=["Usage Telemetry (Read-Only)"])
    def usage_admin_login(req: UsageAdminLoginRequest, request: Request) -> JSONResponse:
        client_ip = request.client.host if request.client else "unknown"
        if _is_login_rate_limited(client_ip):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many failed viewer key attempts. Retry after 5 minutes.",
                headers={"Retry-After": "300"},
            )
        if not ledger_mod.resolve_configured_usage_viewer_key():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Usage viewer key is not configured on the server.",
            )
        if not ledger_mod.is_valid_usage_viewer_key(req.viewer_key):
            _record_login_failure(client_ip)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid read-only usage viewer key.",
            )
        _clear_login_failures(client_ip)
        session_tok = ledger_mod.issue_usage_viewer_session_token(ttl_sec=_SESSION_TTL_SEC)
        is_https = request.url.scheme == "https" or request.headers.get("X-Forwarded-Proto", "").lower() == "https"
        resp = JSONResponse(
            content={
                "authenticated": True,
                "scope": ledger_mod.USAGE_VIEWER_SCOPE,
                "expires_in_sec": _SESSION_TTL_SEC,
            },
            headers={"Cache-Control": "no-store"},
        )
        resp.set_cookie(
            key=ledger_mod.USAGE_VIEWER_COOKIE_NAME,
            value=session_tok,
            httponly=True,
            samesite="strict",
            secure=is_https,
            max_age=_SESSION_TTL_SEC,
            path="/",
        )
        return resp

    @router.post("/api/v1/usage-admin/logout", tags=["Usage Telemetry (Read-Only)"])
    def usage_admin_logout() -> JSONResponse:
        resp = JSONResponse(
            content={"authenticated": False},
            headers={"Cache-Control": "no-store"},
        )
        resp.delete_cookie(key=ledger_mod.USAGE_VIEWER_COOKIE_NAME, path="/")
        return resp

    @router.get("/api/v1/usage-admin/summary", tags=["Usage Telemetry (Read-Only)"])
    def get_usage_admin_summary(
        request: Request,
        preset: str = Query("7d"),
        start_date: Optional[str] = Query(None),
        end_date: Optional[str] = Query(None),
    ) -> JSONResponse:
        _authorize_viewer(request)
        try:
            summary = get_usage_ledger().get_dashboard_summary(
                preset=preset,
                start_date=start_date,
                end_date=end_date,
            )
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(ve))
        return JSONResponse(
            content=summary,
            headers={"Cache-Control": "no-store"},
        )

    return router
