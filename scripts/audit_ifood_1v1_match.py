import json
import pathlib
import pandas as pd
import numpy as np


def main():
    df = pd.read_csv(
        "human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv",
        sep=";",
    )
    print("=== 1. IFOOD PHYSICAL GROUND TRUTH ===")
    resp_cnt = int(df["Response"].sum())
    resp_pct = float(df["Response"].mean() * 100.0)
    pilot_cost = int(df["Z_CostContact"].sum())
    pilot_rev = int((df["Z_Revenue"] * df["Response"]).sum())
    pilot_net = pilot_rev - pilot_cost
    print(f"Rows: {len(df)} | Cols: {len(df.columns)}")
    print(f"Response==1 (BUYERS / GOOD): {resp_cnt} ({resp_pct:.2f}%) | Non-Responders (WASTED SPEND): {len(df)-resp_cnt} ({100-resp_pct:.2f}%)")
    print(f"Pilot Cost: {pilot_cost:,} MU | Pilot Revenue: {pilot_rev:,} MU | Pilot Net P&L: {pilot_net:,} MU")
    print(f"Missing Income: {int(df['Income'].isna().sum())} | Max Income: {df['Income'].max()} | Min Year_Birth: {df['Year_Birth'].min()}")

    for col in ["AcceptedCmp5", "AcceptedCmp1", "AcceptedCmp3", "Teenhome", "Kidhome", "Education", "Marital_Status"]:
        g = df.groupby(col)["Response"].agg(["count", "mean"]).sort_values("mean", ascending=False)
        g["conv_rate_pct"] = (g["mean"] * 100.0).round(2)
        g["campaign_net_mu"] = (g["count"] * (g["mean"] * 11.0 - 3.0)).round(0).astype(int)
        print(f"\n-- {col} vs Response==1 (CONVERSION & NET P&L MU) --")
        print(g[["count", "conv_rate_pct", "campaign_net_mu"]].head(6).to_string())

    print("\n-- Numeric Medians (Buyers vs Non-Buyers) --")
    for nc in ["Recency", "MntWines", "MntMeatProducts", "NumCatalogPurchases", "Income"]:
        r1 = float(df.loc[df["Response"] == 1, nc].median())
        r0 = float(df.loc[df["Response"] == 0, nc].median())
        print(f"  {nc}: Buyers={r1:.1f} vs Non-Buyers={r0:.1f}")

    # Check Top-10% targeting profit if we only contacted Top-10% predicted buyers (224 contacts)
    job_out = pathlib.Path("runs/tenants/ifood_1v1_match/jobs/run_1796059727_350fba9d980a43dd/output")
    print("\n=== 2. DATAX-RAY BLIND ARTIFACTS ===")
    for fname in [
        "canonical_evidence_graph.json",
        "mastermind_cognitive_graph.json",
        "universal_strategy_playbook.json",
        "profit_loss_human_mind.json",
        "PLAIN_BUSINESS_SUMMARY.md",
    ]:
        p = job_out / fname
        print(f"  {fname}: exists={p.exists()} size={p.stat().st_size if p.exists() else 0}")

    ceg = json.loads((job_out / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    mv = ceg.get("multivariate_causal") or {}
    t10 = mv.get("capacity_triage_top10") or {}
    print(f"\nMV Status: {mv.get('status')} | ROC-AUC: {mv.get('model_auc')}")
    print("Top Independent Cat Drivers:")
    for d in (mv.get("independent_drivers") or [])[:6]:
        print(" ", d["dimension"], "=", d["segment"], f"| rate={d['unadjusted_rate_pct']}% | AdjOR={d['adjusted_odds_ratio']}x | excess={d.get('excess_events_est')}")
    print("Top Independent Num Drivers:")
    for d in (mv.get("independent_numeric_drivers") or [])[:6]:
        print(" ", d["dimension"], d["segment"], f"| rate={d['unadjusted_rate_pct']}% | AdjOR={d['adjusted_odds_ratio']}x")
    print("Confounded Proxies:")
    for d in (mv.get("confounded_proxies") or [])[:6]:
        print(" ", d["dimension"], "=", d["segment"], f"| raw={d['unadjusted_rate_pct']}% | AdjOR={d['adjusted_odds_ratio']}x | atten={d.get('attenuation_pct')}%")
    print("Protective Benchmarks:")
    for d in (mv.get("protective_benchmarks") or [])[:6]:
        print(" ", d["dimension"], "=", d["segment"], f"| rate={d['unadjusted_rate_pct']}% | AdjOR={d['adjusted_odds_ratio']}x")
    print("Top-10% Queue:", t10)
    if t10.get("flagged_records_est") and t10.get("precision_pct"):
        n_flag = int(t10["flagged_records_est"])
        est_buyers = round(n_flag * float(t10["precision_pct"]) / 100.0)
        t10_profit = est_buyers * 11 - n_flag * 3
        print(f"  -> If CMO targets ONLY DataX-Ray Top-10% Queue ({n_flag} contacts): ~{est_buyers} buyers -> Profit = {t10_profit:+,} MU (vs -3,046 MU blanket loss!)")

    if (job_out / "universal_strategy_playbook.json").exists():
        v10 = json.loads((job_out / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
        print("\nV10 Playbook:", v10.get("synthesis_mode"), "| Physics:", v10.get("operational_physics_archetype"))
        print("  Diagnosis:", (v10.get("executive_diagnosis_en") or "")[:300])
        for ph in (v10.get("execution_roadmap") or []):
            print(f"  [{ph.get('phase')}] {ph.get('title_en')}: {(ph.get('concrete_action_en') or '')[:160]}")

    if (job_out / "mastermind_cognitive_graph.json").exists():
        mm = json.loads((job_out / "mastermind_cognitive_graph.json").read_text(encoding="utf-8"))
        print("\nMastermind Conf:", mm.get("causal_confidence_index"))

    pl = json.loads((job_out / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    print("\n=== 3. V13 PROFIT & LOSS MIND BLIND OUTPUT ===")
    print("Verdict:", pl.get("human_mind_verdict_en"))
    print("Money Semantics:", pl.get("money_semantics"))
    for lv in (pl.get("loss_cutting_levers") or []):
        print("  LOSS LEVER:", lv.get("title_en"), "| score:", lv.get("lever_survival_score"), "| gain:", lv.get("realistic_net_gain_fmt"))
    for pv in (pl.get("profit_creation_levers") or []):
        print("  PROFIT ENG:", pv.get("title_en"), "| score:", pv.get("lever_survival_score"), "| up:", pv.get("realistic_upside_fmt"))


if __name__ == "__main__":
    main()
