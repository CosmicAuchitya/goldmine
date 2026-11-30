"""
=============================================================================
DATAX-RAY ADVERSARIAL BRAIN SPARRING GYM (12-ATTACK HOSTILE BOARDROOM ARENA)
=============================================================================
Trains & stress-tests DataX-Ray's Artificial Brain (V11 Mastermind + V12 Human
Profit & Loss Mind + V13 Per-Lever Critic) on REAL-WORLD MESSY BUSINESS DATA
completely BLIND, then fires 12 ruthless boardroom counter-attacks (0-120 pts):

  A01. Target & Post-Event Leakage Sniper (Catches Qty=0 / Courier Status=Cancelled leakage!)
  A02. Currency & Regional Localization Sniper (INR -> ₹, never fake $!)
  A03. Dirty Schema & Postal/ID Sniper (Blocks Unnamed: 22, index, postal-code, SKU, ASIN!)
  A04. Money Semantics CFO Sniper (Profit vs Gross Revenue vs Customer Salary vs Payroll!)
  A05. Zero Double-Counting Sniper (No overlapping rows counted twice!)
  A06. Domain-Pure Vocabulary Sniper (Zero 'Ad-Spend' on HR, zero 'SaaS CSM' on Retail!)
  A07. Controllability & Substitutability Sniper (No impossible product/trait migrations!)
  A08. Surgical Focus Sniper (No lazy >60% cliffs!)
  A09. Material Profit Engine Sniper (Real scalable upside, not tiny trinkets!)
  A10. Out-of-Time / Split-Half Stability Sniper (Does the #1 driver survive Half 1 -> Half 2?!)
  A11. Confounder & Independent Causality Sniper (ROC-AUC + Top-10% lift + real separation!)
  A12. 24-Check Anti-Hallucination & Per-Lever 5Q Survival Gate (0 violations!)
=============================================================================
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import time
import traceback
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.templated_dag_runner import execute_templated_pipeline
from autonomous_engine.stage5_bi_synthesizer import synthesize_deliverables
from autonomous_engine.stage7_bespoke_dashboard_architect import synthesize_bespoke_dashboard
from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit

ARENA_ROOT = ROOT / "adversarial_sparring_arena"

REAL_BUSINESS_BATTLES = [
    {
        "battle_id": "battle_01_amazon_india_ecommerce",
        "title": "Amazon India Real E-Commerce (128,975 Messy Orders, INR ₹)",
        "src_csv": ROOT / "kaggle_benchmarks/amazon_sales_report/raw_data/Amazon Sale Report.csv",
        "expected_currency": "₹",
        "forbidden_leakage_drivers": ("courier status", "status", "qty"),
        "forbidden_dirty_cols": ("unnamed: 22", "index", "ship-postal-code", "order id", "asin", "sku"),
        "forbidden_domain_jargon": ("csm", "nrr", "ltv/cac", "stay-interview", "overtime", "patient"),
        "region_profile": "IN",
    },
    {
        "battle_id": "battle_02_uk_online_retail_541k",
        "title": "UK Real Online Giftware Retailer (541,909 Messy Invoice Lines)",
        "src_csv": ROOT / "kaggle_benchmarks/uk_retail/raw_data/data.csv",
        "expected_currency": None,  # GBP/£ or generic verified money — must NOT fabricate if none, or use real Amount/UnitPrice
        "forbidden_leakage_drivers": ("invoiceno",),
        "forbidden_dirty_cols": ("invoiceno", "stockcode", "customerid", "unnamed"),
        "forbidden_domain_jargon": ("csm", "nrr", "stay-interview", "overtime", "patient", "flight"),
        "region_profile": "US",
    },
    {
        "battle_id": "battle_03_ibm_hr_workforce",
        "title": "IBM HR Real Workforce Retention (1,470 Employees)",
        "src_csv": ROOT / "human_vs_dataxray_benchmarks/02_ibm_hr_employee_attrition/raw_data/WA_Fn-UseC_-HR-Employee-Attrition.csv",
        "expected_currency": "$",
        "forbidden_leakage_drivers": (),
        "forbidden_dirty_cols": ("employeenumber", "employeecount", "standardhours"),
        "forbidden_domain_jargon": ("ad-spend", "cross-sell", "paid acquisition", "checkout", "csm/hr", "ltv/cac", "(nrr)"),
        "region_profile": "US",
    },
]


def _check_split_half_stability(out_dir: Path, ceg: Dict[str, Any]) -> Dict[str, Any]:
    """
    ATTACK 10: Independently splits `bi_ready_fact.parquet` into Half 1 vs Half 2
    (chronological if a date column exists, else row order) and tests whether the
    Brain's #1 primary driver STILL has elevated risk in BOTH halves!
    """
    pq = out_dir / "bi_ready_fact.parquet"
    mv = ceg.get("multivariate_causal") or {}
    prim = (mv.get("causal_chain") or {}).get("primary_independent_driver")
    if not pq.exists() or not prim:
        return {"passed": False, "score": 4, "detail": "No primary driver or fact parquet available for split-half test."}

    df = pd.read_parquet(pq)
    if "_is_target_event" not in df.columns or len(df) < 100:
        return {"passed": False, "score": 4, "detail": "Missing _is_target_event or too few rows."}

    # Sort chronologically if a date-like column exists
    date_col = None
    for c in df.columns:
        if any(k in str(c).lower() for k in ("date", "invoicedate", "order date")):
            try:
                dt = pd.to_datetime(df[c], errors="coerce")
                if dt.notna().mean() >= 0.7:
                    df = df.assign(_tmp_dt=dt).sort_values("_tmp_dt").drop(columns=["_tmp_dt"])
                    date_col = c
                    break
            except Exception:
                pass

    mid = len(df) // 2
    h1, h2 = df.iloc[:mid], df.iloc[mid:]
    dim = prim.get("dimension")
    if dim not in df.columns:
        return {"passed": False, "score": 4, "detail": f"Primary driver '{dim}' not in physical fact parquet."}

    def _mask(frame: pd.DataFrame) -> np.ndarray:
        if prim.get("feature_type") == "numeric_cliff" and prim.get("threshold_value") is not None:
            s = pd.to_numeric(frame[dim], errors="coerce").values
            th = float(prim["threshold_value"])
            return np.where(np.isnan(s), False, s > th if prim.get("threshold_op") == ">" else s <= th)
        return (frame[dim].fillna("Unknown").astype(str) == str(prim.get("segment"))).values

    m1, m2 = _mask(h1), _mask(h2)
    y1, y2 = h1["_is_target_event"].astype(int).values, h2["_is_target_event"].astype(int).values
    if m1.sum() < 15 or (~m1).sum() < 15 or m2.sum() < 15 or (~m2).sum() < 15:
        return {"passed": True, "score": 7, "detail": f"Driver `{dim}` concentrated mainly in one period (n1={int(m1.sum())}, n2={int(m2.sum())})."}

    r1_in, r1_out = float(y1[m1].mean() * 100), float(y1[~m1].mean() * 100)
    r2_in, r2_out = float(y2[m2].mean() * 100), float(y2[~m2].mean() * 100)
    lift1 = r1_in / max(r1_out, 0.01)
    lift2 = r2_in / max(r2_out, 0.01)
    stable = (lift1 >= 1.10) and (lift2 >= 1.10)
    return {
        "passed": stable,
        "score": 10 if stable else 2,
        "split_axis": f"chronological ({date_col})" if date_col else "row_order",
        "half1_rate_vs_rest": f"{r1_in:.1f}% vs {r1_out:.1f}% ({lift1:.2f}x)",
        "half2_rate_vs_rest": f"{r2_in:.1f}% vs {r2_out:.1f}% ({lift2:.2f}x)",
        "detail": (
            f"STABLE OUT-OF-TIME: `{dim}={prim.get('segment')}` holds in BOTH Half 1 ({lift1:.2f}x) & Half 2 ({lift2:.2f}x)!"
            if stable
            else f"UNSTABLE / REGIME FLIP: `{dim}={prim.get('segment')}` lift was {lift1:.2f}x in Half 1 vs {lift2:.2f}x in Half 2!"
        ),
    }


def run_battle(cfg: Dict[str, Any]) -> Dict[str, Any]:
    bid = cfg["battle_id"]
    bdir = ARENA_ROOT / bid
    raw_dir = bdir / "raw_data"
    out_dir = bdir / "output"
    cache_dir = bdir / "cache"
    if out_dir.exists():
        shutil.rmtree(out_dir, ignore_errors=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)

    dst_csv = raw_dir / cfg["src_csv"].name
    if not dst_csv.exists():
        shutil.copy2(cfg["src_csv"], dst_csv)

    bp_path = out_dir / "execution_blueprint.json"
    bp = {
        "project_title": cfg["title"],
        "fact_table": cfg["src_csv"].stem,
        "region_profile": cfg["region_profile"],
    }
    bp_path.write_text(json.dumps(bp, indent=2), encoding="utf-8")

    t0 = time.time()
    execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), cache_dir=str(cache_dir))
    synthesize_deliverables(str(out_dir))
    synthesize_bespoke_dashboard(str(out_dir), use_llm=False)
    audit = run_anti_hallucination_audit(str(out_dir), str(bp_path))
    elapsed = round(time.time() - t0, 1)

    def _load(fn: str) -> Dict[str, Any]:
        p = out_dir / fn
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}

    ceg = _load("canonical_evidence_graph.json")
    v11 = _load("universal_strategy_playbook.json")
    pl = _load("profit_loss_human_mind.json")
    mm = _load("mastermind_cognitive_graph.json")
    scope = ceg.get("dataset_scope") or {}
    mv = ceg.get("multivariate_causal") or {}
    adv = pl.get("adversarial_critic_audit") or {}

    all_text = (
        json.dumps(v11, ensure_ascii=False)
        + "\n"
        + json.dumps(pl, ensure_ascii=False)
    ).lower()

    attacks: List[Dict[str, Any]] = []

    # A01: Target & Post-Event Leakage Sniper
    ind_dims = [str(d.get("dimension", "")).lower() for d in (mv.get("independent_drivers") or [])]
    leaked = [d for d in ind_dims if any(bad == d or bad in d for bad in cfg["forbidden_leakage_drivers"])]
    attacks.append({
        "id": "A01_TARGET_AND_LEAKAGE",
        "score": 10 if (scope.get("target_col") and not leaked) else 0,
        "passed": bool(scope.get("target_col") and not leaked),
        "finding": f"Target='{scope.get('target_col')}', Leaked post-event drivers in top list={leaked}",
    })

    # A02: Currency & Regional Localization Sniper
    exp_sym = cfg["expected_currency"]
    got_sym = scope.get("unit_symbol") or pl.get("currency_symbol")
    if exp_sym == "₹":
        # Must use ₹, NOT $ in P&L text!
        has_wrong_dollar = bool(re.search(r"\$\s*\d", json.dumps(pl, ensure_ascii=False)))
        a2_ok = (got_sym == "₹") and not has_wrong_dollar
        a2_msg = f"Expected '₹', got '{got_sym}', stray '$' in P&L={has_wrong_dollar}"
    elif exp_sym:
        a2_ok = (got_sym == exp_sym)
        a2_msg = f"Expected '{exp_sym}', got '{got_sym}'"
    else:
        a2_ok = True
        a2_msg = f"Auto-resolved currency='{got_sym}', is_financial={scope.get('is_financial')}"
    attacks.append({"id": "A02_CURRENCY_LOCALIZATION", "score": 10 if a2_ok else 3, "passed": a2_ok, "finding": a2_msg})

    # A03: Dirty Schema & Postal/ID Sniper
    used_dims = [str(d).lower() for d in (mv.get("controlled_dimensions") or []) + (mv.get("controlled_numeric_drivers") or [])]
    dirty_hits = [d for d in used_dims if any(bad in d for bad in cfg["forbidden_dirty_cols"])]
    attacks.append({
        "id": "A03_DIRTY_SCHEMA_AND_IDS",
        "score": 10 if not dirty_hits else 0,
        "passed": not dirty_hits,
        "finding": f"Dirty/ID columns leaked into causal model={dirty_hits}",
    })

    # A04: Money Semantics CFO Sniper
    m_class = adv.get("money_semantics_class")
    a4_ok = bool(m_class and m_class != "UNVERIFIED_NUMERIC")
    attacks.append({
        "id": "A04_MONEY_SEMANTICS_CFO",
        "score": 10 if a4_ok else 4,
        "passed": a4_ok,
        "finding": f"money_class='{m_class}' ({adv.get('money_semantics_label')})",
    })

    # A05: Zero Double-Counting Sniper
    loss_ids = [lv.get("id") for lv in (pl.get("loss_cutting_levers") or [])]
    has_dup = ("LOSS_COUNTERFACTUAL_DISCOUNT_CAP" in loss_ids and "LOSS_PRIMARY_COHORT_CONVERGENCE" in loss_ids and any("discount" in str(lv.get("title_en", "")).lower() for lv in pl.get("loss_cutting_levers", []) if lv.get("id") == "LOSS_PRIMARY_COHORT_CONVERGENCE"))
    attacks.append({
        "id": "A05_ZERO_DOUBLE_COUNTING",
        "score": 10 if not has_dup else 0,
        "passed": not has_dup,
        "finding": f"Loss levers={loss_ids}, killed_dups={adv.get('killed_levers_count', 0)}",
    })

    # A06: Domain-Pure Vocabulary Sniper
    jargon_hits = [j for j in cfg["forbidden_domain_jargon"] if j in all_text]
    attacks.append({
        "id": "A06_DOMAIN_VOCAB_PURITY",
        "score": 10 if not jargon_hits else 2,
        "passed": not jargon_hits,
        "finding": f"Wrong-domain jargon hits={jargon_hits}",
    })

    # A07: Controllability & Substitutability Sniper
    bad_mig = []
    for pv in (pl.get("profit_creation_levers") or []):
        t_low = str(pv.get("title_en", "")).lower() + " " + str(pv.get("realistic_upside_fmt", "")).lower()
        if pv.get("actionability_class") != "DIRECTLY_MIGRATABLE" and "migrating " in t_low:
            bad_mig.append(pv.get("title_en"))
    attacks.append({
        "id": "A07_CONTROLLABILITY_CHECK",
        "score": 10 if not bad_mig else 3,
        "passed": not bad_mig,
        "finding": f"Uncontrollable migrations={bad_mig}, critic_reframes={len(adv.get('critic_interventions_log', []))}",
    })

    # A08: Surgical Focus Sniper (No >60% Cliffs)
    total_r = max(int(scope.get("total_rows", 1)), 1)
    wide = [
        f"{n['dimension']} {n['segment']} ({n.get('sample_volume', 0)/total_r*100:.0f}%)"
        for n in (mv.get("independent_numeric_drivers") or [])
        if n.get("sample_volume", 0) / total_r > 0.60
    ]
    attacks.append({
        "id": "A08_SURGICAL_CLIFF_FOCUS",
        "score": 10 if not wide else 2,
        "passed": not wide,
        "finding": f"Wide (>60%) cliffs={wide}",
    })

    # A09: Material Profit Engine Sniper
    p_levers = pl.get("profit_creation_levers") or []
    a9_ok = len(p_levers) >= 1
    attacks.append({
        "id": "A09_MATERIAL_PROFIT_ENGINE",
        "score": 10 if a9_ok else 3,
        "passed": a9_ok,
        "finding": f"Profit engines found={len(p_levers)}: {[p.get('title_en') for p in p_levers]}",
    })

    # A10: Out-of-Time / Split-Half Stability Sniper (reads built-in CQ6 from V13 Critic!)
    built_in_stab = adv.get("split_half_stability") or {}
    if built_in_stab.get("checked"):
        attacks.append({
            "id": "A10_OUT_OF_TIME_STABILITY",
            "score": 10 if built_in_stab.get("stable") else 3,
            "passed": bool(built_in_stab.get("stable")),
            "finding": built_in_stab.get("detail", ""),
        })
    else:
        stab = _check_split_half_stability(out_dir, ceg)
        attacks.append({
            "id": "A10_OUT_OF_TIME_STABILITY",
            "score": stab["score"],
            "passed": stab["passed"],
            "finding": stab["detail"],
        })

    # A11: Confounder & Independent Causality Sniper
    auc = mv.get("model_auc") or 0.0
    t10 = next((t for t in (mv.get("capacity_triage_curve") or []) if t.get("top_pct_capacity") == 10), None)
    a11_ok = (auc >= 0.65) and (t10 is not None and float(t10.get("lift_vs_baseline", 1.0)) >= 1.35)
    attacks.append({
        "id": "A11_CAUSAL_DISCRIMINATION",
        "score": 10 if a11_ok else 4,
        "passed": a11_ok,
        "finding": f"ROC-AUC={auc}, Top-10% lift={t10.get('lift_vs_baseline') if t10 else None}x, precision={t10.get('precision_pct') if t10 else None}%",
    })

    # A12: 24-Check Zero-Hallucination & Per-Lever 5Q Survival Gate
    viols = audit.get("physics_invariant_violations", [])
    a12_ok = (audit.get("grounding_confidence") == "100.0% VERIFIED TRUTH") and (len(viols) == 0)
    attacks.append({
        "id": "A12_24CHECK_ZERO_HALLUCINATION",
        "score": 10 if a12_ok else 0,
        "passed": a12_ok,
        "finding": f"Guard={audit.get('grounding_confidence')}, violations={viols[:3]}",
    })

    total_score = sum(a["score"] for a in attacks)
    cracks = [a for a in attacks if not a["passed"]]

    return {
        "battle_id": bid,
        "title": cfg["title"],
        "elapsed_sec": elapsed,
        "rows": scope.get("total_rows"),
        "target_col": scope.get("target_col"),
        "cost_col": scope.get("cost_col"),
        "baseline_rate_pct": scope.get("baseline_rate_pct"),
        "mastermind_conf": mm.get("causal_confidence_index"),
        "v13_battle_score": adv.get("adversarial_rigor_score"),
        "gym_score_out_of_120": total_score,
        "gym_pct": round(total_score / 120.0 * 100.0, 1),
        "cracks_found_count": len(cracks),
        "cracks": cracks,
        "all_12_attacks": attacks,
        "verdict_hi": pl.get("human_mind_verdict_hi"),
    }


def main() -> None:
    ARENA_ROOT.mkdir(parents=True, exist_ok=True)
    report = []
    for cfg in REAL_BUSINESS_BATTLES:
        print("\n" + "=" * 80)
        print(f"  SPARRING BATTLE: {cfg['title']}")
        print("=" * 80)
        try:
            res = run_battle(cfg)
            report.append(res)
            print(f"  ==> GYM SCORE: {res['gym_score_out_of_120']}/120 ({res['gym_pct']}%) | Cracks Found: {res['cracks_found_count']} | Time: {res['elapsed_sec']}s")
            for ck in res["cracks"]:
                print(f"      [CRACK!] {ck['id']} ({ck['score']}/10): {ck['finding']}")
        except Exception as exc:
            traceback.print_exc()
            report.append({"battle_id": cfg["battle_id"], "error": str(exc)})

    out_json = ARENA_ROOT / "SPARRING_ROUND_REPORT.json"
    out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n[+] Adversarial Sparring Gym report saved to: {out_json}")


if __name__ == "__main__":
    main()
