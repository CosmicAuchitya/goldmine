import json
import pathlib
import pandas as pd

d = pathlib.Path("human_vs_dataxray_benchmarks/dunnhumby_grocery_1v1_match")

print("=== 1. HUMAN ANALYST NOTEBOOK FINDINGS ===")
for nb_name in ["human_eda.ipynb", "human_modeling.ipynb"]:
    nb = json.loads((d / nb_name).read_text(encoding="utf-8"))
    cells = nb.get("cells", [])
    print(f"\n--- {nb_name} (cells={len(cells)}) ---")
    for i, c in enumerate(cells):
        if c.get("cell_type") == "markdown":
            txt = "".join(c.get("source", [])).strip()
            if txt:
                print(f"[MD {i}] {txt[:240]}")
        elif c.get("cell_type") == "code":
            for o in c.get("outputs", []):
                if o.get("output_type") == "stream":
                    out_t = "".join(o.get("text", [])).strip()
                    if out_t:
                        print(f"[OUT {i}] {out_t[:260]}")
                        break

print("\n=== 2. PHYSICAL DUNNHUMBY GROCERY STORE GROUND TRUTH ===")
xl = pd.ExcelFile(d / "Breakfast_at_the_Frat.xlsx")
stores = xl.parse("dh Store Lookup", header=1).dropna(how="all")
prods = xl.parse("dh Products Lookup", header=1).dropna(how="all")
trans = xl.parse("dh Transaction Data", header=1).dropna(how="all")
print(f"Stores: {stores.shape} | Products: {prods.shape} | Transactions: {trans.shape}")

df = trans.merge(prods, on="UPC", how="left").merge(stores, left_on="STORE_NUM", right_on="STORE_ID", how="left")
for col in ["UNITS", "VISITS", "HHS", "SPEND", "PRICE", "BASE_PRICE", "FEATURE", "DISPLAY", "TPR_ONLY", "AVG_WEEKLY_BASKETS"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
df["DISCOUNT_PCT"] = ((df["BASE_PRICE"] - df["PRICE"]) / df["BASE_PRICE"].clip(lower=0.01) * 100.0).round(2)
df["LOW_MOVER"] = (df["UNITS"] <= 3).astype(int)

# Save clean joined dataset (and also keep raw Excel)
csv_out = d / "dunnhumby_grocery_clean.csv"
df.drop(columns=["LOW_MOVER"]).to_csv(csv_out, index=False)
print(f"Saved clean CSV: {csv_out} ({df.shape[0]:,} rows x {df.shape[1]-1} cols)")
print("Null counts:", {k: int(v) for k, v in df.isna().sum().items() if v > 0})
print("UNITS summary:", df["UNITS"].describe().round(2).to_dict())
print("Slow/Zero-velocity weeks (UNITS <= 3):", int(df["LOW_MOVER"].sum()), f"({df['LOW_MOVER'].mean()*100:.2f}%)")
print("Negative/Zero SPEND rows:", int((df["SPEND"] <= 0).sum()))

print("\n--- CATEGORY BREAKDOWN (What Sold Best vs Worst) ---")
print(df.groupby("CATEGORY").agg(
    rows=("UNITS", "count"),
    total_units=("UNITS", "sum"),
    total_spend=("SPEND", "sum"),
    mean_units=("UNITS", "mean"),
    slow_pct=("LOW_MOVER", "mean"),
    mean_price=("PRICE", "mean"),
    feat_pct=("FEATURE", "mean"),
    disp_pct=("DISPLAY", "mean"),
    tpr_pct=("TPR_ONLY", "mean"),
).round(3).to_string())

print("\n--- TOP SELLING vs WORST SELLING PRODUCTS ---")
prod_perf = df.groupby(["CATEGORY", "MANUFACTURER", "DESCRIPTION"]).agg(
    weeks=("UNITS", "count"),
    total_units=("UNITS", "sum"),
    total_spend=("SPEND", "sum"),
    mean_units=("UNITS", "mean"),
    slow_pct=("LOW_MOVER", "mean"),
).sort_values("total_units", ascending=False)
print("TOP 5 ITEMS:\n", prod_perf.head(5).round(2).to_string())
print("BOTTOM 5 ITEMS:\n", prod_perf.tail(5).round(2).to_string())

print("\n--- PROMO MATRIX (FEATURE x DISPLAY x TPR_ONLY) ---")
print(df.groupby(["FEATURE", "DISPLAY", "TPR_ONLY"]).agg(
    rows=("UNITS", "count"),
    mean_units=("UNITS", "mean"),
    mean_spend=("SPEND", "mean"),
    slow_pct=("LOW_MOVER", "mean"),
).round(2).to_string())

print("\n--- STORE DEMOGRAPHIC TIER & STATE ---")
print(df.groupby("SEG_VALUE_NAME").agg(rows=("UNITS", "count"), total_spend=("SPEND", "sum"), mean_units=("UNITS", "mean"), slow_pct=("LOW_MOVER", "mean")).round(2).to_string())
print(df.groupby("ADDRESS_STATE_PROV_CODE").agg(rows=("UNITS", "count"), total_spend=("SPEND", "sum"), mean_units=("UNITS", "mean"), slow_pct=("LOW_MOVER", "mean")).round(2).to_string())
