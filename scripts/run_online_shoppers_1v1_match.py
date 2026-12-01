import json
import pathlib
import time
import pandas as pd
import requests


def main():
    job_out = pathlib.Path("runs/tenants/ifood_v14_rematch/jobs/run_1796117586_af83a87be2d55df4/output")
    v10 = json.loads((job_out / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
    print("=== 1. IFOOD V14 V10 PLAYBOOK FILE ===")
    print("Mode:", v10.get("synthesis_mode"), "| Physics:", v10.get("operational_physics_archetype"))
    print("Diag:", (v10.get("executive_diagnosis_en") or "")[:280])

    # 2. Ground truth for 2nd BLIND dataset: Online Shoppers Intention (12,330 sessions)
    csv_p = pathlib.Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match/online_shoppers_intention.csv")
    df = pd.read_csv(csv_p)
    print("\n=== 2. ONLINE SHOPPERS PHYSICAL GROUND TRUTH ===")
    print(f"Rows: {len(df):,} | Cols: {len(df.columns)}")
    print("Revenue counts:", df["Revenue"].value_counts().to_dict(), f"({df['Revenue'].mean()*100:.2f}% conversion)")
    for nc in ["PageValues", "BounceRates", "ExitRates", "ProductRelated_Duration"]:
        m1 = float(df.loc[df["Revenue"] == True, nc].mean())
        m0 = float(df.loc[df["Revenue"] == False, nc].mean())
        print(f"  Mean {nc}: Buyers={m1:.3f} vs Non-Buyers={m0:.3f}")
    print("Month top conversion:", (df.groupby("Month")["Revenue"].agg(["count", "mean"]).assign(conv=lambda x: (x["mean"] * 100).round(2)).sort_values("conv", ascending=False))[["count", "conv"]].head(5).to_dict())
    print("VisitorType conv:", (df.groupby("VisitorType")["Revenue"].agg(["count", "mean"]).assign(conv=lambda x: (x["mean"] * 100).round(2)))[["count", "conv"]].to_dict())

    # 3. LIVE HTTP BLIND UPLOAD
    t0 = time.time()
    with open(csv_p, "rb") as f:
        r = requests.post(
            "http://127.0.0.1:8000/api/v1/analyze-upload",
            files={"file": ("online_shoppers_intention.csv", f, "text/csv")},
            data={"tenant_id": "online_shoppers_1v1", "region_profile": "US", "mode": "templated"},
            timeout=240,
        )
    dt = round(time.time() - t0, 2)
    print(f"\n=== 3. ONLINE SHOPPERS BLIND UPLOAD HTTP {r.status_code} ({dt}s) ===")
    assert r.status_code == 200, r.text[:1000]
    res = r.json()
    rid = res["run_id"]
    ep2 = res.get("executive_pulse") or {}
    print("run_id       :", rid)
    print("target_col   :", ep2.get("target_col"), "| desc:", ep2.get("target_desc"))
    print("cost_col     :", ep2.get("cost_col"), "| is_financial:", ep2.get("is_financial"), "| unit:", ep2.get("unit_symbol"))
    print("rows/events  :", ep2.get("total_records"), "/", ep2.get("total_adverse_events"), f"({ep2.get('overall_adverse_rate_pct')}%)")

    out2 = pathlib.Path(f"runs/tenants/online_shoppers_1v1/jobs/{rid}/output")
    ceg2 = json.loads((out2 / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    v10_2 = json.loads((out2 / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
    pl_2 = json.loads((out2 / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    adv_2 = pl_2.get("adversarial_critic_audit") or {}
    mv2 = ceg2.get("multivariate_causal") or {}

    print("target_pol   :", (ceg2.get("dataset_scope") or {}).get("target_polarity"))
    print("MV AUC       :", mv2.get("model_auc"))
    print("Top Cat Drvs :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv2.get("independent_drivers") or [])[:5]])
    print("Top Num Drvs :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv2.get("independent_numeric_drivers") or [])[:5]])
    print("Dead/Prot    :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv2.get("protective_benchmarks") or [])[:4]])
    print("T10 Queue    :", (mv2.get("capacity_triage_curve") or [None])[0])
    print("V10 Mode/Phy :", v10_2.get("synthesis_mode"), "|", v10_2.get("operational_physics_archetype"))
    print("V10 Diag     :", (v10_2.get("executive_diagnosis_en") or "")[:280])
    print("V14 Battle   :", adv_2.get("adversarial_rigor_score"), "| money_class:", (pl_2.get("money_semantics") or {}).get("money_class"))
    print("V14 Verdict  :", pl_2.get("human_mind_verdict_en"))
    print("V14 Loss     :", [(x.get("title_en"), x.get("lever_survival_score"), x.get("realistic_net_gain_fmt")) for x in (pl_2.get("loss_cutting_levers") or [])])
    print("V14 Profit   :", [(x.get("title_en"), x.get("lever_survival_score"), x.get("realistic_upside_fmt")) for x in (pl_2.get("profit_creation_levers") or [])])
    pathlib.Path("human_vs_dataxray_benchmarks/online_shoppers_1v1_match/DATAXRAY_BLIND_RESULT.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
