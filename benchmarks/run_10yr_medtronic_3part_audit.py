"""
=============================================================================
10-YEAR REAL MEDTECH SAFETY AUDIT (MEDTRONIC FDA MAUDE, 2015-2024)
=============================================================================
Splits 10 years of real FDA Medtronic device adverse event logs (2015-2024,
20,000 events) into 3 strictly chronological periods:
  - Part 1 (2015-2017): Blind Brain input only (6,000 events)
  - Part 2 (2018-2020): Sealed future window #1 (6,000 events)
  - Part 3 (2021-2024): Sealed future window #2 (8,000 events)

Strips post-event investigation fields (`event_type`, `adverse_event_flag`,
`product_problem_flag`, `remedial_action`, `device_evaluated_by_manufacturer`,
`type_of_report`, `mdr_report_key`, `rcv_year`, `rcv_quarter`, `date_received`)
so only pre-investigation product, operator, and reporter context remains,
while `cost_col` stays None (strict non-monetary honesty).
=============================================================================
"""

from __future__ import annotations

import json
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from autonomous_engine.decision_prediction_engine import (
    PredictiveDecisionEngine,
    _compute_ece_pct,
)
from autonomous_engine.domain_causal_world_model import build_domain_world_model
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


POST_EVENT_DROP_COLS = (
    "mdr_report_key",
    "rcv_quarter",
    "date_received",
    "event_type",
    "adverse_event_flag",
    "product_problem_flag",
    "remedial_action",
    "device_evaluated_by_manufacturer",
    "type_of_report",
)


def _train_medtech_brain(df_train: pd.DataFrame, label: str) -> Tuple[Dict[str, Any], PredictiveDecisionEngine]:
    with tempfile.TemporaryDirectory(prefix=f"dx_med10_{label}_") as td:
        ws = Path(td)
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

        summary = {
            "label": label,
            "train_rows": int(len(df_train)),
            "target_col": tgt,
            "cost_col": mm.get("cost_col"),
            "unit_symbol": mm.get("unit_symbol"),
            "playbook_id": wm.get("playbook_id"),
            "operating_model_id": wm.get("operating_model_id"),
            "algorithm": mm.get("algorithm"),
            "train_oof_auc": round(float(mm.get("roc_auc", 0.5)), 4),
            "train_ece_pct": float(mm.get("ece_pct", 0.0)),
            "top_drivers": ov.get("top_drivers", [])[:5],
            "strategic_bottleneck": {
                "segment": dos.get("high_risk_segment"),
                "rate_pct": dos.get("high_risk_rate"),
                "rest_rate_pct": dos.get("rest_rate"),
                "risk_multiplier": dos.get("relative_risk_multiplier"),
                "is_significant": dos.get("is_statistically_significant"),
            },
            "presets": ov.get("presets", []),
        }
        return summary, eng


def _eval_slice(eng: PredictiveDecisionEngine, df_future: pd.DataFrame, target_col: str) -> Dict[str, Any]:
    can_f = resolve_canonical_target_and_cost(df_future, blueprint={"target_override": target_col}, region_profile="US")
    y_f = can_f["binary_target"].astype(int).to_numpy()
    X_f = eng._prepare_feature_matrix(df_future)
    p_f = (
        np.mean([m.predict_proba(X_f)[:, 1] for m in eng.fold_models], axis=0)
        if eng.fold_models
        else np.full(len(df_future), float(y_f.mean()))
    )
    auc_f = float(roc_auc_score(y_f, p_f)) if len(np.unique(y_f)) >= 2 else 0.5
    ece_f = _compute_ece_pct(y_f, p_f)
    cal_gap = round(float(p_f.mean() - y_f.mean()) * 100.0, 2)
    q80, q20 = float(np.quantile(p_f, 0.80)), float(np.quantile(p_f, 0.20))
    top_m, bot_m = (p_f >= q80), (p_f <= q20)
    top_n, top_pos = int(top_m.sum()), int(y_f[top_m].sum())
    tot_pos = int(y_f.sum())
    prec20 = float(y_f[top_m].mean() * 100.0) if top_m.any() else float(y_f.mean() * 100.0)
    cap20 = float(top_pos / max(1, tot_pos) * 100.0)
    bot_r = float(y_f[bot_m].mean() * 100.0) if bot_m.any() else float(y_f.mean() * 100.0)
    return {
        "rows": int(len(df_future)),
        "actual_harm_events": tot_pos,
        "actual_harm_rate_pct": round(float(y_f.mean() * 100.0), 2),
        "predicted_mean_rate_pct": round(float(p_f.mean() * 100.0), 2),
        "calibration_bias_pp": cal_gap,
        "ece_pct": float(ece_f),
        "sealed_auc": round(auc_f, 4),
        "top20_n": top_n,
        "top20_actual_harm_captured": top_pos,
        "top20_precision_pct": round(prec20, 2),
        "top20_capture_pct": round(cap20, 2),
        "bottom20_harm_pct": round(bot_r, 2),
        "top20_vs_bot20_lift_x": round(prec20 / max(0.5, bot_r), 2),
    }


def _verify_presets(presets: List[Dict[str, Any]], df_future: pd.DataFrame, target_col: str) -> List[Dict[str, Any]]:
    can_f = resolve_canonical_target_and_cost(df_future, blueprint={"target_override": target_col}, region_profile="US")
    y_f = can_f["binary_target"].astype(int).to_numpy()
    out = []
    for p in presets:
        dec = p.get("decision") or {}
        col = dec.get("column")
        act = dec.get("action_type") or dec.get("action")
        if act == "replace_category" and col in df_future.columns:
            s = df_future[col].fillna("Missing").astype(str)
            m_from = s == str(dec.get("from_value"))
            m_to = s == str(dec.get("to_value"))
            if m_from.sum() >= 5 and m_to.sum() >= 5:
                r_from, r_to = float(y_f[m_from].mean() * 100.0), float(y_f[m_to].mean() * 100.0)
                out.append({
                    "title": p.get("title_en"),
                    "column": col,
                    "from_count": int(m_from.sum()),
                    "to_count": int(m_to.sum()),
                    "future_from_harm_pct": round(r_from, 2),
                    "future_to_harm_pct": round(r_to, 2),
                    "gap_pp": round(r_from - r_to, 2),
                    "direction_accurate": bool(r_from > r_to),
                })
    return out


def main() -> None:
    t0 = time.perf_counter()
    raw_path = _REPO_ROOT / "user_test_datasets" / "real_10yr_medtronic_audit" / "medtronic_fda_events_2015_2024.csv"
    df = pd.read_csv(raw_path, low_memory=False)
    df["severe_patient_harm"] = (
        df["event_type"].astype(str).str.contains("Injury|Death", case=False, na=False).astype(int)
    )

    out_dir = _REPO_ROOT / "benchmarks" / "ten_year_medtronic_3part_audit"
    out_dir.mkdir(parents=True, exist_ok=True)

    df_clean = df.drop(columns=[c for c in POST_EVENT_DROP_COLS if c in df.columns])
    p1 = df_clean[(df_clean["rcv_year"] >= 2015) & (df_clean["rcv_year"] <= 2017)].drop(columns=["rcv_year"]).reset_index(drop=True)
    p2 = df_clean[(df_clean["rcv_year"] >= 2018) & (df_clean["rcv_year"] <= 2020)].drop(columns=["rcv_year"]).reset_index(drop=True)
    p3 = df_clean[(df_clean["rcv_year"] >= 2021) & (df_clean["rcv_year"] <= 2024)].drop(columns=["rcv_year"]).reset_index(drop=True)

    p1.to_csv(out_dir / "part1_2015_2017.csv", index=False)
    p2.to_csv(out_dir / "part2_2018_2020.csv", index=False)
    p3.to_csv(out_dir / "part3_2021_2024.csv", index=False)

    p1_sum, eng_p1 = _train_medtech_brain(p1, "p1_2015_2017")
    tgt = p1_sum["target_col"]
    p1_on_p2 = _eval_slice(eng_p1, p2, tgt)
    p1_on_p3 = _eval_slice(eng_p1, p3, tgt)

    p12 = pd.concat([p1, p2], ignore_index=True)
    p12_sum, eng_p12 = _train_medtech_brain(p12, "p12_2015_2020")
    p12_on_p3 = _eval_slice(eng_p12, p3, tgt)

    p1_presets_p2 = _verify_presets(p1_sum["presets"], p2, tgt)
    p12_presets_p3 = _verify_presets(p12_sum["presets"], p3, tgt)

    elapsed = round(time.perf_counter() - t0, 2)
    payload = {
        "experiment": "10-Year Real Medtronic FDA Safety 3-Part & Backward-Learning Audit (2015-2024)",
        "elapsed_sec": elapsed,
        "dataset_source": str(raw_path),
        "periods": {
            "part1_2015_2017": {"rows": len(p1), "harm_events": int(p1["severe_patient_harm"].sum()), "harm_rate_pct": round(float(p1["severe_patient_harm"].mean() * 100.0), 2)},
            "part2_2018_2020": {"rows": len(p2), "harm_events": int(p2["severe_patient_harm"].sum()), "harm_rate_pct": round(float(p2["severe_patient_harm"].mean() * 100.0), 2)},
            "part3_2021_2024": {"rows": len(p3), "harm_events": int(p3["severe_patient_harm"].sum()), "harm_rate_pct": round(float(p3["severe_patient_harm"].mean() * 100.0), 2)},
        },
        "part1_brain": p1_sum,
        "part12_backward_brain": p12_sum,
        "eval_p1_on_p2": p1_on_p2,
        "eval_p1_on_p3": p1_on_p3,
        "eval_p12_on_p3": p12_on_p3,
        "backward_learning_auc_gain": round(p12_on_p3["sealed_auc"] - p1_on_p3["sealed_auc"], 4),
        "p1_presets_verified_on_p2": p1_presets_p2,
        "p12_presets_verified_on_p3": p12_presets_p3,
    }
    (out_dir / "TEN_YEAR_MEDTRONIC_3PART_REPORT.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    md = [
        "# 10-Year Real Corporate Safety 3-Part Audit (Medtronic FDA MAUDE, 2015–2024)",
        f"- **Elapsed Seconds**: {elapsed}s",
        f"- **Non-Monetary Honesty**: `cost_col={p1_sum['cost_col']}`, `operating_model={p1_sum['operating_model_id']}`",
        "",
        "| Split Period | Rows | Injury/Death Events | Event Rate % |",
        "|---|---:|---:|---:|",
        f"| Part 1 (2015–2017) | {len(p1):,} | {int(p1['severe_patient_harm'].sum()):,} | {payload['periods']['part1_2015_2017']['harm_rate_pct']}% |",
        f"| Part 2 (2018–2020) | {len(p2):,} | {int(p2['severe_patient_harm'].sum()):,} | {payload['periods']['part2_2018_2020']['harm_rate_pct']}% |",
        f"| Part 3 (2021–2024) | {len(p3):,} | {int(p3['severe_patient_harm'].sum()):,} | {payload['periods']['part3_2021_2024']['harm_rate_pct']}% |",
        "",
        "| Model | Evaluated On | Sealed AUC | Calibration Gap | Top-20% Precision % | Top-20% Capture % | Lift |",
        "|---|---|---:|---:|---:|---:|---:|",
        f"| Part 1 (2015–17) | Part 2 (2018–20) | {p1_on_p2['sealed_auc']} | {p1_on_p2['calibration_bias_pp']} pp | {p1_on_p2['top20_precision_pct']}% | {p1_on_p2['top20_capture_pct']}% | {p1_on_p2['top20_vs_bot20_lift_x']}x |",
        f"| Part 1 (2015–17) | Part 3 (2021–24) | {p1_on_p3['sealed_auc']} | {p1_on_p3['calibration_bias_pp']} pp | {p1_on_p3['top20_precision_pct']}% | {p1_on_p3['top20_capture_pct']}% | {p1_on_p3['top20_vs_bot20_lift_x']}x |",
        f"| Backward-Learned (2015–20) | Part 3 (2021–24) | {p12_on_p3['sealed_auc']} | {p12_on_p3['calibration_bias_pp']} pp | {p12_on_p3['top20_precision_pct']}% | {p12_on_p3['top20_capture_pct']}% | {p12_on_p3['top20_vs_bot20_lift_x']}x |",
    ]
    (out_dir / "TEN_YEAR_MEDTRONIC_3PART_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    print(f"MEDTRONIC 3-PART AUDIT COMPLETE in {elapsed}s")
    print(f"P1->P2: AUC={p1_on_p2['sealed_auc']} | Prec20={p1_on_p2['top20_precision_pct']}% | Cap20={p1_on_p2['top20_capture_pct']}% | Gap={p1_on_p2['calibration_bias_pp']}pp")
    print(f"P1->P3: AUC={p1_on_p3['sealed_auc']} | Prec20={p1_on_p3['top20_precision_pct']}% | Cap20={p1_on_p3['top20_capture_pct']}% | Gap={p1_on_p3['calibration_bias_pp']}pp")
    print(f"P12->P3 (Backward): AUC={p12_on_p3['sealed_auc']} (+{round(p12_on_p3['sealed_auc']-p1_on_p3['sealed_auc'], 4)}) | Prec20={p12_on_p3['top20_precision_pct']}% | Cap20={p12_on_p3['top20_capture_pct']}% | Gap={p12_on_p3['calibration_bias_pp']}pp")


if __name__ == "__main__":
    main()
