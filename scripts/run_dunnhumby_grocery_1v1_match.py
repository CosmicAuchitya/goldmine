import json
import pathlib
import time
import pandas as pd
import requests

d = pathlib.Path("human_vs_dataxray_benchmarks/dunnhumby_grocery_1v1_match")
csv_p = d / "dunnhumby_grocery_524k.csv"
if not csv_p.exists():
    xl = pd.ExcelFile(d / "Breakfast_at_the_Frat.xlsx")
    stores = xl.parse("dh Store Lookup", header=1).dropna(how="all").drop_duplicates(subset=["STORE_ID"])
    prods = xl.parse("dh Products Lookup", header=1).dropna(how="all").drop_duplicates(subset=["UPC"])
    trans = xl.parse("dh Transaction Data", header=1).dropna(how="all")

    df = trans.merge(prods, on="UPC", how="left").merge(stores, left_on="STORE_NUM", right_on="STORE_ID", how="left")
    assert len(df) == len(trans), f"Join drift: {len(df)} != {len(trans)}"

    for col in ["UNITS", "VISITS", "HHS", "SPEND", "PRICE", "BASE_PRICE", "FEATURE", "DISPLAY", "TPR_ONLY", "AVG_WEEKLY_BASKETS"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["DISCOUNT_PCT"] = ((df["BASE_PRICE"] - df["PRICE"]) / df["BASE_PRICE"].clip(lower=0.01) * 100.0).round(2)

    df.to_csv(csv_p, index=False)
    print(f"Exact 0-drift Grocery CSV saved: {csv_p} ({len(df):,} rows x {len(df.columns)} cols)")
else:
    print(f"Using existing exact 0-drift Grocery CSV: {csv_p}")

# 100% BLIND UPLOAD to live V15.1 FastAPI Server (ZERO overrides, ZERO hints)
t0 = time.time()
with open(csv_p, "rb") as f:
    r = requests.post(
        "http://127.0.0.1:8000/api/v1/analyze-upload",
        files={"file": ("dunnhumby_grocery_524k.csv", f, "text/csv")},
        data={"tenant_id": "dunnhumby_grocery_v15_1", "region_profile": "US", "mode": "templated"},
        timeout=600,
    )
dt = round(time.time() - t0, 2)
print(f"\n=== DATAX-RAY V15.1 BLIND UPLOAD HTTP {r.status_code} ({dt}s) ===")
assert r.status_code == 200, r.text[:1000]
res = r.json()
rid = res["run_id"]
out_dir = pathlib.Path(f"runs/tenants/dunnhumby_grocery_v15_1/jobs/{rid}/output")

ep = res.get("executive_pulse") or {}
ceg = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
v10 = json.loads((out_dir / "universal_strategy_playbook.json").read_text(encoding="utf-8"))
pl = json.loads((out_dir / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
wm = ceg.get("domain_world_model") or {}
mv = ceg.get("multivariate_causal") or {}
adv = pl.get("adversarial_critic_audit") or {}

print("run_id       :", rid)
print("target / pol :", ep.get("target_col"), "|", (ceg.get("dataset_scope") or {}).get("target_polarity"), "| desc:", ep.get("target_desc"))
print("rows/events  :", ep.get("total_records"), "/", ep.get("total_adverse_events"), f"({ep.get('overall_adverse_rate_pct')}%)")
print("cost / fin   :", ep.get("monetary_col") or ep.get("cost_col"), "| is_fin:", ep.get("is_financial"), "| unit:", ep.get("unit_symbol"))
print("entity_grain :", wm.get("entity_grain"), "| playbook:", wm.get("playbook_id"))
print("paradoxes    :", [p.get("paradox_id") for p in (wm.get("domain_paradoxes") or [])])
print("MV AUC       :", mv.get("model_auc"))
print("Top Cat Drvs :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv.get("independent_drivers") or [])[:5]])
print("Top Num Drvs :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv.get("independent_numeric_drivers") or [])[:4]])
print("Protective   :", [(d["dimension"], d["segment"], d["unadjusted_rate_pct"], d["adjusted_odds_ratio"]) for d in (mv.get("protective_benchmarks") or [])[:4]])
print("V10 Mode/Phy :", v10.get("synthesis_mode"), "|", v10.get("operational_physics_archetype"))
print("V10 Diag     :", v10.get("executive_diagnosis_en"))
print("V15 Battle   :", adv.get("adversarial_rigor_score"), "| CQs:", adv.get("counter_questions_asked_total"))
print("V15 Verdict  :", pl.get("human_mind_verdict_en"))
for kind, lst in (("LOSS", pl.get("loss_cutting_levers") or []), ("PROFIT", pl.get("profit_creation_levers") or [])):
    for x in lst:
        arc = x.get("action_reaction_chain") or {}
        print(f"  [{kind} {x.get('lever_survival_score')}/100] {x.get('title_en')}")
        print(f"     Gain/Up  : {x.get('realistic_net_gain_fmt') or x.get('realistic_upside_fmt')}")
        print(f"     Reaction : {arc.get('second_order_reaction_en')}")

(d / "DATAXRAY_V15_BLIND_RESULT.json").write_text(
    json.dumps(res, indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8"
)
