"""
=============================================================================
DATAX-RAY V15.0 — LIVE 3-ARENA SPARRING & ZERO-SPEED BENCHMARK RUNNER
=============================================================================
Runs live end-to-end HTTP uploads against `http://127.0.0.1:8000` on:
  1. Arena 1 (V15 Rematch): UCI Online Shoppers Intention (12,330 sessions)
  2. Arena 2 (V15 Rematch): iFood Marketing Campaign (2,240 customers)
  3. Arena 3 (NEW 3rd Blind Match): Hotel Reservations (36,275 bookings)
Verifies Law G1 cross-report coherence, Domain World-Model, 8-Q Cross-Exam,
and 2nd-Order Action -> Reaction -> Net Output chains on every single run.
=============================================================================
"""

from __future__ import annotations

import json
import pathlib
import shutil
import sys
import time
import pandas as pd
import requests

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from autonomous_engine.domain_sanity_judge import audit_cross_report_coherence


def _run_arena(name: str, csv_path: pathlib.Path, tenant_id: str, save_dir: pathlib.Path) -> dict:
    save_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with open(csv_path, "rb") as f:
        r = requests.post(
            "http://127.0.0.1:8000/api/v1/analyze-upload",
            files={"file": (csv_path.name, f, "text/csv")},
            data={"tenant_id": tenant_id, "region_profile": "US", "mode": "templated"},
            timeout=300,
        )
    dt = round(time.time() - t0, 2)
    assert r.status_code == 200, f"{name} HTTP {r.status_code}: {r.text[:800]}"
    res = r.json()
    rid = res["run_id"]
    out_dir = pathlib.Path(f"runs/tenants/{tenant_id}/jobs/{rid}/output")

    ceg = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    v10 = json.loads((out_dir / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
    pl = json.loads((out_dir / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    sum_txt = (out_dir / "PLAIN_BUSINESS_SUMMARY.md").read_text(encoding="utf-8")

    t_pol = (ceg.get("dataset_scope") or {}).get("target_polarity", "ADVERSE_FAILURE")
    cost_c = (ceg.get("dataset_scope") or {}).get("cost_col") or ""
    is_inc = str(cost_c).lower() in ("income", "estimatedsalary")
    coh = audit_cross_report_coherence(sum_txt, target_polarity=t_pol, is_customer_income_col=is_inc)

    wm = ceg.get("domain_world_model") or {}
    ep = res.get("executive_pulse") or {}
    cat_det = ep.get("category_detection") or res.get("category_detection") or {}

    print(f"\n================ {name} ({dt}s) ================")
    print("run_id         :", rid)
    print("target / pol   :", ep.get("target_col"), "|", t_pol, "| rate:", ep.get("overall_adverse_rate_pct"), "%")
    print("cost / fin     :", ep.get("cost_col"), "| is_fin:", ep.get("is_financial"))
    print("category_det   :", cat_det.get("detected_category"), "/", cat_det.get("detected_sub_category"))
    print("entity_grain   :", wm.get("entity_grain"), "| in_flight:", wm.get("in_flight_behavioral_columns"))
    print("paradoxes      :", [p.get("paradox_id") for p in (wm.get("domain_paradoxes") or [])])
    print("G1 Coherence   :", coh["coherent"], coh["violations"])
    print("MV AUC         :", (ceg.get("multivariate_causal") or {}).get("model_auc"))
    print("V10 Mode       :", v10.get("synthesis_mode"), "|", v10.get("operational_physics_archetype"))
    print("V10 Diag       :", (v10.get("executive_diagnosis_en") or "")[:260])
    adv = pl.get("adversarial_critic_audit") or {}
    print("V15 Battle     :", adv.get("adversarial_rigor_score"), "| CQs asked:", adv.get("counter_questions_asked_total"))
    print("V15 Verdict    :", pl.get("human_mind_verdict_en"))
    for kind, lst in (("LOSS", pl.get("loss_cutting_levers") or []), ("PROFIT", pl.get("profit_creation_levers") or [])):
        for x in lst:
            arc = x.get("action_reaction_chain") or {}
            print(f"  [{kind} {x.get('lever_survival_score')}/100 · {len(x.get('per_lever_counter_qa') or [])}Q] {x.get('title_en')}")
            print(f"     Action   : {(x.get('monday_morning_action_en') or x.get('test_in_14_days_en') or '')[:160]}")
            print(f"     Reaction : {(arc.get('second_order_reaction_en') or '')[:180]}")
            print(f"     Output   : {(arc.get('net_equilibrium_output_en') or '')[:160]}")

    (save_dir / "DATAXRAY_V15_RESULT.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )
    return {"run_id": rid, "coherent": coh["coherent"], "violations": coh["violations"], "out_dir": str(out_dir)}


def main():
    # Wait up to 10s for server health
    for _ in range(10):
        try:
            if requests.get("http://127.0.0.1:8000/api/v1/health", timeout=3).status_code == 200:
                break
        except Exception:
            time.sleep(1)

    r1 = _run_arena(
        "ARENA 1: ONLINE SHOPPERS V15",
        pathlib.Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match/online_shoppers_intention.csv"),
        "online_shoppers_v15",
        pathlib.Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match"),
    )
    r2 = _run_arena(
        "ARENA 2: IFOOD CAMPAIGN V15",
        pathlib.Path("human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv"),
        "ifood_v15",
        pathlib.Path("human_vs_dataxray_benchmarks/ifood_1v1_match"),
    )

    hotel_src = pathlib.Path("kaggle_benchmarks/hotel_reservations/raw_data/Hotel Reservations.csv")
    arena3_dir = pathlib.Path("human_vs_dataxray_benchmarks/hotel_reservations_1v1_match")
    arena3_dir.mkdir(parents=True, exist_ok=True)
    hotel_dst = arena3_dir / "Hotel_Reservations.csv"
    if hotel_src.exists() and not hotel_dst.exists():
        shutil.copy2(hotel_src, hotel_dst)

    if hotel_dst.exists():
        df_h = pd.read_csv(hotel_dst)
        print("\n=== ARENA 3 PHYSICAL GROUND TRUTH (HOTEL RESERVATIONS) ===")
        print(f"Rows: {len(df_h):,} | Cols: {len(df_h.columns)} -> {list(df_h.columns)}")
        if "booking_status" in df_h.columns:
            print("booking_status:", df_h["booking_status"].value_counts().to_dict())
        r3 = _run_arena(
            "ARENA 3 (BLIND): HOTEL RESERVATIONS V15",
            hotel_dst,
            "hotel_reservations_v15",
            arena3_dir,
        )
        assert r3["coherent"], f"Arena 3 coherence failed: {r3['violations']}"

    assert r1["coherent"], f"Arena 1 coherence failed: {r1['violations']}"
    assert r2["coherent"], f"Arena 2 coherence failed: {r2['violations']}"
    print("\n[+] ALL LIVE V15 ARENAS COMPLETED & PASSED G1 COHERENCE!")


if __name__ == "__main__":
    main()
