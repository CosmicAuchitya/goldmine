# 1-vs-1 Rematch Scorecard: iFood Marketing Campaign (Pure Knowledge, Findings & Decision Rubric — ZERO Speed Points)

**Dataset:** `marketing_campaign.csv` — `2,240` customers × `29` columns (`334` responders = `14.91%`; `Z_CostContact = 3`, `Z_Revenue = 11`).
**Strict Ground Rule (User Mandate):** **0 points for execution speed.** Judged strictly on **Domain Understanding, Unit Economics, Causal Findings, Strategy/Suggestions, and Internal Consistency**.
**Runs Compared:** V13 (`run_1796059727_350fba9d980a43dd`) vs V14 (`run_1796117586_af83a87be2d55df4`) vs Top Human Analyst Benchmark (`npradaschnor/ifood_Case` / Kaggle winning notebooks).

---

## Pure Knowledge & Decision Scorecard (Out of 100 — Zero Speed Points)

| Dimension (Weight) | Top Human Analyst Benchmark | DataX-Ray V13 | DataX-Ray V14.0 | Honest Verdict |
|---|---:|---:|---:|---|
| **1. Domain, Polarity & Data Hygiene (20 pts)** | **19 / 20** — Treats `Response=1` as sale, cleans `Year_Birth=1893`, `Income=666,666`, `24` nulls, `YOLO`/`Absurd`. | **5 / 20** — Flipped `Response=1` into `"failure"`; didn't alert on `1893`/`666,666`/`YOLO`. | **17 / 20** — Locked `POSITIVE_CONVERSION` + auto-flagged all `6` anomalies (`1893`, `666,666`, `24` nulls, `YOLO`), **-3 pts** because Sections 1/3/4/6 of `PLAIN_BUSINESS_SUMMARY.md` still printed `Income \$20.05M at risk` & `"failure rate"`. | **Human +2** *(over V14 due to summary leak)* |
| **2. Unit Economics & Statistical Findings (25 pts)** | **21 / 25** — Calculates `-\$3,046` pilot loss, `27.27%` break-even, finds `AcceptedCmp5/1`, `Wine/Meat`, `Teenhome=0`, `Recency`, hits `+\$900–\$1,200` via model threshold. | **10 / 25** — Found `AUC 0.855` & ORs, but missed `Z_CostContact=3` break-even math. | **24 / 25** — Exact `-\$3,046` & `27.27%` break-even + **3-fold out-of-fold CV curve** comparing `p>=27.3%` (**`+\$1,146` net, `+\$4,192` swing**) vs Top-10%/20%/30%, plus `Teenhome=0 + Recency<=19` (`37.90%` hotspot, `AUC 0.855`). **-1 pt** for lighter Wine/Meat product-basket clustering. | **DataX-Ray V14 +3** |
| **3. Business Decisions & Concrete Suggestions (30 pts)** | **26 / 30** — Clear, internally consistent persona & channel advice (target empty-nester high-spend wine/meat buyers, stop catalog spam to low-intent families). | **2 / 30** — 180° backwards: told CMO *"replicate `Education=Basic` (`3.7%` buyers)"*. | **24 / 30** — V10 & V14 P&L gave strong profit-maximizing plan (`p>=27.3%`, stop `Basic`/`Kidhome=2`/`Teenhome=1` burn, scale `AcceptedCmp5=1` `+\$523`), **-6 pts** because in the SAME Executive Summary (`PLAIN_BUSINESS_SUMMARY.md` Sec 4), `Pathway A/B/C` still claimed `AcceptedCmp5=1` has a `"56.44% failure rate"` and `\$1.48M–\$6.01M` risk off `Income`! | **Human +2** *(contradiction in summary)* |
| **4. Quantitative Guardrails & Red-Team Rigor (25 pts)** | **20 / 25** — Strong practical EDA; rarely formalizes 2x friction stress tests (`Q5`) or joint vs confounded OR proof automatically. | **10 / 25** — Lacked `Q0` polarity veto, so critic scored backwards advice `92/100`. | **23 / 25** — `Q0–Q5` adversarial cross-exam verified, `Income` blocked from P&L budget (`CAMPAIGN_UNIT_ECONOMICS`), reach vs profit trade-off (`-83.2%` reach for `+\$4,192` swing) stated clearly. | **DataX-Ray V14 +3** |
| **TOTAL SCORE** | **86 / 100** | **27 / 100** *(without speed points)* | **88 / 100** | **RAZOR-THIN SPLIT (V14 +2 on Math/CV; Human cleaner narrative)** |

---

## Bottom Line (Zero Sugarcoating)
- **V13 -> V14 Jump Is Real:** Fixing target polarity (`Response=1`), `Z_Cost=3/Z_Rev=11` break-even math, and hygiene outliers genuinely took DataX-Ray from **completely broken (`27–58`)** to **competitive with a strong human (`88 vs 86`)**.
- **Why V14 Is Still Only `88` (Not `96`) Without Speed Padding:** A human CFO reading [PLAIN_BUSINESS_SUMMARY.md](file:///c:/Users/91945/OneDrive/Desktop/XXX/Ai%20aotumation%20learning/runs/tenants/ifood_v14_rematch/jobs/run_1796117586_af83a87be2d55df4/output/PLAIN_BUSINESS_SUMMARY.md) sees `+\$1,146 net profit` in Section 8 and **`\$6,010,627.18 risk averted` + `56.44% failure rate`** in Section 4 of the exact same document. Until Sections 1, 3, 4, 6 are polarity-fixed, a human analyst's narrative coherence beats DataX-Ray's summary sheet.
