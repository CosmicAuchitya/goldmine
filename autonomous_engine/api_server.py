"""
=============================================================================
DATAX-RAY ENTERPRISE PRODUCTION REST API SERVER (FASTAPI)
=============================================================================
Enables headless, cross-platform integration for ERPs, Slack/Teams bots,
SaaS frontends, and mobile apps:
1. GET  /health -> System health and version.
2. POST /api/v1/analyze-upload -> Streaming chunked dataset upload (DoS protected),
   isolated sandbox execution, anti-hallucination audit gate, and deliverable synthesis.
3. POST /api/v1/ask -> Conversational bilingual Q&A with DuckDB verification & resource cleanup.
4. GET  /api/v1/download/{run_id}/{artifact_name} -> Secure artifact retrieval.
=============================================================================
"""

import os
import re
import hmac
import ipaddress
import time
import json
import uuid
import secrets
import shutil
import threading
import asyncio
from collections import defaultdict, deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import io
import zipfile
import tempfile

import numpy as np
import pandas as pd
from fastapi import FastAPI, Request, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse

# Support both package and direct script execution
try:
    from .common_utils import locate_primary_fact_parquet
    from .master_orchestrator import run_master_pipeline
    from .anti_hallucination_guard import run_anti_hallucination_audit, run_strict_production_audit
    from .action_ledger import ActionLedger
    from .decision_outcome_tracker import DecisionOutcomeTracker
    from .historical_drift_radar import analyze_historical_drift
    from .tenant_auth import TenantAuthManager, is_valid_admin_api_key, sanitize_tenant_id, role_satisfies
    from .billing_manager import TenantBillingManager
    from .oauth_connectors import OAuthVaultAndScheduleManager
    from .db_adapter import DatabaseAdapter
    from .storage_backend import build_storage_backend
    from .queue_backend import DistributedQueueBackend, DistributedRateLimiter
    from .token_usage_ledger import TokenUsageLedger
except ImportError:
    from common_utils import locate_primary_fact_parquet
    from master_orchestrator import run_master_pipeline
    from anti_hallucination_guard import run_anti_hallucination_audit, run_strict_production_audit
    from action_ledger import ActionLedger
    from decision_outcome_tracker import DecisionOutcomeTracker
    from historical_drift_radar import analyze_historical_drift
    from tenant_auth import TenantAuthManager, is_valid_admin_api_key, sanitize_tenant_id, role_satisfies
    from billing_manager import TenantBillingManager
    from oauth_connectors import OAuthVaultAndScheduleManager
    from db_adapter import DatabaseAdapter
    from storage_backend import build_storage_backend
    from queue_backend import DistributedQueueBackend, DistributedRateLimiter
    from token_usage_ledger import TokenUsageLedger

WORKSPACE_ROOT = Path.cwd().resolve()
WEB_CLIENT_PATH = Path(__file__).resolve().parent / "web_client.html"
MAX_UPLOAD_BYTES = int(os.environ.get("DATAXRAY_MAX_UPLOAD_MB", "500") or 500) * 1024 * 1024  # 500 MB default
MAX_PREVIEW_UNCOMPRESSED_BYTES = 25 * 1024 * 1024  # 25 MB zip-bomb ceiling for preview
CHUNK_SIZE = 1024 * 1024  # 1 MB stream chunk
ALLOWED_EXTENSIONS = {".csv", ".tsv", ".txt", ".xlsx", ".xls", ".parquet", ".pdf", ".zip"}
PUBLIC_BENCHMARK_IDS = {
    "nexura_lifestyle_brand",
    "nexura_omnichannel_3yr",
    "real_opensource_shopkeeper",
    "hotel_booking_cancellation",
    "supermarket_retail_operations",
    "airline_flight_delays_operations",
    "credit_card_loan_default",
    "california_housing_real_estate",
}
BENCHMARK_ID_ALIASES = {
    "nexura_omnichannel_3yr": "nexura_lifestyle_brand",
}

ALLOWED_ARTIFACTS = {
    "PLAIN_BUSINESS_SUMMARY.md",
    "DATA_XRAY_EXECUTIVE_DOSSIER.md",
    "POWERBI_TABLEAU_MEASURE_GUIDE.md",
    "CERTIFICATION_AUDIT_CHECKLIST.md",
    "actionable_priority_worklist.csv",
    "enterprise_interactive_dashboard.html",  # Legacy Stage 6 opt-in / historical runs; canonical offline HTML is bespoke_executive_dashboard.html
    "bespoke_executive_dashboard.html",
    "dashboard_design_blueprint.json",
    "semantic_metrics_manifest.json",
    "vega_lite_dashboard_spec.json",
    "temporal_trend_summary.json",
    "historical_drift_summary.json",
    "omni_leak_report.json",
    "universal_200_questions_report.json",
    "ranked_leaks_report.json",
    "growth_inventory_report.json",
    "category_intelligence_report.json",
    "proactive_anomaly_report.json",
    "voice_brief_script.json",
    "cashflow_udhaar_report.json",
    "bi_ready_fact.parquet"
}

action_ledger = ActionLedger()
decision_outcome_tracker = DecisionOutcomeTracker()
auth_manager = TenantAuthManager()
usage_ledger = TokenUsageLedger()

# Sliding-window IP rate limiter (thread-safe)
_RATE_BUCKETS: Dict[str, deque] = defaultdict(deque)
_RATE_LOCK = threading.Lock()


def _resolve_safe_pipeline_mode(requested_mode: str) -> str:
    """
    P0 Sandbox Guard: Defaults public cloud API execution to the 100%-verified
    deterministic DAG engine ('templated'), eliminating arbitrary LLM-generated
    Python execution on shared multi-tenant containers unless explicitly enabled
    via DATAXRAY_ALLOW_AI_CODEGEN=true.
    """
    allow_ai = os.environ.get("DATAXRAY_ALLOW_AI_CODEGEN", "false").strip().lower() in ("1", "true", "yes")
    if not allow_ai:
        return "templated"
    return "templated" if str(requested_mode or "").lower() in ("templated", "dag", "deterministic") else "ai"


def _extract_request_credential(request: Request) -> Optional[str]:
    provided = request.headers.get("X-API-Key")
    if not provided:
        auth_h = request.headers.get("Authorization", "")
        if auth_h.startswith("Bearer "):
            provided = auth_h[7:].strip()
    if not provided:
        provided = request.query_params.get("api_key") or request.query_params.get("token")
    return provided.strip() if provided else None


def _enforce_tenant_access(
    request: Request,
    target_tenant: Optional[str],
    run_id: Optional[str] = None,
    allow_public_benchmark: bool = True,
) -> None:
    """
    P0 Multi-Tenant IDOR Guard:
    Ensures an authenticated tenant user can ONLY read/query/modify/purge resources
    belonging to their own tenant_id (with optional read-only access to public benchmarks).
    """
    if getattr(request.state, "is_admin", False):
        return
    auth_tenant = getattr(request.state, "auth_tenant_id", None)
    if not auth_tenant:
        return

    if allow_public_benchmark:
        if (run_id and run_id in PUBLIC_BENCHMARK_IDS) or (target_tenant and target_tenant in PUBLIC_BENCHMARK_IDS):
            return

    norm_auth = sanitize_tenant_id(auth_tenant)
    norm_target = sanitize_tenant_id(target_tenant or "")
    if norm_target != norm_auth:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: Cross-tenant resource access is denied.",
        )


def _extract_tenant_from_output_dir(safe_out_dir: Path) -> Optional[str]:
    """Determines owning tenant_id if a path resides inside runs/tenants/<tenant>/..."""
    try:
        rel = safe_out_dir.resolve().relative_to(WORKSPACE_ROOT)
        parts = rel.parts
        if len(parts) >= 3 and parts[0] == "runs" and parts[1] == "tenants":
            return parts[2]
        if len(parts) >= 2 and parts[0] == "kaggle_benchmarks":
            return parts[1]
    except Exception:
        pass
    return None


app = FastAPI(
    title="DataX-Ray Autonomous Engine API",
    description="Enterprise Autonomous AI Data Engineering, Forensic Analytics, Grounded Q&A & Bespoke Dashboard Server",
    version="5.5.0"
)

# Restrictive CORS policy (configurable via DATAXRAY_CORS_ORIGINS comma-separated list)
_cors_env = os.environ.get("DATAXRAY_CORS_ORIGINS", "").strip()
_cors_origins = [o.strip() for o in _cors_env.split(",") if o.strip()] if _cors_env else [
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "X-API-Key", "Content-Type"],
)


_TRUSTED_PROXY_NETWORKS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("169.254.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
)


def _is_private_or_loopback_ip(ip_str: str) -> bool:
    """Matches genuine RFC 1918 / loopback / ULA internal proxy hops (without false-matching RFC 5737 IPs)."""
    s = str(ip_str or "").strip().lower()
    if not s or s in ("localhost", "testclient", "unknown"):
        return True
    try:
        addr = ipaddress.ip_address(s)
        return any(addr in net for net in _TRUSTED_PROXY_NETWORKS if addr.version == net.version)
    except ValueError:
        return False


def _resolve_rightmost_untrusted_client_ip(xff_header: str, raw_host: str) -> str:
    """
    RFC 7239 / Cloudflare / Caddy multi-hop safe client IP extraction:
    Walks X-Forwarded-For right-to-left, skipping trusted private/internal proxy hops
    (e.g. 10.0.0.1, 127.0.0.1) and returning the rightmost public/untrusted client IP.
    Defeats leftmost spoofing AND prevents multi-hop internal proxy IP collapse.
    """
    xff_parts = [p.strip() for p in str(xff_header or "").split(",") if p.strip()]
    if not xff_parts:
        return raw_host
    for hop in reversed(xff_parts):
        if not _is_private_or_loopback_ip(hop):
            return hop
    return xff_parts[-1]


@app.middleware("http")
async def security_headers_and_rate_limit_middleware(request: Request, call_next):
    """P0 Defense: Reverse-proxy-aware sliding-window rate limiter + OWASP HTTP security headers."""
    rpm_env = os.environ.get("DATAXRAY_RATE_LIMIT_RPM", "120").strip()
    try:
        max_rpm = int(rpm_env)
    except ValueError:
        max_rpm = 120

    raw_host = request.client.host if request.client else "unknown"
    is_local_proxy = _is_private_or_loopback_ip(raw_host)
    trust_env = os.environ.get("DATAXRAY_TRUST_PROXY_HEADERS", "").strip().lower()
    trust_proxy = (trust_env in ("1", "true", "yes")) if trust_env else is_local_proxy
    xff = request.headers.get("X-Forwarded-For", "").strip() if trust_proxy else ""
    client_ip = _resolve_rightmost_untrusted_client_ip(xff, raw_host)
    # Only scope rate bucket by verified credential identity; never let untrusted random Bearer headers spawn infinite buckets
    cred = _extract_request_credential(request)
    verified_fp = ""
    if cred:
        api_key_cfg = os.environ.get("DATAXRAY_API_KEY", "").strip()
        if api_key_cfg and hmac.compare_digest(cred, api_key_cfg):
            verified_fp = "admin"
        else:
            try:
                tok_user = auth_manager.verify_token(cred)
                uid_val = (tok_user.get("sub") or tok_user.get("user_id")) if isinstance(tok_user, dict) else None
                if uid_val:
                    verified_fp = str(uid_val)[:20]
            except Exception:
                verified_fp = ""
    bucket_key = f"{client_ip}::{verified_fp}" if verified_fp else client_ip

    # Tighten burst limit on unauthenticated public i18n UI translation endpoint to stop quota drain
    if not verified_fp and request.url.path == "/api/v1/i18n/translate-ui":
        max_rpm = min(max_rpm, 20)
        bucket_key = f"i18n_pub::{client_ip}"

    is_health = request.url.path in ("/health", "/api/v1/health", "/api/v1/system/cloud-status")
    # Apply rate limiting when positive and either non-test client or explicitly lowered for tests
    enforce_rl = max_rpm > 0 and not is_health and (raw_host != "testclient" or max_rpm <= 30)
    if enforce_rl:
        if rate_limiter.is_redis:
            allowed_rl, _ = rate_limiter.allow_request(bucket_key, max_rpm, window_sec=60)
            if not allowed_rl:
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": f"Rate limit exceeded ({max_rpm} requests/minute). Please retry shortly."},
                    headers={"Retry-After": "60"},
                )
        else:
            now = time.time()
            window_start = now - 60.0
            with _RATE_LOCK:
                if len(_RATE_BUCKETS) > 1024:
                    stale_keys = [k for k, v in list(_RATE_BUCKETS.items()) if not v or v[-1] < window_start]
                    for sk in stale_keys:
                        _RATE_BUCKETS.pop(sk, None)
                q = _RATE_BUCKETS[bucket_key]
                while q and q[0] < window_start:
                    q.popleft()
                if len(q) >= max_rpm:
                    return JSONResponse(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        content={"detail": f"Rate limit exceeded ({max_rpm} requests/minute). Please retry shortly."},
                        headers={"Retry-After": "60"},
                    )
                q.append(now)

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    return response


@app.middleware("http")
async def api_key_auth_middleware(request: Request, call_next):
    """
    P0 Hardened Authentication & Multi-Tenant Identity Middleware:
    - Always parses Bearer Tenant JWT (dx1.<payload>.<sig>) or Admin DATAXRAY_API_KEY
      (constant-time compare) to populate request.state.auth_tenant_id & is_admin.
    - When DATAXRAY_API_KEY or DATAXRAY_REQUIRE_AUTH=true is configured, strictly
      blocks unauthenticated access to all private APIs, dashboards, and reports
      (only public web shell, health, auth endpoints, and certified demo benchmarks
      remain unauthenticated).
    """
    request.state.is_admin = False
    request.state.auth_user = None
    request.state.auth_tenant_id = None
    request.state.auth_role = None

    provided_cred = _extract_request_credential(request)
    if provided_cred:
        if is_valid_admin_api_key(provided_cred):
            request.state.is_admin = True
            request.state.auth_role = "admin"
        else:
            jwt_payload = auth_manager.verify_token(provided_cred)
            if jwt_payload:
                sub_id = str(jwt_payload.get("sub") or "")
                live_user = auth_manager.get_user_by_id(sub_id) if sub_id.startswith("usr_") else None
                if sub_id.startswith("usr_") and live_user is None:
                    # User was removed from workspace -> immediately invalidate token
                    jwt_payload = None
                elif live_user is not None:
                    jwt_payload["role"] = live_user["role"]
                    jwt_payload["tenant_id"] = live_user["tenant_id"]
                if jwt_payload:
                    request.state.auth_user = jwt_payload
                    request.state.auth_tenant_id = jwt_payload.get("tenant_id")
                    request.state.auth_role = jwt_payload.get("role", "owner")
                    request.state.is_admin = (request.state.auth_role == "admin")

    api_key_expected = os.environ.get("DATAXRAY_API_KEY", "").strip()
    require_auth = os.environ.get("DATAXRAY_REQUIRE_AUTH", "false").strip().lower() in ("1", "true", "yes")

    if api_key_expected or require_auth:
        path = request.url.path
        exempt_exact = {
            "/", "/app", "/docs", "/openapi.json", "/redoc",
            "/health", "/api/v1/health",
            "/api/v1/auth/register", "/api/v1/auth/login",
            "/api/v1/team/accept-invite",
            "/api/v1/benchmarks", "/api/v1/connectors", "/api/v1/categories",
            "/api/v1/oauth/providers",
            "/api/v1/billing/plans",
            "/api/v1/billing/webhooks/stripe",
            "/api/v1/billing/webhooks/razorpay",
            "/api/v1/i18n/languages",
            "/api/v1/i18n/translate-ui",
            "/admin-usage",
            "/api/v1/usage-admin/login",
            "/api/v1/usage-admin/logout",
            "/api/v1/usage-admin/summary",
        }
        is_oauth_callback = (
            request.method == "GET"
            and path.startswith("/api/v1/oauth/")
            and path.endswith("/callback")
        )
        is_public_demo_route = is_oauth_callback
        if request.method == "GET":
            for prefix in (
                "/api/v1/benchmarks/",
                "/api/v1/runs/",
                "/api/v1/dashboard/",
                "/api/v1/audit-proof/",
                "/api/v1/digest/",
                "/api/v1/questions-200/",
                "/api/v1/ranked-leaks/",
                "/api/v1/predict/overview/",
                "/api/v1/boardroom/starters/",
                "/api/v1/v8/cashflow/",
                "/api/v1/v8/compare/",
                "/api/v1/v8/goals/",
            ):
                if path.startswith(prefix):
                    rid = path[len(prefix):].strip("/").split("/")[0]
                    is_public_demo_route = rid in PUBLIC_BENCHMARK_IDS
                    break
            if not is_public_demo_route and path.startswith("/api/v1/report/") and (path.endswith("/printable") or path.endswith("/boardroom-brief")):
                rid = path[len("/api/v1/report/"):].rsplit("/", 1)[0].strip("/")
                is_public_demo_route = rid in PUBLIC_BENCHMARK_IDS
            if not is_public_demo_route and path.startswith("/api/v1/download/"):
                parts = path[len("/api/v1/download/"):].strip("/").split("/")
                if parts and parts[0] in PUBLIC_BENCHMARK_IDS:
                    is_public_demo_route = True
        elif not is_public_demo_route and request.method == "POST" and path.startswith("/api/v1/predict/simulate/"):
            rid = path[len("/api/v1/predict/simulate/"):].strip("/").split("/")[0]
            is_public_demo_route = rid in PUBLIC_BENCHMARK_IDS
        elif not is_public_demo_route and request.method == "POST" and path.startswith("/api/v1/i18n/translate-run/"):
            rid = path[len("/api/v1/i18n/translate-run/"):].strip("/").split("/")[0]
            is_public_demo_route = rid in PUBLIC_BENCHMARK_IDS
        elif not is_public_demo_route and request.method == "POST" and path.startswith(("/api/v1/boardroom/discuss/", "/api/v1/v8/compare/", "/api/v1/v8/goals/")):
            rid = ""
            for pfx in ("/api/v1/boardroom/discuss/", "/api/v1/v8/compare/", "/api/v1/v8/goals/"):
                if path.startswith(pfx):
                    rid = path[len(pfx):].strip("/").split("/")[0]
                    break
            is_public_demo_route = rid in PUBLIC_BENCHMARK_IDS

        is_exempt = (path in exempt_exact) or is_public_demo_route
        if not is_exempt:
            is_authenticated = bool(request.state.is_admin or request.state.auth_tenant_id)
            if not is_authenticated:
                return JSONResponse(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    content={"detail": "Unauthorized: Valid DataX-Ray API Key or Tenant Bearer Token required."}
                )
    return await call_next(request)


def _require_role(request: Request, min_role: str = "analyst") -> str:
    """
    Phase B Role-Based Access Control (RBAC) Gate:
    - Enforces hierarchy: viewer (read-only) < analyst (runs/Q&A/schedules) < owner (billing/OAuth/team) < admin.
    - Admin API key always satisfies all roles.
    - In local unauthenticated dev mode (no Bearer token & DATAXRAY_REQUIRE_AUTH=false), permits local developer usage.
    """
    if getattr(request.state, "is_admin", False):
        return "admin"
    auth_role = getattr(request.state, "auth_role", None)
    if not auth_role:
        require_auth = os.environ.get("DATAXRAY_REQUIRE_AUTH", "false").strip().lower() in ("1", "true", "yes")
        if require_auth or os.environ.get("DATAXRAY_API_KEY", "").strip():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
        return "owner"
    if not role_satisfies(auth_role, min_role):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Forbidden (RBAC): Your role '{auth_role}' cannot perform this action. Required role: '{min_role}' or higher.",
        )
    return str(auth_role)


class JobRecord:
    def __init__(
        self,
        job_id: str,
        tenant_id: str,
        run_root: Path,
        mode: str = "ai",
        region_profile: str = "US",
        language: str = "english",
        target_override: Optional[str] = None,
        cost_override: Optional[str] = None,
        business_category: str = "auto",
        business_sub_category: Optional[str] = None,
    ):
        self.job_id = job_id
        self.tenant_id = tenant_id
        self.run_root = run_root
        self.mode = mode
        self.region_profile = region_profile
        self.language = language
        self.target_override = target_override
        self.cost_override = cost_override
        self.business_category = business_category or "auto"
        self.business_sub_category = business_sub_category
        self.status = "QUEUED"  # QUEUED, PROCESSING, COMPLETED, FAILED, PURGED
        self.current_stage = "QUEUED"
        self.progress_pct = 0
        self.active_node = "ingest"
        self.brain_trace: List[Dict[str, Any]] = []
        self.created_at = time.time()
        self.started_at: Optional[float] = None
        self.completed_at: Optional[float] = None
        self.error: Optional[str] = None
        self.result_payload: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        elapsed = round((self.completed_at or time.time()) - (self.started_at or self.created_at), 2)
        return {
            "job_id": self.job_id,
            "tenant_id": self.tenant_id,
            "status": self.status,
            "current_stage": self.current_stage,
            "progress_pct": self.progress_pct,
            "active_node": self.active_node,
            "brain_trace": list(self.brain_trace),
            "created_at": self.created_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "elapsed_seconds": elapsed,
            "error": self.error,
            "result": self.result_payload
        }


try:
    from .pulse_payload_builder import (
        _humanize_col_name,
        _format_local_money,
        _localize_currency_in_text,
        _humanize_interval_str,
        _extract_executive_pulse,
        build_brain_trace_from_output,
    )
except ImportError:
    from pulse_payload_builder import (
        _humanize_col_name,
        _format_local_money,
        _localize_currency_in_text,
        _humanize_interval_str,
        _extract_executive_pulse,
        build_brain_trace_from_output,
    )


def _build_run_result_payload(
    run_id: str,
    tenant_id: str,
    staging_out: Path,
    elapsed_sec: float = 0.0,
    audit_conf: str = "100.0% VERIFIED TRUTH",
    reconcile_ledger: bool = True
) -> Dict[str, Any]:
    """Builds a unified, 100% physically grounded response payload for any run or benchmark."""
    manifest_data = {}
    manifest_f = staging_out / "semantic_metrics_manifest.json"
    if manifest_f.exists():
        try:
            manifest_data = json.loads(manifest_f.read_text(encoding="utf-8"))
        except Exception:
            pass

    temporal_data = {}
    temp_f = staging_out / "temporal_trend_summary.json"
    if temp_f.exists():
        try:
            temporal_data = json.loads(temp_f.read_text(encoding="utf-8"))
        except Exception:
            pass

    plain_summary_text = ""
    summary_f = staging_out / "PLAIN_BUSINESS_SUMMARY.md"
    if summary_f.exists():
        try:
            plain_summary_text = summary_f.read_text(encoding="utf-8")
        except Exception:
            pass

    worklist_preview: List[Dict[str, Any]] = []
    worklist_meta = {
        "total_rows": 0,
        "total_flagged": 0,
        "preventive_count": 0,
        "recovery_count": 0,
        "primary_id_col": "entity_id",
        "primary_id_column": "entity_id"
    }
    wl_f = staging_out / "actionable_priority_worklist.csv"
    if wl_f.exists():
        try:
            df_wl = pd.read_csv(wl_f)
            worklist_meta["total_rows"] = int(len(df_wl))
            worklist_meta["total_flagged"] = int(len(df_wl))
            if len(df_wl.columns) > 0:
                worklist_meta["primary_id_col"] = str(df_wl.columns[0])
                worklist_meta["primary_id_column"] = str(df_wl.columns[0])
            if "action_queue" in df_wl.columns:
                worklist_meta["preventive_count"] = int((df_wl["action_queue"] == "PREVENTIVE_RETENTION_WATCH").sum())
                worklist_meta["recovery_count"] = int((df_wl["action_queue"] == "REALIZED_LOSS_RECOVERY_AUDIT").sum())
            cleaned_preview = df_wl.head(25).replace([np.inf, -np.inf], np.nan)
            worklist_preview = [
                {k: (None if pd.isna(v) else (v.item() if isinstance(v, np.generic) else v)) for k, v in row.items()}
                for row in cleaned_preview.to_dict(orient="records")
            ]
        except Exception:
            pass

    design_bp_data = {}
    bp_f = staging_out / "dashboard_design_blueprint.json"
    if bp_f.exists():
        try:
            design_bp_data = json.loads(bp_f.read_text(encoding="utf-8"))
        except Exception:
            pass

    drift_res = {}
    try:
        drift_res = analyze_historical_drift(
            current_out_dir=staging_out,
            tenant_id=tenant_id,
            current_manifest=manifest_data,
            current_plain_summary=plain_summary_text
        )
    except Exception as de:
        print(f"[-] Historical drift warning: {de}")

    if reconcile_ledger:
        try:
            fact_pq = staging_out / "bi_ready_fact.parquet"
            if fact_pq.exists():
                df_fact = pd.read_parquet(fact_pq)
                id_col = design_bp_data.get("primary_id_column") if isinstance(design_bp_data, dict) else None
                tgt_col = manifest_data.get("target_outcome", {}).get("column_name")
                f_exp = manifest_data.get("financial_exposure", {}) or {}
                cst_col = f_exp.get("monetary_column") or f_exp.get("cost_column")
                u_sym = f_exp.get("currency_unit", "$")
                action_ledger.reconcile_saved_capital(
                    tenant_id=tenant_id,
                    new_fact_df=df_fact,
                    id_col=id_col,
                    target_col=tgt_col,
                    cost_col=cst_col,
                    currency_symbol=u_sym
                )
        except Exception as le:
            print(f"[-] Action ledger reconciliation warning: {le}")

    roi_data = action_ledger.get_roi_summary(tenant_id, run_id=run_id)
    executive_pulse = _extract_executive_pulse(staging_out, manifest_data, plain_summary_text)

    omni_data = {}
    omni_f = staging_out / "omni_leak_report.json"
    if omni_f.exists():
        try:
            omni_data = json.loads(omni_f.read_text(encoding="utf-8"))
        except Exception:
            omni_data = {}
    if omni_data:
        executive_pulse["omni_leak_report"] = omni_data
        existing_dims = {b.get("raw_dimension") or b.get("dimension") for b in executive_pulse.get("cohort_breakdowns", [])}
        extra_breakdowns = [
            b for b in omni_data.get("all_cohort_breakdowns", [])
            if (b.get("raw_dimension") or b.get("dimension")) not in existing_dims
        ]
        if extra_breakdowns:
            executive_pulse["cohort_breakdowns"] = list(executive_pulse.get("cohort_breakdowns", [])) + extra_breakdowns

    artifact_urls = {
        name: f"/api/v1/download/{run_id}/{name}"
        for name in ALLOWED_ARTIFACTS
        if (staging_out / name).exists()
    }

    try:
        rel_out_dir = str(staging_out.resolve().relative_to(WORKSPACE_ROOT))
    except ValueError:
        rel_out_dir = str(staging_out)

    q200_summary: Dict[str, Any] = {
        "total_questions": 200,
        "answered_count": 200,
        "endpoint": f"/api/v1/questions-200/{run_id}",
    }
    q200_json_path = staging_out / "universal_200_questions_report.json"
    if q200_json_path.exists():
        try:
            with open(q200_json_path, "r", encoding="utf-8") as qf:
                q200_loaded = json.load(qf)
            if isinstance(q200_loaded, dict) and isinstance(q200_loaded.get("summary"), dict):
                q200_summary = {**q200_loaded["summary"], "endpoint": f"/api/v1/questions-200/{run_id}"}
        except Exception:
            pass

    ranked_leaks_data: Dict[str, Any] = {}
    ranked_json_path = staging_out / "ranked_leaks_report.json"
    if ranked_json_path.exists():
        try:
            with open(ranked_json_path, "r", encoding="utf-8") as rf:
                loaded_rk = json.load(rf)
            if isinstance(loaded_rk, dict) and loaded_rk.get("schema_version") == "2.0":
                ranked_leaks_data = loaded_rk
        except Exception:
            ranked_leaks_data = {}
    if not ranked_leaks_data:
        try:
            from .ranked_leak_synthesizer import synthesize_ranked_leaks
            fact_pq = staging_out / "bi_ready_fact.parquet"
            df_for_rank = pd.read_parquet(fact_pq) if fact_pq.exists() else None
            if not omni_data and df_for_rank is not None:
                try:
                    from .omni_leak_scanner import run_omni_leak_scan
                    tgt_c = (manifest_data.get("target_outcome") or {}).get("column_name")
                    f_exp = manifest_data.get("financial_exposure") or {}
                    cst_c = f_exp.get("monetary_column") or f_exp.get("cost_column")
                    u_sym = f_exp.get("currency_unit") or "$"
                    omni_data = run_omni_leak_scan(
                        df_for_rank,
                        target_col=tgt_c,
                        cost_col=cst_c,
                        is_financial=bool(executive_pulse.get("is_financial", False)),
                        unit_symbol=u_sym,
                    )
                except Exception:
                    pass
            q200_for_rank = {}
            if q200_json_path.exists():
                with open(q200_json_path, "r", encoding="utf-8") as qf2:
                    q200_for_rank = json.load(qf2)
            if omni_data or q200_for_rank or df_for_rank is not None:
                ranked_leaks_data = synthesize_ranked_leaks(df_for_rank, omni_report=omni_data, q200_report=q200_for_rank, out_dir=None)
        except Exception:
            ranked_leaks_data = {}

    try:
        from .voice_brief_synthesizer import build_impact_verifier_summary
    except ImportError:
        from voice_brief_synthesizer import build_impact_verifier_summary
    impact_verifier_data = build_impact_verifier_summary(
        historical_drift=drift_res,
        roi_summary=roi_data,
        is_financial=bool(executive_pulse.get("is_financial", False)),
        currency_unit=str(executive_pulse.get("unit_symbol", "$")),
    )

    return {
        "run_id": run_id,
        "tenant_id": tenant_id,
        "status": "success",
        "execution_time_seconds": elapsed_sec,
        "output_dir": rel_out_dir,
        "audit_confidence": audit_conf,
        "manifest": manifest_data,
        "executive_pulse": executive_pulse,
        "category_intelligence": executive_pulse.get("category_intelligence"),
        "proactive_anomaly": executive_pulse.get("proactive_anomaly"),
        "voice_brief": executive_pulse.get("voice_brief"),
        "canonical_evidence_graph": executive_pulse.get("canonical_evidence_graph"),
        "universal_strategy": executive_pulse.get("universal_strategy"),
        "impact_verifier": impact_verifier_data,
        "omni_leak_report": omni_data,
        "ranked_leaks": ranked_leaks_data,
        "questions_200_summary": q200_summary,
        "kpis": manifest_data.get("certified_metrics", []),
        "temporal_summary": temporal_data,
        "historical_drift": drift_res,
        "roi_summary": roi_data,
        "dashboard_design_blueprint": design_bp_data,
        "plain_summary_markdown": _localize_currency_in_text(plain_summary_text, executive_pulse.get("unit_symbol", "$")),
        "english_summary_markdown": executive_pulse.get("english_summary_markdown", plain_summary_text),
        "hinglish_summary_markdown": executive_pulse.get("hinglish_summary_markdown", plain_summary_text),
        "worklist_meta": worklist_meta,
        "worklist_preview": worklist_preview,
        "artifact_download_urls": artifact_urls,
        "dashboard_url": f"/api/v1/dashboard/{run_id}",
        "printable_report_url": f"/api/v1/report/{run_id}/printable",
        "boardroom_brief_url": f"/api/v1/report/{run_id}/boardroom-brief",
        "brain_trace": build_brain_trace_from_output(staging_out),
    }


def _execute_job_in_background(job_id: str) -> None:
    job = job_manager.get_job(job_id)
    if not job or job.status == "PURGED":
        return

    job.status = "PROCESSING"
    job.started_at = time.time()
    job.active_node = "stage1_topology"
    job.current_stage = "Stage 1: Topology Profiling & Cardinality Scan"
    job.progress_pct = 15
    job_manager.persist_job(job)

    staging_raw = job.run_root / "raw_data"
    staging_out = job.run_root / "output"
    staging_cache = job.run_root / "cache"

    def _on_stage_event(evt: Dict[str, Any]) -> None:
        nid = str(evt.get("node_id") or "").strip()
        if not nid:
            return
        with job_manager._lock:
            job.active_node = nid
            if evt.get("label"):
                job.current_stage = str(evt["label"])
            if evt.get("progress_pct") is not None:
                job.progress_pct = int(evt["progress_pct"])
            idx = next((i for i, x in enumerate(job.brain_trace) if x.get("node_id") == nid), None)
            if idx is None:
                job.brain_trace.append(dict(evt))
            else:
                job.brain_trace[idx] = dict(evt)

    try:
        pipeline_mode = _resolve_safe_pipeline_mode(job.mode)

        success = run_master_pipeline(
            data_dir=str(staging_raw),
            output_dir=str(staging_out),
            cache_dir=str(staging_cache),
            mode=pipeline_mode,
            target_override=job.target_override,
            cost_override=job.cost_override,
            region_profile=job.region_profile, run_id=job_id,
            business_category=getattr(job, "business_category", "auto"), business_sub_category=getattr(job, "business_sub_category", None),
            stage_callback=_on_stage_event,
        )
        if not success:
            job.status = "FAILED"
            job.error = "Master autonomous pipeline execution failed."
            job.completed_at = time.time()
            job_manager.persist_job(job)
            return

        job.current_stage = "Stages 5-7: Semantic Modeling & Bespoke Dashboard Synthesis"
        job.progress_pct = 80
        job_manager.persist_job(job)

        # Anti-Hallucination Guard Audit (Strict Production Evidence Profile — Fail-Closed)
        job.current_stage = "Anti-Hallucination Guard: Physical DuckDB SQL Grounding Audit"
        job.progress_pct = 90
        job_manager.persist_job(job)
        bp_path = staging_out / "execution_blueprint.json"
        audit_res = run_strict_production_audit(str(staging_out), str(bp_path), expected_run_id=job_id)
        if audit_res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
            violations = audit_res.get("physics_invariant_violations", [])
            job.status = "FAILED"
            job.current_stage = "FAILED: Anti-Hallucination Audit Gate"
            job.error = f"Anti-Hallucination Audit Gate Failed: {violations}"
            job.completed_at = time.time()
            job_manager.persist_job(job)
            return

        # Build the full result payload BEFORE flipping status to COMPLETED so no
        # status poll or SSE stream can ever observe COMPLETED with an empty result.
        job.current_stage = "Finalizing Certified Deliverables & Action Ledger"
        job.progress_pct = 95
        job_manager.persist_job(job)

        completed_ts = time.time()
        payload = _build_run_result_payload(
            run_id=job_id,
            tenant_id=job.tenant_id,
            staging_out=staging_out,
            elapsed_sec=round(completed_ts - (job.started_at or job.created_at), 2),
            audit_conf=audit_res.get("grounding_confidence", "100.0% VERIFIED TRUTH"),
            reconcile_ledger=True
        )
        with job_manager._lock:
            payload["brain_trace"] = build_brain_trace_from_output(staging_out, live_trace=job.brain_trace)
            job.brain_trace = list(payload["brain_trace"])
            job.active_node = "completed"
            job.result_payload = payload
            job.completed_at = completed_ts
            job.progress_pct = 100
            job.current_stage = "COMPLETED"
            job.status = "COMPLETED"
        job_manager.persist_job(job)
    except Exception as exc:
        job.status = "FAILED"
        job.error = str(exc)
        job.completed_at = time.time()
        job_manager.persist_job(job)


class JobManager:
    """Thread-safe, DatabaseAdapter-persisted (SQLite WAL / PostgreSQL 16) job queue manager."""

    def __init__(self, max_workers: int = 4, state_dir: Optional[Path] = None, database_url: Optional[str] = None):
        self._jobs: Dict[str, JobRecord] = {}
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="dataxray_worker")
        self._state_dir = (state_dir or (WORKSPACE_ROOT / "runs" / "state")).resolve()
        self._state_dir.mkdir(parents=True, exist_ok=True)
        self._db_path = self._state_dir / "jobs.sqlite"
        self.db = DatabaseAdapter(self._db_path, database_url=database_url)
        self._init_db()

    def _connect(self):
        return self.db.connect()

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    job_id TEXT PRIMARY KEY,
                    tenant_id TEXT NOT NULL,
                    run_root TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    region_profile TEXT NOT NULL,
                    language TEXT NOT NULL,
                    target_override TEXT,
                    cost_override TEXT,
                    status TEXT NOT NULL,
                    current_stage TEXT NOT NULL,
                    progress_pct INTEGER NOT NULL DEFAULT 0,
                    created_at REAL NOT NULL,
                    started_at REAL,
                    completed_at REAL,
                    error TEXT,
                    result_json TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_tenant ON jobs(tenant_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_jobs_created ON jobs(created_at);")

    def persist_job(self, job: JobRecord) -> None:
        res_json = None
        if job.result_payload is not None:
            try:
                res_json = json.dumps(job.result_payload, default=str)
            except Exception:
                res_json = None
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    job_id, tenant_id, run_root, mode, region_profile, language,
                    target_override, cost_override, status, current_stage, progress_pct,
                    created_at, started_at, completed_at, error, result_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id) DO UPDATE SET
                    status=excluded.status,
                    current_stage=excluded.current_stage,
                    progress_pct=excluded.progress_pct,
                    started_at=excluded.started_at,
                    completed_at=excluded.completed_at,
                    error=excluded.error,
                    result_json=excluded.result_json
                """,
                (
                    job.job_id, job.tenant_id, str(job.run_root), job.mode,
                    job.region_profile, job.language, job.target_override, job.cost_override,
                    job.status, job.current_stage, int(job.progress_pct),
                    float(job.created_at), job.started_at, job.completed_at,
                    job.error, res_json,
                ),
            )

    def _row_to_job(self, row: Any) -> JobRecord:
        jr = JobRecord(
            job_id=row["job_id"],
            tenant_id=row["tenant_id"],
            run_root=Path(row["run_root"]),
            mode=row["mode"],
            region_profile=row["region_profile"],
            language=row["language"],
            target_override=row["target_override"],
            cost_override=row["cost_override"],
        )
        jr.status = row["status"]
        jr.current_stage = row["current_stage"]
        jr.progress_pct = int(row["progress_pct"])
        jr.created_at = float(row["created_at"])
        jr.started_at = row["started_at"]
        jr.completed_at = row["completed_at"]
        jr.error = row["error"]
        if row["result_json"]:
            try:
                jr.result_payload = json.loads(row["result_json"])
            except Exception:
                jr.result_payload = None
        return jr

    def register_job(self, job: JobRecord) -> None:
        with self._lock:
            self._jobs[job.job_id] = job
        self.persist_job(job)

    def get_job(self, job_id: str) -> Optional[JobRecord]:
        _qb = globals().get("queue_backend")
        _is_dist = bool(_qb is not None and getattr(_qb, "is_redis", False))
        if not _is_dist:
            with self._lock:
                mem = self._jobs.get(job_id)
                if mem is not None:
                    return mem
        with self._lock, self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if not row:
                return None
            jr = self._row_to_job(row)
            if not _is_dist:
                self._jobs[job_id] = jr
            return jr

    def submit_job(self, job: JobRecord, payload_bytes: int = 0) -> None:
        self.maybe_cleanup_expired_runs()
        self.register_job(job)
        if queue_backend.is_redis:
            remote_prefix = f"tenants/{job.tenant_id}/runs/{job.job_id}"
            raw_dir = job.run_root / "raw_data"
            if raw_dir.exists():
                storage_backend.sync_dir_up(raw_dir, f"{remote_prefix}/raw_data")
            queue_backend.enqueue_pipeline_job(
                job_spec={
                    "job_id": job.job_id,
                    "tenant_id": job.tenant_id,
                    "mode": job.mode,
                    "region_profile": job.region_profile,
                    "language": job.language,
                    "target_override": job.target_override,
                    "cost_override": job.cost_override,
                    "remote_prefix": remote_prefix,
                    "local_raw_dir": str(raw_dir),
                },
                payload_bytes=payload_bytes,
            )
            return
        self._executor.submit(_execute_job_in_background, job.job_id)

    def purge_job(self, job_id: str) -> bool:
        job = self.get_job(job_id)
        if not job:
            return False
        with self._lock:
            job.status = "PURGED"
            job.current_stage = "PURGED"
            job.result_payload = None
            if job.run_root.exists():
                shutil.rmtree(job.run_root, ignore_errors=True)
        self.persist_job(job)
        return True

    def cleanup_expired_runs(self, max_age_hours: Optional[float] = None) -> int:
        """Disk exhaustion guard: purges finished job artifacts & run folders older than max_age_hours."""
        if max_age_hours is None:
            try:
                max_age_hours = float(os.environ.get("DATAXRAY_RETENTION_HOURS", "168").strip())
            except ValueError:
                max_age_hours = 168.0
        cutoff = time.time() - (float(max_age_hours) * 3600.0)
        removed = 0
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT job_id, tenant_id, run_root FROM jobs WHERE created_at < ? AND status IN ('COMPLETED', 'FAILED')",
                (cutoff,),
            ).fetchall()
            for r in rows:
                p = Path(r["run_root"])
                if p.exists():
                    shutil.rmtree(p, ignore_errors=True)
                conn.execute("UPDATE jobs SET status = 'PURGED', result_json = NULL WHERE job_id = ?", (r["job_id"],))
                self._jobs.pop(r["job_id"], None)
                removed += 1

        # Also clean up expired synchronous upload/connector folders on disk (run_... / conn_...)
        for scan_glob in (
            (WORKSPACE_ROOT / "runs" / "tenants").glob("*/jobs/*"),
            (WORKSPACE_ROOT / "runs" / "uploads").glob("*"),
        ):
            for folder in scan_glob:
                try:
                    if folder.is_dir() and folder.stat().st_mtime < cutoff:
                        shutil.rmtree(folder, ignore_errors=True)
                        removed += 1
                except Exception:
                    pass
        self._last_cleanup_ts = time.time()
        return removed

    def maybe_cleanup_expired_runs(self, interval_sec: float = 600.0) -> int:
        """Runs disk retention cleanup at most once every interval_sec."""
        last_ts = getattr(self, "_last_cleanup_ts", 0.0)
        if (time.time() - last_ts) >= interval_sec:
            try:
                return self.cleanup_expired_runs()
            except Exception:
                return 0
        return 0


storage_backend = build_storage_backend(WORKSPACE_ROOT)
queue_backend = DistributedQueueBackend(max_local_workers=4)
rate_limiter = DistributedRateLimiter()
job_manager = JobManager(max_workers=4)
billing_manager = TenantBillingManager()
oauth_scheduler = OAuthVaultAndScheduleManager()


def _estimate_staged_max_rows(staging_raw: Path) -> int:
    """Fast row-count estimator across staged tabular files for per-run plan ceiling enforcement."""
    max_rows = 0
    for tp in staging_raw.rglob("*"):
        if not tp.is_file():
            continue
        ext_t = tp.suffix.lower()
        try:
            if ext_t == ".parquet":
                import pyarrow.parquet as pq
                n_rows = int(pq.ParquetFile(tp).metadata.num_rows)
            elif ext_t in (".csv", ".tsv", ".txt"):
                with open(tp, "rb") as fh:
                    n_lines = sum(buf.count(b"\n") for buf in iter(lambda: fh.read(1024 * 1024), b""))
                n_rows = max(0, n_lines - 1)
            elif ext_t == ".xlsx":
                try:
                    import openpyxl
                    wb = openpyxl.load_workbook(tp, read_only=True, data_only=True)
                    try:
                        n_rows = max(0, max((int(ws.max_row or 0) - 1 for ws in wb.worksheets), default=0))
                    finally:
                        wb.close()
                except Exception:
                    n_rows = len(pd.read_excel(tp, usecols=[0]))
            elif ext_t == ".xls":
                n_rows = len(pd.read_excel(tp, usecols=[0]))
            elif ext_t == ".pdf":
                try:
                    from .tally_pdf_ingestion import extract_table_from_pdf
                except ImportError:
                    from tally_pdf_ingestion import extract_table_from_pdf
                n_rows = len(extract_table_from_pdf(tp))
            else:
                continue
            if n_rows > max_rows:
                max_rows = n_rows
        except Exception:
            continue
    return max_rows


@app.get("/health", tags=["System"])
@app.get("/api/v1/health", tags=["System"])
def get_health() -> Dict[str, str]:
    """Health check endpoint for container orchestrators and load balancers."""
    return {
        "status": "healthy",
        "engine": "DataX-Ray Autonomous Engine",
        "version": "8.0.0"
    }


@app.get("/api/v1/categories", tags=["Business Categories"])
def list_business_categories() -> Dict[str, Any]:
    """Returns canonical 10-category (+ auto) taxonomy, sub-categories, and EN/HI Economics & Statistics packs."""
    try:
        from .business_category_registry import get_category_catalog_for_ui
    except ImportError:
        from business_category_registry import get_category_catalog_for_ui
    return {
        "status": "success",
        "categories": get_category_catalog_for_ui(),
    }


@app.get("/api/v1/system/cloud-status", tags=["System"])
def get_cloud_scale_status() -> Dict[str, Any]:
    """Reports active Phase C horizontal cloud scale topology, LLM RPM headroom, and sandbox posture with all secrets masked."""
    db_info = job_manager.db.get_backend_info()
    st_info = storage_backend.get_backend_info()
    q_info = queue_backend.get_backend_info()

    # LLM Free/Paid Key Pool RPM Headroom & Ask-AI Cache Telemetry
    key_names = ["GEMINI_API_KEY", "GEMINI_API_KEY_SECONDARY"] + [f"GEMINI_API_KEY_{i}" for i in range(2, 10)]
    active_keys = len({os.environ.get(k, "").strip() for k in key_names if os.environ.get(k, "").strip()})
    try:
        per_key_rpm = max(1, int(os.environ.get("GEMINI_MAX_RPM", "14").strip()))
    except ValueError:
        per_key_rpm = 14
    try:
        try:
            from .conversational_qa_engine import get_qa_cache_stats
        except ImportError:
            from conversational_qa_engine import get_qa_cache_stats
        qa_cache = get_qa_cache_stats()
    except Exception:
        qa_cache = {"entries": 0, "max_entries": 256}

    allow_ai = os.environ.get("DATAXRAY_ALLOW_AI_CODEGEN", "false").strip().lower() in ("1", "true", "yes")
    sandbox_mode = os.environ.get("DATAXRAY_SANDBOX_MODE", "").strip().lower()
    if not allow_ai:
        sandbox_posture = "disabled_deterministic_only"
    elif sandbox_mode == "container_isolated":
        sandbox_posture = "container_isolated"
    else:
        sandbox_posture = "local_dev_ast_only"

    return {
        "status": "ok",
        "database": db_info,
        "storage": st_info,
        "queue": q_info,
        "distributed_rate_limiter": "redis" if rate_limiter.is_redis else "local_memory",
        "llm_capacity": {
            "active_gemini_keys": active_keys,
            "per_key_rpm_limit": per_key_rpm,
            "total_rpm_capacity": active_keys * per_key_rpm,
            "ask_ai_cache": qa_cache,
        },
        "ai_codegen_sandbox_posture": sandbox_posture,
        "horizontal_cloud_scale_ready": bool(
            db_info.get("horizontal_multi_pod_ready")
            and st_info.get("horizontal_multi_pod_ready")
            and q_info.get("horizontal_multi_pod_ready")
        ),
    }


# =============================================================================
# PART 3: CERTIFIED BENCHMARK CATALOG & RUN OUTPUT RESOLVER
# (Domain endpoints live inside autonomous_engine/routers/*)
# =============================================================================
BENCHMARK_CATALOG: List[Dict[str, str]] = [
    {
        "id": "nexura_lifestyle_brand",
        "title": "Nexura 3-Year D2C Brand (₹ INR)",
        "sector": "Indian D2C & Logistics",
        "badge": "15,000 Orders · ₹25.51 L At Risk",
        "description": "See why Cash-on-Delivery orders fail during dispatch delays and how to recover ₹25.51 L in returns."
    },
    {
        "id": "supermarket_retail_operations",
        "title": "Supermarket POS & Margin Operations",
        "sector": "Retail & FMCG",
        "badge": "1,000 Invoices · $60.3K Drag",
        "description": "Audit checkout basket sizes, payment friction, and product-line satisfaction across 3 regional branches."
    },
    {
        "id": "hotel_booking_cancellation",
        "title": "Hotel Booking & Cancellation Ledger",
        "sector": "Hospitality & Travel",
        "badge": "119,390 Bookings · $4.64M Drag",
        "description": "Isolate lead-time cancellation cliffs, OTA channel leakage, and room-rate revenue exposure."
    },
    {
        "id": "airline_flight_delays_operations",
        "title": "US Airline Network Delay Audit",
        "sector": "Aviation & Logistics",
        "badge": "300,000 Flights · 18.9% Delay",
        "description": "Pinpoint departure clock tipping points, carrier propagation bottlenecks, and hub turnaround risks."
    },
    {
        "id": "credit_card_loan_default",
        "title": "Credit Card Delinquency & Default Risk",
        "sector": "BFSI & Lending",
        "badge": "30,000 Accounts · NT$1.1B Drag",
        "description": "Detect repayment status delinquency cascades, credit limit exposure, and early collections queues."
    },
    {
        "id": "california_housing_real_estate",
        "title": "California Spatial Property Valuation",
        "sector": "Real Estate & Spatial",
        "badge": "20,640 Tracts · Geo-Spatial",
        "description": "Evaluate median income valuation corridors, coastal proximity premiums, and structural age breakpoints."
    },
]


def _resolve_staging_out_for_run(run_id: str) -> Tuple[Path, str]:
    """Resolves the output directory and tenant_id for a benchmark, job, or upload run_id."""
    if not re.match(r'^[A-Za-z0-9_-]{3,80}$', run_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid run_id format.")

    resolved_id = BENCHMARK_ID_ALIASES.get(run_id, run_id)
    cand_upload = WORKSPACE_ROOT / "runs" / "uploads" / resolved_id / "output"
    if (cand_upload / "semantic_metrics_manifest.json").exists():
        return cand_upload, "founder_workspace"

    tenant_matches = list((WORKSPACE_ROOT / "runs" / "tenants").glob(f"*/jobs/{resolved_id}/output"))
    if not tenant_matches:
        tenant_matches = list((WORKSPACE_ROOT / "runs" / "tenants").glob(f"*/runs/{resolved_id}/output"))
    if tenant_matches and (tenant_matches[0] / "semantic_metrics_manifest.json").exists():
        t_name = tenant_matches[0].parents[2].name
        return tenant_matches[0], t_name

    cand_bench = WORKSPACE_ROOT / "kaggle_benchmarks" / resolved_id / "output"
    if (cand_bench / "semantic_metrics_manifest.json").exists():
        return cand_bench, resolved_id

    cand_showcase = WORKSPACE_ROOT / "enterprise_showcase_data" / resolved_id / "output"
    if (cand_showcase / "semantic_metrics_manifest.json").exists():
        return cand_showcase, resolved_id

    cand_user_ds = WORKSPACE_ROOT / "user_test_datasets" / resolved_id / "output"
    if (cand_user_ds / "semantic_metrics_manifest.json").exists():
        return cand_user_ds, resolved_id

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Audited output for '{run_id}' not found.")


# =============================================================================
# PART 4C: STAGE 8 — PREDICTIVE DECISION INTELLIGENCE & ML SIMULATOR
# =============================================================================
_PREDICT_CACHE_LOCK = threading.Lock()
_PREDICT_ENGINE_CACHE: "OrderedDict[Tuple[str, float], Any]" = OrderedDict()
_PREDICT_CACHE_MAX = 12


def _get_cached_decision_engine(staging_out: Path) -> Any:
    fact_p = staging_out / "bi_ready_fact.parquet"
    if not fact_p.exists():
        pqs = list(staging_out.glob("*.parquet"))
        if not pqs:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Parquet fact table found for prediction.")
        fact_p = pqs[0]
    mtime = float(fact_p.stat().st_mtime)
    ckey = (str(staging_out.resolve()), mtime)
    with _PREDICT_CACHE_LOCK:
        cached = _PREDICT_ENGINE_CACHE.get(ckey)
        if cached is not None:
            _PREDICT_ENGINE_CACHE.move_to_end(ckey)
            return cached

    try:
        from .decision_prediction_engine import PredictiveDecisionEngine
    except ImportError:
        from decision_prediction_engine import PredictiveDecisionEngine

    eng = PredictiveDecisionEngine(str(staging_out))
    with _PREDICT_CACHE_LOCK:
        _PREDICT_ENGINE_CACHE[ckey] = eng
        _PREDICT_ENGINE_CACHE.move_to_end(ckey)
        while len(_PREDICT_ENGINE_CACHE) > _PREDICT_CACHE_MAX:
            _PREDICT_ENGINE_CACHE.popitem(last=False)
    return eng


# =============================================================================
# PART 4C–4.95: MODULAR FASTAPI ROUTERS (ALL DOMAIN ROUTERS MOUNTED CLEANLY)
# =============================================================================
try:
    from .routers import (
        build_predict_router,
        build_i18n_router,
        build_boardroom_router,
        build_system_router,
        build_auth_router,
        build_billing_router,
        build_jobs_router,
        build_connectors_router,
        build_reports_router,
        build_usage_admin_router,
    )
    from .routers.auth_router import (
        AuthRegisterRequest,
        AuthLoginRequest,
        TeamInviteRequest,
        TeamAcceptInviteRequest,
        TeamRoleUpdateRequest,
    )
    from .routers.billing_router import BillingCheckoutRequest
    from .routers.reports_router import (
        AskRequest,
        WorklistActionRequest,
        DigestDispatchRequest,
        AlertDispatchRequest,
    )
    from .routers.connectors_router import (
        ConnectorIngestRequest,
        RealLiveConnectorRequest,
        AutoScheduleAlertRequest,
        DigestScheduleCreateRequest,
        OAuthStartRequest,
        OAuthManualConnectRequest,
        OAuthVaultSyncRequest,
    )
except ImportError:
    from routers import (
        build_predict_router,
        build_i18n_router,
        build_boardroom_router,
        build_system_router,
        build_auth_router,
        build_billing_router,
        build_jobs_router,
        build_connectors_router,
        build_reports_router,
        build_usage_admin_router,
    )
    from routers.auth_router import (
        AuthRegisterRequest,
        AuthLoginRequest,
        TeamInviteRequest,
        TeamAcceptInviteRequest,
        TeamRoleUpdateRequest,
    )
    from routers.billing_router import BillingCheckoutRequest
    from routers.reports_router import (
        AskRequest,
        WorklistActionRequest,
        DigestDispatchRequest,
        AlertDispatchRequest,
    )
    from routers.connectors_router import (
        ConnectorIngestRequest,
        RealLiveConnectorRequest,
        AutoScheduleAlertRequest,
        DigestScheduleCreateRequest,
        OAuthStartRequest,
        OAuthManualConnectRequest,
        OAuthVaultSyncRequest,
    )

app.include_router(
    build_auth_router(
        get_auth_manager=lambda: auth_manager,
        require_role=_require_role,
    )
)
app.include_router(
    build_billing_router(
        get_billing_manager=lambda: billing_manager,
        require_role=_require_role,
    )
)
app.include_router(
    build_jobs_router(
        workspace_root=WORKSPACE_ROOT,
        allowed_extensions=ALLOWED_EXTENSIONS,
        max_upload_bytes=MAX_UPLOAD_BYTES,
        max_preview_uncompressed_bytes=MAX_PREVIEW_UNCOMPRESSED_BYTES,
        chunk_size=CHUNK_SIZE,
        job_record_cls=JobRecord,
        get_job_manager=lambda: job_manager,
        get_billing_manager=lambda: billing_manager,
        get_storage_backend=lambda: storage_backend,
        get_action_ledger=lambda: action_ledger,
        get_run_master_pipeline=lambda: run_master_pipeline,
        resolve_safe_pipeline_mode=_resolve_safe_pipeline_mode,
        enforce_tenant_access=_enforce_tenant_access,
        require_role=_require_role,
        estimate_staged_max_rows=_estimate_staged_max_rows,
        build_run_result_payload=_build_run_result_payload,
    )
)
app.include_router(
    build_connectors_router(
        workspace_root=WORKSPACE_ROOT,
        get_oauth_scheduler=lambda: oauth_scheduler,
        get_billing_manager=lambda: billing_manager,
        get_job_manager=lambda: job_manager,
        get_run_master_pipeline=lambda: run_master_pipeline,
        enforce_tenant_access=_enforce_tenant_access,
        require_role=_require_role,
        resolve_staging_out=_resolve_staging_out_for_run,
        build_run_result_payload=_build_run_result_payload,
    )
)
app.include_router(
    build_reports_router(
        workspace_root=WORKSPACE_ROOT,
        allowed_artifacts=ALLOWED_ARTIFACTS,
        benchmark_catalog=BENCHMARK_CATALOG,
        benchmark_id_aliases=BENCHMARK_ID_ALIASES,
        get_billing_manager=lambda: billing_manager,
        get_action_ledger=lambda: action_ledger,
        enforce_tenant_access=_enforce_tenant_access,
        require_role=_require_role,
        extract_tenant_from_output_dir=_extract_tenant_from_output_dir,
        resolve_staging_out=_resolve_staging_out_for_run,
        build_run_result_payload=_build_run_result_payload,
    )
)
app.include_router(
    build_predict_router(
        resolve_staging_out=_resolve_staging_out_for_run,
        enforce_tenant_access=_enforce_tenant_access,
        require_role=_require_role,
        sanitize_tenant_id=sanitize_tenant_id,
        get_cached_decision_engine=_get_cached_decision_engine,
        decision_outcome_tracker=decision_outcome_tracker,
    )
)
app.include_router(
    build_i18n_router(
        workspace_root=WORKSPACE_ROOT,
        resolve_staging_out=_resolve_staging_out_for_run,
        enforce_tenant_access=_enforce_tenant_access,
        extract_executive_pulse=_extract_executive_pulse,
    )
)
app.include_router(
    build_boardroom_router(
        resolve_staging_out=_resolve_staging_out_for_run,
        enforce_tenant_access=_enforce_tenant_access,
        get_cached_decision_engine=_get_cached_decision_engine,
    )
)
app.include_router(
    build_system_router(
        workspace_root=WORKSPACE_ROOT,
        require_role=_require_role,
    )
)
app.include_router(
    build_usage_admin_router(
        get_usage_ledger=lambda: usage_ledger,
    )
)
try:
    from .routers.v8_features_router import build_v8_features_router
except ImportError:
    from routers.v8_features_router import build_v8_features_router
app.include_router(build_v8_features_router(resolve_staging_out=_resolve_staging_out_for_run, enforce_tenant_access=_enforce_tenant_access, build_executive_pulse=_extract_executive_pulse))


# =============================================================================
# PART 5: PRODUCTION SAAS WEB PORTAL
# =============================================================================
@app.get("/", tags=["Frontend"])
@app.get("/app", tags=["Frontend"])
def serve_web_client() -> HTMLResponse:
    """Renders the consumer-grade SaaS web portal for business founders and CFOs."""
    if not WEB_CLIENT_PATH.exists():
        return HTMLResponse(
            "<html><body style='font-family:sans-serif;padding:40px;background:#0b0f19;color:#e2e8f0;'>"
            "<h2>DataX-Ray Autonomous Engine API</h2>"
            "<p>API server is active on port 8000. Interactive docs available at <a style='color:#38bdf8;' href='/docs'>/docs</a>.</p>"
            "</body></html>",
            status_code=200
        )
    return HTMLResponse(
        content=WEB_CLIENT_PATH.read_text(encoding="utf-8"),
        media_type="text/html"
    )


