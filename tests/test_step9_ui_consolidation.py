"""
================================================================================
STEP 9 REGRESSION SUITE: TRIPLE UI & DUPLICATE STATIC HTML CONSOLIDATION (K-08)
================================================================================
Verifies:
1. Default Stage 6 emits the 4 formal BI/Governance artifacts and omits the
   duplicate `enterprise_interactive_dashboard.html`, unifying offline interactive
   HTML delivery onto Stage 7 `bespoke_executive_dashboard.html`.
2. Legacy Stage 6 HTML remains explicitly opt-in via `emit_legacy_html=True` or
   `DATAXRAY_EMIT_LEGACY_STAGE6_HTML=true` with XSS neutralization intact.
3. `app_dashboard.py` is reduced to a clean thin deprecation shim (<350 lines)
   preserving `escape_currency_markdown` & `render_safe_markdown` with zero
   duplicated ingestion/chat/HTML logic.
4. `build_web_client --check` passes and FastAPI `GET /app` serves the canonical
   `web_client.html` portal while `ALLOWED_ARTIFACTS` keeps backward compat.
5. `master_orchestrator.py` explicitly calls `synthesize_semantic_and_viz` with
   `emit_legacy_html=False`.
"""

import ast
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.stage5_bi_synthesizer import synthesize_deliverables
from autonomous_engine.stage6_semantic_viz_synthesizer import synthesize_semantic_and_viz
from autonomous_engine.stage7_bespoke_dashboard_architect import synthesize_bespoke_dashboard

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def _seed_synthetic_fact_dir(tmp_path: Path, inject_xss: bool = False) -> Path:
    rng = np.random.default_rng(42)
    n = 240
    seg_choices = (
        ["Month-to-month", "</script><script>alert(1)</script>", "Two year"]
        if inject_xss
        else ["Month-to-month", "One year", "Two year"]
    )
    seg = rng.choice(seg_choices, size=n, p=[0.5, 0.25, 0.25])
    churn = np.where(
        seg == "Month-to-month",
        rng.choice(["Yes", "No"], size=n, p=[0.45, 0.55]),
        rng.choice(["Yes", "No"], size=n, p=[0.08, 0.92]),
    )
    df = pd.DataFrame(
        {
            "customer_id": [f"C_{i:04d}" for i in range(n)],
            "contract_type": seg,
            "monthly_charge": rng.uniform(35.0, 125.0, size=n).round(2),
            "tenure_months": rng.integers(1, 72, size=n),
            "churn": churn,
        }
    )
    df.to_parquet(tmp_path / "bi_ready_fact.parquet", index=False)
    bp = {
        "project_title": "Step 9 SaaS UI Consolidation Audit",
        "fact_table": "accounts",
        "primary_id_column": "customer_id",
        "target_metric": "churn",
    }
    (tmp_path / "execution_blueprint.json").write_text(json.dumps(bp), encoding="utf-8")
    return tmp_path


def test_stage6_default_omits_duplicate_html_and_emits_formal_bi_specs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATAXRAY_EMIT_LEGACY_STAGE6_HTML", raising=False)
    out = _seed_synthetic_fact_dir(tmp_path)

    synthesize_deliverables(str(out))
    s6_res = synthesize_semantic_and_viz(str(out))
    s7_res = synthesize_bespoke_dashboard(str(out), use_llm=False)

    assert s6_res["status"] == "SUCCESS"
    assert s6_res["html_dashboard"] is None
    assert s6_res["legacy_html_emitted"] is False
    assert Path(s7_res["html_dashboard"]).name == "bespoke_executive_dashboard.html"

    # Single offline HTML deliverable rule
    assert (out / "bespoke_executive_dashboard.html").exists()
    assert not (out / "enterprise_interactive_dashboard.html").exists()

    # All 4 formal Stage 6 BI & Governance deliverables present
    assert (out / "semantic_model" / "model.tmdl").exists()
    assert (out / "semantic_metrics_manifest.json").exists()
    assert (out / "vega_lite_dashboard_spec.json").exists()
    assert (out / "CERTIFICATION_AUDIT_CHECKLIST.md").exists()

    chk_text = (out / "CERTIFICATION_AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "bespoke_executive_dashboard.html" in chk_text
    assert "enterprise_interactive_dashboard.html" not in chk_text

    # Anti-Hallucination Guard (including Check 9 & Check 11) must pass 100%
    audit = run_anti_hallucination_audit(str(out), str(out / "execution_blueprint.json"))
    assert audit["grounding_confidence"] == "100.0% VERIFIED TRUTH", audit["physics_invariant_violations"]


def test_stage6_explicit_legacy_html_opt_in_and_env_flag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    # 1. Explicit Python kwarg opt-in
    dir_kw = tmp_path / "kw_opt_in"
    dir_kw.mkdir()
    _seed_synthetic_fact_dir(dir_kw, inject_xss=True)
    synthesize_deliverables(str(dir_kw))
    res_kw = synthesize_semantic_and_viz(str(dir_kw), emit_legacy_html=True)

    legacy_file_kw = dir_kw / "enterprise_interactive_dashboard.html"
    assert res_kw["legacy_html_emitted"] is True
    assert legacy_file_kw.exists()
    html_text = legacy_file_kw.read_text(encoding="utf-8")
    assert "</script><script>alert(1)" not in html_text
    assert "renderOfflineFallback" in html_text

    # 2. Explicit environment variable opt-in
    dir_env = tmp_path / "env_opt_in"
    dir_env.mkdir()
    _seed_synthetic_fact_dir(dir_env)
    synthesize_deliverables(str(dir_env))
    monkeypatch.setenv("DATAXRAY_EMIT_LEGACY_STAGE6_HTML", "true")
    res_env = synthesize_semantic_and_viz(str(dir_env))

    assert res_env["legacy_html_emitted"] is True
    assert (dir_env / "enterprise_interactive_dashboard.html").exists()
    chk_env = (dir_env / "CERTIFICATION_AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "bespoke_executive_dashboard.html" in chk_env
    assert "enterprise_interactive_dashboard.html" in chk_env


def test_app_dashboard_thin_deprecation_wrapper_contract():
    app_path = WORKSPACE_ROOT / "autonomous_engine" / "app_dashboard.py"
    src = app_path.read_text(encoding="utf-8")
    line_count = len(src.splitlines())
    assert line_count < 350, f"Expected thin deprecation shim (<350 lines), got {line_count} lines."

    for removed_symbol in (
        "file_uploader",
        "run_master_pipeline",
        "ConversationalBusinessQAEngine",
        "enterprise_interactive_dashboard.html",
        "kaggle_harvester",
    ):
        assert removed_symbol not in src, f"Duplicate portal reference '{removed_symbol}' still present in app_dashboard.py!"

    tree = ast.parse(src, filename=str(app_path))
    imported_modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_modules.add(node.module)
    assert "sqlite3" not in imported_modules

    import autonomous_engine.app_dashboard as app_mod

    assert app_mod.APP_DASHBOARD_DEPRECATED is True
    assert app_mod.CANONICAL_WEB_PORTAL_URL == "http://localhost:8000/app"
    assert callable(app_mod.escape_currency_markdown)
    assert callable(app_mod.render_safe_markdown)


def test_canonical_web_client_parity_and_fastapi_app_route():
    proc = subprocess.run(
        [sys.executable, "-m", "autonomous_engine.build_web_client", "--check"],
        cwd=str(WORKSPACE_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert proc.returncode == 0, f"build_web_client --check failed:\n{proc.stdout}\n{proc.stderr}"

    from autonomous_engine import api_server

    assert "bespoke_executive_dashboard.html" in api_server.ALLOWED_ARTIFACTS
    assert "enterprise_interactive_dashboard.html" in api_server.ALLOWED_ARTIFACTS

    client = TestClient(api_server.app)
    resp = client.get("/app")
    assert resp.status_code == 200
    assert "text/html" in resp.headers.get("content-type", "")
    web_client_src = (WORKSPACE_ROOT / "autonomous_engine" / "web_client.html").read_text(encoding="utf-8")
    assert resp.text == web_client_src


def test_master_orchestrator_enforces_single_html_dashboard():
    orch_path = WORKSPACE_ROOT / "autonomous_engine" / "master_orchestrator.py"
    tree = ast.parse(orch_path.read_text(encoding="utf-8"), filename=str(orch_path))

    s6_calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            fn = node.func
            fn_name = fn.id if isinstance(fn, ast.Name) else (fn.attr if isinstance(fn, ast.Attribute) else None)
            if fn_name == "synthesize_semantic_and_viz":
                s6_calls.append(node)

    assert len(s6_calls) >= 2, "Expected Stage 6 and self-heal calls to synthesize_semantic_and_viz in master_orchestrator.py"
    for call_node in s6_calls:
        kw_map = {kw.arg: kw.value for kw in call_node.keywords if kw.arg}
        assert "emit_legacy_html" in kw_map, "master_orchestrator must pass emit_legacy_html=False explicitly."
        val_node = kw_map["emit_legacy_html"]
        assert isinstance(val_node, ast.Constant) and val_node.value is False
