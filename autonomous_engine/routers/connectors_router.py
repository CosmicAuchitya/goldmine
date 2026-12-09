"""Isolated FastAPI Router for Live Data Connectors, Scheduled Alerts & 1-Click OAuth 2.0 Vault."""
import asyncio
import re
import secrets
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, Optional
from fastapi import APIRouter, HTTPException, Query, Request, status
from pydantic import BaseModel, Field

from . import import_engine_module
from .reports_router import AlertDispatchRequest, compute_ranked_leaks_feed, execute_ranked_leak_alert


class ConnectorIngestRequest(BaseModel):
    connector_id: Optional[str] = Field(None, description="Preset ERP/Cloud connector ID (e.g. shopify_orders_live, tally_prime_ledger_in)")
    source_url: Optional[str] = Field(None, description="Google Sheets share URL or direct HTTPS CSV/JSON URL")
    data_url: Optional[str] = Field(None, description="Alias for source_url")
    tenant_id: str = Field("founder_workspace", description="Workspace / tenant identifier")
    region_profile: str = Field("IN", description="Currency & numbering profile: US, IN, EU, GB")
    target_override: Optional[str] = Field(None, description="Optional target outcome column override")
    cost_override: Optional[str] = Field(None, description="Optional financial exposure column override")


class RealLiveConnectorRequest(BaseModel):
    provider: str = Field(..., description="shopify | stripe | razorpay | woocommerce | zoho_books | tally_xml")
    credentials: Dict[str, Any] = Field(..., description="Runtime read-only API credentials or Tally XML (never persisted to disk)")
    tenant_id: str = Field("founder_workspace")
    region_profile: str = Field("IN")
    limit: int = Field(1000, ge=10, le=50000)


class AutoScheduleAlertRequest(BaseModel):
    run_id: Optional[str] = Field(None, description="Active Run ID to monitor and alert on (omit to sweep all due saved schedules)")
    channel: str = Field("whatsapp", description="whatsapp | email | webhook")
    recipient: Optional[str] = Field(None, description="Email or WhatsApp number")
    webhook_url: Optional[str] = Field(None, description="Webhook URL")
    lang: str = Field("hi", description="hi | en")


class DigestScheduleCreateRequest(BaseModel):
    name: str = Field("Monday Morning Executive Digest", min_length=2, max_length=100)
    source_type: str = Field("run_id", description="run_id | oauth_connection")
    source_ref: str = Field(..., min_length=1, max_length=120, description="Run/Benchmark ID or connected OAuth provider ID")
    frequency: str = Field("weekly_monday", description="daily | weekly_monday | weekly_friday")
    hour_utc: int = Field(8, ge=0, le=23)
    channel: str = Field("email", description="email | whatsapp | webhook")
    recipient: Optional[str] = Field(None, max_length=180)
    webhook_url: Optional[str] = Field(None, max_length=500)
    lang: str = Field("en", description="en | hi")
    region_profile: str = Field("US", description="US | IN | EU | GB")
    run_immediately_due: bool = Field(False, description="Mark immediately due for next cron sweep (testing/instant run)")


class OAuthStartRequest(BaseModel):
    redirect_uri: Optional[str] = Field(None, max_length=500, description="OAuth callback URL (auto-derived if omitted)")
    shop_domain: Optional[str] = Field(None, max_length=160, description="Shopify store domain (e.g. my-store.myshopify.com)")
    organization_id: Optional[str] = Field(None, max_length=120, description="Zoho Books organization ID")
    zoho_region: str = Field("in", description="Zoho DC region: in | com | eu | au")


class OAuthManualConnectRequest(BaseModel):
    credentials: Dict[str, Any] = Field(..., description="Read-only API token credentials (encrypted at rest via AES-256-GCM)")
    account_label: Optional[str] = Field(None, max_length=120)


class OAuthVaultSyncRequest(BaseModel):
    region_profile: str = Field("US", description="US | IN | EU | GB")
    limit: int = Field(1000, ge=10, le=50000)


def build_connectors_router(
    *,
    workspace_root: Path,
    get_oauth_scheduler: Callable[[], Any],
    get_billing_manager: Callable[[], Any],
    get_job_manager: Callable[[], Any],
    get_run_master_pipeline: Callable[[], Any],
    enforce_tenant_access: Callable,
    require_role: Callable,
    resolve_staging_out: Callable,
    build_run_result_payload: Callable,
) -> APIRouter:
    router = APIRouter()
    sanitize_tenant_id = import_engine_module("tenant_auth").sanitize_tenant_id
    lc_mod = import_engine_module("live_connectors")
    run_strict_production_audit = import_engine_module("anti_hallucination_guard").run_strict_production_audit

    def _execute_oauth_vault_sync(
        tenant_id: str,
        provider: str,
        region_profile: str = "US",
        limit: int = 1000,
        is_admin: bool = False,
    ) -> Dict[str, Any]:
        """Decrypts tenant's encrypted OAuth token strictly in-memory, pulls fresh data, runs 7-stage pipeline."""
        safe_tenant = sanitize_tenant_id(tenant_id)
        bm = get_billing_manager()
        osched = get_oauth_scheduler()
        ok_feat, feat_reason, _ = bm.check_feature_access(safe_tenant, "live_connectors", is_admin=is_admin)
        if not ok_feat:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=feat_reason)
        allowed_q, q_reason, _ = bm.check_run_quota(safe_tenant, is_admin=is_admin)
        if not allowed_q:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=q_reason)

        creds = osched.get_decrypted_credentials(safe_tenant, provider)
        if not creds:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No active encrypted connection found for provider '{provider}' in workspace '{safe_tenant}'.",
            )

        run_id = f"oauth_{re.sub(r'[^a-z0-9_]', '_', provider.lower())}_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        staging_root = workspace_root / "runs" / "tenants" / safe_tenant / "runs" / run_id
        raw_dir = staging_root / "raw_data"
        out_dir = staging_root / "output"
        cache_dir = staging_root / "cache"

        t0 = time.time()
        try:
            meta = lc_mod.stage_real_live_provider_to_directory(raw_dir, provider, creds, limit=limit)
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"OAuth provider live sync failed: {exc}")

        ok = get_run_master_pipeline()(
            data_dir=str(raw_dir),
            output_dir=str(out_dir),
            cache_dir=str(cache_dir),
            mode="templated",
            region_profile=region_profile, run_id=run_id,
        )
        if not ok:
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Pipeline failed on OAuth synced records.")

        bp_path = out_dir / "execution_blueprint.json"
        audit_res = run_strict_production_audit(str(out_dir), str(bp_path), expected_run_id=run_id)
        if audit_res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
            violations = audit_res.get("physics_invariant_violations", [])
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={"message": "Anti-Hallucination Audit Gate Failed", "violations": violations},
            )

        osched.mark_connection_synced(safe_tenant, provider)
        payload = build_run_result_payload(
            run_id=run_id,
            tenant_id=safe_tenant,
            staging_out=out_dir,
            elapsed_sec=round(time.time() - t0, 2),
            audit_conf=audit_res.get("grounding_confidence", "100.0% VERIFIED TRUTH"),
            reconcile_ledger=True,
        )
        rows_cnt = int(((payload.get("manifest") or {}).get("governance") or {}).get("audited_fact_records") or 0)
        bm.record_run_usage(safe_tenant, rows_audited=rows_cnt)
        payload["live_connector_meta"] = meta
        return payload

    @router.get("/api/v1/connectors", tags=["Live Data Connectors"])
    def list_live_connectors() -> Dict[str, Any]:
        """Lists 1-Click Cloud/ERP Connectors (Shopify, Tally Prime, Razorpay, Stripe) & Google Sheets sync support."""
        return {
            "status": "success",
            "connectors": lc_mod.CONNECTOR_CATALOG,
            "supports_google_sheets_url": True,
            "supports_direct_csv_json_url": True
        }

    @router.post("/api/v1/connectors/ingest", tags=["Live Data Connectors"])
    async def ingest_from_live_connector(req: ConnectorIngestRequest, request: Request) -> Dict[str, Any]:
        """
        Zero-Upload Live Connector Ingestion (non-blocking threadpool execution):
        Pulls data from a 1-click ERP preset or Google Sheets / HTTPS CSV URL (DNS + redirect SSRF hardened),
        executes the deterministic 7-stage pipeline, and returns the audited Executive Pulse.
        """
        require_role(request, "analyst")
        t0 = time.time()
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        if auth_tenant and not is_admin:
            safe_tenant = sanitize_tenant_id(auth_tenant)
        else:
            safe_tenant = re.sub(r'[^A-Za-z0-9_-]', '_', str(req.tenant_id).strip()) or "founder_workspace"

        bm = get_billing_manager()
        jm = get_job_manager()
        ok_feat, feat_reason, _ = bm.check_feature_access(safe_tenant, "live_connectors", is_admin=is_admin)
        if not ok_feat:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=feat_reason)
        allowed_q, q_reason, _ = bm.check_run_quota(safe_tenant, is_admin=is_admin)
        if not allowed_q:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=q_reason)

        jm.maybe_cleanup_expired_runs()
        label = req.connector_id or "url_sync"
        run_id = f"conn_{re.sub(r'[^A-Za-z0-9_-]', '', label)[:20]}_{secrets.token_hex(8)}"
        run_root = workspace_root / "runs" / "tenants" / safe_tenant / "jobs" / run_id
        staging_raw = run_root / "raw_data"
        staging_out = run_root / "output"
        staging_cache = run_root / "cache"

        staging_raw.mkdir(parents=True, exist_ok=True)
        staging_out.mkdir(parents=True, exist_ok=True)
        staging_cache.mkdir(parents=True, exist_ok=True)

        try:
            eff_url = req.source_url or req.data_url
            saved_file, default_reg = await asyncio.to_thread(
                lc_mod.stage_connector_or_url_to_directory,
                staging_raw_dir=staging_raw,
                connector_id=req.connector_id,
                source_url=eff_url
            )
            eff_region = req.region_profile or default_reg
            success = await asyncio.to_thread(
                get_run_master_pipeline(),
                data_dir=str(staging_raw),
                output_dir=str(staging_out),
                cache_dir=str(staging_cache),
                mode="templated",
                target_override=req.target_override,
                cost_override=req.cost_override,
                region_profile=eff_region, run_id=run_id,
            )
            if not success:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Connector pipeline execution failed."
                )

            bp_path = staging_out / "execution_blueprint.json"
            audit_res = await asyncio.to_thread(run_strict_production_audit, str(staging_out), str(bp_path), expected_run_id=run_id)
            if audit_res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
                violations = audit_res.get("physics_invariant_violations", [])
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "message": "Anti-Hallucination Audit Gate Failed",
                        "violations": violations,
                    },
                )
            payload = await asyncio.to_thread(
                build_run_result_payload,
                run_id=run_id,
                tenant_id=safe_tenant,
                staging_out=staging_out,
                elapsed_sec=round(time.time() - t0, 2),
                audit_conf=audit_res.get("grounding_confidence", "100.0% VERIFIED TRUTH"),
                reconcile_ledger=True
            )
            conn_obj = next((c for c in lc_mod.CONNECTOR_CATALOG if c["id"] == req.connector_id), None)
            payload["connector_source"] = req.connector_id or eff_url
            payload["connector_meta"] = {
                "connector_id": req.connector_id or "url_sync",
                "connector_title": conn_obj["name"] if conn_obj else "Live URL Sync",
                "source": req.connector_id or eff_url
            }
            rows_cnt = int(((payload.get("manifest") or {}).get("governance") or {}).get("audited_fact_records") or 0)
            bm.record_run_usage(safe_tenant, rows_audited=rows_cnt)
            return payload
        except ValueError as ve:
            shutil.rmtree(run_root, ignore_errors=True)
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
        except HTTPException:
            raise
        except Exception as exc:
            shutil.rmtree(run_root, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Live connector ingestion error: {exc}"
            )

    @router.get("/api/v1/connectors/live-providers", tags=["Real Live API Connectors"])
    def list_supported_live_providers() -> Dict[str, Any]:
        """Lists all supported live read-only ERP, accounting, e-commerce, and payment gateway connectors."""
        return {
            "status": "success",
            "providers": [
                {"id": "shopify", "name": "Shopify Admin REST API", "required_fields": ["shop_domain", "access_token"]},
                {"id": "quickbooks", "name": "QuickBooks Online REST API v3", "required_fields": ["realm_id", "access_token"]},
                {"id": "woocommerce", "name": "WooCommerce REST API v3", "required_fields": ["store_url", "consumer_key", "consumer_secret"]},
                {"id": "razorpay", "name": "Razorpay Payments REST API", "required_fields": ["key_id", "key_secret"]},
                {"id": "stripe", "name": "Stripe Charges REST API", "required_fields": ["api_key"]},
                {"id": "zoho_books", "name": "Zoho Books Invoices REST API", "required_fields": ["access_token", "organization_id"]},
                {"id": "tally_xml", "name": "Tally Prime / ERP 9 DayBook XML", "required_fields": ["xml_content"]},
            ],
        }

    @router.get("/api/v1/schedules", tags=["Automated Scheduled Alerting"])
    def list_digest_schedules(request: Request, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Lists all saved recurring Morning Digest schedules for the authenticated tenant."""
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        eff_tid = sanitize_tenant_id(auth_tenant) if (auth_tenant and not is_admin) else sanitize_tenant_id(tenant_id or auth_tenant or "default_tenant")
        return {
            "status": "success",
            "tenant_id": eff_tid,
            "schedules": get_oauth_scheduler().list_tenant_schedules(eff_tid),
        }

    @router.post("/api/v1/schedules", status_code=status.HTTP_201_CREATED, tags=["Automated Scheduled Alerting"])
    def create_digest_schedule(req: DigestScheduleCreateRequest, request: Request) -> Dict[str, Any]:
        """Creates a recurring Daily or Weekly Morning Digest schedule for the authenticated workspace."""
        require_role(request, "analyst")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        auth_user = getattr(request.state, "auth_user", None) or {}
        is_admin = bool(getattr(request.state, "is_admin", False))
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        ok_feat, feat_reason, _ = get_billing_manager().check_feature_access(eff_tid, "scheduled_digests", is_admin=is_admin)
        if not ok_feat:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=feat_reason)
        try:
            sched = get_oauth_scheduler().create_digest_schedule(
                tenant_id=eff_tid,
                name=req.name,
                source_type=req.source_type,
                source_ref=req.source_ref,
                frequency=req.frequency,
                hour_utc=req.hour_utc,
                channel=req.channel,
                recipient=req.recipient,
                webhook_url=req.webhook_url,
                lang=req.lang,
                region_profile=req.region_profile,
                created_by=str(auth_user.get("email") or "owner"),
                run_immediately_due=req.run_immediately_due,
            )
            return {"status": "created", "schedule": sched}
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.delete("/api/v1/schedules/{schedule_id}", tags=["Automated Scheduled Alerting"])
    def delete_digest_schedule(schedule_id: str, request: Request) -> Dict[str, Any]:
        """Deletes a recurring Morning Digest schedule owned by the authenticated tenant."""
        require_role(request, "analyst")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        deleted = get_oauth_scheduler().delete_schedule(eff_tid, schedule_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Schedule '{schedule_id}' not found.")
        return {"status": "deleted", "schedule_id": schedule_id}

    @router.post("/api/v1/schedules/run-due", tags=["Automated Scheduled Alerting"])
    def trigger_scheduled_anomaly_alert(
        request: Request,
        req: Optional[AutoScheduleAlertRequest] = None,
    ) -> Dict[str, Any]:
        """
        Automated Scheduled Anomaly Scanner & Dispatcher:
        - If `run_id` is supplied: evaluates that specific run's Autonomous Exception Brain
          and dispatches bilingual alert when `abnormal_count > 0`.
        - If omitted (cron sweep mode): sweeps all due saved schedules in `digest_schedules`,
          runs live OAuth sync when `source_type == 'oauth_connection'`, and dispatches alerts.
        """
        require_role(request, "analyst")
        if req is not None and req.run_id:
            ranked = compute_ranked_leaks_feed(
                req.run_id,
                request,
                resolve_staging_out=resolve_staging_out,
                enforce_tenant_access=enforce_tenant_access,
            )
            abn_cnt = int((ranked.get("summary") or {}).get("abnormal_count", 0))
            if abn_cnt == 0:
                return {
                    "status": "healthy_no_alert_needed",
                    "run_id": req.run_id,
                    "abnormal_count": 0,
                    "message": "0 abnormal deviations detected — alert suppressed automatically.",
                }
            alert_req = AlertDispatchRequest(
                channel=req.channel,
                recipient=req.recipient,
                webhook_url=req.webhook_url,
                lang=req.lang,
            )
            dispatch_res = execute_ranked_leak_alert(
                req.run_id,
                alert_req,
                request,
                resolve_staging_out=resolve_staging_out,
                enforce_tenant_access=enforce_tenant_access,
                require_role=require_role,
            )
            return {
                "status": "alert_triggered",
                "run_id": req.run_id,
                "abnormal_count": abn_cnt,
                "dispatch_result": dispatch_res,
            }

        is_admin = bool(getattr(request.state, "is_admin", False))
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        scope_tenant = None if is_admin else (sanitize_tenant_id(auth_tenant) if auth_tenant else None)
        osched = get_oauth_scheduler()
        due_list = osched.list_due_schedules(tenant_id=scope_tenant)
        results = []
        for sched in due_list:
            sid = sched["schedule_id"]
            try:
                target_run_id = sched["source_ref"]
                if sched["source_type"] == "oauth_connection":
                    sync_res = _execute_oauth_vault_sync(
                        tenant_id=sched["tenant_id"],
                        provider=sched["source_ref"],
                        region_profile=sched.get("region_profile") or "US",
                        limit=1000,
                        is_admin=True,
                    )
                    target_run_id = sync_res["run_id"]
                ranked = compute_ranked_leaks_feed(
                    target_run_id,
                    request,
                    resolve_staging_out=resolve_staging_out,
                    enforce_tenant_access=enforce_tenant_access,
                )
                abn_cnt = int((ranked.get("summary") or {}).get("abnormal_count", 0))
                if abn_cnt == 0:
                    osched.mark_schedule_executed(sid, "healthy_0_abnormal")
                    results.append({"schedule_id": sid, "status": "healthy_no_alert_needed", "run_id": target_run_id, "abnormal_count": 0})
                else:
                    a_req = AlertDispatchRequest(
                        channel=sched["channel"],
                        recipient=sched.get("recipient"),
                        webhook_url=sched.get("webhook_url"),
                        lang=sched.get("lang") or "en",
                    )
                    d_res = execute_ranked_leak_alert(
                        target_run_id,
                        a_req,
                        request,
                        resolve_staging_out=resolve_staging_out,
                        enforce_tenant_access=enforce_tenant_access,
                        require_role=require_role,
                    )
                    osched.mark_schedule_executed(sid, f"dispatched:{d_res.get('status', 'ok')}")
                    results.append({
                        "schedule_id": sid,
                        "status": "alert_triggered",
                        "run_id": target_run_id,
                        "abnormal_count": abn_cnt,
                        "dispatch_result": d_res,
                    })
            except Exception as exc:
                osched.mark_schedule_executed(sid, f"error:{str(exc)[:120]}")
                results.append({"schedule_id": sid, "status": "error", "error": str(exc)})
        return {
            "status": "cron_sweep_completed",
            "due_count": len(due_list),
            "processed_count": len(results),
            "results": results,
        }

    @router.post("/api/v1/connectors/live-sync", tags=["Real Live API Connectors"])
    def sync_real_live_provider(req: RealLiveConnectorRequest, request: Request) -> Dict[str, Any]:
        """
        Real read-only API ingestion from Shopify Admin REST API, QuickBooks Online,
        Stripe Charges API, WooCommerce, Zoho Books, or Razorpay Payments API.
        """
        require_role(request, "analyst")
        enforce_tenant_access(request, req.tenant_id, allow_public_benchmark=False)
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        safe_tenant = sanitize_tenant_id(auth_tenant) if (auth_tenant and not is_admin) else sanitize_tenant_id(req.tenant_id)

        bm = get_billing_manager()
        ok_feat, feat_reason, _ = bm.check_feature_access(safe_tenant, "live_connectors", is_admin=is_admin)
        if not ok_feat:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=feat_reason)
        allowed_q, q_reason, _ = bm.check_run_quota(safe_tenant, is_admin=is_admin)
        if not allowed_q:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=q_reason)

        run_id = f"live_{req.provider.lower()}_{int(time.time())}_{uuid.uuid4().hex[:6]}"
        staging_root = workspace_root / "runs" / "tenants" / safe_tenant / "runs" / run_id
        raw_dir = staging_root / "raw_data"
        out_dir = staging_root / "output"
        cache_dir = staging_root / "cache"

        t0 = time.time()
        try:
            meta = lc_mod.stage_real_live_provider_to_directory(raw_dir, req.provider, req.credentials, limit=req.limit)
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
        except Exception as e:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Live API fetch failed: {e}")

        ok = get_run_master_pipeline()(
            data_dir=str(raw_dir),
            output_dir=str(out_dir),
            cache_dir=str(cache_dir),
            mode="templated",
            region_profile=req.region_profile, run_id=run_id,
        )
        if not ok:
            shutil.rmtree(staging_root, ignore_errors=True)
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Pipeline execution failed on live fetched data.")

        bp_path = out_dir / "execution_blueprint.json"
        audit_res = run_strict_production_audit(str(out_dir), str(bp_path), expected_run_id=run_id)
        if audit_res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
            violations = audit_res.get("physics_invariant_violations", [])
            shutil.rmtree(staging_root, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "message": "Anti-Hallucination Audit Gate Failed",
                    "violations": violations,
                },
            )

        payload = build_run_result_payload(
            run_id=run_id,
            tenant_id=safe_tenant,
            staging_out=out_dir,
            elapsed_sec=round(time.time() - t0, 2),
            audit_conf=audit_res.get("grounding_confidence", "100.0% VERIFIED TRUTH"),
            reconcile_ledger=True,
        )
        rows_cnt = int(((payload.get("manifest") or {}).get("governance") or {}).get("audited_fact_records") or 0)
        bm.record_run_usage(safe_tenant, rows_audited=rows_cnt)
        payload["live_connector_meta"] = meta
        return payload

    @router.get("/api/v1/oauth/providers", tags=["1-Click OAuth Connectors"])
    def list_oauth_connector_providers() -> Dict[str, Any]:
        """Lists supported 1-Click OAuth 2.0 providers (Shopify, QuickBooks, Stripe Connect, Zoho Books) and config state."""
        return {
            "status": "success",
            "providers": get_oauth_scheduler().list_oauth_providers(),
        }

    @router.get("/api/v1/oauth/connections", tags=["1-Click OAuth Connectors"])
    def list_tenant_oauth_connections(request: Request, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        """Returns connected OAuth accounts for the authenticated workspace (secrets stay encrypted; never returned)."""
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        eff_tid = sanitize_tenant_id(auth_tenant) if (auth_tenant and not is_admin) else sanitize_tenant_id(tenant_id or auth_tenant or "default_tenant")
        return {
            "status": "success",
            "tenant_id": eff_tid,
            "connections": get_oauth_scheduler().list_tenant_connections(eff_tid),
        }

    @router.post("/api/v1/oauth/{provider}/start", tags=["1-Click OAuth Connectors"])
    def start_oauth_connection(provider: str, req: OAuthStartRequest, request: Request) -> Dict[str, Any]:
        """Owner-only: creates a single-use CSRF state token and returns the provider OAuth 2.0 authorization URL."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        default_cb = f"{str(request.base_url).rstrip('/')}/api/v1/oauth/{provider.lower()}/callback"
        extras: Dict[str, Any] = {
            "shop_domain": req.shop_domain,
            "organization_id": req.organization_id,
            "zoho_region": req.zoho_region,
        }
        try:
            return get_oauth_scheduler().start_oauth_flow(
                tenant_id=eff_tid,
                provider=provider,
                redirect_uri=req.redirect_uri or default_cb,
                extra_params=extras,
            )
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.get("/api/v1/oauth/{provider}/callback", tags=["1-Click OAuth Connectors"])
    def complete_oauth_callback_route(
        provider: str,
        state: str = Query(..., description="Single-use CSRF state token"),
        code: str = Query(..., description="OAuth authorization code"),
        realmId: Optional[str] = Query(None, description="QuickBooks Online Company Realm ID"),
        shop: Optional[str] = Query(None, description="Shopify shop domain"),
    ) -> Dict[str, Any]:
        """Public OAuth 2.0 callback authenticated via single-use CSRF state; encrypts exchanged tokens in tenant vault."""
        try:
            return get_oauth_scheduler().complete_oauth_callback(
                provider=provider,
                state=state,
                code=code,
                callback_params={"realmId": realmId, "shop_domain": shop},
            )
        except PermissionError as pe:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(pe))
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
        except Exception as exc:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"OAuth token exchange failed: {exc}")

    @router.post("/api/v1/oauth/{provider}/connect-manual", tags=["1-Click OAuth Connectors"])
    def save_manual_encrypted_connection(provider: str, req: OAuthManualConnectRequest, request: Request) -> Dict[str, Any]:
        """Owner-only: stores read-only API credentials encrypted at rest in the tenant's AES-256-GCM vault."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        auth_user = getattr(request.state, "auth_user", None) or {}
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        try:
            return get_oauth_scheduler().save_encrypted_connection(
                tenant_id=eff_tid,
                provider=provider,
                credentials=req.credentials,
                account_label=req.account_label,
                connected_by=str(auth_user.get("email") or "owner"),
            )
        except ValueError as ve:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))

    @router.post("/api/v1/oauth/{provider}/sync", tags=["1-Click OAuth Connectors"])
    def sync_connected_oauth_provider(provider: str, req: OAuthVaultSyncRequest, request: Request) -> Dict[str, Any]:
        """Analyst+: runs a zero-upload live sync using the tenant's encrypted OAuth vault credentials."""
        require_role(request, "analyst")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        return _execute_oauth_vault_sync(
            tenant_id=eff_tid,
            provider=provider,
            region_profile=req.region_profile,
            limit=req.limit,
            is_admin=is_admin,
        )

    @router.delete("/api/v1/oauth/{provider}/disconnect", tags=["1-Click OAuth Connectors"])
    def disconnect_oauth_provider(provider: str, request: Request) -> Dict[str, Any]:
        """Owner-only: revokes and permanently deletes the encrypted OAuth token from the tenant vault."""
        require_role(request, "owner")
        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        eff_tid = sanitize_tenant_id(auth_tenant or "default_tenant")
        removed = get_oauth_scheduler().disconnect_provider(eff_tid, provider)
        if not removed:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Provider '{provider}' is not connected.")
        return {"status": "disconnected", "tenant_id": eff_tid, "provider": provider}

    return router
