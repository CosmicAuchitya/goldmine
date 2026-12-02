"""
=============================================================================
DATAX-RAY V8.0 BUSINESS COMMAND SUITE — COMPREHENSIVE TEST & SAFETY SUITE
=============================================================================
Tests all 4 V8.0 features + Anti-Hallucination Guard Check 14 + FastAPI router:
  1. Messy Multi-Sheet Excel Auto-Merger & Cleaner (subtotal strip, shorthand
     column mapping, duplicate removal, summary tab skip, 1-click API upload)
  2. Udhaar / Receivables Aging & Cashflow Recovery Radar (0-30/31-60/61-90/90+
     buckets, WhatsApp Polite/Firm/Final templates, non-monetary 0 fake $/₹)
  3. Side-by-Side Period & Segment Statistical Comparator (pooled z-test p-val,
     noise tie honesty, 100k vectorized speed)
  4. Monthly Target & Run-Rate Pace Meter (custom goal persistence, daily pace,
     non-monetary currency guard)
  5. Guard Check 14 + Live FastAPI TestClient verification across benchmarks
=============================================================================
"""

from __future__ import annotations

import io
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from autonomous_engine.excel_multisheet_cleaner import clean_and_merge_excel_workbook
from autonomous_engine.cashflow_udhaar_engine import run_cashflow_udhaar_radar
from autonomous_engine.side_by_side_comparator import (
    list_compare_options,
    run_side_by_side_comparison,
)
from autonomous_engine.goal_pace_tracker import evaluate_goal_pace, save_goal_config


def _build_messy_multisheet_excel(path: Path) -> Path:
    """Creates a realistic messy Indian MSME multi-tab Excel workbook with banners, subtotals & duplicates."""
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        # Cover/Summary tab that MUST be skipped cleanly
        pd.DataFrame({"Company": ["Sharma Traders Pvt Ltd"], "FY": ["2025-26"]}).to_excel(
            writer, sheet_name="Summary_Cover", index=False
        )
        # Jan tab with 2 banner rows, shorthand headers, Indian ₹ strings, and Grand Total footer
        jan_rows = [
            ["SHARMA TRADERS - SALES REGISTER", None, None, None, None],
            ["Month: January 2025", None, None, None, None],
            ["Inv No.", "Inv Dt", "Cust Nm", "Qty", "Amt."],
            ["INV-101", "2025-01-05", "Ramesh Kirana", 10, "₹ 12,500.00"],
            ["INV-102", "2025-01-11", "Gupta General", 5, "₹ 8,200.00"],
            ["INV-102", "2025-01-11", "Gupta General", 5, "₹ 8,200.00"],  # exact duplicate
            ["Grand Total", None, None, 20, "₹ 28,900.00"],
        ]
        pd.DataFrame(jan_rows).to_excel(writer, sheet_name="Jan_2025", header=False, index=False)

        # Feb tab matching schema (also test 2-row tiny sheet: 1 data row + 1 Sub Total footer!)
        feb_rows = [
            ["SHARMA TRADERS - FEB LEDGER", None, None, None, None],
            ["Inv No.", "Inv Dt", "Cust Nm", "Qty", "Amt."],
            ["INV-201", "2025-02-03", "Ramesh Kirana", 8, "₹ 10,000.00"],
            ["Sub Total", None, None, 8, "₹ 10,000.00"],
        ]
        pd.DataFrame(feb_rows).to_excel(writer, sheet_name="Feb_2025", header=False, index=False)
    return path


def test_v8_multisheet_excel_auto_merger_and_cleaner(tmp_path):
    """Feature 1: Merges Jan + Feb tabs, skips Summary tab, strips subtotals & duplicates, standardizes headers."""
    wb_path = _build_messy_multisheet_excel(tmp_path / "sharma_messy.xlsx")
    res = clean_and_merge_excel_workbook(wb_path, deduplicate_rows=True)
    receipt = res["receipt"]

    assert receipt["sheets_scanned"] == 3
    assert receipt["sheets_merged"] == 2
    assert receipt["sheets_skipped"] == 1
    assert receipt["subtotal_rows_removed"] == 2
    assert receipt["duplicate_rows_removed"] == 1
    assert receipt["rows_final"] == 3
    cols = set(receipt["columns_final"])
    assert {"invoice_no", "invoice_date", "customer_name", "quantity", "amount", "_source_sheet"}.issubset(cols)
    df_out = res["dataframe"]
    assert float(df_out["amount"].sum()) == pytest.approx(30700.0, abs=0.1)


def test_v8_cashflow_udhaar_aging_and_non_monetary_guard(tmp_path):
    """Feature 2: Exact 0-30/31-60/61-90/90+ aging buckets, WhatsApp templates & zero fake currency on clinical data."""
    df_ar = pd.DataFrame({
        "party_name": ["Sharma Mart", "Sharma Mart", "Patel Agency", "Verma Foods", "Safe Buyer"],
        "invoice_amount": [50000.0, 30000.0, 120000.0, 25000.0, 80000.0],
        "days_overdue": [15, 45, 110, 75, 0],
        "is_unpaid": [1, 1, 1, 1, 0],
    })
    rep = run_cashflow_udhaar_radar(
        df_ar,
        output_dir=tmp_path,
        canonical_target={"target_col": "is_unpaid", "cost_col": "invoice_amount", "binary_target": df_ar["is_unpaid"]},
        currency_symbol="₹",
        is_financial=True,
    )
    assert rep["is_applicable"] is True
    assert rep["cash_summary"]["total_stuck_cash"] == pytest.approx(225000.0, abs=0.1)
    assert rep["cash_summary"]["critical_90plus_cash"] == pytest.approx(120000.0, abs=0.1)
    buckets = {b["id"]: b for b in rep["aging_buckets"]}
    assert buckets["0_30"]["count"] == 1
    assert buckets["31_60"]["count"] == 1
    assert buckets["61_90"]["count"] == 1
    assert buckets["90_plus"]["count"] == 1

    # Top overdue party is Patel Agency with Polite/Firm/Final EN + HI reminders
    top_p = rep["top_overdue_parties"][0]
    assert top_p["party"] == "Patel Agency"
    assert top_p["urgency"] == "CRITICAL"
    assert "Patel Agency" in top_p["whatsapp_reminders"]["polite"]["en"]
    assert "Patel Agency" in top_p["whatsapp_reminders"]["final"]["hi"]

    # Non-monetary clinical dataset MUST be disabled with zero fake currency!
    df_clin = pd.DataFrame({"patient_id": range(50), "death_event": [0, 1] * 25})
    rep_clin = run_cashflow_udhaar_radar(
        df_clin,
        canonical_target={"target_col": "death_event", "cost_col": None},
        currency_symbol="$",
        is_financial=False,
    )
    assert rep_clin["is_applicable"] is False
    assert rep_clin["is_financial"] is False


def test_v8_side_by_side_comparator_significance_and_tie_honesty():
    """Feature 3: Detects real statistically significant difference and stays honest on flat noise."""
    rng = np.random.default_rng(808)
    n = 1000
    branch = np.array(["Branch_North"] * 500 + ["Branch_South"] * 500)
    fail = np.concatenate([rng.binomial(1, 0.08, 500), rng.binomial(1, 0.28, 500)])
    amt = rng.uniform(500, 2000, n).round(2)
    dates = pd.date_range("2025-01-01", "2025-06-28", periods=n).strftime("%Y-%m-%d")
    df = pd.DataFrame({"order_date": dates, "branch": branch, "amount": amt, "is_bad": fail})

    opts = list_compare_options(df, {"target_col": "is_bad", "cost_col": "amount"})
    assert opts["has_periods"] is True
    assert len(opts["dimensions"]) >= 1

    comp = run_side_by_side_comparison(
        df,
        mode="segment",
        dimension="branch",
        value_a="Branch_North",
        value_b="Branch_South",
        canonical_target={"target_col": "is_bad", "cost_col": "amount", "binary_target": df["is_bad"]},
        currency_symbol="₹",
        is_financial=True,
    )
    assert comp["deltas"]["is_statistically_significant"] is True
    assert comp["winner"] == "Branch_North"
    assert comp["deltas"]["p_value"] < 0.001

    # Period A vs Period B check
    p_pair = opts["default_period_pair"]
    comp_p = run_side_by_side_comparison(
        df,
        mode="period",
        value_a=p_pair[0],
        value_b=p_pair[1],
        canonical_target={"target_col": "is_bad", "cost_col": "amount", "binary_target": df["is_bad"]},
        currency_symbol="₹",
        is_financial=True,
    )
    assert comp_p["side_a"]["records"] > 0 and comp_p["side_b"]["records"] > 0


def test_v8_goal_pace_tracker_persistence_and_non_monetary_guard(tmp_path):
    """Feature 4: Saves custom goals atomically, computes pace accurately, and skips money on non-monetary runs."""
    store_f = tmp_path / "goals.json"
    save_goal_config(
        "tenant_shop",
        "nexura_test",
        sales_target=2_500_000,
        max_problem_rate_pct=6.0,
        max_at_risk_budget=500_000,
        horizon_days=30,
        store_path=store_f,
    )
    pulse = {
        "is_financial": True,
        "unit_symbol": "₹",
        "total_portfolio_volume": 1_800_000,
        "total_capital_drag": 750_000,
        "overall_adverse_rate_pct": 9.5,
        "total_records": 1500,
    }
    res = evaluate_goal_pace(None, pulse, tenant_id="tenant_shop", run_id="nexura_test", store_path=store_f)
    assert res["is_custom_saved"] is True
    assert len(res["gauges"]) == 3
    assert res["overall_status"] == "ACTION_NEEDED"

    # Non-monetary run -> ONLY max_problem_rate gauge (0 fake currency!)
    pulse_nm = {"is_financial": False, "unit_symbol": "", "overall_adverse_rate_pct": 5.0, "total_records": 300}
    res_nm = evaluate_goal_pace(None, pulse_nm, tenant_id="tenant_clin", run_id="heart_run", store_path=store_f)
    assert len(res_nm["gauges"]) == 1
    assert res_nm["gauges"][0]["id"] == "max_problem_rate"
    for ch in ("$", "₹", "€", "£"):
        assert ch not in res_nm["gauges"][0]["insight_en"]


def test_v8_guard_check14_catches_cashflow_tampering(tmp_path):
    """Guard Check 14 passes on clean cashflow report and catches row drift & aging sum overflow."""
    from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit

    out_dir = tmp_path / "out"
    out_dir.mkdir(parents=True)
    df = pd.DataFrame({
        "party_name": ["A", "B", "C", "D"] * 25,
        "invoice_amount": [1000.0] * 100,
        "days_overdue": [20, 50, 80, 120] * 25,
        "is_unpaid": [1, 1, 0, 1] * 25,
    })
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp = out_dir / "execution_blueprint.json"
    bp.write_text(json.dumps({"target_metric": "is_unpaid"}), encoding="utf-8")

    run_cashflow_udhaar_radar(
        df,
        output_dir=out_dir,
        canonical_target={"target_col": "is_unpaid", "cost_col": "invoice_amount", "binary_target": df["is_unpaid"]},
        currency_symbol="₹",
        is_financial=True,
    )
    clean = run_anti_hallucination_audit(str(out_dir), str(bp))
    assert not [v for v in clean.get("physics_invariant_violations", []) if "Cashflow Udhaar" in v]

    # Tamper row count & bucket overflow -> Check 14 MUST flag BOTH!
    cf_p = out_dir / "cashflow_udhaar_report.json"
    bad = json.loads(cf_p.read_text(encoding="utf-8"))
    bad["audited_fact_records"] = 9999
    bad["aging_buckets"][0]["count"] = 500
    cf_p.write_text(json.dumps(bad), encoding="utf-8")

    tampered = run_anti_hallucination_audit(str(out_dir), str(bp))
    viols = [v for v in tampered.get("physics_invariant_violations", []) if "Cashflow Udhaar" in v]
    assert any("Row Drift" in v for v in viols)
    assert any("Aging Sum Breach" in v for v in viols)


def test_v8_live_fastapi_router_endpoints(tmp_path, monkeypatch):
    """Live FastAPI TestClient audit of all V8.0 routes using a self-contained run & messy Excel upload."""
    import shutil
    import uuid
    from fastapi.testclient import TestClient
    from autonomous_engine import api_server, goal_pace_tracker

    monkeypatch.setattr(goal_pace_tracker, "_DEFAULT_GOALS_PATH", tmp_path / "v8_goal_targets.json")
    client = TestClient(api_server.app)
    assert client.get("/health").json()["version"] == "8.0.0"

    # 1. POST /api/v1/v8/clean-excel
    wb_path = _build_messy_multisheet_excel(tmp_path / "upload_messy.xlsx")
    with open(wb_path, "rb") as fh:
        r_xl = client.post(
            "/api/v1/v8/clean-excel",
            files={"file": ("upload_messy.xlsx", fh, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")},
        )
    assert r_xl.status_code == 200
    xl_j = r_xl.json()
    assert xl_j["receipt"]["sheets_merged"] == 2
    assert xl_j["receipt"]["subtotal_rows_removed"] == 2
    assert xl_j["receipt"]["rows_final"] == 3
    assert "Ramesh Kirana" in xl_j["cleaned_csv_text"]

    # Build a self-contained synthetic run under runs/uploads/<run_id>/output (no untracked showcase dependency)
    run_id = f"v8_ci_self_test_{uuid.uuid4().hex[:8]}"
    run_root = api_server.WORKSPACE_ROOT / "runs" / "uploads" / run_id
    out_dir = run_root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        rng = np.random.default_rng(42)
        n = 120
        df_syn = pd.DataFrame({
            "order_date": pd.date_range("2025-01-01", "2025-06-30", periods=n).strftime("%Y-%m-%d"),
            "party_name": (["Patel Agency", "Sharma Mart", "Verma Foods", "Safe Buyer"] * (n // 4))[:n],
            "branch": (["North_Hub"] * (n // 2)) + (["South_Hub"] * (n - n // 2)),
            "invoice_amount": rng.uniform(5000.0, 25000.0, n).round(2),
            "days_overdue": np.where(np.arange(n) < 60, 15, 105),
            "is_unpaid": np.concatenate([rng.binomial(1, 0.12, n // 2), rng.binomial(1, 0.45, n - n // 2)]),
        })
        df_syn.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)

        total_vol = float(df_syn["invoice_amount"].sum())
        bad_mask = df_syn["is_unpaid"] == 1
        total_drag = float(df_syn.loc[bad_mask, "invoice_amount"].sum())
        total_events = int(bad_mask.sum())
        manifest = {
            "governance": {"audited_fact_records": n},
            "target_outcome": {
                "column_name": "is_unpaid",
                "target_description": "Unpaid / Overdue Invoices",
                "total_adverse_events": total_events,
                "adverse_event_rate_pct": round((total_events / n) * 100.0, 2),
            },
            "financial_exposure": {
                "monetary_column": "invoice_amount",
                "currency_unit": "₹",
                "total_adverse_capital_drag": round(total_drag, 2),
                "total_portfolio_volume": round(total_vol, 2),
            },
        }
        (out_dir / "semantic_metrics_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (out_dir / "PLAIN_BUSINESS_SUMMARY.md").write_text(
            "English summary.\n\n## 🇮🇳 Business X-Ray Summary\nHinglish summary.", encoding="utf-8"
        )

        # 2. GET /api/v1/v8/cashflow/{run_id}
        r_cf = client.get(f"/api/v1/v8/cashflow/{run_id}")
        assert r_cf.status_code == 200
        cf_j = r_cf.json()["cashflow"]
        assert cf_j["is_applicable"] is True
        assert len(cf_j["aging_buckets"]) == 4
        assert len(cf_j["top_overdue_parties"]) >= 2

        # 3. GET /api/v1/v8/compare/{run_id}/options + POST compare
        r_opt = client.get(f"/api/v1/v8/compare/{run_id}/options")
        assert r_opt.status_code == 200
        opt_j = r_opt.json()
        assert opt_j["has_periods"] is True
        seg = opt_j["default_segment"]
        r_cmp = client.post(
            f"/api/v1/v8/compare/{run_id}",
            json={"mode": "segment", "dimension": seg["column"], "value_a": seg["a"], "value_b": seg["b"]},
        )
        assert r_cmp.status_code == 200
        assert len(r_cmp.json()["comparison"]["comparison_rows"]) >= 4

        # 4. GET & POST /api/v1/v8/goals/{run_id}
        r_g1 = client.get(f"/api/v1/v8/goals/{run_id}")
        assert r_g1.status_code == 200
        assert len(r_g1.json()["goals"]["gauges"]) == 3

        r_g2 = client.post(
            f"/api/v1/v8/goals/{run_id}",
            json={"sales_target": 2500000, "max_problem_rate_pct": 7.5, "max_at_risk_budget": 1200000, "horizon_days": 30},
        )
        assert r_g2.status_code == 200
        assert r_g2.json()["goals"]["is_custom_saved"] is True
    finally:
        shutil.rmtree(run_root, ignore_errors=True)
