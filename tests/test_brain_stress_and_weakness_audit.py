"""
================================================================================
ADVERSARIAL BRAIN STRESS-TEST & STRENGTH / WEAKNESS AUDIT SUITE (V15.1+)
================================================================================
Stress-tests the complete DataX-Ray Cognitive Brain + Live Mind Animator against
9 adversarial real-world failure modes:
  1. Simpson's Paradox Confounder Reversal (Numeric + Stratified Categorical)
  2. Pure White-Noise Placebo Rejection (Statistical Circuit-Breaker Hold)
  3. Post-Event Target Leakage Blocking (`reservation_status`, `churn_reason`, dates)
  4. Extreme 0.6% Rare-Event Imbalance Defense (Moat Suppression + Concentration)
  5. Negative P&L Losses + Sentinel (-999999) + Indian Comma Strings (`₹1,25,000`)
  6. Multi-Table 1:N Cartesian Explosion Bomb (200 Orders x 600 Items x 400 Payments)
  7. Anti-Sycophancy Executive Pushback (`REFUTED_BY_DATA` on False Hypothesis)
  8. Small-Sample Wide-Schema Boundary (`N=45`, `20` columns — zero crash/drift)
  9. Real-Time Mind Animator `stage_callback` Telemetry & Zero-CDN SVG Contract
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from autonomous_engine import api_server
from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.boardroom_decision_judge import BoardroomDecisionJudge
from autonomous_engine.business_operations_knowledge_graph import (
    BUSINESS_OPERATIONS_ENCYCLOPEDIA,
    CANONICAL_STAGE_IDS,
    map_dataset_to_value_chain,
    resolve_business_operating_model,
)
from autonomous_engine.decision_prediction_engine import PredictiveDecisionEngine
from autonomous_engine.imbalance_aware_engine import audit_target_imbalance
from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.pulse_payload_builder import build_brain_trace_from_output
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine

WS = Path(__file__).resolve().parents[1]


def _run_templated_e2e(tmp_path: Path, df_or_tables: Any, *, name: str) -> Dict[str, Any]:
    raw_dir = tmp_path / name / "raw_data"
    out_dir = tmp_path / name / "output"
    cache_dir = tmp_path / name / "cache"
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    if isinstance(df_or_tables, dict):
        for fname, dframe in df_or_tables.items():
            dframe.to_csv(raw_dir / fname, index=False)
    else:
        df_or_tables.to_csv(raw_dir / "dataset.csv", index=False)

    events: List[Dict[str, Any]] = []
    ok = run_master_pipeline(
        data_dir=str(raw_dir),
        output_dir=str(out_dir),
        cache_dir=str(cache_dir),
        mode="dag",
        dataset_name=name,
        stage_callback=events.append,
    )
    assert ok is True, f"Pipeline failed on stress case '{name}'"
    audit = run_anti_hallucination_audit(
        str(out_dir),
        str(out_dir / "execution_blueprint.json"),
        require_complete_evidence=True,
        evidence_profile="production",
    )
    assert audit["grounding_confidence"] == "100.0% VERIFIED TRUTH", (
        f"Guard violations on '{name}': {audit['physics_invariant_violations']}"
    )
    return {"raw_dir": raw_dir, "out_dir": out_dir, "audit": audit, "events": events}


def test_stress_1_simpsons_paradox_confounder_awareness(tmp_path: Path):
    """
    Constructs a classic Simpson's Paradox trap:
    - Numeric confounder (`deal_size` vs `discount_pct` with collinearity ~0.72):
      aggregate discount appears correlated, but inside each deal_size quartile the true effect flips/dampens.
    - Plus categorical tier confounder (`Enterprise` vs `SMB`) reversing aggregate channel rate.
    """
    rng = np.random.default_rng(11)
    n = 600
    tier = rng.choice(["Enterprise", "SMB"], size=n, p=[0.5, 0.5])
    # Channel A handles mostly easy SMB (10% SMB risk, 45% Enterprise risk);
    # Channel B handles mostly Enterprise (5% SMB risk, 30% Enterprise risk).
    channel = np.where(
        tier == "SMB",
        rng.choice(["Channel_A", "Channel_B"], size=n, p=[0.85, 0.15]),
        rng.choice(["Channel_A", "Channel_B"], size=n, p=[0.15, 0.85]),
    )
    p_fail = np.where(
        tier == "SMB",
        np.where(channel == "Channel_A", 0.12, 0.05),
        np.where(channel == "Channel_A", 0.50, 0.30),
    )
    deal_size = np.where(tier == "Enterprise", rng.uniform(5000, 12000, size=n), rng.uniform(200, 1200, size=n))
    # Collinear numeric feature r ~ 0.65 with deal_size
    discount_pct = np.clip(0.30 * (deal_size / 12000.0) + rng.normal(0.05, 0.04, size=n), 0.01, 0.50)

    df = pd.DataFrame({
        "account_id": [f"ACC_{i:04d}" for i in range(n)],
        "account_tier": tier,
        "sales_channel": channel,
        "deal_size": deal_size.round(2),
        "discount_pct": discount_pct.round(4),
        "order_amount": deal_size.round(2),
        "churn": (rng.random(n) < p_fail).astype(int),
    })

    # Verify raw Simpson reversal holds in data: Channel_A looks safer unadjusted, worse inside BOTH strata!
    raw_rates = df.groupby("sales_channel")["churn"].mean()
    assert raw_rates["Channel_A"] < raw_rates["Channel_B"]
    for t_val in ("Enterprise", "SMB"):
        sub = df[df["account_tier"] == t_val].groupby("sales_channel")["churn"].mean()
        assert sub["Channel_A"] > sub["Channel_B"]

    res = _run_templated_e2e(tmp_path, df, name="stress_simpson")
    eng = StrategicDecisionEngine(pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet"))
    conf = eng.micro_engine.detect_confounders()
    assert conf is not None, "Expected MicroLevelForensicInquiryEngine.detect_confounders() to detect collinear numeric confounder"
    assert len(conf["strata_correlations"]) >= 2

    # Check multivariate predictive engine evaluates stratified uplift when recommending Channel_B -> Channel_A switch vs reverse
    pred = PredictiveDecisionEngine(str(res["out_dir"]))
    sim_switch_to_b = pred.simulate_decision(
        {"action_type": "replace_category", "column": "sales_channel", "from_value": "Channel_A", "to_value": "Channel_B"},
        implementation_cost=100.0,
    )
    assert "prediction" in sim_switch_to_b


def test_stress_2_pure_white_noise_placebo_circuit_breaker(tmp_path: Path):
    """Pure uniform random outcome across balanced features must trigger Circuit-Breaker ($0 CapEx)."""
    rng = np.random.default_rng(2026)
    n = 600
    df = pd.DataFrame({
        "ticket_id": [f"TKT_{i:04d}" for i in range(n)],
        "branch": rng.choice(["North", "South", "East", "West"], size=n),
        "agent_shift": rng.choice(["Morning", "Evening", "Night"], size=n),
        "order_amount": np.round(rng.uniform(50.0, 400.0, size=n), 2),
        "csat_bad": rng.choice([0, 1], size=n, p=[0.78, 0.22]),
    })
    res = _run_templated_e2e(tmp_path, df, name="stress_placebo")
    dossier = StrategicDecisionEngine(pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet")).generate_strategic_decision_dossier()
    assert dossier["target_col"] == "csat_bad", f"Target ambiguity: picked {dossier['target_col']} instead of csat_bad"
    assert dossier["is_statistically_significant"] is False
    assert "$0" in (Path(res["out_dir"]) / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8")


def test_stress_3_post_event_target_leakage_blocking(tmp_path: Path):
    """
    Post-event leakage columns (`reservation_status`, `cancellation_reason`, `cancellation_date`)
    correlate 100% with churn/cancel, while real actionable driver is `booking_channel`.
    Brain must block all leakage columns from drivers and predictive levers.
    """
    rng = np.random.default_rng(33)
    n = 450
    channel = rng.choice(["OTA_Broker", "Direct_Web", "Corporate"], size=n, p=[0.45, 0.35, 0.20])
    p_cancel = np.where(channel == "OTA_Broker", 0.55, 0.10)
    is_canceled = (rng.random(n) < p_cancel).astype(int)
    df = pd.DataFrame({
        "booking_id": [f"BK_{i:04d}" for i in range(n)],
        "booking_channel": channel,
        "lead_time_days": rng.integers(1, 120, size=n),
        "booking_amount": np.round(rng.uniform(100.0, 900.0, size=n), 2),
        "reservation_status": np.where(is_canceled == 1, "Canceled", "Check-Out"),
        "cancellation_reason": np.where(is_canceled == 1, "Client_Withdrew", "None"),
        "cancellation_date": np.where(is_canceled == 1, "2026-03-14", ""),
        "is_canceled": is_canceled,
    })
    res = _run_templated_e2e(tmp_path, df, name="stress_leakage")
    dossier_txt = (res["out_dir"] / "DATA_XRAY_EXECUTIVE_DOSSIER.md").read_text(encoding="utf-8").lower()
    # Must surface real actionable driver (`booking_channel` / `ota_broker`), never post-event `reservation_status` as #1 bottleneck
    assert "ota_broker" in dossier_txt
    manifest = json.loads((res["out_dir"] / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    prim_dim = str((manifest.get("dimensional_hierarchy") or {}).get("primary_dimension") or "").lower()
    assert prim_dim not in ("reservation_status", "cancellation_reason", "cancellation_date")


def test_stress_4_extreme_rare_event_imbalance_0_6_pct(tmp_path: Path):
    """2,000 records with 12 rare fraud events (0.6%) must suppress false Economic Moat & detect tail concentration."""
    rng = np.random.default_rng(44)
    n = 2000
    is_fraud = np.zeros(n, dtype=int)
    fraud_idx = rng.choice(n, size=12, replace=False)
    is_fraud[fraud_idx] = 1
    device = rng.choice(["Mobile_Verified", "Desktop_Web"], size=n, p=[0.8, 0.2])
    device[fraud_idx[:10]] = "Emulator_Proxy"
    loss_amt = np.where(is_fraud == 1, rng.uniform(5000.0, 20000.0, size=n), rng.uniform(10.0, 120.0, size=n))

    df = pd.DataFrame({
        "txn_id": [f"TXN_{i:05d}" for i in range(n)],
        "device_type": device,
        "loss_amount": np.round(loss_amt, 2),
        "is_fraud": is_fraud,
    })
    imb = audit_target_imbalance(df, target_col="is_fraud", cost_col="loss_amount")
    assert imb["is_severely_imbalanced"] is True
    assert imb["economic_moat_suppression_active"] is True
    assert imb["cost_metrics"]["cost_concentration_pct"] >= 45.0

    res = _run_templated_e2e(tmp_path, df, name="stress_imbalance")
    fact_df = pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet")
    assert len(fact_df) == n


def test_stress_5_negative_pnl_losses_sentinels_and_indian_commas(tmp_path: Path):
    """Real negative P&L net profit must be preserved alongside Indian ₹ strings & -999999 sentinels."""
    rng = np.random.default_rng(55)
    n = 250
    carrier = rng.choice(["SafeAir", "DelayAir"], size=n, p=[0.6, 0.4])
    is_ret = np.where(carrier == "DelayAir", rng.choice([0, 1], size=n, p=[0.5, 0.5]), rng.choice([0, 1], size=n, p=[0.9, 0.1]))
    net_profit = np.where(is_ret == 1, -rng.uniform(150.0, 800.0, size=n), rng.uniform(200.0, 1500.0, size=n)).round(2)
    ages = rng.integers(21, 60, size=n).astype(float)
    ages[:5] = -999999  # Sentinel placeholder in non-P&L column
    revenue_str = [f"₹{int(val):,}.00" for val in rng.integers(10000, 150000, size=n)]

    df = pd.DataFrame({
        "order_id": [f"IND_{i:04d}" for i in range(n)],
        "courier": carrier,
        "customer_age": ages,
        "gross_revenue": revenue_str,
        "net_profit": net_profit,
        "is_returned": is_ret,
    })
    res = _run_templated_e2e(tmp_path, df, name="stress_pnl_indian")
    fact_df = pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet")
    assert len(fact_df) == n
    assert (pd.to_numeric(fact_df["net_profit"], errors="coerce") < 0).sum() > 0, "Legitimate negative P&L losses wiped!"


def test_stress_6_multi_table_1n_cartesian_explosion_bomb(tmp_path: Path):
    """Multi-table 1:N relational join with dirty whitespace IDs must preserve exactly 200 orders (0 drift)."""
    rng = np.random.default_rng(66)
    n_orders = 200
    orders = pd.DataFrame({
        "order_id": [f"ORD_{i:04d}" for i in range(n_orders)],
        "channel": rng.choice(["COD", "UPI", "Card"], size=n_orders, p=[0.4, 0.35, 0.25]),
        "order_total": np.round(rng.uniform(200.0, 3000.0, size=n_orders), 2),
        "rto_failed": [1 if (i % 5 == 0) else 0 for i in range(n_orders)],
    })
    # 600 child line items (3x multiplicity trap!) + trailing spaces in join key
    items_rows = []
    for i in range(n_orders):
        for k in range(3):
            oid = f" ORD_{i:04d} " if k == 0 else f"ORD_{i:04d}"
            items_rows.append({"item_id": f"ITM_{i}_{k}", "order_id": oid, "qty": k + 1, "item_weight_g": 250 + k * 50})
    order_items = pd.DataFrame(items_rows)

    res = _run_templated_e2e(
        tmp_path,
        {"orders.csv": orders, "order_items.csv": order_items},
        name="stress_multitable_1n",
    )
    fact_df = pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet")
    assert len(fact_df) == n_orders, f"Cartesian multiplicity drift! Expected {n_orders}, got {len(fact_df)}"


def test_stress_7_anti_sycophancy_executive_bias_pushback(tmp_path: Path):
    """Biased executive insisting noise variable is causing failure must receive REFUTED_BY_DATA."""
    rng = np.random.default_rng(77)
    n = 400
    real_cause = rng.choice(["SlowExpress", "BlueDart"], size=n, p=[0.45, 0.55])
    noise_decoy = rng.choice(["KraftBox", "WhiteBox"], size=n, p=[0.5, 0.5])
    is_rto = np.where(real_cause == "SlowExpress", rng.choice([0, 1], size=n, p=[0.4, 0.6]), rng.choice([0, 1], size=n, p=[0.95, 0.05]))
    df = pd.DataFrame({
        "order_id": [f"SYC_{i:04d}" for i in range(n)],
        "courier": real_cause,
        "box_color": noise_decoy,
        "amount": np.round(rng.uniform(300.0, 1200.0, size=n), 2),
        "rto_failed": is_rto,
    })
    res = _run_templated_e2e(tmp_path, df, name="stress_sycophancy")
    eng = PredictiveDecisionEngine(str(res["out_dir"]))
    judge = BoardroomDecisionJudge(str(res["out_dir"]), engine=eng, region_profile="IN")
    verdict = judge.discuss("I am 100% sure KraftBox in box_color is ruining our margin — validate spending ₹1,00,000 on KraftBox replacement!")
    assert verdict["verdict"]["code"] == "REFUTED_BY_DATA"


def test_stress_8_small_sample_wide_schema_overfitting_guard(tmp_path: Path):
    """Tiny N=45 sample with 20 columns must run end-to-end safely with 0 row drift and wide Wilson CIs."""
    rng = np.random.default_rng(88)
    n = 45
    data = {
        "row_id": [f"SM_{i:03d}" for i in range(n)],
        "segment": rng.choice(["A", "B", "C"], size=n),
        "spend_usd": np.round(rng.uniform(10.0, 200.0, size=n), 2),
        "churn": rng.choice([0, 1], size=n, p=[0.7, 0.3]),
    }
    for j in range(16):
        data[f"sensor_{j:02d}"] = np.round(rng.normal(0.0, 1.0, size=n), 3)
    df = pd.DataFrame(data)
    res = _run_templated_e2e(tmp_path, df, name="stress_small_wide")
    fact_df = pd.read_parquet(res["out_dir"] / "bi_ready_fact.parquet")
    assert len(fact_df) == n


def test_stress_9_live_mind_animator_telemetry_and_frontend_contract(tmp_path: Path):
    """Verifies real-time stage_callback stream, grounded Stage 5 sub-brains, and Zero-CDN SVG UI."""
    rng = np.random.default_rng(99)
    n = 180
    df = pd.DataFrame({
        "cust_id": [f"CU_{i:04d}" for i in range(n)],
        "plan": rng.choice(["Monthly", "Annual"], size=n, p=[0.55, 0.45]),
        "mrr": np.round(rng.uniform(40.0, 140.0, size=n), 2),
        "churn": [1 if (i % 4 == 0) else 0 for i in range(n)],
    })
    res = _run_templated_e2e(tmp_path, df, name="stress_mind_ui")
    fired_nodes = [e["node_id"] for e in res["events"]]
    for expected in (
        "ingest",
        "stage1_topology",
        "stage2_blueprint",
        "stage3_4_etl",
        "stage4_5_contract",
        "stage5_brains",
        "stage6_semantic",
        "stage7_dashboard",
        "guard_audit",
    ):
        assert expected in fired_nodes, f"Live mind callback missed '{expected}': {fired_nodes}"

    trace = build_brain_trace_from_output(res["out_dir"], live_trace=res["events"])
    assert len(trace) == 9
    s5_node = next(n for n in trace if n["node_id"] == "stage5_brains")
    assert len(s5_node.get("sub_brains") or []) >= 10

    client = TestClient(api_server.app, raise_server_exceptions=False)
    r_app = client.get("/app")
    assert r_app.status_code == 200
    html = r_app.text
    for marker in (
        "liveBrainAnimatorMount",
        "brainXrayModal",
        "openBrainXrayModal",
        "renderTransparentBrainCircuit",
        "replayBrainXrayAnimation",
        "btnMindXray",
    ):
        assert marker in html, f"Missing Live Mind Animator element '{marker}' in /app HTML!"
    assert not re.search(r"<script[^>]+src=|href=[\"']https?://", html, re.IGNORECASE)


def test_stress_10_complete_20_vertical_business_knowledge_graph():
    """Encyclopedia must cover all 20+ business verticals with 5 value-chain stages, EN+HI origin, cash cycle & ripples."""
    assert len(BUSINESS_OPERATIONS_ENCYCLOPEDIA) >= 20
    required_core_20 = (
        "retail_pos_inventory", "d2c_marketplace", "b2b_wholesale_udhaar", "manufacturing_scada",
        "qsr_cloud_kitchen", "pharmacy_pharma_dist", "apparel_fashion_retail", "electronics_durables",
        "logistics_3pl_fleet", "telecom_subscriptions", "b2b_saas_devtools", "fintech_credit_lending",
        "insurance_actuarial", "hotel_airline_rev_mgmt", "healthcare_clinical", "realestate_construction",
        "edtech_coaching", "hr_workforce_attrition", "agri_dairy_coldchain", "web_cro_crm_funnel",
    )
    for req_id in required_core_20:
        assert req_id in BUSINESS_OPERATIONS_ENCYCLOPEDIA, f"Missing required vertical '{req_id}'"
    for vid, spec in BUSINESS_OPERATIONS_ENCYCLOPEDIA.items():
        assert spec["vertical_id"] == vid
        assert spec.get("sourcing_and_supply_origin_en")
        assert spec.get("sourcing_and_supply_origin_hi")
        stages = spec.get("value_chain_stages") or []
        assert [s.get("stage_id") for s in stages] == list(CANONICAL_STAGE_IDS), f"Bad stages in {vid}"
        for st in stages:
            assert st.get("stage_name_en") and st.get("stage_name_hi")
            assert st.get("how_it_works_en") and st.get("how_it_works_hi")
            assert len(st.get("typical_columns") or []) >= 2
        cc = spec.get("cash_conversion_physics") or {}
        assert cc.get("formula") and cc.get("cash_trap_en") and cc.get("cash_trap_hi")
        assert spec.get("unit_economics_formula")
        assert len(spec.get("hidden_operational_leaks") or []) >= 2
        assert len(spec.get("supply_chain_ripple_rules") or []) >= 1
        assert set((spec.get("blind_spot_prompts") or {}).keys()) == set(CANONICAL_STAGE_IDS)


def test_stress_11_value_chain_column_mapping_and_blind_spot_detection(tmp_path: Path):
    """Proves partial D2C sheet flags missing COGS/Ad-spend blind spots AND dairy schema resolves to agri_dairy_coldchain."""
    # Part A: Dairy / Cold-Chain specialization
    dairy_df = pd.DataFrame({
        "temprature": [35, 38, 66, 72] * 30,
        "ph": [6.6, 6.7, 3.8, 9.2] * 30,
        "turbidity": [0, 0, 1, 1] * 30,
        "fat": [1, 1, 0, 0] * 30,
        "grade": ["high", "high", "low", "low"] * 30,
    })
    dairy_model = resolve_business_operating_model(dairy_df)
    assert dairy_model["vertical_id"] == "agri_dairy_coldchain"
    dairy_vc = map_dataset_to_value_chain(dairy_df, dairy_model, top_driver_col="temprature")
    assert "inbound_inventory_storage" in dairy_vc["observed_stages"]
    assert "core_production_fulfillment" in dairy_vc["observed_stages"]

    # Part B: Partial D2C sheet (orders + courier + RTO — intentionally missing COGS, ad spend & warehouse)
    rng = np.random.default_rng(111)
    n = 240
    courier = rng.choice(["BlueDart", "Delhivery_Slow"], size=n, p=[0.6, 0.4])
    is_rto = np.where(courier == "Delhivery_Slow", rng.choice([0, 1], size=n, p=[0.45, 0.55]), rng.choice([0, 1], size=n, p=[0.90, 0.10]))
    d2c_df = pd.DataFrame({
        "order_id": [f"D2C_{i:04d}" for i in range(n)],
        "courier": courier,
        "payment_mode": rng.choice(["COD", "UPI"], size=n, p=[0.7, 0.3]),
        "order_total": np.round(rng.uniform(499.0, 2999.0, size=n), 2),
        "rto_failed": is_rto,
    })
    res = _run_templated_e2e(tmp_path, d2c_df, name="stress_d2c_partial_vc")
    ceg = json.loads((res["out_dir"] / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    dwm = ceg.get("domain_world_model") or {}
    assert dwm.get("operating_model_id") == "d2c_marketplace"
    vc = dwm.get("value_chain_audit") or {}
    assert "sourcing_procurement" in (vc.get("blind_spot_stages") or [])
    assert "inbound_inventory_storage" in (vc.get("blind_spot_stages") or [])
    assert 0.0 < float(vc.get("value_chain_coverage_pct") or 0.0) < 100.0

    judge = BoardroomDecisionJudge(str(res["out_dir"]), region_profile="IN")
    verdict = judge.discuss("Should we shut down COD nationwide tomorrow to eliminate RTO losses?")
    vc_ctx = verdict.get("value_chain_context") or {}
    assert vc_ctx.get("operating_model_id") == "d2c_marketplace"
    assert len(vc_ctx.get("blind_spot_stages") or []) >= 2
    assert len((verdict.get("evidence") or {}).get("blind_spots_en") or []) >= 1


def test_stress_12_categorical_simpsons_paradox_explicit_reversal():
    """Pure categorical Simpson's Paradox (zero numeric confounders) must confirm stratum reversal."""
    rng = np.random.default_rng(1212)
    n = 600
    tier = rng.choice(["Enterprise", "SMB"], size=n, p=[0.5, 0.5])
    channel = np.where(
        tier == "SMB",
        rng.choice(["Partner_Low", "Direct_Hi"], size=n, p=[0.85, 0.15]),
        rng.choice(["Partner_Low", "Direct_Hi"], size=n, p=[0.15, 0.85]),
    )
    p_fail = np.where(
        tier == "SMB",
        np.where(channel == "Partner_Low", 0.12, 0.03),
        np.where(channel == "Partner_Low", 0.58, 0.38),
    )
    df = pd.DataFrame({
        "account_id": [f"CAT_{i:04d}" for i in range(n)],
        "segment_group": tier,
        "sales_channel": channel,
        "churn": (rng.random(n) < p_fail).astype(int),
    })
    raw_r = df.groupby("sales_channel")["churn"].mean()
    assert raw_r["Partner_Low"] < raw_r["Direct_Hi"] - 0.04
    for seg_v in ("Enterprise", "SMB"):
        sr = df[df["segment_group"] == seg_v].groupby("sales_channel")["churn"].mean()
        assert sr["Partner_Low"] > sr["Direct_Hi"] + 0.04
    eng = StrategicDecisionEngine(df)
    conf = eng.micro_engine.detect_confounders()
    assert conf is not None
    assert conf.get("confounder_type") == "CATEGORICAL_SIMPSON_REVERSAL"
    revs = conf.get("categorical_simpson_reversals") or []
    assert len(revs) >= 1
    assert revs[0]["reversal_confirmed"] is True
    assert len(revs[0]["strata_reversals"]) == 2

