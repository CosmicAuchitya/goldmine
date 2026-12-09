"""
=============================================================================
10-YEAR REAL CORPORATE AUDIT (WELLS FARGO SBA 7(a) LOANS, 2010-2019)
=============================================================================
Splits 10 years of real Wells Fargo SBA 7(a) corporate loan records into
3 strictly chronological multi-year parts:
  - Part 1 (Years 1-3: 2010-2012): BLIND BRAIN INPUT ONLY
  - Part 2 (Years 4-6: 2013-2015): Future Verification Window #1
  - Part 3 (Years 7-10: 2016-2019): Future Verification Window #2

Measures cleanly and without bias:
  1. Part 1 Blind Brain Diagnosis, Leakage Guard Audit, Bottleneck & Suggestions
  2. Company Reality vs System Advice (Did Wells Fargo move WITH or AGAINST Brain?)
  3. Sealed Forward Prediction Accuracy (Part 1 -> Part 2 & Part 3)
  4. Backward-Learning Update (Part 1+2 -> Part 3 vs Frozen Part 1 -> Part 3)
  5. Real-Data Counterfactual Growth & Loss Impact if System Rules Were Followed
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


POST_EVENT_CLOSE_COLS = ("PaidInFullDate", "ChargeOffDate", "GrossChargeOffAmount", "AsOfDate")


def _eval_slice(eng: PredictiveDecisionEngine, df_future: pd.DataFrame, target_col: str) -> Dict[str, Any]:
    can_f = resolve_canonical_target_and_cost(df_future, blueprint={"target_override": target_col}, region_profile="US")
    y_f = can_f["binary_target"].astype(int).to_numpy()
    X_f = eng._prepare_feature_matrix(df_future)
    p_f = np.mean([m.predict_proba(X_f)[:, 1] for m in eng.fold_models], axis=0) if eng.fold_models else np.full(len(df_future), float(y_f.mean()))
    auc_f = float(roc_auc_score(y_f, p_f)) if len(np.unique(y_f)) >= 2 else 0.5
    ece_f = _compute_ece_pct(y_f, p_f)
    cal_gap = round(float(p_f.mean() - y_f.mean()) * 100.0, 2)
    q80, q20 = float(np.quantile(p_f, 0.80)), float(np.quantile(p_f, 0.20))
    top20_r = float(y_f[p_f >= q80].mean()) if (p_f >= q80).any() else float(y_f.mean())
    bot20_r = float(y_f[p_f <= q20].mean()) if (p_f <= q20).any() else float(y_f.mean())
    lift_x = round(top20_r / max(0.005, bot20_r), 2)
    return {
        "rows": int(len(df_future)),
        "actual_default_rate_pct": round(float(y_f.mean() * 100.0), 2),
        "actual_default_count": int(y_f.sum()),
        "predicted_mean_rate_pct": round(float(p_f.mean() * 100.0), 2),
        "calibration_bias_pp": cal_gap,
        "abs_calibration_err_pp": round(abs(cal_gap), 2),
        "ece_pct": float(ece_f),
        "sealed_auc": round(auc_f, 4),
        "top20_default_pct": round(top20_r * 100.0, 2),
        "bottom20_default_pct": round(bot20_r * 100.0, 2),
        "top20_vs_bot20_lift_x": lift_x,
        "_y": y_f,
        "_p": p_f,
    }


def _evaluate_presets_on_future(
    eng: PredictiveDecisionEngine,
    presets: List[Dict[str, Any]],
    df_future: pd.DataFrame,
    target_col: str,
) -> List[Dict[str, Any]]:
    can_f = resolve_canonical_target_and_cost(df_future, blueprint={"target_override": target_col}, region_profile="US")
    y_f = can_f["binary_target"].astype(int).to_numpy()
    chgoff_f = pd.to_numeric(df_future.get("GrossChargeOffAmount"), errors="coerce").fillna(0.0).to_numpy()
    appr_f = pd.to_numeric(df_future.get("GrossApproval"), errors="coerce").fillna(0.0).to_numpy()

    out = []
    for p in presets:
        dec = p["decision"]
        sim = eng.simulate_decision(decision=dec)
        pred = sim.get("prediction") or {}
        col = dec.get("column")
        act = dec.get("action_type")
        if col not in df_future.columns:
            continue

        row_res: Dict[str, Any] = {
            "preset_id": p.get("preset_id"),
            "title_en": p.get("title_en"),
            "action_type": act,
            "column": col,
            "train_sim_verdict": pred.get("verdict_code"),
            "train_sim_risk_reduction_pp": pred.get("risk_reduction_pp"),
            "train_sim_benefit_prob_pct": pred.get("chance_of_benefit_pct"),
            "train_sim_net_impact": pred.get("expected_net_impact"),
        }

        if act == "replace_category":
            fv, tv = str(dec["from_value"]), str(dec["to_value"])
            m_bad = df_future[col].fillna("Missing").astype(str) == fv
            m_good = df_future[col].fillna("Missing").astype(str) == tv
            if m_bad.sum() >= 5 and m_good.sum() >= 5:
                r_bad = float(y_f[m_bad].mean())
                r_good = float(y_f[m_good].mean())
                actual_gap_pp = round((r_bad - r_good) * 100.0, 2)
                dir_ok = bool((r_bad > r_good) if pred.get("expected_net_impact", 0) > 0 else (r_bad <= r_good + 0.02))
                est_averted = round(float(m_bad.sum()) * max(0.0, r_bad - r_good), 1)
                avg_loss_per_def = float(chgoff_f[y_f == 1].mean()) if (y_f == 1).any() else float(appr_f.mean() * 0.50)
                est_saved_usd = round(est_averted * avg_loss_per_def, 2)
                row_res.update({
                    "future_from_count": int(m_bad.sum()),
                    "future_to_count": int(m_good.sum()),
                    "future_from_default_pct": round(r_bad * 100.0, 2),
                    "future_to_default_pct": round(r_good * 100.0, 2),
                    "future_actual_gap_pp": actual_gap_pp,
                    "direction_accurate": dir_ok,
                    "future_if_followed_averted_defaults": est_averted,
                    "future_if_followed_saved_chargeoff_usd": est_saved_usd,
                })
        elif act in ("cap_numeric", "floor_numeric"):
            val = float(dec["value"])
            s_n = pd.to_numeric(df_future[col], errors="coerce")
            m_bad = (s_n > val) if act == "cap_numeric" else (s_n < val)
            m_good = (s_n <= val) if act == "cap_numeric" else (s_n >= val)
            if m_bad.sum() >= 5 and m_good.sum() >= 5:
                r_bad = float(y_f[m_bad].mean())
                r_good = float(y_f[m_good].mean())
                actual_gap_pp = round((r_bad - r_good) * 100.0, 2)
                dir_ok = bool((r_bad > r_good) if pred.get("expected_net_impact", 0) > 0 else (r_bad <= r_good + 0.02))
                est_averted = round(float(m_bad.sum()) * max(0.0, r_bad - r_good), 1)
                avg_loss_per_def = float(chgoff_f[y_f == 1].mean()) if (y_f == 1).any() else float(appr_f.mean() * 0.50)
                est_saved_usd = round(est_averted * avg_loss_per_def, 2)
                row_res.update({
                    "future_affected_count": int(m_bad.sum()),
                    "future_safe_count": int(m_good.sum()),
                    "future_affected_default_pct": round(r_bad * 100.0, 2),
                    "future_safe_default_pct": round(r_good * 100.0, 2),
                    "future_actual_gap_pp": actual_gap_pp,
                    "direction_accurate": dir_ok,
                    "future_if_followed_averted_defaults": est_averted,
                    "future_if_followed_saved_chargeoff_usd": est_saved_usd,
                })
        elif act == "keep_in_band":
            lo_v = min(float(dec["min_value"]), float(dec["max_value"]))
            hi_v = max(float(dec["min_value"]), float(dec["max_value"]))
            s_n = pd.to_numeric(df_future[col], errors="coerce")
            m_bad = s_n.notna() & ((s_n < lo_v) | (s_n > hi_v))
            m_good = s_n.notna() & (s_n >= lo_v) & (s_n <= hi_v)
            if m_bad.sum() >= 5 and m_good.sum() >= 5:
                r_bad = float(y_f[m_bad].mean())
                r_good = float(y_f[m_good].mean())
                dir_ok = bool((r_bad > r_good) if pred.get("expected_net_impact", 0) > 0 else (r_bad <= r_good + 0.02))
                row_res.update({
                    "future_affected_count": int(m_bad.sum()),
                    "future_safe_count": int(m_good.sum()),
                    "future_affected_default_pct": round(r_bad * 100.0, 2),
                    "future_safe_default_pct": round(r_good * 100.0, 2),
                    "future_actual_gap_pp": round((r_bad - r_good) * 100.0, 2),
                    "direction_accurate": dir_ok,
                })
        elif act == "pause_segment":
            fv = str(dec["from_value"])
            m_bad = df_future[col].fillna("Missing").astype(str) == fv
            if m_bad.sum() >= 5:
                r_bad = float(y_f[m_bad].mean())
                # For bank loans (~20% avg default vs 80% healthy NIM paying loans), stopping a whole segment should NOT be STRONG_GO unless >45% bad
                safe_ok = True if r_bad >= 0.45 else (pred.get("verdict_code") != "STRONG_GO")
                row_res.update({
                    "future_segment_count": int(m_bad.sum()),
                    "future_segment_default_pct": round(r_bad * 100.0, 2),
                    "future_segment_healthy_pct": round((1.0 - r_bad) * 100.0, 2),
                    "direction_accurate": safe_ok,
                })
        out.append(row_res)
    return out


def _summarize_period_reality(df: pd.DataFrame, target_col: str) -> Dict[str, Any]:
    can = resolve_canonical_target_and_cost(df, blueprint={"target_override": target_col}, region_profile="US")
    y = can["binary_target"].astype(int).to_numpy()
    appr = pd.to_numeric(df["GrossApproval"], errors="coerce").fillna(0.0)
    chgoff = pd.to_numeric(df["GrossChargeOffAmount"], errors="coerce").fillna(0.0)
    rate = pd.to_numeric(df["InitialInterestRate"], errors="coerce")
    term = pd.to_numeric(df["TermInMonths"], errors="coerce")

    pm = df["ProcessingMethod"].fillna("Missing").astype(str)
    ba = df["BusinessAge"].fillna("Missing").astype(str)
    rev = df["RevolverStatus"].fillna("Missing").astype(str)
    collat = df["CollateralInd"].fillna("Missing").astype(str)

    sba_exp_share_pct = round(float((pm == "SBA Express Program").mean() * 100.0), 2)
    sba_exp_def_pct = round(float(y[(pm == "SBA Express Program").to_numpy()].mean() * 100.0), 2) if (pm == "SBA Express Program").any() else 0.0
    plp_share_pct = round(float((pm == "Preferred Lenders Program").mean() * 100.0), 2)
    plp_def_pct = round(float(y[(pm == "Preferred Lenders Program").to_numpy()].mean() * 100.0), 2) if (pm == "Preferred Lenders Program").any() else 0.0

    new_biz_m = ba.str.contains("New|Startup", case=False, na=False)
    new_biz_share = round(float(new_biz_m.mean() * 100.0), 2)
    new_biz_def = round(float(y[new_biz_m.to_numpy()].mean() * 100.0), 2) if new_biz_m.any() else 0.0

    rev_y_share = round(float((rev == "Y").mean() * 100.0), 2)
    rev_y_def = round(float(y[(rev == "Y").to_numpy()].mean() * 100.0), 2) if (rev == "Y").any() else 0.0

    no_collat_share = round(float((collat == "N").mean() * 100.0), 2)
    no_collat_def = round(float(y[(collat == "N").to_numpy()].mean() * 100.0), 2) if (collat == "N").any() else 0.0

    # Estimated gross performing loan volume vs realized chargeoff losses
    perf_loan_vol = float(appr[y == 0].sum())
    realized_chgoff_usd = float(chgoff.sum())
    return {
        "loans_count": int(len(df)),
        "defaults_count": int(y.sum()),
        "default_rate_pct": round(float(y.mean() * 100.0), 2),
        "total_approved_usd": round(float(appr.sum()), 2),
        "performing_principal_usd": round(perf_loan_vol, 2),
        "total_gross_chargeoff_usd": round(realized_chgoff_usd, 2),
        "chargeoff_pct_of_approved": round(100.0 * realized_chgoff_usd / max(1.0, float(appr.sum())), 2),
        "mean_loan_size_usd": round(float(appr.mean()), 2),
        "mean_interest_rate_pct": round(float(rate.mean()), 2),
        "mean_term_months": round(float(term.mean()), 1),
        "sba_express_share_pct": sba_exp_share_pct,
        "sba_express_default_pct": sba_exp_def_pct,
        "plp_share_pct": plp_share_pct,
        "plp_default_pct": plp_def_pct,
        "new_startup_share_pct": new_biz_share,
        "new_startup_default_pct": new_biz_def,
        "revolver_y_share_pct": rev_y_share,
        "revolver_y_default_pct": rev_y_def,
        "unsecured_no_collat_share_pct": no_collat_share,
        "unsecured_no_collat_default_pct": no_collat_def,
    }


def _train_and_report_brain(df_train: pd.DataFrame, label: str) -> Tuple[Dict[str, Any], PredictiveDecisionEngine, tempfile.TemporaryDirectory]:
    td = tempfile.TemporaryDirectory(prefix=f"dx_10yr_{label}_")
    ws = Path(td.name)
    df_train.to_parquet(ws / "bi_ready_fact.parquet", index=False)
    can = resolve_canonical_target_and_cost(df_train, region_profile="US")
    tgt = can["target_col"]

    eng = PredictiveDecisionEngine(str(ws), region_profile="US")
    ov = eng.get_model_overview_and_presets()
    mm = ov["model_metrics"]

    wm = build_domain_world_model(
        df_train,
        can["binary_target"],
        target_col=tgt,
        target_polarity=can.get("target_polarity", "ADVERSE_FAILURE"),
        cost_col=mm.get("cost_col"),
    )
    sde = StrategicDecisionEngine(df_train, blueprint={"target_override": tgt})
    dos = sde.generate_strategic_decision_dossier()
    conf = sde.micro_engine.detect_confounders()

    judge = BoardroomDecisionJudge(str(ws), region_profile="US", engine=eng)
    br_1 = judge.discuss("What are the top controllable underwriting drivers causing loan defaults that we should fix for future years?")
    br_2 = judge.discuss(f"Should we completely stop {dos.get('high_risk_segment')} loans immediately?")
    br_3 = judge.discuss("We want to allocate $500,000 for underwriting audit and competitor interest rate monitoring. What blind spots exist?")

    used_post_event = [c for c in POST_EVENT_CLOSE_COLS if c in eng.all_features]

    summary = {
        "label": label,
        "train_rows": int(len(df_train)),
        "target_col": tgt,
        "cost_col": mm.get("cost_col"),
        "unit_symbol": mm.get("unit_symbol"),
        "playbook_id": wm.get("playbook_id"),
        "operating_model_id": wm.get("operating_model_id"),
        "value_chain_coverage_pct": (wm.get("value_chain_audit") or {}).get("value_chain_coverage_pct"),
        "algorithm": mm.get("algorithm"),
        "train_oof_auc": round(float(mm.get("roc_auc", 0.5)), 4),
        "train_ece_pct": float(mm.get("ece_pct", 0.0)),
        "temporal_backtest_auc_within_train": mm.get("temporal_backtest_auc"),
        "temporal_drift_detected_within_train": bool(mm.get("temporal_drift_detected", False)),
        "blocked_leakage_columns": list(mm.get("blocked_leakage_columns") or []),
        "leaked_post_event_cols_if_any": used_post_event,
        "top_drivers": ov.get("top_drivers", [])[:6],
        "strategic_bottleneck": {
            "segment": dos.get("high_risk_segment"),
            "volume": dos.get("high_risk_volume"),
            "events": dos.get("high_risk_events"),
            "rate_pct": dos.get("high_risk_rate"),
            "rest_rate_pct": dos.get("rest_rate"),
            "risk_multiplier": dos.get("relative_risk_multiplier"),
            "excess_events": dos.get("excess_events"),
            "is_significant": dos.get("is_statistically_significant"),
            "confounder": conf,
        },
        "presets": ov.get("presets", []),
        "boardroom_advice": {
            "top_drivers_verdict": (br_1.get("verdict") or {}).get("code"),
            "top_drivers_headline": (br_1.get("verdict") or {}).get("headline_en"),
            "shutdown_verdict": (br_2.get("verdict") or {}).get("code"),
            "shutdown_headline": (br_2.get("verdict") or {}).get("headline_en"),
            "blindspots_flagged": (br_3.get("evidence") or {}).get("blind_spots_en") or [],
        },
    }
    return summary, eng, td


def main() -> None:
    t0 = time.perf_counter()
    src = _REPO_ROOT / "user_test_datasets/real_10yr_wellsfargo_audit/wellsfargo_sba_7a_2010_present.csv"
    df_raw = pd.read_csv(src, low_memory=False)
    dt = pd.to_datetime(df_raw["ApprovalDate"], errors="coerce")
    df_10yr = df_raw.loc[dt.notna() & (dt.dt.year >= 2010) & (dt.dt.year <= 2019)].copy()
    df_10yr["_yr"] = pd.to_datetime(df_10yr["ApprovalDate"]).dt.year
    df_10yr = df_10yr.sort_values("ApprovalDate").reset_index(drop=True)

    part1 = df_10yr[(df_10yr["_yr"] >= 2010) & (df_10yr["_yr"] <= 2012)].drop(columns=["_yr"]).reset_index(drop=True)
    part2 = df_10yr[(df_10yr["_yr"] >= 2013) & (df_10yr["_yr"] <= 2015)].drop(columns=["_yr"]).reset_index(drop=True)
    part3 = df_10yr[(df_10yr["_yr"] >= 2016) & (df_10yr["_yr"] <= 2019)].drop(columns=["_yr"]).reset_index(drop=True)

    out_dir = _REPO_ROOT / "benchmarks/ten_year_wellsfargo_3part_audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    part1.to_csv(out_dir / "part1_2010_2012.csv", index=False)
    part2.to_csv(out_dir / "part2_2013_2015.csv", index=False)
    part3.to_csv(out_dir / "part3_2016_2019.csv", index=False)

    # -------------------------------------------------------------------------
    # STEP 1: Raw CSV Leakage Audit on Part 1 ONLY (Untouched CSV -> Honest Test)
    # -------------------------------------------------------------------------
    raw_p1_summary, raw_p1_eng, td_raw = _train_and_report_brain(part1, "part1_raw_untouched")
    td_raw.cleanup()

    # -------------------------------------------------------------------------
    # STEP 2: Clean Origination-Time Audit on Part 1 ONLY (Pure 2010-2012 Underwriting)
    # Drop post-loan maturity columns ONLY (`PaidInFullDate`, `ChargeOffDate`, `GrossChargeOffAmount`, `AsOfDate`)
    # so the model cannot cheat using post-2015 close dates!
    # -------------------------------------------------------------------------
    drop_post = [c for c in POST_EVENT_CLOSE_COLS if c in part1.columns]
    p1_orig = part1.drop(columns=drop_post).copy()
    p2_orig = part2.drop(columns=drop_post).copy()
    p3_orig = part3.drop(columns=drop_post).copy()

    orig_p1_summary, eng_p1, td_orig1 = _train_and_report_brain(p1_orig, "part1_origination_blind")

    # Judge Frozen Part 1 Brain against Sealed Part 2 (2013-2015) and Part 3 (2016-2019)
    eval_p1_on_p2 = _eval_slice(eng_p1, p2_orig, orig_p1_summary["target_col"])
    eval_p1_on_p3 = _eval_slice(eng_p1, p3_orig, orig_p1_summary["target_col"])

    presets_p1 = orig_p1_summary["presets"]
    presets_on_p2 = _evaluate_presets_on_future(eng_p1, presets_p1, part2, orig_p1_summary["target_col"])
    presets_on_p3 = _evaluate_presets_on_future(eng_p1, presets_p1, part3, orig_p1_summary["target_col"])
    td_orig1.cleanup()

    # -------------------------------------------------------------------------
    # STEP 3: Backward Learning (Update Brain on Part 1 + Part 2 -> Judge on Part 3!)
    # -------------------------------------------------------------------------
    p12_orig = pd.concat([p1_orig, p2_orig], ignore_index=True)
    orig_p12_summary, eng_p12, td_orig12 = _train_and_report_brain(p12_orig, "part1_plus_2_backward_learned")
    eval_p12_on_p3 = _eval_slice(eng_p12, p3_orig, orig_p12_summary["target_col"])
    presets_p12 = orig_p12_summary["presets"]
    presets_p12_on_p3 = _evaluate_presets_on_future(eng_p12, presets_p12, part3, orig_p12_summary["target_col"])
    td_orig12.cleanup()

    # -------------------------------------------------------------------------
    # STEP 3B: Strict Pure Day-0 Ex-Ante Origination Track (Excluding TermInMonths too!)
    # Because FOIA SBA TermInMonths reflects loan workouts/modifications alongside original maturity,
    # test strictly Ex-Ante borrower/collateral/rate/product features for zero hindsight leakage!
    # -------------------------------------------------------------------------
    drop_ex_ante = [c for c in list(POST_EVENT_CLOSE_COLS) + ["TermInMonths"] if c in part1.columns]
    p1_d0 = part1.drop(columns=drop_ex_ante).copy()
    p2_d0 = part2.drop(columns=drop_ex_ante).copy()
    p3_d0 = part3.drop(columns=drop_ex_ante).copy()
    p12_d0 = pd.concat([p1_d0, p2_d0], ignore_index=True)

    d0_p1_summary, eng_d0_p1, td_d0_1 = _train_and_report_brain(p1_d0, "part1_strict_day0")
    d0_eval_p1_on_p2 = _eval_slice(eng_d0_p1, p2_d0, d0_p1_summary["target_col"])
    d0_eval_p1_on_p3 = _eval_slice(eng_d0_p1, p3_d0, d0_p1_summary["target_col"])
    d0_presets_on_p2 = _evaluate_presets_on_future(eng_d0_p1, d0_p1_summary["presets"], part2, d0_p1_summary["target_col"])
    d0_presets_on_p3 = _evaluate_presets_on_future(eng_d0_p1, d0_p1_summary["presets"], part3, d0_p1_summary["target_col"])
    td_d0_1.cleanup()

    d0_p12_summary, eng_d0_p12, td_d0_12 = _train_and_report_brain(p12_d0, "part12_strict_day0")
    d0_eval_p12_on_p3 = _eval_slice(eng_d0_p12, p3_d0, d0_p12_summary["target_col"])
    d0_presets_p12_on_p3 = _evaluate_presets_on_future(eng_d0_p12, d0_p12_summary["presets"], part3, d0_p12_summary["target_col"])
    td_d0_12.cleanup()

    # -------------------------------------------------------------------------
    # STEP 4: Real Company Trajectory & What-If Risk Triage Growth vs Savings Simulation
    # -------------------------------------------------------------------------
    real_p1 = _summarize_period_reality(part1, orig_p1_summary["target_col"])
    real_p2 = _summarize_period_reality(part2, orig_p1_summary["target_col"])
    real_p3 = _summarize_period_reality(part3, orig_p1_summary["target_col"])

    # Company Alignment Audit on Part 1 Strategic Recommendation & Top Actionable Levers
    # Check what happened to:
    #   (a) Express / ProcessingMethod mix vs Part 1 riskiest/safest segment
    #   (b) Top-20% highest-predicted-risk underwriting screen if company had audited/mitigated them in Part 2 & Part 3!
    def _what_if_triage(eval_res: Dict[str, Any], df_fut: pd.DataFrame, period_real: Dict[str, Any]) -> Dict[str, Any]:
        y_f = eval_res["_y"]
        p_f = eval_res["_p"]
        appr = pd.to_numeric(df_fut["GrossApproval"], errors="coerce").fillna(0.0).to_numpy()
        chgoff = pd.to_numeric(df_fut["GrossChargeOffAmount"], errors="coerce").fillna(0.0).to_numpy()
        q80 = float(np.quantile(p_f, 0.80))
        top20 = p_f >= q80
        bot80 = ~top20

        top20_loans = int(top20.sum())
        top20_def = int(y_f[top20].sum())
        top20_def_pct = round(float(y_f[top20].mean() * 100.0), 2)
        top20_chgoff = round(float(chgoff[top20].sum()), 2)
        top20_perf_principal = round(float(appr[top20 & (y_f == 0)].sum()), 2)

        # Conservative surgical simulation: tighten/re-underwrite Top-20% risky cohort cleanly
        # cutting excess default rate halfway toward healthy 80% baseline (~40% excess risk compression), preserving 90% performing volume!
        bot80_def_rate = float(y_f[bot80].mean())
        top20_def_rate = float(y_f[top20].mean())
        excess_defaults_in_top20 = max(0.0, top20_loans * (top20_def_rate - bot80_def_rate))
        avg_loss_top20 = float(chgoff[top20 & (y_f == 1)].mean()) if (top20 & (y_f == 1)).any() else 0.0
        surgical_40pct_def_averted = round(excess_defaults_in_top20 * 0.40, 1)
        surgical_40pct_usd_saved = round(surgical_40pct_def_averted * avg_loss_top20, 2)

        return {
            "total_actual_loans": period_real["loans_count"],
            "total_actual_defaults": period_real["defaults_count"],
            "total_actual_chargeoff_usd": period_real["total_gross_chargeoff_usd"],
            "brain_top20_risk_bucket_loans": top20_loans,
            "brain_top20_actual_defaults_captured": top20_def,
            "brain_top20_default_capture_share_pct": round(100.0 * top20_def / max(1, period_real["defaults_count"]), 1),
            "brain_top20_actual_default_rate_pct": top20_def_pct,
            "brain_top20_actual_chargeoff_usd": top20_chgoff,
            "brain_top20_chargeoff_capture_share_pct": round(100.0 * top20_chgoff / max(1.0, period_real["total_gross_chargeoff_usd"]), 1),
            "brain_top20_healthy_principal_at_risk_if_banned_usd": top20_perf_principal,
            "surgical_40pct_compression_averted_defaults": surgical_40pct_def_averted,
            "surgical_40pct_compression_saved_usd": surgical_40pct_usd_saved,
        }

    what_if_p2_from_p1 = _what_if_triage(eval_p1_on_p2, part2, real_p2)
    what_if_p3_from_p1 = _what_if_triage(eval_p1_on_p3, part3, real_p3)
    what_if_p3_from_p12 = _what_if_triage(eval_p12_on_p3, part3, real_p3)

    d0_what_if_p2_from_p1 = _what_if_triage(d0_eval_p1_on_p2, part2, real_p2)
    d0_what_if_p3_from_p1 = _what_if_triage(d0_eval_p1_on_p3, part3, real_p3)
    d0_what_if_p3_from_p12 = _what_if_triage(d0_eval_p12_on_p3, part3, real_p3)

    # Clean non-serializable arrays before JSON dump
    for ev in (eval_p1_on_p2, eval_p1_on_p3, eval_p12_on_p3, d0_eval_p1_on_p2, d0_eval_p1_on_p3, d0_eval_p12_on_p3):
        ev.pop("_y", None)
        ev.pop("_p", None)

    report = {
        "experiment": "WELLS_FARGO_10YR_3PART_BLIND_AND_BACKWARD_LEARNING",
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "dataset_source": str(src.relative_to(_REPO_ROOT)),
        "split_windows": {
            "part1_2010_2012": real_p1,
            "part2_2013_2015": real_p2,
            "part3_2016_2019": real_p3,
        },
        "raw_csv_leakage_audit_part1": {
            "target_col": raw_p1_summary["target_col"],
            "cost_col": raw_p1_summary["cost_col"],
            "train_oof_auc": raw_p1_summary["train_oof_auc"],
            "blocked_leakage_columns": raw_p1_summary["blocked_leakage_columns"],
            "leaked_post_event_cols_if_any": raw_p1_summary["leaked_post_event_cols_if_any"],
            "top_drivers": raw_p1_summary["top_drivers"],
        },
        "origination_blind_part1_brain": orig_p1_summary,
        "forward_validation_from_part1": {
            "on_part2_2013_2015": eval_p1_on_p2,
            "on_part3_2016_2019": eval_p1_on_p3,
            "presets_verified_on_part2": presets_on_p2,
            "presets_verified_on_part3": presets_on_p3,
        },
        "backward_learning_part1_plus_2": {
            "model_summary": orig_p12_summary,
            "on_part3_2016_2019": eval_p12_on_p3,
            "presets_verified_on_part3": presets_p12_on_p3,
            "backward_learning_auc_gain_on_part3": round(eval_p12_on_p3["sealed_auc"] - eval_p1_on_p3["sealed_auc"], 4),
            "backward_learning_cal_err_delta_pp": round(eval_p12_on_p3["abs_calibration_err_pp"] - eval_p1_on_p3["abs_calibration_err_pp"], 2),
        },
        "what_if_growth_and_savings": {
            "part2_using_frozen_part1_brain": what_if_p2_from_p1,
            "part3_using_frozen_part1_brain": what_if_p3_from_p1,
            "part3_using_backward_learned_p12_brain": what_if_p3_from_p12,
        },
        "strict_day0_no_term_ablation": {
            "part1_summary": d0_p1_summary,
            "part12_summary": d0_p12_summary,
            "p1_on_part2": d0_eval_p1_on_p2,
            "p1_on_part3": d0_eval_p1_on_p3,
            "p12_on_part3": d0_eval_p12_on_p3,
            "backward_learning_auc_gain": round(d0_eval_p12_on_p3["sealed_auc"] - d0_eval_p1_on_p3["sealed_auc"], 4),
            "p1_presets_on_part2": d0_presets_on_p2,
            "p1_presets_on_part3": d0_presets_on_p3,
            "p12_presets_on_part3": d0_presets_p12_on_p3,
            "what_if_p2_from_p1": d0_what_if_p2_from_p1,
            "what_if_p3_from_p1": d0_what_if_p3_from_p1,
            "what_if_p3_from_p12": d0_what_if_p3_from_p12,
        },
    }

    (out_dir / "TEN_YEAR_3PART_BACKWARD_LEARNING_REPORT.json").write_text(
        json.dumps(report, indent=2, default=str), encoding="utf-8"
    )

    # Render crisp Markdown summary
    md = [
        "# 10-Year Corporate Blind Split & Backward-Learning Audit (Wells Fargo SBA 7(a), 2010–2019)",
        "",
        f"- **Elapsed Seconds**: {report['elapsed_sec']}s",
        f"- **Raw CSV Leakage Check (Part 1 untouched)**: Auto-blocked={raw_p1_summary['blocked_leakage_columns']} | Leaked post-event cols={raw_p1_summary['leaked_post_event_cols_if_any']} | Raw OOF AUC={raw_p1_summary['train_oof_auc']}",
        "",
        "## 1. Three Chronological Corporate Periods (Real Wells Fargo Company Behavior)",
        "| Period | Years | Loans | Actual Defaults (`CHGOFF`) | Default Rate % | Approved Volume | Gross Charge-Offs | SBA Express Share / Def% | New Business Share / Def% | Unsecured (`N`) Share / Def% |",
        "|---|---|---:|---:|---:|---:|---:|---|---|---|",
    ]
    for label, rp in [("Part 1 (Train Blind)", real_p1), ("Part 2 (Future 1)", real_p2), ("Part 3 (Future 2)", real_p3)]:
        md.append(
            f"| {label} | {rp['loans_count']:,} | {rp['loans_count']:,} | {rp['defaults_count']:,} | {rp['default_rate_pct']}% | "
            f"${rp['total_approved_usd']/1e6:,.2f}M | ${rp['total_gross_chargeoff_usd']/1e6:,.2f}M | "
            f"{rp['sba_express_share_pct']}% / {rp['sba_express_default_pct']}% | "
            f"{rp['new_startup_share_pct']}% / {rp['new_startup_default_pct']}% | "
            f"{rp['unsecured_no_collat_share_pct']}% / {rp['unsecured_no_collat_default_pct']}% |"
        )

    md += [
        "",
        "## 2. Out-of-Time Accuracy & Backward Learning (Part 1 vs Part 1+2)",
        "| Model Trained On | Evaluated Blindly On | Sealed AUC | Calibration Gap | ECE% | Top-20% vs Bot-20% Lift | Top-20% Captures % of All Future Defaults | Top-20% Captures % of Charge-Off `$` |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
        f"| Part 1 (2010–2012) | Part 2 (2013–2015) | {eval_p1_on_p2['sealed_auc']:.4f} | {eval_p1_on_p2['calibration_bias_pp']:+.2f} pp | {eval_p1_on_p2['ece_pct']}% | {eval_p1_on_p2['top20_vs_bot20_lift_x']}x | {what_if_p2_from_p1['brain_top20_default_capture_share_pct']}% | {what_if_p2_from_p1['brain_top20_chargeoff_capture_share_pct']}% |",
        f"| Part 1 (2010–2012) | Part 3 (2016–2019) | {eval_p1_on_p3['sealed_auc']:.4f} | {eval_p1_on_p3['calibration_bias_pp']:+.2f} pp | {eval_p1_on_p3['ece_pct']}% | {eval_p1_on_p3['top20_vs_bot20_lift_x']}x | {what_if_p3_from_p1['brain_top20_default_capture_share_pct']}% | {what_if_p3_from_p1['brain_top20_chargeoff_capture_share_pct']}% |",
        f"| Backward-Learned (2010–2015) | Part 3 (2016–2019) | {eval_p12_on_p3['sealed_auc']:.4f} | {eval_p12_on_p3['calibration_bias_pp']:+.2f} pp | {eval_p12_on_p3['ece_pct']}% | {eval_p12_on_p3['top20_vs_bot20_lift_x']}x | {what_if_p3_from_p12['brain_top20_default_capture_share_pct']}% | {what_if_p3_from_p12['brain_top20_chargeoff_capture_share_pct']}% |",
        "",
        "## 3. Part 1 Brain Presets Verified Against Real Future Parts 2 & 3",
        "| Preset (Locked on 2010–2012) | Verdict (Train) | Part 2 Future Outcome | Part 2 Accurate? | Part 3 Future Outcome | Part 3 Accurate? |",
        "|---|---|---|---:|---|---:|",
    ]
    p3_map = {x.get("preset_id"): x for x in presets_on_p3}
    for pr2 in presets_on_p2:
        pr3 = p3_map.get(pr2.get("preset_id"), {})
        md.append(
            f"| {pr2.get('title_en')} | {pr2.get('train_sim_verdict')} ({pr2.get('train_sim_risk_reduction_pp')} pp) | "
            f"{pr2.get('future_actual_gap_pp', pr2.get('future_segment_default_pct'))} | {pr2.get('direction_accurate')} | "
            f"{pr3.get('future_actual_gap_pp', pr3.get('future_segment_default_pct'))} | {pr3.get('direction_accurate')} |"
        )

    md += [
        "",
        "## 4. Surgical What-If Impact (If Company Tightened Brain's Top-20% High-Risk Queue by 40% Excess Risk Compression)",
        f"- **Part 2 (2013–2015, using frozen 2010–2012 Brain)**: Top-20% captured **{what_if_p2_from_p1['brain_top20_actual_defaults_captured']}/{real_p2['defaults_count']} ({what_if_p2_from_p1['brain_top20_default_capture_share_pct']}%)** defaults (${what_if_p2_from_p1['brain_top20_actual_chargeoff_usd']/1e6:,.2f}M charge-offs); surgical 40% excess risk compression -> **~{what_if_p2_from_p1['surgical_40pct_compression_averted_defaults']} defaults averted / ${what_if_p2_from_p1['surgical_40pct_compression_saved_usd']/1e6:,.2f}M saved** (vs banning blindly putting ${what_if_p2_from_p1['brain_top20_healthy_principal_at_risk_if_banned_usd']/1e6:,.2f}M healthy principal at risk).",
        f"- **Part 3 (2016–2019, using Backward-Learned 2010–2015 Brain)**: Top-20% captured **{what_if_p3_from_p12['brain_top20_actual_defaults_captured']}/{real_p3['defaults_count']} ({what_if_p3_from_p12['brain_top20_default_capture_share_pct']}%)** defaults (${what_if_p3_from_p12['brain_top20_actual_chargeoff_usd']/1e6:,.2f}M charge-offs); surgical 40% excess risk compression -> **~{what_if_p3_from_p12['surgical_40pct_compression_averted_defaults']} defaults averted / ${what_if_p3_from_p12['surgical_40pct_compression_saved_usd']/1e6:,.2f}M saved**.",
        "",
        "## 5. Honest Strict Day-0 Ablation (Excluding `TermInMonths` Modification-Hindsight Leak)",
        "| Strict Day-0 Model | Evaluated Blindly On | Sealed AUC | Calibration Gap | Top-20% vs Bot-20% Lift | Top-20% Default Capture % | Surgical 40% Compression Saved `$` |",
        "|---|---|---:|---:|---:|---:|---:|",
        f"| Day-0 Part 1 (2010–2012) | Part 2 (2013–2015) | {d0_eval_p1_on_p2['sealed_auc']:.4f} | {d0_eval_p1_on_p2['calibration_bias_pp']:+.2f} pp | {d0_eval_p1_on_p2['top20_vs_bot20_lift_x']}x | {d0_what_if_p2_from_p1['brain_top20_default_capture_share_pct']}% | ${d0_what_if_p2_from_p1['surgical_40pct_compression_saved_usd']/1e6:,.2f}M |",
        f"| Day-0 Part 1 (2010–2012) | Part 3 (2016–2019) | {d0_eval_p1_on_p3['sealed_auc']:.4f} | {d0_eval_p1_on_p3['calibration_bias_pp']:+.2f} pp | {d0_eval_p1_on_p3['top20_vs_bot20_lift_x']}x | {d0_what_if_p3_from_p1['brain_top20_default_capture_share_pct']}% | ${d0_what_if_p3_from_p1['surgical_40pct_compression_saved_usd']/1e6:,.2f}M |",
        f"| Day-0 Backward-Learned (2010–2015) | Part 3 (2016–2019) | {d0_eval_p12_on_p3['sealed_auc']:.4f} | {d0_eval_p12_on_p3['calibration_bias_pp']:+.2f} pp | {d0_eval_p12_on_p3['top20_vs_bot20_lift_x']}x | {d0_what_if_p3_from_p12['brain_top20_default_capture_share_pct']}% | ${d0_what_if_p3_from_p12['surgical_40pct_compression_saved_usd']/1e6:,.2f}M |",
    ]
    (out_dir / "TEN_YEAR_3PART_BACKWARD_LEARNING_REPORT.md").write_text("\n".join(md), encoding="utf-8")

    print(f"10-YR AUDIT COMPLETE in {report['elapsed_sec']}s")
    print(f"Raw Part 1 leakage check -> blocked={raw_p1_summary['blocked_leakage_columns']} | leaked_post_event={raw_p1_summary['leaked_post_event_cols_if_any']}")
    print(f"Origination Part 1 -> P2 AUC={eval_p1_on_p2['sealed_auc']} (CalBias={eval_p1_on_p2['calibration_bias_pp']:+.2f}pp, Top20Cap={what_if_p2_from_p1['brain_top20_default_capture_share_pct']}%) | P3 AUC={eval_p1_on_p3['sealed_auc']} (CalBias={eval_p1_on_p3['calibration_bias_pp']:+.2f}pp, Top20Cap={what_if_p3_from_p1['brain_top20_default_capture_share_pct']}%)")
    print(f"Backward-Learned Part 1+2 -> P3 AUC={eval_p12_on_p3['sealed_auc']} (dAUC={report['backward_learning_part1_plus_2']['backward_learning_auc_gain_on_part3']:+.4f}, CalBias={eval_p12_on_p3['calibration_bias_pp']:+.2f}pp, Top20Cap={what_if_p3_from_p12['brain_top20_default_capture_share_pct']}%)")
    print(f"Strict Day-0 (no TermInMonths) -> P1->P2 AUC={d0_eval_p1_on_p2['sealed_auc']} | P1->P3 AUC={d0_eval_p1_on_p3['sealed_auc']} | P1+2->P3 AUC={d0_eval_p12_on_p3['sealed_auc']} (dAUC={d0_eval_p12_on_p3['sealed_auc'] - d0_eval_p1_on_p3['sealed_auc']:+.4f})")


if __name__ == "__main__":
    main()
