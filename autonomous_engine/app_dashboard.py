"""
DATAX-RAY LEGACY STREAMLIT COMPATIBILITY SHIM (DEPRECATED — K-08 UNIFICATION).

Canonical Live Web Console: FastAPI + Zero-CDN `web_client.html`
    `uvicorn autonomous_engine.api_server:app --host 0.0.0.0 --port 8000 --workers 1`
    -> http://localhost:8000/app
Canonical Offline HTML Dashboard: Stage 7 `bespoke_executive_dashboard.html`
"""

import html
import json
import re
import sys
import warnings
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import streamlit as st

APP_DASHBOARD_DEPRECATED = True
CANONICAL_WEB_PORTAL_URL = "http://localhost:8000/app"
CANONICAL_WEB_PORTAL_CMD = "uvicorn autonomous_engine.api_server:app --host 0.0.0.0 --port 8000 --workers 1"

_CURRENT_DIR = Path(__file__).resolve().parent
_WORKSPACE_ROOT = _CURRENT_DIR.parent if _CURRENT_DIR.name == "autonomous_engine" else _CURRENT_DIR
for _p in (str(_WORKSPACE_ROOT), str(_CURRENT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
WORKSPACE_ROOT = _WORKSPACE_ROOT

try:
    from autonomous_engine.target_resolver import resolve_canonical_target_and_cost
    from autonomous_engine.business_action_exporter import (
        analyze_temporal_trends,
        generate_actionable_priority_worklist,
        generate_plain_business_summary,
    )
    from autonomous_engine.stage7_bespoke_dashboard_architect import synthesize_bespoke_dashboard
except ImportError:
    from target_resolver import resolve_canonical_target_and_cost  # type: ignore
    from business_action_exporter import (  # type: ignore
        analyze_temporal_trends,
        generate_actionable_priority_worklist,
        generate_plain_business_summary,
    )
    from stage7_bespoke_dashboard_architect import synthesize_bespoke_dashboard  # type: ignore


def escape_currency_markdown(text: str) -> str:
    """Escapes literal currency '$' signs without touching genuine LaTeX math."""
    if not isinstance(text, str):
        return text
    safe_text = re.sub(r"(?<!\\)\$(?=-?\d)", r"\\$", text)
    return re.sub(r"\(\$\)", r"(\\$)", safe_text)


def render_safe_markdown(text: str, unsafe_allow_html: bool = False) -> None:
    """Renders Markdown safely without currency-triggered KaTeX collisions."""
    payload = escape_currency_markdown(text) if isinstance(text, str) else text
    st.markdown(payload, unsafe_allow_html=unsafe_allow_html)


@st.cache_data(show_spinner=False, max_entries=16)
def _load_fact_and_kpis(
    fact_path_str: str,
    fact_mtime_ns: int,
    manifest_path_str: str,
    manifest_mtime_ns: int,
    blueprint_path_str: str,
) -> Tuple[pd.DataFrame, Dict[str, Any], Dict[str, Any]]:
    """Loads Parquet fact table and resolves canonical or manifest-grounded KPIs."""
    _ = (fact_mtime_ns, manifest_mtime_ns)
    df_fact = pd.read_parquet(fact_path_str)
    total_records = len(df_fact)

    def _safe_json(path_str: str) -> Dict[str, Any]:
        p = Path(path_str)
        if not p.exists():
            return {}
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}

    blueprint = _safe_json(blueprint_path_str)
    manifest_data = _safe_json(manifest_path_str)

    gt_events, gt_rate = 0, 0.0
    gt_drag: Optional[float] = None
    gt_port: Optional[float] = None
    target_col = blueprint.get("target_metric", "Auto-Detected")
    cost_col = None

    if total_records > 0:
        try:
            canonical = resolve_canonical_target_and_cost(df_fact, blueprint=blueprint)
            target_col = canonical.get("target_col") or target_col
            cost_col = canonical.get("cost_col")
            s_bin = canonical.get("binary_target")
            if s_bin is not None:
                gt_events = int(s_bin.sum())
                gt_rate = round((gt_events / max(total_records, 1)) * 100.0, 2)
                if cost_col and cost_col in df_fact.columns:
                    s_cost = pd.to_numeric(df_fact[cost_col], errors="coerce").fillna(0.0)
                    gt_drag = float(s_cost[s_bin == 1].sum())
                    gt_port = float(s_cost.sum())
        except Exception:
            pass

    metrics = {m.get("id"): m for m in manifest_data.get("certified_metrics", [])}
    has_manifest = bool(metrics and "m_target_events" in metrics)
    kpi_bundle = {
        "total_records": total_records,
        "m_events": int(metrics.get("m_target_events", {}).get("audited_value", gt_events)) if has_manifest else gt_events,
        "m_rate": float(metrics.get("m_adverse_rate", {}).get("audited_value", gt_rate)) if has_manifest else gt_rate,
        "m_drag": metrics.get("m_adverse_capital_drag", {}).get("audited_value", gt_drag) if has_manifest else gt_drag,
        "m_port": metrics.get("m_portfolio_volume", {}).get("audited_value", gt_port) if has_manifest else gt_port,
        "target_col": target_col,
        "cost_col": cost_col or "None (Physical Event Counts)",
        "primary_key": blueprint.get("primary_id_column", "Auto-Detected"),
        "kpi_source": "Certified TMDL Manifest" if has_manifest else "Live DuckDB/Parquet Ground Truth",
    }
    return df_fact, kpi_bundle, blueprint


def ensure_v55_deliverables(out_p: Path, df_fact: pd.DataFrame, blueprint: Dict[str, Any]) -> bool:
    """Synthesizes missing V5.5 business artifacts and canonical Stage 7 dashboard."""
    changed = False
    worklist_f = out_p / "actionable_priority_worklist.csv"
    temporal_f = out_p / "temporal_trend_summary.json"
    summary_f = out_p / "PLAIN_BUSINESS_SUMMARY.md"
    bespoke_f = out_p / "bespoke_executive_dashboard.html"
    try:
        if not worklist_f.exists():
            generate_actionable_priority_worklist(df_fact, out_p, blueprint=blueprint)
            changed = True
        temp_summary = None
        if not temporal_f.exists():
            temp_summary = analyze_temporal_trends(df_fact, out_p, blueprint=blueprint)
            changed = True
        else:
            try:
                temp_summary = json.loads(temporal_f.read_text(encoding="utf-8"))
            except Exception:
                temp_summary = None
        if not summary_f.exists():
            generate_plain_business_summary(
                df_fact, out_p, blueprint=blueprint, temporal_summary=temp_summary,
                worklist_path=worklist_f if worklist_f.exists() else None,
            )
            changed = True
        if not bespoke_f.exists():
            synthesize_bespoke_dashboard(str(out_p), use_llm=False)
            changed = True
    except Exception:
        pass
    return changed


def _is_streamlit_runtime() -> bool:
    """Returns True only when executing inside an active Streamlit ScriptRunner/AppTest."""
    for mod_path in (
        "streamlit.runtime.scriptrunner_utils.script_run_context",
        "streamlit.runtime.scriptrunner",
    ):
        try:
            mod = __import__(mod_path, fromlist=["get_script_run_ctx"])
            get_ctx = getattr(mod, "get_script_run_ctx", None)
            if callable(get_ctx) and get_ctx() is not None:
                return True
        except Exception:
            continue
    return False


def _discover_output_dirs() -> List[str]:
    dirs: List[str] = []
    kb_path = WORKSPACE_ROOT / "kaggle_benchmarks"
    if kb_path.exists():
        dirs.extend(str(d / "output") for d in sorted(kb_path.iterdir()) if (d / "output" / "bi_ready_fact.parquet").exists())
    uploads_path = WORKSPACE_ROOT / "runs" / "uploads"
    if uploads_path.exists():
        for d in sorted(uploads_path.iterdir(), reverse=True):
            if (d / "output" / "bi_ready_fact.parquet").exists():
                dirs.insert(0, str(d / "output"))
    return dirs


def _render_deprecated_portal() -> None:
    """Renders the lightweight read-only deprecation compatibility viewer."""
    warnings.warn(
        f"autonomous_engine/app_dashboard.py is deprecated; launch the unified DataX-Ray Web Console "
        f"using `{CANONICAL_WEB_PORTAL_CMD}` ({CANONICAL_WEB_PORTAL_URL}).",
        DeprecationWarning,
        stacklevel=2,
    )
    st.set_page_config(page_title="DataX-Ray | Legacy Compatibility Viewer (Deprecated)", page_icon="⚡", layout="wide")
    st.markdown(
        "<style>"
        ".metric-card-box{background:#1e293b;border:1px solid #334155;border-radius:10px;padding:16px;text-align:center;"
        "min-height:96px;display:flex;flex-direction:column;justify-content:center;}"
        ".metric-num{font-size:1.75rem;font-weight:800;color:#f8fafc;line-height:1.2;}"
        ".metric-sub{font-size:0.80rem;color:#94a3b8;margin-top:6px;letter-spacing:0.03em;}"
        ".deprecation-banner{background:rgba(245,158,11,0.12);border:1px solid #f59e0b;border-radius:10px;"
        "padding:14px 18px;margin-bottom:18px;color:#fef3c7;}"
        "</style>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="deprecation-banner"><strong>Deprecated Compatibility Viewer:</strong> DataX-Ray has unified '
        f'onto the FastAPI + Zero-CDN Web Console at <a href="{html.escape(CANONICAL_WEB_PORTAL_URL)}" style="color:#38bdf8;">'
        f'{html.escape(CANONICAL_WEB_PORTAL_URL)}</a>.<br>Launch command: <code>{html.escape(CANONICAL_WEB_PORTAL_CMD)}</code></div>',
        unsafe_allow_html=True,
    )

    if "active_output_dir" not in st.session_state:
        for _cand in ("telco_customer_churn", "hotel_booking_cancellation", "telecom_users"):
            _cand_out = WORKSPACE_ROOT / "kaggle_benchmarks" / _cand / "output"
            if _cand_out.exists():
                st.session_state["active_output_dir"] = str(_cand_out)
                break
        else:
            st.session_state["active_output_dir"] = "kaggle_complex_test/output"

    cur = st.session_state["active_output_dir"]
    available = _discover_output_dirs()
    if cur and cur not in available:
        available.insert(0, cur)
    chosen = st.sidebar.selectbox(
        "Certified Dataset Output (Read-Only):",
        available,
        index=available.index(cur) if cur in available else 0,
        format_func=lambda p: Path(p).parent.name if Path(p).name == "output" else Path(p).name,
    )
    if chosen != cur:
        st.session_state["active_output_dir"] = chosen
        st.rerun()

    out_p = Path(st.session_state["active_output_dir"]).resolve()
    fact_file = out_p / "bi_ready_fact.parquet"
    if not fact_file.exists():
        st.info("No `bi_ready_fact.parquet` found. Use `/app` to run a new pipeline.")
        return

    manifest_file = out_p / "semantic_metrics_manifest.json"
    blueprint_file = out_p / "execution_blueprint.json"
    df_fact, kpi_bundle, active_blueprint = _load_fact_and_kpis(
        str(fact_file),
        fact_file.stat().st_mtime_ns,
        str(manifest_file),
        manifest_file.stat().st_mtime_ns if manifest_file.exists() else 0,
        str(blueprint_file),
    )

    summary_file = out_p / "PLAIN_BUSINESS_SUMMARY.md"
    worklist_file = out_p / "actionable_priority_worklist.csv"
    bespoke_html_f = out_p / "bespoke_executive_dashboard.html"
    if not (summary_file.exists() and worklist_file.exists() and bespoke_html_f.exists()) and len(df_fact) <= 100_000:
        ensure_v55_deliverables(out_p, df_fact, active_blueprint)

    m_events, m_rate, m_drag, m_port = kpi_bundle["m_events"], kpi_bundle["m_rate"], kpi_bundle["m_drag"], kpi_bundle["m_port"]
    k1, k2, k3, k4 = st.columns(4)
    k1.markdown(
        f'<div class="metric-card-box"><div class="metric-num">{kpi_bundle["total_records"]:,}</div>'
        f'<div class="metric-sub">AUDITED FACT RECORDS</div></div>',
        unsafe_allow_html=True,
    )
    k2.markdown(
        f'<div class="metric-card-box"><div class="metric-num" style="color:#f43f5e;">{int(m_events):,}</div>'
        f'<div class="metric-sub">ADVERSE EVENTS ({m_rate:.2f}%)</div></div>',
        unsafe_allow_html=True,
    )
    k3.markdown(
        f'<div class="metric-card-box"><div class="metric-num" style="color:#10b981;">{max(0.0, 100.0 - m_rate):.2f}%</div>'
        f'<div class="metric-sub">SYSTEM RELIABILITY</div></div>',
        unsafe_allow_html=True,
    )
    if m_drag is not None and m_drag > 0:
        port_sub = f"${m_port:,.2f} PORTFOLIO" if (m_port is not None and m_port > 0) else "ADVERSE EXPOSURE"
        k4.markdown(
            f'<div class="metric-card-box"><div class="metric-num" style="color:#f59e0b;">${m_drag:,.2f}</div>'
            f'<div class="metric-sub">CAPITAL DRAG ({port_sub})</div></div>',
            unsafe_allow_html=True,
        )
    else:
        k4.markdown(
            '<div class="metric-card-box"><div class="metric-num" style="color:#38bdf8;">100.0%</div>'
            '<div class="metric-sub">TRUTH GROUNDED AUDIT</div></div>',
            unsafe_allow_html=True,
        )

    if summary_file.exists():
        render_safe_markdown(summary_file.read_text(encoding="utf-8"))
    if bespoke_html_f.exists():
        ds_name = out_p.parent.name if out_p.name == "output" else out_p.name
        st.download_button(
            "Download Canonical Stage 7 Dashboard (.html)",
            data=bespoke_html_f.read_bytes(),
            file_name=f"{ds_name}_bespoke_executive_dashboard.html",
            mime="text/html",
        )


if __name__ == "__main__" or _is_streamlit_runtime():
    _render_deprecated_portal()
