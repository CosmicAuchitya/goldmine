"""
=============================================================================
DATAX-RAY V8.0: MONTHLY TARGET & RUN-RATE PACE METER ("GOAL TRACKER")
=============================================================================
Lets founders & ops managers set custom targets per run/tenant:
  - Target Sales / Portfolio Volume (monetary datasets ONLY — zero fake $/₹!)
  - Max Allowed Problem / Failure Rate % (e.g., max 8.0% RTO / cancel / defect)
  - Max Allowed At-Risk Cash Cap (monetary datasets ONLY)
Computes live progress %, current daily run-rate (when date axis exists),
projected landing, gap-to-goal, required daily pace, and clear bilingual
ON_TRACK / WATCH / ACTION_NEEDED status with atomic JSON persistence.
=============================================================================
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

try:
    from .cashflow_udhaar_engine import _fmt_money_in
    from .proactive_anomaly_radar import _detect_primary_date_series
except ImportError:
    from cashflow_udhaar_engine import _fmt_money_in
    try:
        from proactive_anomaly_radar import _detect_primary_date_series
    except ImportError:
        def _detect_primary_date_series(df):
            return None, None


_GOALS_LOCK = threading.Lock()
_DEFAULT_GOALS_PATH = Path("runs/state/v8_goal_targets.json")


def _load_goals_store(store_path: Optional[Path] = None) -> Dict[str, Any]:
    p = Path(store_path) if store_path is not None else _DEFAULT_GOALS_PATH
    with _GOALS_LOCK:
        if not p.exists():
            return {}
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}


def save_goal_config(
    tenant_id: str,
    run_id: str,
    *,
    sales_target: Optional[float] = None,
    max_problem_rate_pct: Optional[float] = None,
    max_at_risk_budget: Optional[float] = None,
    horizon_days: int = 30,
    store_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Thread-safe atomic persistence for tenant/run goal settings."""
    p = Path(store_path) if store_path is not None else _DEFAULT_GOALS_PATH
    key = f"{str(tenant_id or 'default').strip()}::{str(run_id or 'default').strip()}"
    cfg = {
        "sales_target": round(float(sales_target), 2) if (sales_target is not None and float(sales_target) > 0) else None,
        "max_problem_rate_pct": round(max(0.1, min(100.0, float(max_problem_rate_pct))), 2) if max_problem_rate_pct is not None else None,
        "max_at_risk_budget": round(float(max_at_risk_budget), 2) if (max_at_risk_budget is not None and float(max_at_risk_budget) > 0) else None,
        "horizon_days": max(7, min(365, int(horizon_days or 30))),
        "updated_at": time.time(),
    }
    with _GOALS_LOCK:
        store: Dict[str, Any] = {}
        if p.exists():
            try:
                loaded = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    store = loaded
            except Exception:
                store = {}
        store[key] = cfg
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.parent / f".{p.name}.tmp"
        tmp.write_text(json.dumps(store, indent=2), encoding="utf-8")
        tmp.replace(p)
    return cfg


def evaluate_goal_pace(
    df: Optional[pd.DataFrame],
    executive_pulse: Dict[str, Any],
    *,
    tenant_id: str = "default",
    run_id: str = "default",
    goal_override: Optional[Dict[str, Any]] = None,
    store_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Computes live Goal & Run-Rate Pace Meter strictly honoring `is_financial`.
    If no custom goal has been saved yet, synthesizes sensible editable starter
    benchmarks (+15% revenue growth target, -25% lower problem rate target) so
    the user sees an instant actionable pace meter immediately!
    """
    pulse = executive_pulse or {}
    is_fin = bool(pulse.get("is_financial", False))
    sym = str(pulse.get("unit_symbol", "$")) if is_fin else ""

    total_vol = float(pulse.get("total_portfolio_volume", 0.0) or 0.0) if is_fin else 0.0
    total_drag = float(pulse.get("total_capital_drag", 0.0) or 0.0) if is_fin else 0.0
    actual_rate = float(pulse.get("overall_adverse_rate_pct", pulse.get("adverse_rate_pct", 0.0)) or 0.0)
    total_rec = int(pulse.get("total_records", 0) or 0)

    # Derive current period (latest month or span) daily run-rate when dates exist
    observed_days = 30
    recent_period_sales = total_vol
    recent_period_label = "Full Audited Period"
    has_date_pace = False
    if df is not None and not df.empty:
        d_col, dt_s = _detect_primary_date_series(df)
        if d_col and dt_s is not None and dt_s.notna().sum() >= 20:
            dt_valid = dt_s.dropna()
            span_days = max(1, int((dt_valid.max() - dt_valid.min()).days) + 1)
            has_date_pace = True
            # Measure latest 30-day window if multi-month dataset, else full span
            if span_days > 45:
                cutoff = dt_valid.max() - pd.Timedelta(days=29)
                m_30 = dt_s >= cutoff
                observed_days = 30
                recent_period_label = f"Last 30 Days ({cutoff.strftime('%Y-%m-%d')} → {dt_valid.max().strftime('%Y-%m-%d')})"
                m_col = pulse.get("monetary_col")
                if is_fin and m_col and m_col in df.columns:
                    recent_period_sales = float(pd.to_numeric(df.loc[m_30, m_col], errors="coerce").fillna(0.0).clip(lower=0.0).sum())
            else:
                observed_days = span_days
                recent_period_label = f"{span_days} Days Audited"

    # Load saved config or build smart default target
    key = f"{str(tenant_id or 'default').strip()}::{str(run_id or 'default').strip()}"
    saved_cfg = goal_override if goal_override is not None else _load_goals_store(store_path).get(key)
    is_custom_saved = saved_cfg is not None

    horizon_days = int((saved_cfg or {}).get("horizon_days") or 30)
    default_sales_tgt = round(max(recent_period_sales, total_vol / max(observed_days / 30.0, 1.0)) * 1.15, 2) if is_fin else None
    default_rate_cap = round(max(1.0, actual_rate * 0.75), 1)
    default_drag_cap = round(total_drag * 0.65, 2) if is_fin else None

    sales_target = (saved_cfg or {}).get("sales_target") if is_fin else None
    if is_fin and not sales_target:
        sales_target = default_sales_tgt
    max_rate_cap = (saved_cfg or {}).get("max_problem_rate_pct")
    if max_rate_cap is None:
        max_rate_cap = default_rate_cap
    max_drag_cap = (saved_cfg or {}).get("max_at_risk_budget") if is_fin else None
    if is_fin and not max_drag_cap:
        max_drag_cap = default_drag_cap

    gauges: List[Dict[str, Any]] = []

    # 1. Sales / Revenue Pace Gauge (strictly monetary only!)
    if is_fin and sales_target and sales_target > 0:
        actual_sales = recent_period_sales if has_date_pace else total_vol
        daily_pace = actual_sales / max(observed_days, 1)
        projected_val = daily_pace * horizon_days
        pct_achieved = min(200.0, (actual_sales / sales_target) * 100.0)
        gap_val = sales_target - actual_sales
        req_daily = max(0.0, sales_target / max(horizon_days, 1))
        extra_daily_needed = max(0.0, (sales_target - projected_val) / max(horizon_days, 1))
        status_s = "ON_TRACK" if pct_achieved >= 95.0 else ("WATCH" if pct_achieved >= 75.0 else "ACTION_NEEDED")
        gauges.append({
            "id": "sales_target",
            "title_en": f"{horizon_days}-Day Revenue / Sales Target",
            "title_hi": f"{horizon_days}-दिन बिक्री / रेवेन्यू टारगेट",
            "status": status_s,
            "progress_pct": round(min(100.0, pct_achieved), 1),
            "actual_raw": round(actual_sales, 2),
            "target_raw": round(sales_target, 2),
            "actual_fmt": _fmt_money_in(actual_sales, sym),
            "target_fmt": _fmt_money_in(sales_target, sym),
            "daily_pace_fmt": f"{_fmt_money_in(daily_pace, sym)}/day",
            "required_daily_fmt": f"{_fmt_money_in(req_daily, sym)}/day",
            "insight_en": (
                f"Target achieved ({pct_achieved:.1f}%) — running at {_fmt_money_in(daily_pace, sym)}/day."
                if gap_val <= 0 else
                f"At {_fmt_money_in(daily_pace, sym)}/day, gap to target is {_fmt_money_in(gap_val, sym)} — need +{_fmt_money_in(extra_daily_needed, sym)}/day to hit {_fmt_money_in(sales_target, sym)}."
            ),
            "insight_hi": (
                f"टारगेट पूरा ({pct_achieved:.1f}%) — आपकी रफ़्तार {_fmt_money_in(daily_pace, sym)}/दिन चल रही है।"
                if gap_val <= 0 else
                f"{_fmt_money_in(daily_pace, sym)}/दिन के पेस पर {_fmt_money_in(gap_val, sym)} की कमी है — टारगेट के लिए रोज़ +{_fmt_money_in(extra_daily_needed, sym)} अतिरिक्त चाहिए।"
            ),
        })

    # 2. Max Problem Rate Guardrail Gauge (Works for ALL monetary & non-monetary datasets!)
    rate_gap = round(actual_rate - float(max_rate_cap), 2)
    if rate_gap <= 0:
        r_status = "ON_TRACK"
        r_prog = 100.0
        r_en = f"Healthy! Current problem rate ({actual_rate:.2f}%) is safely below your {max_rate_cap:.1f}% limit."
        r_hi = f"शानदार! मौजूदा समस्या दर ({actual_rate:.2f}%) आपकी तय सीमा ({max_rate_cap:.1f}%) के अंदर सुरक्षित है।"
    else:
        r_status = "WATCH" if rate_gap <= 3.0 else "ACTION_NEEDED"
        r_prog = round(max(10.0, min(95.0, (float(max_rate_cap) / max(actual_rate, 0.01)) * 100.0)), 1)
        r_en = f"Above limit by +{rate_gap:.2f} pp ({actual_rate:.2f}% actual vs {max_rate_cap:.1f}% max) — execute Plan A to close gap."
        r_hi = f"तय सीमा से +{rate_gap:.2f} pp ऊपर ({actual_rate:.2f}% असल बनाम {max_rate_cap:.1f}% सीमा) — Plan A से इसे नीचे लाएँ।"

    gauges.append({
        "id": "max_problem_rate",
        "title_en": "Max Allowed Problem Rate Ceiling",
        "title_hi": "अधिकतम समस्या दर सीमा",
        "status": r_status,
        "progress_pct": r_prog,
        "actual_raw": round(actual_rate, 2),
        "target_raw": round(float(max_rate_cap), 2),
        "actual_fmt": f"{actual_rate:.2f}%",
        "target_fmt": f"<= {float(max_rate_cap):.1f}%",
        "insight_en": r_en,
        "insight_hi": r_hi,
    })

    # 3. Max At-Risk Cash Budget Ceiling (Monetary datasets only!)
    if is_fin and max_drag_cap and max_drag_cap > 0:
        d_gap = total_drag - max_drag_cap
        d_status = "ON_TRACK" if d_gap <= 0 else ("WATCH" if d_gap <= max_drag_cap * 0.25 else "ACTION_NEEDED")
        d_prog = 100.0 if d_gap <= 0 else round(max(10.0, min(95.0, (max_drag_cap / max(total_drag, 1.0)) * 100.0)), 1)
        gauges.append({
            "id": "max_at_risk_budget",
            "title_en": "At-Risk Cash Exposure Ceiling",
            "title_hi": "खतरे में पैसे की अधिकतम सीमा",
            "status": d_status,
            "progress_pct": d_prog,
            "actual_raw": round(total_drag, 2),
            "target_raw": round(max_drag_cap, 2),
            "actual_fmt": _fmt_money_in(total_drag, sym),
            "target_fmt": f"<= {_fmt_money_in(max_drag_cap, sym)}",
            "insight_en": (
                f"Exposure ({_fmt_money_in(total_drag, sym)}) is within your {_fmt_money_in(max_drag_cap, sym)} safety cap."
                if d_gap <= 0 else
                f"Over budget by {_fmt_money_in(d_gap, sym)} — recover top leaks from Call List to get back under {_fmt_money_in(max_drag_cap, sym)}."
            ),
            "insight_hi": (
                f"खतरे की रकम ({_fmt_money_in(total_drag, sym)}) आपकी {_fmt_money_in(max_drag_cap, sym)} सीमा के भीतर है।"
                if d_gap <= 0 else
                f"बजट सीमा से {_fmt_money_in(d_gap, sym)} ज़्यादा रिस्क — Call List के टॉप केस रिकवर करें।"
            ),
        })

    statuses = [g["status"] for g in gauges]
    overall = "ACTION_NEEDED" if "ACTION_NEEDED" in statuses else ("WATCH" if "WATCH" in statuses else "ON_TRACK")

    return {
        "version": "8.0",
        "is_financial": is_fin,
        "currency_symbol": sym,
        "is_custom_saved": is_custom_saved,
        "overall_status": overall,
        "recent_period_label": recent_period_label,
        "observed_days": observed_days,
        "total_records": total_rec,
        "active_config": {
            "sales_target": sales_target,
            "max_problem_rate_pct": max_rate_cap,
            "max_at_risk_budget": max_drag_cap,
            "horizon_days": horizon_days,
        },
        "gauges": gauges,
    }


__all__ = ["save_goal_config", "evaluate_goal_pace"]
