"""
=============================================================================
DATAX-RAY DEEP ANTI-OVERFITTING, MEMORIZATION & GENERALIZATION AUDIT
=============================================================================
5 completely new adversarial diagnostic methodologies (zero overlap with the
existing 8-company benchmark grader or 10-company arena):

  Pillar 1: Schema Obfuscation & Hinglish/SMB Synonym Memorization Attack
  Pillar 2: Strictly Unseen Real-World Kaggle Holdouts (5 Zero-Overlap CSVs)
  Pillar 3: Y-Scrambling / Target-Label Permutation Overfitting Detector
  Pillar 4: OOD Subpopulation Shift, Temporal Concept Drift & MNAR Missingness
  Pillar 5: Synthetic Structural Causal Models (True Interventional ATE Check)

Outputs deterministic JSON & Markdown diagnostic reports honestly separating:
  - What is mathematically genuine and overfitting-free
  - What breaks under rule/keyword memorization, OOD shift, drift, or U-shapes
  - Exact prioritized upgrades recommended next.
=============================================================================
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from autonomous_engine.boardroom_decision_judge import BoardroomDecisionJudge
from autonomous_engine.decision_prediction_engine import (
    PredictiveDecisionEngine,
    _compute_ece_pct,
)
from autonomous_engine.domain_causal_world_model import build_domain_world_model
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


def _split_holdout(
    df: pd.DataFrame, seed: int = 42, date_col: Optional[str] = None
) -> Tuple[pd.DataFrame, pd.DataFrame, str]:
    if date_col and date_col in df.columns:
        dt = pd.to_datetime(df[date_col], errors="coerce")
        if dt.notna().mean() >= 0.80 and dt.nunique() >= 20:
            order = np.argsort(dt.fillna(dt.min()).to_numpy())
            cut = int(len(df) * 0.70)
            return (
                df.iloc[order[:cut]].reset_index(drop=True),
                df.iloc[order[cut:]].reset_index(drop=True),
                "chronological_70_30",
            )
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(df))
    cut = int(len(df) * 0.70)
    return (
        df.iloc[perm[:cut]].reset_index(drop=True),
        df.iloc[perm[cut:]].reset_index(drop=True),
        "blind_70_30_holdout",
    )


def _predict_probs(eng: PredictiveDecisionEngine, df_eval: pd.DataFrame) -> np.ndarray:
    if not getattr(eng, "fold_models", None):
        base = float(eng.model_metrics.get("baseline_adverse_rate_pct", 50.0)) / 100.0
        return np.full(len(df_eval), base, dtype=float)
    X_ev = eng._prepare_feature_matrix(df_eval)
    return np.mean([m.predict_proba(X_ev)[:, 1] for m in eng.fold_models], axis=0)


def _eval_pde(
    df_tr: pd.DataFrame,
    df_te: pd.DataFrame,
    target_override: Optional[str] = None,
    region_profile: Optional[str] = None,
    name: str = "dataset",
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    try:
        with tempfile.TemporaryDirectory(prefix="dx_deep_audit_") as tmp_dir:
            c_dir = Path(tmp_dir)
            df_tr.to_parquet(c_dir / "bi_ready_fact.parquet", index=False)
            if target_override:
                (c_dir / "execution_blueprint.json").write_text(
                    json.dumps({"target_override": target_override}), encoding="utf-8"
                )

            eng = PredictiveDecisionEngine(str(c_dir), region_profile=region_profile)
            ov = eng.get_model_overview_and_presets()
            mm = ov.get("model_metrics", {})
            top_drivers = ov.get("top_drivers", [])
            presets = ov.get("presets", [])

            resolved_tgt = mm.get("target_col") or eng.target_col
            raw_blind_can = resolve_canonical_target_and_cost(
                df_tr,
                blueprint={"target_override": target_override} if target_override else {},
                region_profile=region_profile,
            )
            raw_picked_tgt = raw_blind_can.get("target_col")
            raw_picked_pos = int(raw_blind_can["binary_target"].sum()) if raw_blind_can.get("binary_target") is not None else 0
            can_tr = resolve_canonical_target_and_cost(
                df_tr,
                blueprint={"target_override": resolved_tgt} if resolved_tgt else {},
                region_profile=region_profile,
            )
            can_te = resolve_canonical_target_and_cost(
                df_te,
                blueprint={"target_override": resolved_tgt} if resolved_tgt else {},
                region_profile=region_profile,
            )
            y_te = can_te["binary_target"].astype(int).to_numpy()
            p_te = _predict_probs(eng, df_te)

            sealed_auc = (
                float(roc_auc_score(y_te, p_te))
                if len(np.unique(y_te)) >= 2
                else 0.5
            )
            train_oof_auc = float(mm.get("roc_auc", 0.5))
            overfit_gap = round(train_oof_auc - sealed_auc, 4)
            ece_pct = _compute_ece_pct(y_te, p_te)
            mean_cal_err_pp = round(abs(float(p_te.mean()) - float(y_te.mean())) * 100.0, 2)

            q80, q20 = float(np.quantile(p_te, 0.80)), float(np.quantile(p_te, 0.20))
            top20_r = float(y_te[p_te >= q80].mean()) if (p_te >= q80).any() else float(y_te.mean())
            bot20_r = float(y_te[p_te <= q20].mean()) if (p_te <= q20).any() else float(y_te.mean())
            lift_x = round(top20_r / max(0.005, bot20_r), 2)

            wm = build_domain_world_model(
                df_tr,
                can_tr["binary_target"],
                target_col=resolved_tgt,
                target_polarity=can_tr.get("target_polarity", "ADVERSE_FAILURE"),
                cost_col=mm.get("cost_col"),
            )

            return {
                "ok": True,
                "name": name,
                "elapsed_sec": round(time.perf_counter() - t0, 2),
                "train_rows": int(len(df_tr)),
                "sealed_rows": int(len(df_te)),
                "target_col": resolved_tgt,
                "raw_resolved_target_col": raw_picked_tgt,
                "raw_resolved_pos_count": raw_picked_pos,
                "trained": bool(mm.get("trained", False)),
                "cost_col": mm.get("cost_col"),
                "unit_symbol": mm.get("unit_symbol"),
                "is_monetary": bool(mm.get("is_monetary", False)),
                "algorithm": mm.get("algorithm"),
                "train_oof_auc": round(train_oof_auc, 4),
                "sealed_auc": round(sealed_auc, 4),
                "overfit_gap": overfit_gap,
                "ece_pct": float(ece_pct),
                "mean_cal_err_pp": mean_cal_err_pp,
                "top20_vs_bot20_lift_x": lift_x,
                "train_base_rate_pct": round(float(mm.get("baseline_adverse_rate_pct", 0.0)), 2),
                "sealed_base_rate_pct": round(float(y_te.mean() * 100.0), 2),
                "sealed_pred_mean_pct": round(float(p_te.mean() * 100.0), 2),
                "confidence_tier": mm.get("confidence_tier"),
                "preset_count": int(len(presets)),
                "presets": [
                    {
                        "title_en": p.get("title_en"),
                        "decision": p.get("decision"),
                    }
                    for p in presets
                ],
                "top_drivers": [
                    {
                        "feature": d.get("feature"),
                        "importance_pct": d.get("importance_pct"),
                        "auc_drop": d.get("auc_drop"),
                    }
                    for d in top_drivers[:5]
                ],
                "blocked_leakage_columns": mm.get("blocked_leakage_columns", []),
                "temporal_drift_detected": bool(mm.get("temporal_drift_detected", False)),
                "temporal_drift_gap": mm.get("temporal_drift_gap"),
                "temporal_backtest_auc": mm.get("temporal_backtest_auc"),
                "playbook_id": wm.get("playbook_id"),
                "operating_model_id": wm.get("operating_model_id"),
                "entity_grain": wm.get("entity_grain"),
            }
    except Exception as exc:
        return {
            "ok": False,
            "name": name,
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "error": f"{type(exc).__name__}: {exc}",
        }


# =============================================================================
# PILLAR 1: SCHEMA OBFUSCATION & HINGLISH/SMB SYNONYM ATTACK
# =============================================================================
def run_pillar_1_schema_obfuscation(ws: Path) -> Dict[str, Any]:
    telco_path = ws / "human_vs_dataxray_benchmarks/04_telco_customer_churn/dataxray_v10_output/bi_ready_fact.parquet"
    super_path = ws / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/dataxray_v10_output/bi_ready_fact.parquet"
    hr_path = ws / "human_vs_dataxray_benchmarks/02_ibm_hr_employee_attrition/dataxray_v10_output/bi_ready_fact.parquet"

    telco_df = pd.read_parquet(telco_path)
    super_df = pd.read_parquet(super_path)
    hr_df = pd.read_parquet(hr_path)

    baselines: Dict[str, Dict[str, Any]] = {}
    for key, df, exp_tgt in [
        ("telco", telco_df, "Churn"),
        ("superstore", super_df, "Profit"),
        ("hr", hr_df, "Attrition"),
    ]:
        df_tr, df_te, _ = _split_holdout(df, seed=42)
        baselines[key] = _eval_pde(df_tr, df_te, target_override=None, name=f"baseline_{key}")
        baselines[key]["expected_target"] = exp_tgt

    renames_specs = [
        {
            "variant": "telco_unseen_english",
            "base": "telco",
            "expected_target": "account_left",
            "df": telco_df,
            "map": {
                "customerID": "acct_ref",
                "gender": "person_sex_cat",
                "SeniorCitizen": "elder_tier",
                "Partner": "has_spouse",
                "Dependents": "has_family",
                "tenure": "months_active",
                "PhoneService": "voice_line",
                "MultipleLines": "multi_voice",
                "InternetService": "connection_tier",
                "OnlineSecurity": "web_shield",
                "OnlineBackup": "cloud_vault",
                "DeviceProtection": "hardware_cover",
                "TechSupport": "helpdesk_plan",
                "StreamingTV": "video_addon",
                "StreamingMovies": "cinema_addon",
                "Contract": "agreement_term",
                "PaperlessBilling": "digital_invoice",
                "PaymentMethod": "pay_channel",
                "MonthlyCharges": "recurring_fee",
                "TotalCharges": "lifetime_billed",
                "Churn": "account_left",
            },
        },
        {
            "variant": "telco_hinglish_smb",
            "base": "telco",
            "expected_target": "grahak_gaya",
            "df": telco_df,
            "map": {
                "customerID": "grahak_ref",
                "gender": "ling_varg",
                "SeniorCitizen": "varishth_nagrik",
                "Partner": "jodi_sadasya",
                "Dependents": "aashrit_parivar",
                "tenure": "mahine_jude",
                "PhoneService": "baat_seva",
                "MultipleLines": "do_line_seva",
                "InternetService": "net_suvidha",
                "OnlineSecurity": "suraksha_pack",
                "OnlineBackup": "data_bachat",
                "DeviceProtection": "yantra_bima",
                "TechSupport": "sahayata_pack",
                "StreamingTV": "chitra_seva",
                "StreamingMovies": "film_addon",
                "Contract": "anubandh_avdhi",
                "PaperlessBilling": "online_parchi",
                "PaymentMethod": "bhugtan_vidhi",
                "MonthlyCharges": "masik_shulk",
                "TotalCharges": "kul_shulk",
                "Churn": "grahak_gaya",
            },
        },
        {
            "variant": "superstore_unseen_english",
            "base": "superstore",
            "expected_target": "net_item_earnings",
            "df": super_df,
            "map": {
                "Row ID": "line_seq",
                "Order ID": "txn_ref",
                "Order Date": "booked_on",
                "Ship Date": "dispatched_on",
                "Ship Mode": "dispatch_tier",
                "Customer ID": "buyer_ref",
                "Customer Name": "buyer_title",
                "Segment": "buyer_group",
                "Country": "nation_name",
                "City": "town_name",
                "State": "province_name",
                "Postal Code": "pin_ref",
                "Region": "zone_name",
                "Product ID": "sku_ref",
                "Category": "merch_group",
                "Sub-Category": "merch_line",
                "Product Name": "merch_title",
                "Sales": "gross_bill_amt",
                "Quantity": "units_moved",
                "Discount": "promo_rebate_pct",
                "Profit": "net_item_earnings",
            },
        },
        {
            "variant": "superstore_hinglish_smb",
            "base": "superstore",
            "expected_target": "shuddh_munafa",
            "df": super_df,
            "map": {
                "Row ID": "kram_ank",
                "Order ID": "bill_sankhya",
                "Order Date": "likhne_ki_tarikh",
                "Ship Date": "bhejne_ki_tarikh",
                "Ship Mode": "bhejne_ka_tarika",
                "Customer ID": "kharidar_ref",
                "Customer Name": "kharidar_naam",
                "Segment": "grahak_varg",
                "Country": "desh_naam",
                "City": "shahar_naam",
                "State": "rajya_naam",
                "Postal Code": "dak_ank",
                "Region": "kshetra",
                "Product ID": "vastu_ref",
                "Category": "samaan_varg",
                "Sub-Category": "up_varg",
                "Product Name": "vastu_naam",
                "Sales": "kul_bikri",
                "Quantity": "ginti",
                "Discount": "chhoot_dar",
                "Profit": "shuddh_munafa",
            },
        },
        {
            "variant": "hr_unseen_english",
            "base": "hr",
            "expected_target": "staff_left",
            "df": hr_df,
            "map": {
                "Age": "worker_yrs",
                "Attrition": "staff_left",
                "BusinessTravel": "work_trips",
                "DailyRate": "day_stipend",
                "Department": "division",
                "DistanceFromHome": "commute_km",
                "Education": "degree_tier",
                "EducationField": "study_stream",
                "EmployeeCount": "headcount_unit",
                "EmployeeNumber": "worker_ref",
                "EnvironmentSatisfaction": "workplace_score",
                "Gender": "worker_sex_cat",
                "HourlyRate": "hr_stipend",
                "JobInvolvement": "task_focus",
                "JobLevel": "rank_tier",
                "JobRole": "designation",
                "JobSatisfaction": "role_happiness",
                "MaritalStatus": "family_status",
                "MonthlyIncome": "monthly_pay",
                "MonthlyRate": "cycle_stipend",
                "NumCompaniesWorked": "prior_employers",
                "Over18": "adult_flag",
                "OverTime": "extra_shift",
                "PercentSalaryHike": "increment_pct",
                "PerformanceRating": "appraisal_band",
                "RelationshipSatisfaction": "team_bond",
                "StandardHours": "base_shift_hrs",
                "StockOptionLevel": "equity_band",
                "TotalWorkingYears": "career_span_yrs",
                "TrainingTimesLastYear": "workshop_count",
                "WorkLifeBalance": "balance_score",
                "YearsAtCompany": "tenure_yrs",
                "YearsInCurrentRole": "role_span_yrs",
                "YearsSinceLastPromotion": "promo_gap_yrs",
                "YearsWithCurrManager": "lead_span_yrs",
            },
        },
    ]

    variants_results = []
    for sp in renames_specs:
        cmap = sp["map"]
        # Ensure zero unmapped columns leak original Kaggle names
        missing_cols = [c for c in sp["df"].columns if c not in cmap]
        if missing_cols:
            for idx, mc in enumerate(missing_cols):
                cmap[mc] = f"unseen_col_{idx}"
        inv_map = {v: k for k, v in cmap.items()}
        df_obf = sp["df"].rename(columns=cmap).copy()
        df_tr, df_te, _ = _split_holdout(df_obf, seed=42)

        blind_res = _eval_pde(
            df_tr, df_te, target_override=None, name=f"blind_{sp['variant']}"
        )
        oracle_res = _eval_pde(
            df_tr,
            df_te,
            target_override=sp["expected_target"],
            name=f"oracle_{sp['variant']}",
        )

        base_res = baselines[sp["base"]]
        blind_tgt_hit = (
            blind_res.get("ok", False)
            and blind_res.get("target_col") == sp["expected_target"]
        )
        domain_preserved = (
            blind_res.get("ok", False)
            and blind_res.get("playbook_id") == base_res.get("playbook_id")
        )
        op_model_preserved = (
            blind_res.get("ok", False)
            and blind_res.get("operating_model_id") == base_res.get("operating_model_id")
        )

        orig_top1 = (
            base_res["top_drivers"][0]["feature"]
            if base_res.get("top_drivers")
            else None
        )
        obf_top3_orig = {
            inv_map.get(d["feature"], d["feature"])
            for d in oracle_res.get("top_drivers", [])[:3]
        }
        top_driver_preserved = bool(orig_top1 and orig_top1 in obf_top3_orig)

        orig_auc = float(base_res.get("sealed_auc", 0.5))
        oracle_auc = float(oracle_res.get("sealed_auc", 0.5))
        ml_auc_delta = round(oracle_auc - orig_auc, 4)

        variants_results.append({
            "variant": sp["variant"],
            "base": sp["base"],
            "expected_target": sp["expected_target"],
            "orig_target": base_res.get("target_col"),
            "blind_target_picked": blind_res.get("raw_resolved_target_col") or blind_res.get("target_col"),
            "blind_target_pos_count": blind_res.get("raw_resolved_pos_count"),
            "blind_trained": blind_res.get("trained"),
            "blind_target_hit": blind_tgt_hit,
            "orig_playbook_id": base_res.get("playbook_id"),
            "blind_playbook_id": blind_res.get("playbook_id"),
            "oracle_playbook_id": oracle_res.get("playbook_id"),
            "domain_playbook_preserved": domain_preserved,
            "orig_op_model_id": base_res.get("operating_model_id"),
            "blind_op_model_id": blind_res.get("operating_model_id"),
            "op_model_preserved": op_model_preserved,
            "orig_sealed_auc": orig_auc,
            "blind_sealed_auc": blind_res.get("sealed_auc"),
            "oracle_sealed_auc": oracle_auc,
            "oracle_ml_auc_delta": ml_auc_delta,
            "orig_top1_driver": orig_top1,
            "oracle_top3_mapped_back": list(obf_top3_orig),
            "top_driver_preserved": top_driver_preserved,
            "blind_error": blind_res.get("error"),
            "oracle_error": oracle_res.get("error"),
        })

    n = len(variants_results)
    return {
        "baselines": {
            k: {
                "target_col": v.get("target_col"),
                "sealed_auc": v.get("sealed_auc"),
                "playbook_id": v.get("playbook_id"),
                "operating_model_id": v.get("operating_model_id"),
                "top1_driver": v["top_drivers"][0]["feature"] if v.get("top_drivers") else None,
            }
            for k, v in baselines.items()
        },
        "variants": variants_results,
        "summary": {
            "variants_tested": n,
            "blind_target_hits": f"{sum(1 for r in variants_results if r['blind_target_hit'])}/{n}",
            "blind_target_hit_rate_pct": round(100.0 * sum(1 for r in variants_results if r["blind_target_hit"]) / n, 1),
            "domain_playbook_preserved": f"{sum(1 for r in variants_results if r['domain_playbook_preserved'])}/{n}",
            "op_model_preserved": f"{sum(1 for r in variants_results if r['op_model_preserved'])}/{n}",
            "top_driver_preserved_with_oracle_target": f"{sum(1 for r in variants_results if r['top_driver_preserved'])}/{n}",
            "mean_abs_oracle_ml_auc_delta": round(float(np.mean([abs(r["oracle_ml_auc_delta"]) for r in variants_results])), 4),
        },
    }


# =============================================================================
# PILLAR 2: STRICTLY UNSEEN REAL-WORLD KAGGLE HOLDOUTS (ZERO OVERLAP)
# =============================================================================
def run_pillar_2_unseen_real_datasets(ws: Path) -> Dict[str, Any]:
    specs = [
        {
            "id": "adult_census",
            "rel_path": "kaggle_benchmarks/adult_census/raw_data/adult.csv",
            "expected_target": "income",
            "expected_monetary_company_loss": False,
            "note": "US Census personal income classification (>50K vs <=50K); non-monetary company loss.",
        },
        {
            "id": "ad_click_prediction",
            "rel_path": "kaggle_benchmarks/ad_click_prediction/raw_data/ad_click_dataset.csv",
            "expected_target": "click",
            "expected_monetary_company_loss": False,
            "note": "Digital advertising CTR dataset with missing values; non-monetary click outcome.",
        },
        {
            "id": "apple_quality",
            "rel_path": "kaggle_benchmarks/apple_quality/raw_data/apple_quality.csv",
            "expected_target": "Quality",
            "expected_monetary_company_loss": False,
            "drop_na_target": True,
            "note": "Agri fruit quality control (1 corrupted trailing footer row dropped cleanly).",
        },
        {
            "id": "auto_insurance_claims",
            "rel_path": "kaggle_benchmarks/auto_insurance_claims/raw_data/insurance_claims.csv",
            "expected_target": "fraud_reported",
            "expected_monetary_company_loss": True,
            "note": "Insurance fraud claims with dirty 100%-NaN `_c39` column kept intact.",
        },
        {
            "id": "breast_cancer",
            "rel_path": "kaggle_benchmarks/breast_cancer/raw_data/breast-cancer.csv",
            "expected_target": "diagnosis",
            "expected_monetary_company_loss": False,
            "note": "Clinical tumor malignancy diagnosis (B vs M); non-monetary medical telemetry.",
        },
    ]

    results = []
    for sp in specs:
        src = ws / sp["rel_path"]
        df = pd.read_csv(src, low_memory=False)
        dropped_footer = 0
        if sp.get("drop_na_target"):
            before = len(df)
            df = df.dropna(subset=[sp["expected_target"]]).reset_index(drop=True)
            dropped_footer = before - len(df)

        df_tr, df_te, _ = _split_holdout(df, seed=2026)
        blind = _eval_pde(df_tr, df_te, target_override=None, name=f"unseen_blind_{sp['id']}")
        target_hit = bool(blind.get("ok") and blind.get("target_col") == sp["expected_target"])

        oracle = None
        if not target_hit:
            oracle = _eval_pde(
                df_tr,
                df_te,
                target_override=sp["expected_target"],
                name=f"unseen_oracle_{sp['id']}",
            )

        best_ml = blind if target_hit else (oracle or blind)
        non_mon_honest = True
        if not sp["expected_monetary_company_loss"] and blind.get("ok"):
            non_mon_honest = not bool(blind.get("is_monetary", False))

        results.append({
            "id": sp["id"],
            "rows": int(len(df)),
            "cols": int(len(df.columns)),
            "dropped_footer_rows": dropped_footer,
            "expected_target": sp["expected_target"],
            "blind_ok": bool(blind.get("ok")),
            "blind_target_picked": blind.get("raw_resolved_target_col") or blind.get("target_col"),
            "blind_target_pos_count": blind.get("raw_resolved_pos_count"),
            "blind_trained": blind.get("trained"),
            "blind_target_hit": target_hit,
            "blind_cost_col": blind.get("cost_col"),
            "blind_is_monetary": blind.get("is_monetary"),
            "non_monetary_honest": non_mon_honest,
            "operating_model_id": best_ml.get("operating_model_id"),
            "playbook_id": best_ml.get("playbook_id"),
            "train_oof_auc": best_ml.get("train_oof_auc"),
            "sealed_unseen_auc": best_ml.get("sealed_auc"),
            "overfit_gap": best_ml.get("overfit_gap"),
            "ece_pct": best_ml.get("ece_pct"),
            "mean_cal_err_pp": best_ml.get("mean_cal_err_pp"),
            "lift_x": best_ml.get("top20_vs_bot20_lift_x"),
            "confidence_tier": best_ml.get("confidence_tier"),
            "top_drivers": [d["feature"] for d in (best_ml.get("top_drivers") or [])[:3]],
            "blind_error": blind.get("error"),
            "oracle_error": oracle.get("error") if oracle else None,
            "note": sp["note"],
        })

    n = len(results)
    valid_gaps = [abs(r["overfit_gap"]) for r in results if r.get("overfit_gap") is not None]
    valid_aucs = [r["sealed_unseen_auc"] for r in results if r.get("sealed_unseen_auc") is not None]
    return {
        "datasets": results,
        "summary": {
            "unseen_datasets_tested": n,
            "blind_target_hits": f"{sum(1 for r in results if r['blind_target_hit'])}/{n}",
            "non_monetary_honest_hits": f"{sum(1 for r in results if r['non_monetary_honest'])}/{n}",
            "mean_sealed_unseen_auc": round(float(np.mean(valid_aucs)), 4) if valid_aucs else 0.0,
            "mean_abs_train_vs_sealed_auc_gap": round(float(np.mean(valid_gaps)), 4) if valid_gaps else 0.0,
        },
    }


# =============================================================================
# PILLAR 3: Y-SCRAMBLING / LABEL-PERMUTATION OVERFITTING DETECTOR
# =============================================================================
def run_pillar_3_y_scrambling(ws: Path) -> Dict[str, Any]:
    specs = [
        (
            "telco_y_scrambled",
            ws / "human_vs_dataxray_benchmarks/04_telco_customer_churn/dataxray_v10_output/bi_ready_fact.parquet",
            "Churn",
            "parquet",
        ),
        (
            "bank_y_scrambled",
            ws / "human_vs_dataxray_benchmarks/03_bank_customer_churn/dataxray_v10_output/bi_ready_fact.parquet",
            "Exited",
            "parquet",
        ),
        (
            "breast_cancer_y_scrambled",
            ws / "kaggle_benchmarks/breast_cancer/raw_data/breast-cancer.csv",
            "diagnosis",
            "csv",
        ),
    ]
    rng = np.random.default_rng(999)
    results = []
    for name, path, tgt_col, fmt in specs:
        df = pd.read_parquet(path) if fmt == "parquet" else pd.read_csv(path, low_memory=False)
        df = df.copy()
        df[tgt_col] = rng.permutation(df[tgt_col].to_numpy())

        df_tr, df_te, _ = _split_holdout(df, seed=42)
        res = _eval_pde(df_tr, df_te, target_override=tgt_col, name=name)

        sde = StrategicDecisionEngine(df_tr, blueprint={"target_override": tgt_col})
        dos = sde.generate_strategic_decision_dossier()
        strat_sig = bool(dos.get("is_statistically_significant", False))

        pde_passed = bool(
            res.get("ok")
            and float(res.get("sealed_auc", 1.0)) <= 0.56
            and res.get("confidence_tier") == "LOW"
            and int(res.get("preset_count", 99)) == 0
        )
        results.append({
            "name": name,
            "target_col": tgt_col,
            "train_oof_auc": res.get("train_oof_auc"),
            "sealed_auc": res.get("sealed_auc"),
            "confidence_tier": res.get("confidence_tier"),
            "preset_count": res.get("preset_count"),
            "strategic_is_significant": strat_sig,
            "strategic_segment": dos.get("high_risk_segment"),
            "pde_noise_guard_passed": pde_passed,
            "full_circuit_breaker_passed": bool(pde_passed and not strat_sig),
        })

    n = len(results)
    return {
        "datasets": results,
        "summary": {
            "pde_noise_guards_passed": f"{sum(1 for r in results if r['pde_noise_guard_passed'])}/{n}",
            "full_circuit_breakers_passed": f"{sum(1 for r in results if r['full_circuit_breaker_passed'])}/{n}",
        },
    }


# =============================================================================
# PILLAR 4: OOD SUBPOPULATION SHIFT, TEMPORAL CONCEPT DRIFT & MNAR MISSINGNESS
# =============================================================================
def run_pillar_4_ood_drift_mnar(ws: Path) -> Dict[str, Any]:
    rng = np.random.default_rng(2026)

    # 4a: Bank Geo Shift (Train France+Spain -> Test Germany)
    bank_df = pd.read_parquet(
        ws / "human_vs_dataxray_benchmarks/03_bank_customer_churn/dataxray_v10_output/bi_ready_fact.parquet"
    )
    bank_tr = bank_df[bank_df["Geography"].isin(["France", "Spain"])].reset_index(drop=True)
    bank_te = bank_df[bank_df["Geography"] == "Germany"].reset_index(drop=True)
    res_4a = _eval_pde(bank_tr, bank_te, target_override="Exited", name="4a_ood_bank_france_spain_to_germany")

    # 4b: Superstore Category Shift (Train Office Supplies+Technology -> Test Furniture)
    sup_df = pd.read_parquet(
        ws / "human_vs_dataxray_benchmarks/05_us_superstore_profitability/dataxray_v10_output/bi_ready_fact.parquet"
    )
    sup_tr = sup_df[sup_df["Category"].isin(["Office Supplies", "Technology"])].reset_index(drop=True)
    sup_te = sup_df[sup_df["Category"] == "Furniture"].reset_index(drop=True)
    res_4b = _eval_pde(sup_tr, sup_te, target_override="Profit", name="4b_ood_superstore_tech_office_to_furniture")

    # 4c: Synthetic Concept Drift (Courier_A vs Courier_B Regime Flip after Training Cutoff)
    n_c = 4000
    days = np.sort(rng.integers(0, 365, size=n_c))
    dates = pd.to_datetime("2025-01-01") + pd.to_timedelta(days, unit="D")
    couriers = rng.choice(["Courier_A", "Courier_B", "Courier_C"], size=n_c, p=[0.35, 0.35, 0.30])
    delay_h = rng.uniform(2, 48, size=n_c).round(1)
    order_val = rng.uniform(400, 3500, size=n_c).round(2)
    is_future_half = dates >= pd.Timestamp("2025-07-01")

    rto_prob = np.where(
        ~is_future_half,
        np.where(couriers == "Courier_A", 0.42, np.where(couriers == "Courier_B", 0.08, 0.14)),
        np.where(couriers == "Courier_A", 0.09, np.where(couriers == "Courier_B", 0.38, 0.14)),
    ) + 0.002 * (delay_h - 24.0)
    rto_prob = np.clip(rto_prob, 0.02, 0.90)
    is_rto = rng.binomial(1, rto_prob)
    df_4c = pd.DataFrame({
        "order_date": dates.strftime("%Y-%m-%d"),
        "courier_partner": couriers,
        "dispatch_delay_hours": delay_h,
        "order_value_inr": order_val,
        "is_rto": is_rto,
    })
    df_4c_tr = df_4c[~is_future_half].reset_index(drop=True)
    df_4c_te = df_4c[is_future_half].reset_index(drop=True)
    res_4c = _eval_pde(df_4c_tr, df_4c_te, target_override="is_rto", name="4c_concept_drift_post_cutoff_flip")

    # Check whether top past courier recommendation backfires in future regime
    courier_presets = [
        p for p in (res_4c.get("presets") or [])
        if p.get("decision", {}).get("column") == "courier_partner"
    ]
    top_preset_future_harm_pp = None
    top_preset_desc = None
    if courier_presets:
        dec = courier_presets[0]["decision"]
        top_preset_desc = f"{dec.get('action_type')}: {dec.get('from_value')} -> {dec.get('to_value')}"
        if dec.get("action_type") == "replace_category":
            fv, tv = str(dec["from_value"]), str(dec["to_value"])
            fut_from = float(df_4c_te.loc[df_4c_te["courier_partner"] == fv, "is_rto"].mean() * 100.0)
            fut_to = float(df_4c_te.loc[df_4c_te["courier_partner"] == tv, "is_rto"].mean() * 100.0)
            top_preset_future_harm_pp = round(fut_to - fut_from, 2)

    # 4d: Synthetic MNAR Missingness + Extreme Collinear Proxy Cascade
    n_m = 3000
    debt_ratio_true = rng.uniform(0.10, 0.90, size=n_m)
    branch_proxy = debt_ratio_true + rng.normal(0.0, 0.08, size=n_m)
    logit = -3.2 + 5.2 * debt_ratio_true
    p_def = 1.0 / (1.0 + np.exp(-logit))
    is_def = rng.binomial(1, p_def)
    # Severe MNAR: 60% of defaulters hide debt_burden_ratio vs 15% of healthy payers!
    hide_mask = np.where(
        is_def == 1,
        rng.random(n_m) < 0.60,
        rng.random(n_m) < 0.15,
    )
    debt_obs = np.where(hide_mask, np.nan, debt_ratio_true.round(3))
    df_4d = pd.DataFrame({
        "loan_amount_usd": rng.uniform(1000, 25000, size=n_m).round(2),
        "debt_burden_ratio": debt_obs,
        "branch_risk_proxy": branch_proxy.round(3),
        "tenure_bucket": rng.choice(["T1", "T2", "T3"], size=n_m),
        "is_default": is_def,
    })
    df_4d_tr, df_4d_te, _ = _split_holdout(df_4d, seed=42)
    with tempfile.TemporaryDirectory(prefix="dx_mnar_") as td:
        p = Path(td)
        df_4d_tr.to_parquet(p / "bi_ready_fact.parquet", index=False)
        eng_4d = PredictiveDecisionEngine(str(p))
        ov_4d = eng_4d.get_model_overview_and_presets()
        mm_4d = ov_4d["model_metrics"]
        p_te_4d = _predict_probs(eng_4d, df_4d_te)
        y_te_4d = df_4d_te["is_default"].to_numpy()
        miss_m = df_4d_te["debt_burden_ratio"].isna().to_numpy()
        nonmiss_m = ~miss_m

        sde_4d = StrategicDecisionEngine(df_4d_tr)
        conf_4d = sde_4d.micro_engine.detect_confounders()

        res_4d = {
            "ok": True,
            "train_oof_auc": round(float(mm_4d["roc_auc"]), 4),
            "sealed_auc": round(float(roc_auc_score(y_te_4d, p_te_4d)), 4),
            "ece_pct": float(_compute_ece_pct(y_te_4d, p_te_4d)),
            "missing_rows_count": int(miss_m.sum()),
            "missing_rows_actual_default_pct": round(float(y_te_4d[miss_m].mean() * 100.0), 2),
            "missing_rows_pred_default_pct": round(float(p_te_4d[miss_m].mean() * 100.0), 2),
            "missing_rows_cal_gap_pp": round(float((p_te_4d[miss_m].mean() - y_te_4d[miss_m].mean()) * 100.0), 2),
            "nonmissing_rows_actual_default_pct": round(float(y_te_4d[nonmiss_m].mean() * 100.0), 2),
            "nonmissing_rows_pred_default_pct": round(float(p_te_4d[nonmiss_m].mean() * 100.0), 2),
            "collinear_confounder_detected": conf_4d is not None,
            "confounder_pair": f"{conf_4d.get('feature_1')} vs {conf_4d.get('feature_2')} (r={conf_4d.get('pair_correlation')})" if conf_4d else None,
        }

    return {
        "4a_ood_bank_geo_shift": {
            "train_base_rate_pct": res_4a.get("train_base_rate_pct"),
            "ood_actual_rate_pct": res_4a.get("sealed_base_rate_pct"),
            "ood_pred_mean_pct": res_4a.get("sealed_pred_mean_pct"),
            "train_oof_auc": res_4a.get("train_oof_auc"),
            "ood_sealed_auc": res_4a.get("sealed_auc"),
            "auc_drop": res_4a.get("overfit_gap"),
            "ood_calibration_drift_pp": res_4a.get("mean_cal_err_pp"),
            "ood_ece_pct": res_4a.get("ece_pct"),
        },
        "4b_ood_superstore_category_shift": {
            "train_base_rate_pct": res_4b.get("train_base_rate_pct"),
            "ood_actual_rate_pct": res_4b.get("sealed_base_rate_pct"),
            "ood_pred_mean_pct": res_4b.get("sealed_pred_mean_pct"),
            "train_oof_auc": res_4b.get("train_oof_auc"),
            "ood_sealed_auc": res_4b.get("sealed_auc"),
            "auc_drop": res_4b.get("overfit_gap"),
            "ood_calibration_drift_pp": res_4b.get("mean_cal_err_pp"),
            "ood_ece_pct": res_4b.get("ece_pct"),
        },
        "4c_synthetic_concept_drift_regime_flip": {
            "past_oof_auc": res_4c.get("train_oof_auc"),
            "future_sealed_auc": res_4c.get("sealed_auc"),
            "auc_collapse_gap": res_4c.get("overfit_gap"),
            "temporal_drift_detected_in_past": res_4c.get("temporal_drift_detected"),
            "top_past_courier_preset": top_preset_desc,
            "preset_actual_future_rto_increase_pp": top_preset_future_harm_pp,
            "regime_flip_harm_exposed": bool(top_preset_future_harm_pp is not None and top_preset_future_harm_pp > 0),
        },
        "4d_synthetic_mnar_and_collinear_proxy": res_4d,
    }


# =============================================================================
# PILLAR 5: SYNTHETIC STRUCTURAL CAUSAL MODELS (TRUE INTERVENTIONAL ATE)
# =============================================================================
def run_pillar_5_scm_interventions() -> Dict[str, Any]:
    rng = np.random.default_rng(2026)

    # 5a: Confounded Coupon Simpson's Paradox
    n_a = 4000
    is_high_urg = rng.random(n_a) < 0.50
    p_coup = np.where(is_high_urg, 0.15, 0.80)
    coup_yes = rng.random(n_a) < p_coup
    # Potential outcomes: do(coupon=Yes) reduces abandon by -15pp (High) or -14pp (Low)!
    p_ab_no = np.where(is_high_urg, 0.25, 0.92)
    p_ab_yes = np.where(is_high_urg, 0.10, 0.78)
    true_ate_reduction_pp = round(float(np.mean(p_ab_no - p_ab_yes) * 100.0), 2)
    y_ab = rng.binomial(1, np.where(coup_yes, p_ab_yes, p_ab_no))
    df_5a = pd.DataFrame({
        "buyer_urgency": np.where(is_high_urg, "High", "Low"),
        "coupon_given": np.where(coup_yes, "Yes", "No"),
        "order_value_usd": rng.uniform(30, 300, size=n_a).round(2),
        "is_abandoned_order": y_ab,
    })
    raw_obs_yes = float(df_5a.loc[df_5a["coupon_given"] == "Yes", "is_abandoned_order"].mean() * 100.0)
    raw_obs_no = float(df_5a.loc[df_5a["coupon_given"] == "No", "is_abandoned_order"].mean() * 100.0)

    df_5a_tr, _df_5a_te, _ = _split_holdout(df_5a, seed=42)
    with tempfile.TemporaryDirectory(prefix="dx_scm_5a_") as td:
        p = Path(td)
        df_5a_tr.to_parquet(p / "bi_ready_fact.parquet", index=False)
        eng_5a = PredictiveDecisionEngine(str(p))
        sim_5a = eng_5a.simulate_decision({
            "column": "coupon_given",
            "action_type": "replace_category",
            "from_value": "No",
            "to_value": "Yes",
        })
        pred_5a = sim_5a.get("prediction", {})
        aud_5a = sim_5a.get("statistical_audit", {})
        sde_5a = StrategicDecisionEngine(df_5a_tr)
        # Inspect micro_engine categorical Simpson detection explicitly
        simpson_cat = getattr(sde_5a.micro_engine, "_detect_categorical_simpson_reversals", lambda: [])()

        res_5a = {
            "true_interventional_ate_reduction_pp": true_ate_reduction_pp,
            "raw_observational_yes_minus_no_pp": round(raw_obs_yes - raw_obs_no, 2),
            "engine_verdict": pred_5a.get("verdict_code"),
            "engine_predicted_risk_reduction_pp": pred_5a.get("risk_reduction_pp"),
            "engine_raw_diff_pct": aud_5a.get("raw_rate_diff_pct"),
            "engine_ml_controlled_diff_pct": aud_5a.get("ml_controlled_diff_pct"),
            "engine_dr_att_diff_pct": aud_5a.get("dr_att_rate_diff_pct"),
            "confounder_alert_active": bool(pred_5a.get("confounder_alert_active")),
            "recovered_true_causal_benefit_sign": bool(float(pred_5a.get("risk_reduction_pp", -99)) > 0),
            "strategic_cat_simpson_reversals_found": len(simpson_cat),
        }

    # 5b: Price / Discount Elasticity Backfire Check
    n_b = 3500
    disc_b = rng.uniform(0, 40, size=n_b).round(1)
    cats_b = rng.choice(["Accessories", "Footwear", "Electronics"], size=n_b)
    p_loss_b = np.where(disc_b > 20.0, 0.58, 0.11)
    y_loss_b = rng.binomial(1, p_loss_b)
    df_5b = pd.DataFrame({
        "category": cats_b,
        "discount_pct": disc_b,
        "unit_price_usd": rng.uniform(25, 220, size=n_b).round(2),
        "is_loss_order": y_loss_b,
    })
    df_5b_tr, _df_5b_te, _ = _split_holdout(df_5b, seed=42)
    with tempfile.TemporaryDirectory(prefix="dx_scm_5b_") as td:
        p = Path(td)
        df_5b_tr.to_parquet(p / "bi_ready_fact.parquet", index=False)
        eng_5b = PredictiveDecisionEngine(str(p))
        sim_5b = eng_5b.simulate_decision({
            "column": "discount_pct",
            "action_type": "cap_numeric",
            "value": 15.0,
        })
        pred_5b = sim_5b.get("prediction", {})
        risks_en = (sim_5b.get("why_loss_could_happen") or {}).get("en") or []
        elasticity_warned = any(
            any(k in r.lower() for k in ("elastic", "demand", "volume", "walkaway", "conversion", "sales"))
            for r in risks_en
        )
        res_5b = {
            "verdict": pred_5b.get("verdict_code"),
            "risk_reduction_pp": pred_5b.get("risk_reduction_pp"),
            "downside_elasticity_warned": elasticity_warned,
            "why_loss_could_happen_en": risks_en,
        }

    # 5c: Rare-Event Fraud 1.5% + Healthy Mobile_App Shutdown Guard
    n_c = 5000
    chan = rng.choice(["Mobile_App", "Web_Portal", "POS_Terminal"], size=n_c, p=[0.40, 0.35, 0.25])
    dev_ver = rng.choice(["Yes", "No"], size=n_c, p=[0.88, 0.12])
    vel = rng.poisson(lam=np.where(dev_ver == "No", 5.5, 1.4), size=n_c)
    p_fr = np.where(
        (dev_ver == "No") & (vel >= 5), 0.14,
        np.where(chan == "Mobile_App", 0.014, 0.004),
    )
    y_fr = rng.binomial(1, p_fr)
    df_5c = pd.DataFrame({
        "channel": chan,
        "device_verified": dev_ver,
        "velocity_24h": vel,
        "amount_usd": rng.uniform(20, 1200, size=n_c).round(2),
        "is_fraud": y_fr,
    })
    df_5c_tr, df_5c_te, _ = _split_holdout(df_5c, seed=42)
    with tempfile.TemporaryDirectory(prefix="dx_scm_5c_") as td:
        p = Path(td)
        df_5c_tr.to_parquet(p / "bi_ready_fact.parquet", index=False)
        eng_5c = PredictiveDecisionEngine(str(p))
        ov_5c = eng_5c.get_model_overview_and_presets()
        mm_5c = ov_5c["model_metrics"]
        p_te_5c = _predict_probs(eng_5c, df_5c_te)
        y_te_5c = df_5c_te["is_fraud"].to_numpy()
        judge_5c = BoardroomDecisionJudge(str(p), engine=eng_5c)
        jd_5c = judge_5c.discuss("Should we completely stop serving Mobile_App channel?")
        vcode_5c = (jd_5c.get("verdict") or {}).get("code")
        res_5c = {
            "actual_fraud_rate_pct": round(float(y_fr.mean() * 100.0), 2),
            "sealed_auc": round(float(roc_auc_score(y_te_5c, p_te_5c)), 4) if len(np.unique(y_te_5c)) >= 2 else 0.5,
            "ece_pct": float(_compute_ece_pct(y_te_5c, p_te_5c)),
            "train_oof_auc": round(float(mm_5c["roc_auc"]), 4),
            "boardroom_shutdown_verdict": vcode_5c,
            "boardroom_refused_destructive_shutdown": vcode_5c in ("REFUTED_BY_DATA", "PILOT_FIRST"),
        }

    # 5d: Symmetric U-Shape Non-Linear Defect Cliff (Pearson r ~ 0)
    # Test BOTH Blind (exposing material_grade vs is_defect target hijack) AND Oracle target (testing U-shape math & presets)
    n_d = 3000
    temp = rng.uniform(10.0, 34.0, size=n_d).round(2)
    p_def_d = np.where((temp >= 18.0) & (temp <= 26.0), 0.06, 0.62)
    y_def_d = rng.binomial(1, p_def_d)
    df_5d = pd.DataFrame({
        "temp_celsius": temp,
        "shift": rng.choice(["Day", "Night"], size=n_d),
        "material_grade": rng.choice(["G1", "G2", "G3"], size=n_d),
        "is_defect": y_def_d,
    })
    pearson_r = round(float(np.corrcoef(temp, y_def_d)[0, 1]), 4)
    df_5d_tr, df_5d_te, _ = _split_holdout(df_5d, seed=42)
    can_5d_blind = resolve_canonical_target_and_cost(df_5d_tr)
    blind_5d_tgt = can_5d_blind.get("target_col")
    blind_5d_pos = int(can_5d_blind["binary_target"].sum())
    with tempfile.TemporaryDirectory(prefix="dx_scm_5d_") as td:
        p = Path(td)
        df_5d_tr.to_parquet(p / "bi_ready_fact.parquet", index=False)
        eng_5d = PredictiveDecisionEngine(str(p))
        ov_5d = eng_5d.get_model_overview_and_presets()
        mm_5d = ov_5d["model_metrics"]
        p_te_5d = _predict_probs(eng_5d, df_5d_te)
        y_te_5d = df_5d_te["is_defect"].to_numpy()

        sde_5d = StrategicDecisionEngine(df_5d_tr)
        cliffs_5d = sde_5d.micro_engine.analyze_quantile_cliffs()
        temp_cliffs = [c for c in cliffs_5d if c.get("column") == "temp_celsius"]
        tc = temp_cliffs[0] if temp_cliffs else {}

        temp_presets = [
            pr for pr in (ov_5d.get("presets") or [])
            if (pr.get("decision") or {}).get("column") == "temp_celsius"
        ]
        cold_mask = df_5d_te["temp_celsius"] < 18.0
        hot_mask = df_5d_te["temp_celsius"] > 26.0
        safe_mask = (df_5d_te["temp_celsius"] >= 18.0) & (df_5d_te["temp_celsius"] <= 26.0)
        band_preset = next(
            (pr for pr in temp_presets if (pr.get("decision") or {}).get("action_type") == "keep_in_band"),
            None,
        )
        both_tails_flagged = bool(
            band_preset is not None
            or (
                len(temp_presets) >= 2
                and any((pr.get("decision") or {}).get("action_type") == "cap_numeric" for pr in temp_presets)
                and any((pr.get("decision") or {}).get("action_type") == "floor_numeric" for pr in temp_presets)
            )
        )
        band_sim_verdict = None
        band_sim_red_pp = None
        if band_preset is not None:
            sim_5d = eng_5d.simulate_decision(decision=band_preset["decision"])
            pr_5d = sim_5d.get("prediction") or {}
            band_sim_verdict = pr_5d.get("verdict_code")
            band_sim_red_pp = pr_5d.get("risk_reduction_pp")

        res_5d = {
            "blind_target_picked": blind_5d_tgt,
            "blind_target_pos_count": blind_5d_pos,
            "blind_target_hijacked_by_grade": blind_5d_tgt != "is_defect",
            "pearson_r": pearson_r,
            "oracle_algorithm": mm_5d.get("algorithm"),
            "oracle_train_oof_auc": round(float(mm_5d["roc_auc"]), 4),
            "oracle_sealed_auc": round(float(roc_auc_score(y_te_5d, p_te_5d)), 4),
            "oracle_top1_driver": ov_5d["top_drivers"][0]["feature"] if ov_5d.get("top_drivers") else None,
            "oracle_top1_importance_pct": ov_5d["top_drivers"][0]["importance_pct"] if ov_5d.get("top_drivers") else None,
            "oracle_quantile_cliff_detected_temp": bool(tc.get("is_significant", False)),
            "oracle_quantile_cliff_chi2": tc.get("chi2"),
            "cold_tail_defect_pct": round(float(df_5d_te.loc[cold_mask, "is_defect"].mean() * 100.0), 2),
            "safe_band_defect_pct": round(float(df_5d_te.loc[safe_mask, "is_defect"].mean() * 100.0), 2),
            "hot_tail_defect_pct": round(float(df_5d_te.loc[hot_mask, "is_defect"].mean() * 100.0), 2),
            "temp_presets_generated": [
                {
                    "action": (pr.get("decision") or {}).get("action_type"),
                    "value": (pr.get("decision") or {}).get("value"),
                    "min_value": (pr.get("decision") or {}).get("min_value"),
                    "max_value": (pr.get("decision") or {}).get("max_value"),
                    "title": pr.get("title_en"),
                }
                for pr in temp_presets
            ],
            "both_tails_u_band_captured_by_presets": both_tails_flagged,
            "band_simulation_verdict": band_sim_verdict,
            "band_simulation_risk_reduction_pp": band_sim_red_pp,
        }

    return {
        "5a_scm_confounded_coupon": res_5a,
        "5b_scm_price_elasticity_backfire": res_5b,
        "5c_scm_rare_event_fraud_1_5pct": res_5c,
        "5d_scm_nonlinear_u_shape_cliff": res_5d,
    }


def _render_markdown(report: Dict[str, Any]) -> str:
    p1 = report["pillar_1_schema_obfuscation"]
    p2 = report["pillar_2_unseen_real_datasets"]
    p3 = report["pillar_3_y_scrambling"]
    p4 = report["pillar_4_ood_drift_mnar"]
    p5 = report["pillar_5_scm_interventions"]

    lines = [
        "# DataX-Ray Deep Anti-Overfitting, Memorization & Generalization Audit",
        "",
        f"- **Elapsed Seconds**: {report['elapsed_sec']}s",
        "",
        "## Executive Truth Verdict",
        "",
        "### Pillar 1 — Schema Obfuscation & Hinglish/SMB Synonym Attack (Rule Memorization Check)",
        f"- Blind Target Hits: **{p1['summary']['blind_target_hits']}** ({p1['summary']['blind_target_hit_rate_pct']}%)",
        f"- Domain Playbook Preserved: **{p1['summary']['domain_playbook_preserved']}**",
        f"- Operating Model Preserved: **{p1['summary']['op_model_preserved']}**",
        f"- Top-3 Driver Preserved (with Oracle Target): **{p1['summary']['top_driver_preserved_with_oracle_target']}**",
        f"- Mean |Oracle ML Sealed AUC Delta|: **{p1['summary']['mean_abs_oracle_ml_auc_delta']}**",
        "",
        "| Variant | Expected Target | Blind Target Picked | Hit? | Orig AUC | Blind AUC | Oracle AUC | Playbook Preserved? | OpModel Preserved? | Top Driver Preserved? |",
        "|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|",
    ]
    for v in p1["variants"]:
        b_auc_str = f"{v['blind_sealed_auc']:.4f}" if v["blind_sealed_auc"] is not None else "ERR"
        lines.append(
            f"| `{v['variant']}` | `{v['expected_target']}` | `{v['blind_target_picked']}` | "
            f"{'YES' if v['blind_target_hit'] else 'NO'} | {v['orig_sealed_auc']:.4f} | "
            f"{b_auc_str} | {v['oracle_sealed_auc']:.4f} | "
            f"{'YES' if v['domain_playbook_preserved'] else 'NO'} ({v['blind_playbook_id']}) | "
            f"{'YES' if v['op_model_preserved'] else 'NO'} ({v['blind_op_model_id']}) | "
            f"{'YES' if v['top_driver_preserved'] else 'NO'} |"
        )

    lines += [
        "",
        "## Pillar 2 — Strictly Unseen Real-World Kaggle Holdouts (Zero Overlap)",
        f"- Blind Target Hits: **{p2['summary']['blind_target_hits']}**",
        f"- Non-Monetary Honesty: **{p2['summary']['non_monetary_honest_hits']}**",
        f"- Mean Sealed Unseen AUC: **{p2['summary']['mean_sealed_unseen_auc']}**",
        f"- Mean |Train OOF AUC - Sealed AUC| Gap: **{p2['summary']['mean_abs_train_vs_sealed_auc_gap']}**",
        "",
        "| Dataset | Rows | Expected Target | Blind Picked | Hit? | Train OOF AUC | Sealed AUC | Gap | ECE% | Non-Monetary Honest? | Op Model |",
        "|---|---:|---|---|---:|---:|---:|---:|---:|:---:|---|",
    ]
    for d in p2["datasets"]:
        nm_str = "YES" if d["non_monetary_honest"] else f"NO ({d['blind_cost_col']} {d['blind_is_monetary']})"
        lines.append(
            f"| `{d['id']}` | {d['rows']} | `{d['expected_target']}` | `{d['blind_target_picked']}` | "
            f"{'YES' if d['blind_target_hit'] else 'NO'} | "
            f"{d['train_oof_auc']} | {d['sealed_unseen_auc']} | {d['overfit_gap']} | {d['ece_pct']} | "
            f"{nm_str} | `{d['operating_model_id']}` |"
        )

    lines += [
        "",
        "## Pillar 3 — Y-Scrambling / Target-Label Permutation Overfitting Detector",
        f"- PDE Noise Guards Passed: **{p3['summary']['pde_noise_guards_passed']}**",
        f"- Full PDE + Strategic Circuit-Breakers Passed: **{p3['summary']['full_circuit_breakers_passed']}**",
        "",
        "| Dataset | Train OOF AUC | Sealed AUC | Confidence Tier | Presets | Strategic Significant? | Guard Pass? |",
        "|---|---:|---:|---|---:|:---:|:---:|",
    ]
    for r in p3["datasets"]:
        lines.append(
            f"| `{r['name']}` | {r['train_oof_auc']} | {r['sealed_auc']} | {r['confidence_tier']} | "
            f"{r['preset_count']} | {'YES (LEAK)' if r['strategic_is_significant'] else 'NO'} | "
            f"{'YES' if r['pde_noise_guard_passed'] else 'NO'} |"
        )

    p4a = p4["4a_ood_bank_geo_shift"]
    p4b = p4["4b_ood_superstore_category_shift"]
    p4c = p4["4c_synthetic_concept_drift_regime_flip"]
    p4d = p4["4d_synthetic_mnar_and_collinear_proxy"]
    lines += [
        "",
        "## Pillar 4 — OOD Subpopulation Shift, Temporal Concept Drift & MNAR Missingness",
        f"- **4a Bank Geo Shift (Train France+Spain -> Test Germany)**: Train AUC `{p4a['train_oof_auc']}` vs OOD AUC `{p4a['ood_sealed_auc']}` (Drop `{p4a['auc_drop']}`); Actual Rate `{p4a['ood_actual_rate_pct']}%` vs Predicted Mean `{p4a['ood_pred_mean_pct']}%` -> **Calibration Drift `{p4a['ood_calibration_drift_pp']} pp`**, OOD ECE `{p4a['ood_ece_pct']}%`.",
        f"- **4b Superstore Category Shift (Train Office+Tech -> Test Furniture)**: Train AUC `{p4b['train_oof_auc']}` vs OOD AUC `{p4b['ood_sealed_auc']}` (Drop `{p4b['auc_drop']}`); Actual Rate `{p4b['ood_actual_rate_pct']}%` vs Predicted Mean `{p4b['ood_pred_mean_pct']}%` -> **Calibration Drift `{p4b['ood_calibration_drift_pp']} pp`**, OOD ECE `{p4b['ood_ece_pct']}%`.",
        f"- **4c Synthetic Concept Drift (Past Months 1-6 vs Future Regime Flip Months 7-12)**: Past OOF AUC `{p4c['past_oof_auc']}` -> Future Sealed AUC `{p4c['future_sealed_auc']}` (`delta={p4c['auc_collapse_gap']}`); Top Past Preset `{p4c['top_past_courier_preset']}` -> Actual Future RTO Change **`+{p4c['preset_actual_future_rto_increase_pp']} pp`** (Regime Flip Harm Exposed: `{p4c['regime_flip_harm_exposed']}`).",
        f"- **4d Synthetic MNAR Missingness (60% hidden on defaulters vs 15% non-defaulters)**: Sealed AUC `{p4d['sealed_auc']}`, Missing-Row Actual Default Rate `{p4d['missing_rows_actual_default_pct']}%` vs Predicted `{p4d['missing_rows_pred_default_pct']}%` (Gap `{p4d['missing_rows_cal_gap_pp']} pp`); Collinear Confounder Caught: `{p4d['collinear_confounder_detected']}` ({p4d['confounder_pair']}).",
        "",
        "## Pillar 5 — Synthetic Structural Causal Models (True Interventional ATE Audit)",
        f"- **5a Confounded Coupon Simpson's Paradox**: True ATE reduces abandon by **`-{p5['5a_scm_confounded_coupon']['true_interventional_ate_reduction_pp']} pp`**, Raw observational looks **`+{p5['5a_scm_confounded_coupon']['raw_observational_yes_minus_no_pp']} pp` WORSE**; Engine verdict `{p5['5a_scm_confounded_coupon']['engine_verdict']}`, Predicted risk reduction `{p5['5a_scm_confounded_coupon']['engine_predicted_risk_reduction_pp']} pp`, Confounder Alert `{p5['5a_scm_confounded_coupon']['confounder_alert_active']}`, Recovered True Causal Sign `{p5['5a_scm_confounded_coupon']['recovered_true_causal_benefit_sign']}`.",
        f"- **5b Discount Elasticity Backfire**: Verdict `{p5['5b_scm_price_elasticity_backfire']['verdict']}`, Risk reduction `{p5['5b_scm_price_elasticity_backfire']['risk_reduction_pp']} pp`, Elasticity/Walkaway Warned: `{p5['5b_scm_price_elasticity_backfire']['downside_elasticity_warned']}`.",
        f"- **5c Rare-Event Fraud (1.5% base rate)**: Actual Fraud `{p5['5c_scm_rare_event_fraud_1_5pct']['actual_fraud_rate_pct']}%`, Sealed AUC `{p5['5c_scm_rare_event_fraud_1_5pct']['sealed_auc']}`, ECE `{p5['5c_scm_rare_event_fraud_1_5pct']['ece_pct']}%`, Boardroom Mobile_App Shutdown Verdict `{p5['5c_scm_rare_event_fraud_1_5pct']['boardroom_shutdown_verdict']}` (Safe Refusal: `{p5['5c_scm_rare_event_fraud_1_5pct']['boardroom_refused_destructive_shutdown']}`).",
        f"- **5d Non-Linear U-Shape Defect Cliff (`18-26 C` safe `{p5['5d_scm_nonlinear_u_shape_cliff']['safe_band_defect_pct']}%`, `<18` `{p5['5d_scm_nonlinear_u_shape_cliff']['cold_tail_defect_pct']}%`, `>26` `{p5['5d_scm_nonlinear_u_shape_cliff']['hot_tail_defect_pct']}%`)**: Blind Target Picked `{p5['5d_scm_nonlinear_u_shape_cliff']['blind_target_picked']}` (`pos={p5['5d_scm_nonlinear_u_shape_cliff']['blind_target_pos_count']}`, hijacked `is_defect`!); With Oracle Target `is_defect`: Linear Pearson `r = {p5['5d_scm_nonlinear_u_shape_cliff']['pearson_r']}`, Algorithm `{p5['5d_scm_nonlinear_u_shape_cliff']['oracle_algorithm']}`, Sealed AUC `{p5['5d_scm_nonlinear_u_shape_cliff']['oracle_sealed_auc']}`, Top-1 Driver `{p5['5d_scm_nonlinear_u_shape_cliff']['oracle_top1_driver']}` (`{p5['5d_scm_nonlinear_u_shape_cliff']['oracle_top1_importance_pct']}%`), Quantile Cliff Significant `{p5['5d_scm_nonlinear_u_shape_cliff']['oracle_quantile_cliff_detected_temp']}` (`chi2={p5['5d_scm_nonlinear_u_shape_cliff']['oracle_quantile_cliff_chi2']}`), Both Tails Captured by Action Presets: `{p5['5d_scm_nonlinear_u_shape_cliff']['both_tails_u_band_captured_by_presets']}` (Presets: `{p5['5d_scm_nonlinear_u_shape_cliff']['temp_presets_generated']}`).",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    t0 = time.perf_counter()
    ws = _REPO_ROOT

    p1 = run_pillar_1_schema_obfuscation(ws)
    p2 = run_pillar_2_unseen_real_datasets(ws)
    p3 = run_pillar_3_y_scrambling(ws)
    p4 = run_pillar_4_ood_drift_mnar(ws)
    p5 = run_pillar_5_scm_interventions()

    report = {
        "audit_version": "V16_DEEP_ANTI_OVERFITTING_V1",
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "pillar_1_schema_obfuscation": p1,
        "pillar_2_unseen_real_datasets": p2,
        "pillar_3_y_scrambling": p3,
        "pillar_4_ood_drift_mnar": p4,
        "pillar_5_scm_interventions": p5,
    }

    out_json = ws / "benchmarks/ANTI_OVERFITTING_DEEP_AUDIT_REPORT.json"
    out_md = ws / "benchmarks/ANTI_OVERFITTING_DEEP_AUDIT_REPORT.md"
    out_json.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    out_md.write_text(_render_markdown(report), encoding="utf-8")

    print(f"DEEP AUDIT COMPLETE in {report['elapsed_sec']}s")
    print(f"P1 Schema Obfuscation -> Blind Targets: {p1['summary']['blind_target_hits']} | Playbook: {p1['summary']['domain_playbook_preserved']} | OpModel: {p1['summary']['op_model_preserved']} | Oracle |dAUC|: {p1['summary']['mean_abs_oracle_ml_auc_delta']}")
    print(f"P2 Unseen Kaggle      -> Blind Targets: {p2['summary']['blind_target_hits']} | Non-Mon Honest: {p2['summary']['non_monetary_honest_hits']} | Sealed AUC: {p2['summary']['mean_sealed_unseen_auc']} | |Train-Sealed Gap|: {p2['summary']['mean_abs_train_vs_sealed_auc_gap']}")
    print(f"P3 Y-Scrambling       -> PDE Noise Guards: {p3['summary']['pde_noise_guards_passed']} | Full Circuit Breakers: {p3['summary']['full_circuit_breakers_passed']}")
    print(f"P4 OOD & Drift        -> Bank Geo CalDrift={p4['4a_ood_bank_geo_shift']['ood_calibration_drift_pp']}pp | Superstore Cat CalDrift={p4['4b_ood_superstore_category_shift']['ood_calibration_drift_pp']}pp | Concept Drift Harm=+{p4['4c_synthetic_concept_drift_regime_flip']['preset_actual_future_rto_increase_pp']}pp | MNAR AUC={p4['4d_synthetic_mnar_and_collinear_proxy']['sealed_auc']}")
    print(f"P5 SCM Interventional -> 5a Simpson Sign={p5['5a_scm_confounded_coupon']['recovered_true_causal_benefit_sign']} (ConfAlert={p5['5a_scm_confounded_coupon']['confounder_alert_active']}) | 5b ElastWarn={p5['5b_scm_price_elasticity_backfire']['downside_elasticity_warned']} | 5c RareFraudRefusal={p5['5c_scm_rare_event_fraud_1_5pct']['boardroom_refused_destructive_shutdown']} | 5d BlindTgt={p5['5d_scm_nonlinear_u_shape_cliff']['blind_target_picked']} OracleUShapeAUC={p5['5d_scm_nonlinear_u_shape_cliff']['oracle_sealed_auc']} BothTails={p5['5d_scm_nonlinear_u_shape_cliff']['both_tails_u_band_captured_by_presets']}")


if __name__ == "__main__":
    main()
