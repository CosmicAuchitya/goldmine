"""Isolated FastAPI Router for Job Queue, SSE Events, File Upload Analysis & Intent Previews."""
import asyncio
import json
import re
import secrets
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
import numpy as np
import pandas as pd
from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import StreamingResponse

from . import import_engine_module


def build_jobs_router(
    *,
    workspace_root: Path,
    allowed_extensions: Set[str],
    max_upload_bytes: int,
    max_preview_uncompressed_bytes: int,
    chunk_size: int,
    job_record_cls: Any,
    get_job_manager: Callable[[], Any],
    get_billing_manager: Callable[[], Any],
    get_storage_backend: Callable[[], Any],
    get_action_ledger: Callable[[], Any],
    get_run_master_pipeline: Callable[[], Any],
    resolve_safe_pipeline_mode: Callable[[str], str],
    enforce_tenant_access: Callable,
    require_role: Callable,
    estimate_staged_max_rows: Callable[[Path], int],
    build_run_result_payload: Callable,
) -> APIRouter:
    router = APIRouter()
    sanitize_tenant_id = import_engine_module("tenant_auth").sanitize_tenant_id
    safe_extract_zip = import_engine_module("common_utils").safe_extract_zip
    run_strict_production_audit = import_engine_module("anti_hallucination_guard").run_strict_production_audit
    rc_mod = import_engine_module("robust_csv_sniffer")
    smart_read_csv = rc_mod.smart_read_csv
    normalize_european_decimal_columns = rc_mod.normalize_european_decimal_columns
    profile_raw_directory = import_engine_module("stage1_topology_profiler").profile_raw_directory
    resolve_canonical_target_and_cost = import_engine_module("target_resolver").resolve_canonical_target_and_cost

    @router.post("/api/v1/jobs/submit", status_code=status.HTTP_202_ACCEPTED, tags=["Job Queue"])
    async def submit_job(
        request: Request,
        files: Optional[List[UploadFile]] = File(None),
        file: Optional[UploadFile] = File(None),
        tenant_id: str = Form("default_tenant"),
        mode: str = Form("ai"),
        region_profile: str = Form("US"),
        language: str = Form("english"),
        target_override: Optional[str] = Form(None),
        cost_override: Optional[str] = Form(None),
        business_category: str = Form("auto"),
        business_sub_category: Optional[str] = Form(None),
        business_context: Optional[str] = Form(None),
        unit_failure_cost: Optional[str] = Form(None),
    ) -> Dict[str, Any]:
        """Submits raw dataset files asynchronously for autonomous pipeline execution."""
        require_role(request, "analyst")
        upload_list: List[UploadFile] = []
        if files:
            upload_list.extend(files)
        if file:
            upload_list.append(file)
        if not upload_list:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided for analysis.")

        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        if auth_tenant and not is_admin:
            safe_tenant = sanitize_tenant_id(auth_tenant)
        else:
            safe_tenant = re.sub(r'[^A-Za-z0-9_-]', '_', str(tenant_id).strip()) or "default_tenant"

        bm = get_billing_manager()
        jm = get_job_manager()
        allowed_q, q_reason, _ = bm.check_run_quota(safe_tenant, is_admin=is_admin)
        if not allowed_q:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=q_reason)

        job_id = f"job_{int(time.time())}_{secrets.token_hex(8)}"
        run_root = workspace_root / "runs" / "tenants" / safe_tenant / "jobs" / job_id
        staging_raw = run_root / "raw_data"
        staging_out = run_root / "output"
        staging_cache = run_root / "cache"

        staging_raw.mkdir(parents=True, exist_ok=True)
        staging_out.mkdir(parents=True, exist_ok=True)
        staging_cache.mkdir(parents=True, exist_ok=True)

        total_bytes = 0
        pb_mod = import_engine_module("pulse_payload_builder")
        is_ignorable_folder_junk = pb_mod.is_ignorable_folder_junk
        safe_unique_staged_filename = pb_mod.safe_unique_staged_filename
        used_names: set = set()
        staged_count = 0
        multi_mode = len(upload_list) > 1
        try:
            for uf in upload_list:
                raw_name = uf.filename or "upload_file"
                ext = Path(raw_name).suffix.lower()

                if ext not in allowed_extensions:
                    if multi_mode and is_ignorable_folder_junk(raw_name, allowed_extensions):
                        continue
                    shutil.rmtree(run_root, ignore_errors=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported file extension '{ext}' for file '{Path(raw_name).name}'."
                    )

                safe_name = safe_unique_staged_filename(raw_name, used_names)
                dest_file = staging_raw / safe_name
                file_bytes = 0
                with open(dest_file, "wb") as f_out:
                    while True:
                        chunk = await uf.read(chunk_size)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        file_bytes += len(chunk)
                        if total_bytes > max_upload_bytes:
                            f_out.close()
                            shutil.rmtree(run_root, ignore_errors=True)
                            raise HTTPException(
                                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                                detail=f"Uploaded files exceed maximum size ceiling of {max_upload_bytes // (1024 * 1024)} MB."
                            )
                        f_out.write(chunk)
                if file_bytes == 0:
                    dest_file.unlink(missing_ok=True)
                    continue
                staged_count += 1

                if ext == ".zip":
                    try:
                        safe_extract_zip(dest_file, staging_raw, flatten_tabular=True)
                    except ValueError as ve:
                        shutil.rmtree(run_root, ignore_errors=True)
                        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Archive Security Violation: {ve}")

            if staged_count == 0:
                shutil.rmtree(run_root, ignore_errors=True)
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No valid non-empty CSV, Excel, Parquet, PDF, or ZIP files found in upload.")

            if not is_admin and bm.get_tenant_billing_status(safe_tenant).get("quota_enforcement_active"):
                est_rows = await asyncio.to_thread(estimate_staged_max_rows, staging_raw)
                ok_rows, rows_reason, _ = bm.check_row_limit(safe_tenant, est_rows, is_admin=is_admin)
                if not ok_rows:
                    shutil.rmtree(run_root, ignore_errors=True)
                    raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=rows_reason)

            bcr_mod = import_engine_module("business_category_registry")
            safe_biz_cat = bcr_mod.validate_category_id(business_category)
            safe_biz_sub = bcr_mod.validate_sub_category_id(safe_biz_cat, business_sub_category)

            if (business_context and str(business_context).strip()) or (unit_failure_cost and str(unit_failure_cost).strip()):
                (run_root / "output").mkdir(parents=True, exist_ok=True)
                (run_root / "output" / "user_context.json").write_text(
                    json.dumps({
                        "business_context": str(business_context or "").strip()[:500],
                        "unit_failure_cost": str(unit_failure_cost or "").strip()[:40],
                    }),
                    encoding="utf-8",
                )
            job_record = job_record_cls(
                job_id=job_id, tenant_id=safe_tenant, run_root=run_root, mode=mode,
                region_profile=region_profile, language=language, target_override=target_override,
                cost_override=cost_override, business_category=safe_biz_cat, business_sub_category=safe_biz_sub,
            )
            jm.submit_job(job_record)
            bm.record_run_usage(safe_tenant)

            return {
                "status": "QUEUED",
                "job_id": job_id,
                "tenant_id": safe_tenant,
                "poll_url": f"/api/v1/jobs/{job_id}",
                "events_url": f"/api/v1/jobs/{job_id}/events",
                "message": "Dataset accepted and scheduled for autonomous processing in background worker."
            }
        except HTTPException:
            raise
        except Exception as exc:
            shutil.rmtree(run_root, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Job submission failure: {exc}"
            )

    @router.get("/api/v1/jobs/{job_id}", tags=["Job Queue"])
    @router.get("/api/v1/jobs/{job_id}/status", tags=["Job Queue"])
    def get_job_status(job_id: str, request: Request) -> Dict[str, Any]:
        """Retrieves current execution state, stage progress, and results payload for a job."""
        if not re.match(r'^[A-Za-z0-9_-]{3,80}$', job_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_id format.")

        jm = get_job_manager()
        job = jm.get_job(job_id)
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{job_id}' not found.")

        enforce_tenant_access(request, job.tenant_id, run_id=job_id, allow_public_benchmark=False)
        with jm._lock:
            return job.to_dict()

    @router.get("/api/v1/jobs/{job_id}/events", tags=["Job Queue & Events"])
    async def stream_job_events(job_id: str, request: Request):
        """
        Server-Sent Events (SSE) live streaming feed for frontline progress tracking.
        Enables zero-lag live progress bars on Next.js/React frontends without polling.
        """
        if not re.match(r'^[A-Za-z0-9_-]{3,80}$', job_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_id format.")

        jm = get_job_manager()
        job = jm.get_job(job_id)
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job '{job_id}' not found.")
        enforce_tenant_access(request, job.tenant_id, run_id=job_id, allow_public_benchmark=False)

        async def event_generator():
            last_pct = -1
            last_stage = ""
            while True:
                cur_job = jm.get_job(job_id)
                if not cur_job:
                    break
                if cur_job.progress_pct != last_pct or cur_job.current_stage != last_stage:
                    last_pct = cur_job.progress_pct
                    last_stage = cur_job.current_stage
                    payload = {
                        "job_id": job_id,
                        "status": cur_job.status,
                        "stage": cur_job.current_stage,
                        "progress_pct": cur_job.progress_pct,
                        "active_node": getattr(cur_job, "active_node", "ingest"),
                        "brain_trace": list(getattr(cur_job, "brain_trace", [])),
                        "error": cur_job.error
                    }
                    yield f"data: {json.dumps(payload)}\n\n"
                if cur_job.status in ("COMPLETED", "FAILED", "PURGED"):
                    break
                await asyncio.sleep(0.4)

        return StreamingResponse(event_generator(), media_type="text/event-stream")

    @router.delete("/api/v1/workspaces/{job_id}/purge", tags=["Privacy & Compliance"])
    def purge_workspace_data(job_id: str, request: Request) -> Dict[str, Any]:
        """
        1-Click GDPR Article 17 / India DPDP Act 2023 Right to Erasure Endpoint.
        Enforces strict tenant ownership before permanently wiping uploaded files,
        cached state, DuckDB Parquet tables, HTML artifacts, and Action Ledger entries.
        """
        require_role(request, "owner")
        if not re.match(r'^[A-Za-z0-9_-]{3,80}$', job_id):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid job_id format.")

        jm = get_job_manager()
        existing_job = jm.get_job(job_id)
        if existing_job:
            enforce_tenant_access(request, existing_job.tenant_id, run_id=job_id, allow_public_benchmark=False)

        tenant_dir = workspace_root / "runs" / "tenants"
        matched_tenant_dirs: List[Tuple[str, Path]] = []
        if tenant_dir.exists():
            for cand in tenant_dir.glob(f"*/jobs/{job_id}"):
                owner_tenant = cand.parent.parent.name
                enforce_tenant_access(request, owner_tenant, run_id=job_id, allow_public_benchmark=False)
                matched_tenant_dirs.append((owner_tenant, cand))

        upload_cand = workspace_root / "runs" / "uploads" / job_id
        if upload_cand.exists() and getattr(request.state, "auth_tenant_id", None) and not getattr(request.state, "is_admin", False):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden: Cannot purge unscoped upload workspace.")

        purged_from_manager = jm.purge_job(job_id)
        purged_disk = False

        if upload_cand.exists():
            shutil.rmtree(upload_cand, ignore_errors=True)
            purged_disk = True

        for owner_tenant, cand in matched_tenant_dirs:
            shutil.rmtree(cand, ignore_errors=True)
            purged_disk = True

        eff_purge_tenant = (
            existing_job.tenant_id if existing_job
            else (matched_tenant_dirs[0][0] if matched_tenant_dirs else getattr(request.state, "auth_tenant_id", None))
        )
        purged_cloud_objects = 0
        if eff_purge_tenant:
            try:
                purged_cloud_objects = get_storage_backend().delete_prefix(f"tenants/{sanitize_tenant_id(eff_purge_tenant)}/runs/{job_id}")
            except Exception:
                purged_cloud_objects = 0

        purged_actions = get_action_ledger().purge_run_actions(
            run_id=job_id,
            tenant_id=getattr(request.state, "auth_tenant_id", None) if not getattr(request.state, "is_admin", False) else None,
        )

        if not purged_from_manager and not purged_disk and purged_actions == 0 and purged_cloud_objects == 0:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Workspace for job_id '{job_id}' not found.")

        return {
            "status": "purged",
            "job_id": job_id,
            "purged_ledger_actions": purged_actions,
            "purged_cloud_objects": purged_cloud_objects,
            "message": "All customer raw data, Parquet facts, cloud artifacts, and action ledger records permanently erased in compliance with GDPR & DPDP."
        }

    @router.post("/api/v1/analyze-upload", tags=["Pipeline Execution"])
    async def analyze_upload(
        request: Request,
        files: Optional[List[UploadFile]] = File(None),
        file: Optional[UploadFile] = File(None),
        tenant_id: str = Form("default_tenant"),
        mode: str = Form("ai"),
        region_profile: str = Form("US"),
        language: str = Form("hinglish"),
        target_override: Optional[str] = Form(None),
        cost_override: Optional[str] = Form(None),
        business_category: str = Form("auto"),
        business_sub_category: Optional[str] = Form(None),
    ) -> Dict[str, Any]:
        """
        Streams raw dataset files in chunks, extracts ZIPs safely, runs full 7-stage pipeline
        off the asyncio event loop (non-blocking), validates via Anti-Hallucination Guard,
        and returns audited KPIs, plain-language brief, priority worklist preview, and links.
        """
        require_role(request, "analyst")
        upload_list: List[UploadFile] = []
        if files:
            upload_list.extend(files)
        if file:
            upload_list.append(file)
        if not upload_list:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files provided for analysis.")

        auth_tenant = getattr(request.state, "auth_tenant_id", None)
        is_admin = bool(getattr(request.state, "is_admin", False))
        if auth_tenant and not is_admin:
            safe_tenant = sanitize_tenant_id(auth_tenant)
        else:
            safe_tenant = re.sub(r'[^A-Za-z0-9_-]', '_', str(tenant_id).strip()) or "default_tenant"

        bm = get_billing_manager()
        jm = get_job_manager()
        allowed_q, q_reason, _ = bm.check_run_quota(safe_tenant, is_admin=is_admin)
        if not allowed_q:
            raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=q_reason)

        jm.maybe_cleanup_expired_runs()
        run_id = f"run_{int(time.time())}_{secrets.token_hex(8)}"
        run_root = workspace_root / "runs" / "tenants" / safe_tenant / "jobs" / run_id
        staging_raw = run_root / "raw_data"
        staging_out = run_root / "output"
        staging_cache = run_root / "cache"

        staging_raw.mkdir(parents=True, exist_ok=True)
        staging_out.mkdir(parents=True, exist_ok=True)
        staging_cache.mkdir(parents=True, exist_ok=True)

        total_bytes = 0

        try:
            for uf in upload_list:
                raw_name = uf.filename or "upload_file"
                safe_name = re.sub(r'[^A-Za-z0-9._-]', '_', Path(raw_name).name)
                ext = Path(safe_name).suffix.lower()

                if ext not in allowed_extensions:
                    shutil.rmtree(run_root, ignore_errors=True)
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported file extension '{ext}' for file '{safe_name}'."
                    )

                dest_file = staging_raw / safe_name
                with open(dest_file, "wb") as f_out:
                    while True:
                        chunk = await uf.read(chunk_size)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        if total_bytes > max_upload_bytes:
                            f_out.close()
                            shutil.rmtree(run_root, ignore_errors=True)
                            raise HTTPException(
                                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                                detail=f"Uploaded files exceed maximum size ceiling of {max_upload_bytes // (1024 * 1024)} MB."
                            )
                        f_out.write(chunk)

                if ext == ".zip":
                    try:
                        safe_extract_zip(dest_file, staging_raw, flatten_tabular=True)
                    except ValueError as ve:
                        shutil.rmtree(run_root, ignore_errors=True)
                        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Archive Security Violation: {ve}")

            staged_tabular = [
                p for p in staging_raw.rglob("*")
                if p.is_file() and p.suffix.lower() in (".csv", ".tsv", ".txt", ".xlsx", ".xls", ".parquet", ".pdf")
            ]
            if not staged_tabular:
                shutil.rmtree(run_root, ignore_errors=True)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No valid tabular data files (.csv, .xlsx, .parquet, .pdf) found inside uploaded payload."
                )

            def _check_any_staged_rows(paths: List[Path]) -> bool:
                for tp in paths:
                    try:
                        ext_t = tp.suffix.lower()
                        if ext_t == ".parquet":
                            if len(pd.read_parquet(tp).head(1)) > 0:
                                return True
                        elif ext_t in (".xlsx", ".xls"):
                            if len(pd.read_excel(tp, nrows=2)) > 0:
                                return True
                        elif ext_t == ".pdf":
                            extract_table_from_pdf = import_engine_module("tally_pdf_ingestion").extract_table_from_pdf
                            if len(extract_table_from_pdf(tp)) > 0:
                                return True
                        else:
                            if len(smart_read_csv(tp, nrows=2)) > 0:
                                return True
                    except Exception:
                        return True
                return False

            has_any_rows = await asyncio.to_thread(_check_any_staged_rows, staged_tabular)
            if not has_any_rows:
                shutil.rmtree(run_root, ignore_errors=True)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Uploaded dataset contains 0 data rows (headers only). Please upload a file with at least 1 transaction or record."
                )

            if not is_admin and bm.get_tenant_billing_status(safe_tenant).get("quota_enforcement_active"):
                est_rows = await asyncio.to_thread(estimate_staged_max_rows, staging_raw)
                ok_rows, rows_reason, _ = bm.check_row_limit(safe_tenant, est_rows, is_admin=is_admin)
                if not ok_rows:
                    shutil.rmtree(run_root, ignore_errors=True)
                    raise HTTPException(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail=rows_reason)

            bcr_mod = import_engine_module("business_category_registry")
            safe_biz_cat = bcr_mod.validate_category_id(business_category)
            safe_biz_sub = bcr_mod.validate_sub_category_id(safe_biz_cat, business_sub_category)

            t_start = time.time()
            pipeline_mode = resolve_safe_pipeline_mode(mode)
            pipeline_fn = get_run_master_pipeline()
            success = await asyncio.to_thread(
                pipeline_fn,
                data_dir=str(staging_raw),
                output_dir=str(staging_out),
                cache_dir=str(staging_cache),
                mode=pipeline_mode,
                target_override=target_override,
                cost_override=cost_override,
                region_profile=region_profile,
                business_category=safe_biz_cat, business_sub_category=safe_biz_sub, run_id=run_id,
            )

            if not success:
                shutil.rmtree(run_root, ignore_errors=True)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Autonomous pipeline execution failed. Check server execution logs."
                )

            bp_path = staging_out / "execution_blueprint.json"
            audit_res = await asyncio.to_thread(run_strict_production_audit, str(staging_out), str(bp_path), expected_run_id=run_id)

            if audit_res.get("grounding_confidence") != "100.0% VERIFIED TRUTH":
                violations = audit_res.get("physics_invariant_violations", [])
                shutil.rmtree(run_root, ignore_errors=True)
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail={
                        "message": "Anti-Hallucination Audit Gate Failed",
                        "violations": violations
                    }
                )

            result_payload = await asyncio.to_thread(
                build_run_result_payload,
                run_id=run_id,
                tenant_id=safe_tenant,
                staging_out=staging_out,
                elapsed_sec=round(time.time() - t_start, 2),
                audit_conf=audit_res.get("grounding_confidence", "100.0% VERIFIED TRUTH"),
                reconcile_ledger=True
            )
            rows_cnt = int(((result_payload.get("manifest") or {}).get("governance") or {}).get("audited_fact_records") or 0)
            bm.record_run_usage(safe_tenant, rows_audited=rows_cnt)
            return result_payload
        except HTTPException:
            raise
        except Exception as exc:
            shutil.rmtree(run_root, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Unhandled internal server exception during upload analysis: {exc}"
            )

    @router.post("/api/v1/preview-intent", tags=["Onboarding & Intent Handshake"])
    async def preview_intent(
        file: UploadFile = File(...),
        region_profile: str = Form("US"),
        business_category: Optional[str] = Form(None),
    ) -> Dict[str, Any]:
        """
        1-Second Intent Handshake Endpoint:
        Quickly scans first chunk (up to 500 rows) of uploaded CSV/Excel/ZIP data
        with strict zip-bomb uncompressed size caps and international delimiter sniffing.
        """
        raw_name = file.filename or "uploaded_data"
        ext = Path(raw_name).suffix.lower()
        if ext not in allowed_extensions:
            hint = " (If you dropped a folder, use 'Upload Folder' or drop the folder cleanly so files inside are scanned!)" if ext == "" else ""
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(sorted(allowed_extensions))}{hint}"
            )

        pb_mod = import_engine_module("pulse_payload_builder")
        build_preview_intent_response = pb_mod.build_preview_intent_response
        parse_preview_sample_from_path = pb_mod.parse_preview_sample_from_path

        is_text = ext in (".csv", ".tsv", ".txt")
        tmp_preview_path: Optional[Path] = None
        try:
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tf:
                tmp_preview_path = Path(tf.name)
                total_read = 0
                cap_bytes = (10 * 1024 * 1024) if is_text else max_upload_bytes
                while True:
                    chunk = await file.read(chunk_size)
                    if not chunk:
                        break
                    total_read += len(chunk)
                    if total_read > cap_bytes:
                        if is_text:
                            tf.write(chunk[: max(0, cap_bytes - (total_read - len(chunk)))])
                            break
                        raise HTTPException(
                            status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                            detail=f"File exceeds maximum size ceiling of {max_upload_bytes // (1024 * 1024)} MB."
                        )
                    tf.write(chunk)
            if total_read == 0:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")

            df_sample = await asyncio.to_thread(
                parse_preview_sample_from_path,
                tmp_preview_path,
                ext,
                max_preview_uncompressed_bytes,
            )
        except HTTPException:
            raise
        except OverflowError as ov_err:
            raise HTTPException(
                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                detail=str(ov_err),
            )
        except Exception as read_err:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Could not parse sample rows from file '{raw_name}': {read_err}"
            )
        finally:
            if tmp_preview_path is not None:
                tmp_preview_path.unlink(missing_ok=True)

        if df_sample is None or df_sample.empty:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Dataset has 0 readable rows.")

        return await asyncio.to_thread(
            build_preview_intent_response,
            df_sample,
            raw_name,
            region_profile,
            business_category,
        )

    @router.post("/api/v1/preview-multi-intent", tags=["Onboarding & Intent Handshake"])
    async def preview_multi_intent(
        files: List[UploadFile] = File(...),
        region_profile: str = Form("US")
    ) -> Dict[str, Any]:
        """
        Multi-File Relational Star-Schema Intent Handshake:
        Accepts multiple CSV/Excel/Parquet files or a ZIP archive, profiles table schemas,
        detects candidate Fact table vs Dimension tables, discovers 1:1 and 1:N join foreign keys,
        and returns a visual relational graph with recommended target and financial metrics.
        """
        if not files:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files uploaded.")

        temp_scan_dir = Path(tempfile.mkdtemp(prefix="multi_scan_"))
        total_bytes = 0
        pb_mod = import_engine_module("pulse_payload_builder")
        is_ignorable_folder_junk = pb_mod.is_ignorable_folder_junk
        safe_unique_staged_filename = pb_mod.safe_unique_staged_filename
        is_valid_monetary_column = import_engine_module("column_semantic_profiler").is_valid_monetary_column
        detect_business_category = import_engine_module("business_category_registry").detect_business_category
        used_names: set = set()
        try:
            saved_files = []
            for upload in files:
                raw_name = upload.filename or f"table_{uuid.uuid4().hex[:6]}.csv"
                ext = Path(raw_name).suffix.lower()
                if ext not in allowed_extensions:
                    if is_ignorable_folder_junk(raw_name, allowed_extensions):
                        continue
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Unsupported file extension '{ext}' for file '{Path(raw_name).name}'."
                    )

                safe_name = safe_unique_staged_filename(raw_name, used_names)
                target_file_path = temp_scan_dir / safe_name
                file_bytes = 0
                with open(target_file_path, "wb") as f_out:
                    while True:
                        chunk = await upload.read(chunk_size)
                        if not chunk:
                            break
                        total_bytes += len(chunk)
                        file_bytes += len(chunk)
                        if total_bytes > max_upload_bytes:
                            raise HTTPException(
                                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                                detail=f"Uploaded files exceed maximum size ceiling of {max_upload_bytes // (1024 * 1024)} MB."
                            )
                        f_out.write(chunk)

                if file_bytes == 0:
                    target_file_path.unlink(missing_ok=True)
                    continue

                if ext == ".zip":
                    try:
                        safe_extract_zip(target_file_path, temp_scan_dir, flatten_tabular=True)
                    except ValueError as ve:
                        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Archive Security Violation: {ve}")
                    finally:
                        target_file_path.unlink(missing_ok=True)
                else:
                    saved_files.append(target_file_path)

            profile = await asyncio.to_thread(profile_raw_directory, temp_scan_dir)
            tables = profile.get("tables", {})
            if not tables:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not detect any valid tabular data files in uploaded selection."
                )

            sorted_tables = sorted(
                tables.items(),
                key=lambda x: x[1].get("estimated_rows", 0),
                reverse=True
            )
            fact_table_name, fact_table_meta = sorted_tables[0]
            dimension_tables = [
                {
                    "table_name": name,
                    "estimated_rows": meta.get("estimated_rows", 0),
                    "columns_count": len(meta.get("columns", [])),
                    "columns": meta.get("columns", []),
                    "potential_keys": meta.get("potential_keys", []),
                    "recommended_primary_key": meta.get("recommended_primary_key")
                }
                for name, meta in sorted_tables[1:]
            ]

            fact_file = None
            for cand in temp_scan_dir.rglob("*"):
                if cand.is_file() and cand.stem == fact_table_name:
                    fact_file = cand
                    break
            if not fact_file and sorted_tables:
                for cand in temp_scan_dir.rglob("*"):
                    if cand.is_file() and cand.suffix.lower() in allowed_extensions:
                        fact_file = cand
                        break

            df_fact_sample = pd.DataFrame()
            if fact_file:
                f_ext = fact_file.suffix.lower()
                try:
                    if f_ext in (".csv", ".tsv", ".txt"):
                        df_fact_sample = smart_read_csv(fact_file, nrows=500)
                    elif f_ext in (".xlsx", ".xls"):
                        df_fact_sample = normalize_european_decimal_columns(pd.read_excel(fact_file, nrows=500))
                    elif f_ext == ".parquet":
                        df_fact_sample = pd.read_parquet(fact_file).head(500)
                except Exception:
                    pass

            detected_goal = {}
            candidate_targets = []
            candidate_costs = []
            if not df_fact_sample.empty:
                canonical = resolve_canonical_target_and_cost(
                    df_fact_sample,
                    blueprint={"region_profile": region_profile}
                )
                target_col = canonical.get("target_col")
                cost_col = canonical.get("cost_col")
                unit_symbol = canonical.get("unit_symbol", "$")
                currency_code = canonical.get("currency_code", "USD")
                numbering_system = canonical.get("numbering_system", "WESTERN")
                target_desc = canonical.get("target_desc", target_col or "Business Outcome")

                for c in df_fact_sample.columns:
                    s = df_fact_sample[c]
                    if pd.api.types.is_numeric_dtype(s):
                        vals = s.dropna().unique()
                        if len(vals) == 2 and set(vals).issubset({0, 1, 0.0, 1.0}):
                            candidate_targets.append({
                                "column": c,
                                "type": "binary",
                                "adverse_rate_sample_pct": round(float(s.mean() * 100), 2),
                                "is_detected_default": (c == target_col)
                            })
                        elif len(vals) > 2 and (s > 0).mean() > 0.5:
                            if is_valid_monetary_column(str(c), s) or c == cost_col:
                                candidate_costs.append({
                                    "column": c,
                                    "sample_mean": round(float(s.mean()), 2),
                                    "unit_symbol": unit_symbol,
                                    "is_detected_default": (c == cost_col),
                                })

                if cost_col:
                    q_en = f"What drives adverse '{target_desc}' and how can we recover capital in '{cost_col}' across relational dimensions?"
                    q_hi = f"Kyun '{target_desc}' ho raha hai aur '{cost_col}' ka capital loss multi-table data se kaise rokein?"
                else:
                    q_en = f"What drives adverse '{target_desc}' and what operational bottlenecks exist across relational dimensions?"
                    q_hi = f"Kyun '{target_desc}' ho raha hai aur star-schema tables mein kya bottlenecks hain?"

                detected_goal = {
                    "target_col": target_col,
                    "target_desc": target_desc,
                    "cost_col": cost_col,
                    "is_financial": canonical.get("is_financial", False),
                    "unit_symbol": unit_symbol,
                    "currency_code": currency_code,
                    "numbering_system": numbering_system,
                    "business_question_en": q_en,
                    "business_question_hi": q_hi
                }

            df_clean_head = df_fact_sample.head(5).replace([np.inf, -np.inf], np.nan)
            preview_rows = [
                {k: (None if pd.isna(v) else (v.item() if isinstance(v, np.generic) else v)) for k, v in row.items()}
                for row in df_clean_head.to_dict(orient="records")
            ]

            detected_multi_cat = detect_business_category(
                columns=list(fact_table_meta.get("columns", [])),
                sample_df=df_fact_sample,
                filename=fact_table_name,
            )

            return {
                "status": "success",
                "schema_type": "STAR_SCHEMA" if len(tables) > 1 else "SINGLE_TABLE",
                "total_tables": len(tables),
                "detected_category": detected_multi_cat,
                "fact_table": {
                    "table_name": fact_table_name,
                    "estimated_rows": fact_table_meta.get("estimated_rows", 0),
                    "columns_count": len(fact_table_meta.get("columns", [])),
                    "columns": fact_table_meta.get("columns", []),
                    "recommended_primary_key": fact_table_meta.get("recommended_primary_key"),
                    "sample_preview_rows": preview_rows
                },
                "dimension_tables": dimension_tables,
                "relational_joins": profile.get("relational_hints", []),
                "cardinality_hazards": profile.get("cardinality_hazards", []),
                "composite_key_relations": profile.get("composite_key_relations", []),
                "detected_goal": detected_goal,
                "candidate_targets": candidate_targets,
                "candidate_costs": candidate_costs
            }
        finally:
            shutil.rmtree(temp_scan_dir, ignore_errors=True)

    return router
