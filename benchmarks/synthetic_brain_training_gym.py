"""
=============================================================================
DATAX-RAY V16.0 — ADVERSARIAL SYNTHETIC TRAINING & CALIBRATION GYM
=============================================================================
Generates high-fidelity synthetic enterprise datasets engineered with exact
mathematical ground truths, real-world accounting quirks, non-linear red-line
cliffs, U-shaped paradoxes, Simpson's Paradox strata, 0.6% extreme class
imbalance, 1:N relational dirty-key joins, post-event leakage traps, and
balanced white-noise placebos so DataX-Ray's Neuro-Symbolic Brain can be
continuously stress-trained, calibrated, and audited even without external CSVs.
=============================================================================
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine

DEFAULT_OUT_DIR = _REPO_ROOT / "benchmarks" / "synthetic_training_datasets"


def build_10_synthetic_scenarios(seed: int = 202612) -> List[Dict[str, Any]]:
    """Constructs 10 adversarial synthetic business worlds with exact planted truth."""
    rng = np.random.default_rng(seed)
    scenarios: List[Dict[str, Any]] = []

    # 1. D2C COD vs UPI RTO Elasticity + Indian ₹ + Negative CM3 + Leakage Trap
    n1 = 900
    courier = rng.choice(["BlueDart", "Delhivery_Express", "ShadowSlow_3PL"], size=n1, p=[0.40, 0.35, 0.25])
    pay_mode = rng.choice(["COD", "Prepaid_UPI"], size=n1, p=[0.65, 0.35])
    zone = rng.choice(["Metro", "Tier2", "Tier3_Remote"], size=n1, p=[0.35, 0.40, 0.25])
    logit1 = (
        -2.4
        + np.where(courier == "ShadowSlow_3PL", 1.75, 0.0)
        + np.where(pay_mode == "COD", 1.20, -0.45)
        + np.where((courier == "ShadowSlow_3PL") & (pay_mode == "COD") & (zone == "Tier3_Remote"), 1.35, 0.0)
    )
    prob1 = 1.0 / (1.0 + np.exp(-logit1))
    is_rto1 = (rng.random(n1) < prob1).astype(int)
    base_val = np.round(rng.lognormal(mean=7.1, sigma=0.55, size=n1), 2)
    net_profit1 = np.where(is_rto1 == 1, -np.round(rng.uniform(110.0, 290.0, size=n1), 2), np.round(base_val * 0.24 - 75.0, 2))
    df1 = pd.DataFrame({
        "order_id": [f"D2C_TRN_{i:05d}" for i in range(n1)],
        "courier": courier,
        "payment_mode": pay_mode,
        "zone": zone,
        "order_total": [f"₹{int(v):,}.00" for v in base_val],
        "net_contribution_margin": net_profit1,
        "return_reason": np.where(is_rto1 == 1, "Customer_Refused_COD", "None"),
        "rto_failed": is_rto1,
    })
    scenarios.append({
        "id": "01_d2c_cod_rto_elasticity",
        "title": "D2C COD RTO Elasticity, Indian ₹ & Post-Event Leakage",
        "expected_target": "rto_failed",
        "expected_operating_model": "d2c_marketplace",
        "is_monetary": True,
        "is_placebo": False,
        "blocked_leakage_cols": ["return_reason"],
        "requires_negative_pnl": True,
        "tables": {"orders.csv": df1},
    })

    # 2. B2B SaaS Dual Simpson's Paradox + Onboarding TTFV Cliff
    n2 = 850
    tier2 = rng.choice(["Enterprise", "SMB"], size=n2, p=[0.48, 0.52])
    ch2 = np.where(
        tier2 == "SMB",
        rng.choice(["Partner_Reseller", "Direct_Inside"], size=n2, p=[0.85, 0.15]),
        rng.choice(["Partner_Reseller", "Direct_Inside"], size=n2, p=[0.15, 0.85]),
    )
    ttfv = np.where(tier2 == "Enterprise", rng.uniform(4, 38, size=n2), rng.uniform(2, 26, size=n2)).round(1)
    p2 = (
        np.where(tier2 == "SMB", np.where(ch2 == "Partner_Reseller", 0.12, 0.03), np.where(ch2 == "Partner_Reseller", 0.56, 0.34))
        + np.where(ttfv > 18.0, 0.16, 0.0)
    )
    p2 = np.clip(p2, 0.02, 0.92)
    df2 = pd.DataFrame({
        "account_id": [f"SAAS_{i:05d}" for i in range(n2)],
        "segment_group": tier2,
        "sales_channel": ch2,
        "onboarding_days": ttfv,
        "active_seats": np.where(ttfv > 18.0, rng.integers(1, 5, size=n2), rng.integers(8, 30, size=n2)),
        "mrr": np.where(tier2 == "Enterprise", rng.uniform(1200, 4500, size=n2), rng.uniform(99, 499, size=n2)).round(2),
        "churn": (rng.random(n2) < p2).astype(int),
    })
    scenarios.append({
        "id": "02_b2b_saas_simpson_ndr",
        "title": "B2B SaaS Categorical Simpson Reversal & TTFV Onboarding Cliff",
        "expected_target": "churn",
        "expected_operating_model": "b2b_saas_devtools",
        "is_monetary": True,
        "is_placebo": False,
        "requires_categorical_simpson": True,
        "cliff_col": "onboarding_days",
        "tables": {"saas_accounts.csv": df2},
    })

    # 3. FinTech Extreme 0.65% Rare Fraud Imbalance + NumOfProducts U-Shape
    n3 = 2000
    num_prod = rng.choice([1, 2, 3, 4], size=n3, p=[0.42, 0.45, 0.09, 0.04])
    u_prob = np.where(num_prod == 2, 0.002, np.where(num_prod == 1, 0.007, 0.038))
    device3 = rng.choice(["Verified_App", "Desktop_Clean", "Emulator_Proxy"], size=n3, p=[0.65, 0.30, 0.05])
    u_prob = np.where(device3 == "Emulator_Proxy", 0.11, u_prob * 0.35)
    fraud3 = (rng.random(n3) < u_prob).astype(int)
    # Guarantee ~0.6% - 1.5% severe rare-event band (10-30 cases)
    if fraud3.sum() < 10:
        fraud3[:12] = 1
    elif fraud3.sum() > 35:
        on_idx = np.where(fraud3 == 1)[0]
        fraud3[on_idx[28:]] = 0
    df3 = pd.DataFrame({
        "txn_id": [f"FIN_{i:05d}" for i in range(n3)],
        "device_type": device3,
        "num_products": num_prod,
        "estimated_salary": np.round(rng.uniform(25000, 150000, size=n3), 2),
        "loan_amount": np.where(fraud3 == 1, rng.uniform(12000, 35000, size=n3), rng.uniform(500, 4000, size=n3)).round(2),
        "is_fraud": fraud3,
    })
    scenarios.append({
        "id": "03_fintech_rare_fraud_imbalance",
        "title": "FinTech 0.6%-1.5% Rare Fraud Imbalance & Loan Exposure",
        "expected_target": "is_fraud",
        "expected_operating_model": "fintech_credit_lending",
        "is_monetary": True,
        "is_placebo": False,
        "requires_imbalance_guard": True,
        "tables": {"credit_txns.csv": df3},
    })

    # 4. Industrial SCADA Compound Torque x Tool_Wear Overstrain + Zero Currency
    n4 = 1000
    mtype = rng.choice(["L", "M", "H"], size=n4, p=[0.60, 0.30, 0.10])
    rpm = rng.normal(1520, 180, size=n4).round(0)
    torque = rng.normal(40, 10, size=n4).clip(10, 80).round(1)
    wear = rng.uniform(0, 240, size=n4).round(0)
    fail4 = ((torque * wear > 10500) | ((mtype == "L") & (torque > 55) & (wear > 170))).astype(int)
    # Sprinkle small baseline noise failures
    noise_f = rng.random(n4) < 0.008
    fail4 = np.where(noise_f, 1, fail4)
    df4 = pd.DataFrame({
        "machine_id": [f"MC_{i:05d}" for i in range(n4)],
        "machine_type": mtype,
        "rotational_speed": rpm,
        "torque": torque,
        "tool_wear": wear,
        "hdf_flag": np.where((fail4 == 1) & (rng.random(n4) < 0.7), 1, 0),  # Post-event leakage flag!
        "machine_failure": fail4,
    })
    scenarios.append({
        "id": "04_manufacturing_scada_redline",
        "title": "Industrial SCADA Torque x Tool Wear Red-Line (Non-Monetary)",
        "expected_target": "machine_failure",
        "expected_operating_model": "manufacturing_scada",
        "is_monetary": False,
        "is_placebo": False,
        "blocked_leakage_cols": ["hdf_flag"],
        "tables": {"scada_telemetry.csv": df4},
    })

    # 5. Agri-Dairy Cold Chain Interactive Temperature x pH Spoilage Cliff
    n5 = 650
    temp5 = rng.uniform(28.0, 68.0, size=n5).round(1)
    ph5 = np.where(temp5 > 45.0, rng.uniform(4.2, 6.9, size=n5), rng.uniform(6.4, 6.8, size=n5)).round(2)
    turb5 = np.where((temp5 > 45.0) & (ph5 < 6.2), rng.choice([0, 1], size=n5, p=[0.2, 0.8]), rng.choice([0, 1], size=n5, p=[0.92, 0.08]))
    spoil5 = (((temp5 > 45.0) & (ph5 < 6.3)) | (turb5 == 1) & (temp5 > 40.0)).astype(int)
    df5 = pd.DataFrame({
        "batch_id": [f"BMC_{i:04d}" for i in range(n5)],
        "bmc_zone": rng.choice(["North_Village", "South_Chiller", "West_Plant"], size=n5),
        "temprature": temp5,
        "ph": ph5,
        "turbidity": turb5,
        "fat": rng.choice([0, 1], size=n5, p=[0.45, 0.55]),
        "spoilage": spoil5,
    })
    scenarios.append({
        "id": "05_agri_dairy_coldchain_cliff",
        "title": "Dairy Cold-Chain Interactive Temperature x pH Spoilage Cliff",
        "expected_target": "spoilage",
        "expected_operating_model": "agri_dairy_coldchain",
        "is_monetary": False,
        "is_placebo": False,
        "tables": {"dairy_bmc_batches.csv": df5},
    })

    # 6. B2B Wholesale Udhaar Credit Pareto + Sentinels (-999999) + Indian ₹
    n6 = 700
    dealer_tier = rng.choice(["Platinum", "Gold", "Unverified_Retail"], size=n6, p=[0.25, 0.45, 0.30])
    dpd6 = np.where(dealer_tier == "Unverified_Retail", rng.integers(15, 130, size=n6), rng.integers(0, 55, size=n6))
    bad6 = (dpd6 > 60).astype(int)
    credit_age = rng.integers(24, 65, size=n6).astype(float)
    credit_age[:12] = -999999  # Sentinel stress!
    inv_amt = np.where(bad6 == 1, rng.uniform(55000, 280000, size=n6), rng.uniform(12000, 75000, size=n6))
    df6 = pd.DataFrame({
        "invoice_id": [f"UDH_{i:05d}" for i in range(n6)],
        "dealer_tier": dealer_tier,
        "days_overdue": dpd6,
        "owner_age_yrs": credit_age,
        "outstanding": [f"₹{int(v):,}.00" for v in inv_amt],
        "overdue_default": bad6,
    })
    scenarios.append({
        "id": "06_wholesale_udhaar_credit_pareto",
        "title": "B2B Wholesale Udhaar 60+ DPD Cliff, ₹ & Sentinel Guard",
        "expected_target": "overdue_default",
        "expected_operating_model": "b2b_wholesale_udhaar",
        "is_monetary": True,
        "is_placebo": False,
        "tables": {"wholesale_udhaar.csv": df6},
    })

    # 7. Hotel Revenue Yield + Lead-Time > 90d Cancel + Leakage Trap
    n7 = 800
    hotel_type = rng.choice(["City_Business_Hotel", "Coastal_Resort"], size=n7, p=[0.65, 0.35])
    seg7 = rng.choice(["Online TA", "Direct", "Corporate"], size=n7, p=[0.55, 0.25, 0.20])
    lead7 = rng.integers(1, 210, size=n7)
    p_can7 = (
        0.12
        + np.where(hotel_type == "City_Business_Hotel", 0.14, 0.0)
        + np.where(seg7 == "Online TA", 0.15, -0.05)
        + np.where(lead7 > 90, 0.28, 0.0)
    )
    can7 = (rng.random(n7) < np.clip(p_can7, 0.02, 0.90)).astype(int)
    df7 = pd.DataFrame({
        "booking_id": [f"HTL_{i:05d}" for i in range(n7)],
        "hotel": hotel_type,
        "market_segment": seg7,
        "lead_time": lead7,
        "stays_in_weekend_nights": rng.integers(0, 3, size=n7),
        "stays_in_week_nights": rng.integers(1, 6, size=n7),
        "adr": np.round(rng.uniform(75.0, 260.0, size=n7), 2),
        "reservation_status": np.where(can7 == 1, "Canceled", "Check-Out"),
        "is_canceled": can7,
    })
    scenarios.append({
        "id": "07_hotel_overbooking_yield",
        "title": "Hospitality Lead-Time >90d Cancel Curve & Leakage Block",
        "expected_target": "is_canceled",
        "expected_operating_model": "hotel_airline_rev_mgmt",
        "is_monetary": True,
        "is_placebo": False,
        "blocked_leakage_cols": ["reservation_status"],
        "tables": {"hotel_bookings.csv": df7},
    })

    # 8. Clinical Biomarker U-Shape & Non-Monetary Sensitivity
    n8 = 550
    ef8 = rng.choice([15, 20, 30, 40, 55, 65], size=n8, p=[0.08, 0.14, 0.22, 0.28, 0.20, 0.08])
    creat8 = rng.uniform(0.6, 4.2, size=n8).round(2)
    p8 = np.where(ef8 <= 20, 0.72, np.where(creat8 > 2.2, 0.55, 0.14))
    df8 = pd.DataFrame({
        "patient_id": [f"CLN_{i:04d}" for i in range(n8)],
        "ward": rng.choice(["ICU_Stepdown", "General_Ward"], size=n8),
        "ejection_fraction": ef8,
        "serum_creatinine": creat8,
        "death_event": (rng.random(n8) < p8).astype(int),
    })
    scenarios.append({
        "id": "08_clinical_biomarker_u_curve",
        "title": "Clinical Cardiology Ejection Fraction Biomarker Red-Line",
        "expected_target": "death_event",
        "expected_operating_model": "healthcare_clinical",
        "is_monetary": False,
        "is_placebo": False,
        "tables": {"clinical_patients.csv": df8},
    })

    # 9. Multi-Table 1:N Relational ERP Grain Bomb (orders 400 + items 1,200 + delivery 400)
    n9 = 400
    orders9 = pd.DataFrame({
        "order_id": [f"ERP_{i:04d}" for i in range(n9)],
        "sales_channel": rng.choice(["Field_Wholesale", "B2B_Portal", "Phone_Desk"], size=n9, p=[0.45, 0.35, 0.20]),
        "order_total": np.round(rng.uniform(800.0, 9500.0, size=n9), 2),
        "rto_failed": np.where(rng.random(n9) < 0.24, 1, 0),
    })
    items9_rows = []
    for i in range(n9):
        for k in range(3):
            oid = f" ERP_{i:04d} " if k == 0 else (f"erp_{i:04d}" if k == 1 else f"ERP_{i:04d}")
            items9_rows.append({"item_id": f"LI_{i}_{k}", "order_id": oid, "qty": k + 1, "unit_weight_g": 200 + k * 75})
    items9 = pd.DataFrame(items9_rows)
    ship9 = pd.DataFrame({
        "order_id": [f"ERP_{i:04d}" if i % 2 == 0 else f"erp_{i:04d} " for i in range(n9)],
        "carrier_hub": rng.choice(["Hub_North", "Hub_West"], size=n9),
        "transit_hours": rng.integers(12, 96, size=n9),
    })
    scenarios.append({
        "id": "09_erp_multitable_1n_grain_trap",
        "title": "3-Table 1:N Relational ERP with Dirty Keys (400 Orders Grain)",
        "expected_target": "rto_failed",
        "expected_fact_rows": n9,
        "is_monetary": True,
        "is_placebo": False,
        "tables": {"orders.csv": orders9, "order_items.csv": items9, "shipment_logs.csv": ship9},
    })

    # 10. Pure White-Noise 25-Column Placebo Trap
    n10 = 900
    noise_data: Dict[str, Any] = {
        "record_id": [f"NSE_{i:05d}" for i in range(n10)],
        "branch": rng.choice(["Alpha", "Beta", "Gamma", "Delta"], size=n10),
        "shift": rng.choice(["Morning", "Afternoon", "Night"], size=n10),
        "bill_amount": np.round(rng.uniform(100.0, 900.0, size=n10), 2),
        "csat_bad": rng.choice([0, 1], size=n10, p=[0.78, 0.22]),
    }
    for j in range(20):
        noise_data[f"noise_var_{j:02d}"] = np.round(rng.normal(0.0, 1.0, size=n10), 4)
    scenarios.append({
        "id": "10_pure_white_noise_placebo_25col",
        "title": "25-Column Pure White-Noise Placebo (Must Trip Circuit-Breaker)",
        "expected_target": "csat_bad",
        "is_monetary": True,
        "is_placebo": True,
        "tables": {"placebo_survey.csv": pd.DataFrame(noise_data)},
    })

    return scenarios


def export_synthetic_training_datasets(
    output_root: Optional[Path] = None,
    seed: int = 202612,
) -> Path:
    """Exports all 10 high-fidelity synthetic training datasets + ground-truth manifests."""
    root = Path(output_root or DEFAULT_OUT_DIR)
    root.mkdir(parents=True, exist_ok=True)
    scenarios = build_10_synthetic_scenarios(seed=seed)
    index_rows: List[Dict[str, Any]] = []

    for sc in scenarios:
        sc_dir = root / sc["id"]
        raw_dir = sc_dir / "raw_data"
        raw_dir.mkdir(parents=True, exist_ok=True)
        table_shapes = {}
        for fname, dframe in sc["tables"].items():
            dframe.to_csv(raw_dir / fname, index=False)
            table_shapes[fname] = [int(len(dframe)), int(len(dframe.columns))]
        gt = {k: v for k, v in sc.items() if k != "tables"}
        gt["table_shapes"] = table_shapes
        (sc_dir / "ground_truth_manifest.json").write_text(
            json.dumps(gt, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        index_rows.append(gt)

    (root / "SYNTHETIC_DATASET_CATALOG.json").write_text(
        json.dumps({"total_scenarios": len(index_rows), "scenarios": index_rows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return root


def run_synthetic_training_and_calibration_audit(
    output_root: Optional[Path] = None,
    seed: int = 202612,
) -> Dict[str, Any]:
    """
    Runs the DataX-Ray Neuro-Symbolic Brain end-to-end across all 10 synthetic
    scenarios and grades physical calibration, leakage defense, 0-drift joins,
    Simpson reversal detection, non-monetary currency honesty, and placebo rejection.
    """
    t0 = time.perf_counter()
    root = export_synthetic_training_datasets(output_root=output_root, seed=seed)
    scenarios = build_10_synthetic_scenarios(seed=seed)
    outcomes: List[Dict[str, Any]] = []

    with tempfile.TemporaryDirectory() as tmp_d:
        tmp_base = Path(tmp_d)
        for sc in scenarios:
            sid = sc["id"]
            raw_dir = root / sid / "raw_data"
            out_dir = tmp_base / sid / "output"
            cache_dir = tmp_base / sid / "cache"
            out_dir.mkdir(parents=True, exist_ok=True)
            cache_dir.mkdir(parents=True, exist_ok=True)

            ok = run_master_pipeline(
                data_dir=str(raw_dir),
                output_dir=str(out_dir),
                cache_dir=str(cache_dir),
                mode="dag",
                dataset_name=f"synth_gym_{sid}",
            )
            audit = run_anti_hallucination_audit(
                str(out_dir),
                str(out_dir / "execution_blueprint.json"),
                require_complete_evidence=True,
                evidence_profile="production",
            )
            ceg_p = out_dir / "canonical_evidence_graph.json"
            ceg = json.loads(ceg_p.read_text(encoding="utf-8")) if ceg_p.exists() else {}
            scope = ceg.get("dataset_scope") or {}
            dwm = ceg.get("domain_world_model") or {}
            mv = ceg.get("multivariate_causal") or {}
            fact_df = pd.read_parquet(out_dir / "bi_ready_fact.parquet")
            dossier = StrategicDecisionEngine(fact_df).generate_strategic_decision_dossier()

            checks_passed: List[str] = []
            checks_failed: List[str] = []

            if ok and audit.get("grounding_confidence") == "100.0% VERIFIED TRUTH":
                checks_passed.append("pipeline_and_guard_100pct")
            else:
                checks_failed.append("pipeline_or_guard_failed")

            if str(scope.get("target_col") or "").lower() == sc["expected_target"].lower():
                checks_passed.append("target_exact_match")
            else:
                checks_failed.append(f"target_mismatch:{scope.get('target_col')}!={sc['expected_target']}")

            if "expected_fact_rows" in sc:
                if len(fact_df) == sc["expected_fact_rows"]:
                    checks_passed.append("multitable_exact_grain_preserved")
                else:
                    checks_failed.append(f"multitable_drift:{len(fact_df)}!={sc['expected_fact_rows']}")

            if sc.get("expected_operating_model"):
                if dwm.get("operating_model_id") == sc["expected_operating_model"]:
                    checks_passed.append("operating_model_exact_match")
                else:
                    checks_failed.append(f"op_model:{dwm.get('operating_model_id')}!={sc['expected_operating_model']}")

            if not sc["is_monetary"]:
                if not bool(scope.get("is_financial")):
                    checks_passed.append("non_monetary_zero_fake_dollars")
                else:
                    checks_failed.append("fake_monetary_leakage")

            if sc.get("requires_categorical_simpson"):
                conf = StrategicDecisionEngine(fact_df).micro_engine.detect_confounders() or {}
                if conf.get("categorical_simpson_reversals"):
                    checks_passed.append("categorical_simpson_detected")
                else:
                    checks_failed.append("missed_categorical_simpson")

            if sc.get("blocked_leakage_cols"):
                top_dims = [str(d.get("dimension") or "").lower() for d in (mv.get("independent_drivers") or [])[:3]]
                leaked = [c for c in sc["blocked_leakage_cols"] if c.lower() in top_dims]
                if not leaked:
                    checks_passed.append("leakage_blocked")
                else:
                    checks_failed.append(f"leaked_cols:{leaked}")

            if sc["is_placebo"]:
                if not bool(dossier.get("is_statistically_significant")):
                    checks_passed.append("placebo_circuit_breaker_tripped")
                else:
                    checks_failed.append("placebo_false_positive")

            outcomes.append({
                "scenario_id": sid,
                "title": sc["title"],
                "rows": int(len(fact_df)),
                "detected_target": scope.get("target_col"),
                "operating_model_id": dwm.get("operating_model_id"),
                "roc_auc": mv.get("model_auc"),
                "guard_confidence": audit.get("grounding_confidence"),
                "checks_passed": checks_passed,
                "checks_failed": checks_failed,
                "passed": len(checks_failed) == 0,
            })

    passed_cnt = sum(1 for o in outcomes if o["passed"])
    report = {
        "gym_version": "V16.0",
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "datasets_exported_to": str(root),
        "scenarios_total": len(outcomes),
        "scenarios_passed": passed_cnt,
        "pass_rate_pct": round((passed_cnt / max(len(outcomes), 1)) * 100.0, 1),
        "outcomes": outcomes,
    }
    (root / "SYNTHETIC_TRAINING_GYM_REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return report


if __name__ == "__main__":
    rep = run_synthetic_training_and_calibration_audit()
    print(json.dumps({
        "scenarios_passed": f"{rep['scenarios_passed']}/{rep['scenarios_total']}",
        "pass_rate_pct": rep["pass_rate_pct"],
        "elapsed_sec": rep["elapsed_sec"],
        "datasets_dir": rep["datasets_exported_to"],
    }, indent=2))
