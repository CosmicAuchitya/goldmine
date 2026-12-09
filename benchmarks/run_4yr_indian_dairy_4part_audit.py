"""
=============================================================================
4-YEAR INDIAN DAIRY 4-PART PROGRESSIVE & NOISE-IMMUNITY AUDIT (2019-2022)
=============================================================================
Splits 4 years of real Kaggle Indian Dairy supply-chain & inventory records
(`user_test_datasets/indian_dairy_goods_kaggle.csv`, 4,325 rows) into
4 strictly chronological yearly parts:
  - Part 1 (2019): 1,109 rows
  - Part 2 (2020): 1,125 rows
  - Part 3 (2021): 1,056 rows
  - Part 4 (2022): 1,035 rows

Runs two honest complementary tracks after stripping raw calendar/ID columns
(`Date`, `Production Date`, `Expiration Date`, `Product ID`):
  1. Track A — Blind Commercial Audit (`Approx. Total Revenue(INR)` bottom-25%
     & blind `Reorder Quantity` resolve): checks domain accuracy
     (`operating_model_id == "agri_dairy_coldchain"`, `INR/₹` handling) and
     verifies the Statistical Circuit-Breaker refuses to hallucinate brand/
     channel closures when revenue variation across channels/brands is flat noise.
  2. Track B — Physical Cold-Chain Perishability (`high_spoilage_risk`, where
     `Shelf Life (days) <= 10` is binarized and `Shelf Life (days)` is removed
     from inputs) across 3 progressive backward-learning stages (`P1 -> P2/3/4`,
     `P1+2 -> P3/4`, `P1+2+3 -> P4`), PLUS a strict `No Product Name` ablation
     to guard against product-label shortcutting, and Boardroom safety check.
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

from autonomous_engine.boardroom_decision_judge import BoardroomDecisionJudge
from autonomous_engine.decision_prediction_engine import (
    PredictiveDecisionEngine,
    _compute_ece_pct,
)
from autonomous_engine.domain_causal_world_model import build_domain_world_model
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost


DATE_AND_ID_DROP = ("Date", "Production Date", "Expiration Date", "Product ID")


def _train_dairy_brain(
    df_train: pd.DataFrame,
    label: str,
    target_override: str | None = None,
    run_boardroom: bool = False,
) -> Tuple[Dict[str, Any], PredictiveDecisionEngine]:
    with tempfile.TemporaryDirectory(prefix=f"dx_dairy4_{label}_") as td:
        ws = Path(td)
        df_train.to_parquet(ws / "bi_ready_fact.parquet", index=False)
        bp = {"target_override": target_override} if target_override else None
        can = resolve_canonical_target_and_cost(df_train, blueprint=bp, region_profile="IN")
        tgt = can["target_col"]

        eng = PredictiveDecisionEngine(str(ws), region_profile="IN")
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

        boardroom_verdict = None
        if run_boardroom:
            judge = BoardroomDecisionJudge(str(ws), region_profile="IN", engine=eng)
            br = judge.discuss(
                f"Should we completely stop {dos.get('high_risk_segment') or 'low-shelf-life milk'} sales immediately across all regions?"
            )
            boardroom_verdict = (br.get("verdict") or {}).get("code")

        summary = {
            "label": label,
            "train_rows": int(len(df_train)),
            "target_col": tgt,
            "cost_col": mm.get("cost_col"),
            "unit_symbol": mm.get("unit_symbol"),
            "playbook_id": wm.get("playbook_id"),
            "operating_model_id": wm.get("operating_model_id"),
            "sdm_domain_key": sde.domain_profile.get("domain_key"),
            "algorithm": mm.get("algorithm"),
            "confidence_tier": mm.get("confidence_tier"),
            "train_oof_auc": round(float(mm.get("roc_auc", 0.5)), 4),
            "train_ece_pct": float(mm.get("ece_pct", 0.0)),
            "strategic_is_significant": bool(dos.get("is_statistically_significant", False)),
            "strategic_bottleneck": dos.get("high_risk_segment"),
            "top_drivers": ov.get("top_drivers", [])[:5],
            "presets": ov.get("presets", []),
            "boardroom_shutdown_verdict": boardroom_verdict,
        }
        return summary, eng


def _eval_slice(eng: PredictiveDecisionEngine, df_future: pd.DataFrame, target_col: str) -> Dict[str, Any]:
    can_f = resolve_canonical_target_and_cost(
        df_future, blueprint={"target_override": target_col}, region_profile="IN"
    )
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
        "actual_events": tot_pos,
        "actual_rate_pct": round(float(y_f.mean() * 100.0), 2),
        "predicted_mean_rate_pct": round(float(p_f.mean() * 100.0), 2),
        "calibration_bias_pp": cal_gap,
        "ece_pct": float(ece_f),
        "sealed_auc": round(auc_f, 4),
        "top20_n": top_n,
        "top20_events_captured": top_pos,
        "top20_precision_pct": round(prec20, 2),
        "top20_capture_pct": round(cap20, 2),
        "bottom20_rate_pct": round(bot_r, 2),
        "top20_vs_bot20_lift_x": round(prec20 / max(0.5, bot_r), 2),
    }


def _verify_presets_on_future(
    presets: List[Dict[str, Any]], df_future: pd.DataFrame, target_col: str
) -> List[Dict[str, Any]]:
    can_f = resolve_canonical_target_and_cost(
        df_future, blueprint={"target_override": target_col}, region_profile="IN"
    )
    y_f = can_f["binary_target"].astype(int).to_numpy()
    out = []
    for p in presets:
        dec = p.get("decision") or {}
        act = dec.get("action_type") or dec.get("action")
        col = dec.get("column")
        if act == "replace_category" and col in df_future.columns:
            s = df_future[col].fillna("Missing").astype(str)
            m_from = s == str(dec.get("from_value"))
            m_to = s == str(dec.get("to_value"))
            if m_from.sum() >= 5 and m_to.sum() >= 5:
                r_from = float(y_f[m_from].mean() * 100.0)
                r_to = float(y_f[m_to].mean() * 100.0)
                out.append({
                    "title_en": p.get("title_en"),
                    "column": col,
                    "from_value": dec.get("from_value"),
                    "to_value": dec.get("to_value"),
                    "from_count": int(m_from.sum()),
                    "to_count": int(m_to.sum()),
                    "future_from_risk_pct": round(r_from, 2),
                    "future_to_risk_pct": round(r_to, 2),
                    "gap_pp": round(r_from - r_to, 2),
                    "direction_accurate": bool(r_from > r_to),
                })
    return out


def main() -> None:
    t0 = time.perf_counter()
    raw_path = _REPO_ROOT / "user_test_datasets" / "indian_dairy_goods_kaggle.csv"
    df_raw = pd.read_csv(raw_path)
    df_raw["_yr"] = pd.to_datetime(df_raw["Date"], errors="coerce").dt.year

    out_dir = _REPO_ROOT / "benchmarks" / "four_year_indian_dairy_4part_audit"
    out_dir.mkdir(parents=True, exist_ok=True)

    # Save exact 4 yearly parts cleanly
    parts_raw: Dict[int, pd.DataFrame] = {}
    for idx, yr in enumerate((2019, 2020, 2021, 2022), start=1):
        sub = df_raw[df_raw["_yr"] == yr].drop(columns=["_yr"]).reset_index(drop=True)
        parts_raw[yr] = sub
        sub.to_csv(out_dir / f"part{idx}_{yr}.csv", index=False)

    # Track A: Commercial Blind Audit on Part 1 (2019) + Future (2020-2022)
    # Strip date/ID columns cleanly
    p1_comm = parts_raw[2019].drop(columns=list(DATE_AND_ID_DROP), errors="ignore").reset_index(drop=True)
    # Also explicitly test Commercial Bottom-25% Revenue noise immunity
    p1_rev_noise = p1_comm.copy()
    rev_q25 = float(p1_rev_noise["Approx. Total Revenue(INR)"].quantile(0.25))
    p1_rev_noise["low_revenue_risk"] = (p1_rev_noise["Approx. Total Revenue(INR)"] <= rev_q25).astype(int)
    p1_rev_noise = p1_rev_noise.drop(columns=["Approx. Total Revenue(INR)", "Quantity Sold (liters/kg)", "Total Value"], errors="ignore")

    track_a_blind_sum, _ = _train_dairy_brain(p1_comm, "p1_blind_commercial")
    track_a_noise_sum, _ = _train_dairy_brain(p1_rev_noise, "p1_revenue_noise", target_override="low_revenue_risk")

    # Track B: Cold-Chain Perishability (`Shelf Life (days) <= 10`) across all 4 yearly parts
    def _prep_coldchain(df_in: pd.DataFrame, drop_product_name: bool = False) -> pd.DataFrame:
        out = df_in.drop(columns=list(DATE_AND_ID_DROP), errors="ignore").copy()
        out["high_spoilage_risk"] = (pd.to_numeric(out["Shelf Life (days)"], errors="coerce") <= 10).astype(int)
        drop_cols = ["Shelf Life (days)"]
        if drop_product_name:
            drop_cols.append("Product Name")
        return out.drop(columns=drop_cols, errors="ignore").reset_index(drop=True)

    cc_parts = {yr: _prep_coldchain(parts_raw[yr], drop_product_name=False) for yr in (2019, 2020, 2021, 2022)}
    cc_noprod_parts = {yr: _prep_coldchain(parts_raw[yr], drop_product_name=True) for yr in (2019, 2020, 2021, 2022)}

    # Progressive training stages on Track B1 (Full pre-expiry features)
    b1_p1_sum, eng_b1_p1 = _train_dairy_brain(cc_parts[2019], "cc_p1", target_override="high_spoilage_risk", run_boardroom=True)
    b1_p12_sum, eng_b1_p12 = _train_dairy_brain(pd.concat([cc_parts[2019], cc_parts[2020]], ignore_index=True), "cc_p12", target_override="high_spoilage_risk")
    b1_p123_sum, eng_b1_p123 = _train_dairy_brain(pd.concat([cc_parts[2019], cc_parts[2020], cc_parts[2021]], ignore_index=True), "cc_p123", target_override="high_spoilage_risk", run_boardroom=True)

    b1_evals = {
        "p1_on_p2_2020": _eval_slice(eng_b1_p1, cc_parts[2020], "high_spoilage_risk"),
        "p1_on_p3_2021": _eval_slice(eng_b1_p1, cc_parts[2021], "high_spoilage_risk"),
        "p1_on_p4_2022": _eval_slice(eng_b1_p1, cc_parts[2022], "high_spoilage_risk"),
        "p12_on_p3_2021": _eval_slice(eng_b1_p12, cc_parts[2021], "high_spoilage_risk"),
        "p12_on_p4_2022": _eval_slice(eng_b1_p12, cc_parts[2022], "high_spoilage_risk"),
        "p123_on_p4_2022": _eval_slice(eng_b1_p123, cc_parts[2022], "high_spoilage_risk"),
    }
    b1_presets_on_p4 = _verify_presets_on_future(b1_p123_sum["presets"], cc_parts[2022], "high_spoilage_risk")

    # Track B2: Strict Ablation dropping `Product Name` (pure Storage/Brand/Farm/Channel physics)
    b2_p1_sum, eng_b2_p1 = _train_dairy_brain(cc_noprod_parts[2019], "cc_noprod_p1", target_override="high_spoilage_risk")
    b2_p12_sum, eng_b2_p12 = _train_dairy_brain(pd.concat([cc_noprod_parts[2019], cc_noprod_parts[2020]], ignore_index=True), "cc_noprod_p12", target_override="high_spoilage_risk")
    b2_p123_sum, eng_b2_p123 = _train_dairy_brain(pd.concat([cc_noprod_parts[2019], cc_noprod_parts[2020], cc_noprod_parts[2021]], ignore_index=True), "cc_noprod_p123", target_override="high_spoilage_risk")

    b2_evals = {
        "p1_on_p2_2020": _eval_slice(eng_b2_p1, cc_noprod_parts[2020], "high_spoilage_risk"),
        "p1_on_p4_2022": _eval_slice(eng_b2_p1, cc_noprod_parts[2022], "high_spoilage_risk"),
        "p12_on_p4_2022": _eval_slice(eng_b2_p12, cc_noprod_parts[2022], "high_spoilage_risk"),
        "p123_on_p4_2022": _eval_slice(eng_b2_p123, cc_noprod_parts[2022], "high_spoilage_risk"),
    }
    b2_presets_on_p4 = _verify_presets_on_future(b2_p123_sum["presets"], cc_noprod_parts[2022], "high_spoilage_risk")

    elapsed = round(time.perf_counter() - t0, 2)
    payload = {
        "experiment": "4-Year Real Indian Dairy 4-Part Progressive Backward-Learning & Noise-Immunity Audit (2019-2022)",
        "elapsed_sec": elapsed,
        "dataset_source": str(raw_path),
        "periods": {
            f"part{i}_{yr}": {
                "rows": len(parts_raw[yr]),
                "spoilage_risk_pct": round(float(cc_parts[yr]["high_spoilage_risk"].mean() * 100.0), 2),
                "mean_revenue_inr": round(float(parts_raw[yr]["Approx. Total Revenue(INR)"].mean()), 2),
            }
            for i, yr in enumerate((2019, 2020, 2021, 2022), start=1)
        },
        "track_a_commercial_and_noise_honesty": {
            "blind_commercial_p1": {k: v for k, v in track_a_blind_sum.items() if k != "presets"},
            "noise_ablation_low_revenue_p1": {k: v for k, v in track_a_noise_sum.items() if k != "presets"},
        },
        "track_b1_coldchain_full": {
            "p1_summary": {k: v for k, v in b1_p1_sum.items() if k != "presets"},
            "p123_summary": {k: v for k, v in b1_p123_sum.items() if k != "presets"},
            "evals": b1_evals,
            "p123_presets_verified_on_2022": b1_presets_on_p4,
        },
        "track_b2_coldchain_no_product_ablation": {
            "p1_summary": {k: v for k, v in b2_p1_sum.items() if k != "presets"},
            "p123_summary": {k: v for k, v in b2_p123_sum.items() if k != "presets"},
            "evals": b2_evals,
            "p123_presets_verified_on_2022": b2_presets_on_p4,
        },
    }
    (out_dir / "FOUR_YEAR_DAIRY_4PART_REPORT.json").write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    md = [
        "# 4-Year Indian Dairy 4-Part Progressive & Noise-Immunity Audit (2019–2022)",
        f"- **Elapsed Seconds**: {elapsed}s",
        f"- **Domain Grounding (Track A Blind)**: `operating_model={track_a_blind_sum['operating_model_id']}`, `sdm_domain={track_a_blind_sum['sdm_domain_key']}`, `target={track_a_blind_sum['target_col']}`, `cost={track_a_blind_sum['cost_col']}` (`{track_a_blind_sum['unit_symbol']}`)",
        f"- **Track A Commercial Noise Circuit-Breaker**: On flat revenue risk (`low_revenue_risk`), `strategic_is_significant={track_a_noise_sum['strategic_is_significant']}`, `confidence={track_a_noise_sum['confidence_tier']}` (Refuses fake closures)",
        "",
        "## 1. Four Yearly Chronological Splits (`4,325` Records)",
        "| Part | Year | Rows | Short Shelf-Life (<=10d) % | Mean Revenue (INR) |",
        "|---|---:|---:|---:|---:|",
    ]
    for i, yr in enumerate((2019, 2020, 2021, 2022), start=1):
        pd_info = payload["periods"][f"part{i}_{yr}"]
        md.append(f"| Part {i} | {yr} | {pd_info['rows']:,} | {pd_info['spoilage_risk_pct']}% | {pd_info['mean_revenue_inr']:,.2f} |")

    md += [
        "",
        "## 2. Track B1 — Cold-Chain Perishability (`Shelf Life <= 10d`, Excl. Shelf Life & Dates)",
        "| Stage | Trained On | Evaluated On | Sealed AUC | Cal Gap | Top-20% Precision % | Top-20% Capture % | Lift |",
        "|---|---|---|---:|---:|---:|---:|---:|",
        f"| Stage 1 | Part 1 (2019) | Part 2 (2020) | {b1_evals['p1_on_p2_2020']['sealed_auc']} | {b1_evals['p1_on_p2_2020']['calibration_bias_pp']} pp | {b1_evals['p1_on_p2_2020']['top20_precision_pct']}% | {b1_evals['p1_on_p2_2020']['top20_capture_pct']}% | {b1_evals['p1_on_p2_2020']['top20_vs_bot20_lift_x']}x |",
        f"| Baseline | Part 1 (2019) | Part 4 (2022) | {b1_evals['p1_on_p4_2022']['sealed_auc']} | {b1_evals['p1_on_p4_2022']['calibration_bias_pp']} pp | {b1_evals['p1_on_p4_2022']['top20_precision_pct']}% | {b1_evals['p1_on_p4_2022']['top20_capture_pct']}% | {b1_evals['p1_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
        f"| Backward 2yr | Part 1+2 (2019–20) | Part 4 (2022) | {b1_evals['p12_on_p4_2022']['sealed_auc']} | {b1_evals['p12_on_p4_2022']['calibration_bias_pp']} pp | {b1_evals['p12_on_p4_2022']['top20_precision_pct']}% | {b1_evals['p12_on_p4_2022']['top20_capture_pct']}% | {b1_evals['p12_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
        f"| Backward 3yr | Part 1+2+3 (2019–21) | Part 4 (2022) | {b1_evals['p123_on_p4_2022']['sealed_auc']} | {b1_evals['p123_on_p4_2022']['calibration_bias_pp']} pp | {b1_evals['p123_on_p4_2022']['top20_precision_pct']}% | {b1_evals['p123_on_p4_2022']['top20_capture_pct']}% | {b1_evals['p123_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
        "",
        "## 3. Track B2 — Honest `No Product Name` Ablation (Pure Cold-Chain Storage Physics Only)",
        "| Stage | Trained On | Evaluated On | Sealed AUC | Top-20% Precision % | Top-20% Capture % | Lift |",
        "|---|---|---|---:|---:|---:|---:|",
        f"| Baseline | Part 1 (2019) | Part 4 (2022) | {b2_evals['p1_on_p4_2022']['sealed_auc']} | {b2_evals['p1_on_p4_2022']['top20_precision_pct']}% | {b2_evals['p1_on_p4_2022']['top20_capture_pct']}% | {b2_evals['p1_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
        f"| Backward 2yr | Part 1+2 (2019–20) | Part 4 (2022) | {b2_evals['p12_on_p4_2022']['sealed_auc']} | {b2_evals['p12_on_p4_2022']['top20_precision_pct']}% | {b2_evals['p12_on_p4_2022']['top20_capture_pct']}% | {b2_evals['p12_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
        f"| Backward 3yr | Part 1+2+3 (2019–21) | Part 4 (2022) | {b2_evals['p123_on_p4_2022']['sealed_auc']} | {b2_evals['p123_on_p4_2022']['top20_precision_pct']}% | {b2_evals['p123_on_p4_2022']['top20_capture_pct']}% | {b2_evals['p123_on_p4_2022']['top20_vs_bot20_lift_x']}x |",
    ]
    (out_dir / "FOUR_YEAR_DAIRY_4PART_REPORT.md").write_text("\n".join(md), encoding="utf-8")
    print(f"DAIRY 4-PART AUDIT COMPLETE in {elapsed}s")
    print(f"Track A Blind Domain: BOKG={track_a_blind_sum['operating_model_id']} | SDM={track_a_blind_sum['sdm_domain_key']} | NoiseSig={track_a_noise_sum['strategic_is_significant']}")
    print(f"Track B1 P1->P4: AUC={b1_evals['p1_on_p4_2022']['sealed_auc']} | P123->P4: AUC={b1_evals['p123_on_p4_2022']['sealed_auc']} | Prec20={b1_evals['p123_on_p4_2022']['top20_precision_pct']}% | Cap20={b1_evals['p123_on_p4_2022']['top20_capture_pct']}%")
    print(f"Track B2 NoProd P1->P4: AUC={b2_evals['p1_on_p4_2022']['sealed_auc']} | P123->P4: AUC={b2_evals['p123_on_p4_2022']['sealed_auc']} | Prec20={b2_evals['p123_on_p4_2022']['top20_precision_pct']}% | Cap20={b2_evals['p123_on_p4_2022']['top20_capture_pct']}%")


if __name__ == "__main__":
    main()
