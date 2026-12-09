# DataX-Ray Autonomous Intelligence — Unified Executive Validation & Proof Report

This report consolidates live, reproducible, post-edit validation results across multi-year corporate ledgers (**10-year Wells Fargo SBA 7(a)**, **10-year Medtronic FDA safety**, **4-year Indian Dairy 4-part cold-chain**), **Customer Churn** (`Telco 6-yr` & `Bank 10-yr`), **Word-Collision Domain Immunity**, and the **5-Pillar Deep Anti-Overfitting Audit**. Every number below is computed directly from physical Parquet/CSV tables on disk with zero fabricated metrics.

---

## 1. Executive Scorecard (Verified Summary)
- **Pytest Regression & Guard Suite**: **146 / 146 passed** (97/97 core + v9–v15 + domain-collision immunity + target resolver; 49/49 stress + Stage 8–9 + 8-company accuracy benchmark grader + release gate + financial ledger) + **Pikabo Monolith 7 / 7 passed** (`57,617 lines`, `76 agents`).
- **5-Pillar Deep Anti-Overfitting Audit** ([Details](ANTI_OVERFITTING_DEEP_AUDIT_REPORT.md)):
  - **Schema Obfuscation (Hinglish & Blind Renaming)**: **5/5** blind target hits, **5/5** domain preservation, **5/5** operating models preserved, Mean `|Oracle ΔAUC| = 0.007`.
  - **Strictly Unseen Kaggle Holdouts**: **5/5** blind target hits, **5/5** non-monetary currency honesty, Mean Sealed AUC **0.8679**, Mean `|Train-Sealed Gap| = 0.0036`.
  - **Y-Scrambling Permutation Detector**: **3/3** PDE noise guards & **3/3** statistical circuit-breakers passed (zero hallucinated significance).
  - **Structural Causal Interventional Tests (SCM)**: Recovered true causal sign despite severe **Simpson's Paradox** (`12.16 pp` vs raw `+30.26 pp` mirage), rejected rare-event blanket shutdown (`REFUTED_BY_DATA`), mitigated MNAR missingness gap (`2.37 pp`), and solved non-linear U-shape defects (`Keep 'Temp Celsius' Within 17.4 – 25.8 Safe Band`).

---

## 2. How We Prove Whether System Suggestions Are Actually Right (5-Gate Proof Protocol)
Rather than trusting single train-split accuracy, DataX-Ray proves suggestion quality through five deterministic gates:
1. **Strict Chronological Blind Holdouts**: The brain sees only early years (e.g. `2010–2012` or `2015–2017` or `2019`), locks all rules (`Strong Go`, `Pilot First`, `Cap`, `Keep-in-Band`, `Likely Loss`), and predicts completely sealed future years without peeking.
2. **Recall (Capture) vs. Precision Separation**: We report both **Capture** (what % of total bad outcomes fell in the riskiest Top-20% queue) and **Precision** (out of 100 flagged items, how many actually failed) so no healthy customers are falsely blocked (`Likely Loss` veto).
3. **Direction & Counterfactual Backtest Verification**: Every locked Part-1 rule is checked against real future years: did `From` actually fail significantly more than `To` (`direction_accurate=True`), and what net impact would surgical action achieve vs. blanket bans?
4. **Progressive Backward Learning (`P1 -> P1+2 -> P1+2+3`)**: Comparing Frozen Past vs. Backward-Updated brains tests whether adding middle-window reality reduces calibration drift and raises unseen future AUC / Capture.
5. **Statistical Circuit-Breaker & Y-Scrambling**: On pure flat commercial noise (verified on scrambled labels AND Indian Dairy Revenue bottom-quartile noise), `strategic_is_significant` must remain `False` and advised CapEx must freeze at `0`.

---

## 3. Multi-Year Audit #1: Wells Fargo SBA 7(a) — 10 Years (`2010–2019`, `44,781` Loans, 3 Parts)
- **Company Reality Over Time**: Part 1 (`2010–12`, `8,962` loans, `5.88%` default) -> Part 2 (`2013–15`, `16,277` loans, `7.32%`) -> Part 3 (`2016–19`, `19,542` loans, `7.49%`). Wells Fargo expanded *SBA Express* (`42.5% -> 59.19% -> 67.27%`) and *Unsecured* (`40.11% -> 60.34% -> 70.25%`) against underwriting risk trends.
- **Direction Verification**: `4 / 4` locked Part-1 brain rules (`Startup -> Existing 5+ yrs`, `South Florida -> SF`, `Cap InitialInterestRate <= 8.25`, `Pause SBA Express = LIKELY_LOSS`) remained directionally **True** across future periods (`InitialInterestRate > 8.25` defaulted at `9.65%` vs `4.81%` in Part 3 — `523.1` defaults / `$40.01M` gross charge-off exposure).

|Audit Track|Window|Top-20% Alert Loans|Actual Defaults Inside Alert|Precision (Defaults / 100 Flagged)|Capture (Share of All Defaults)|Sealed AUC|Top vs Bot Lift|
|---|---|---|---|---|---|---|---|
|With TermInMonths (incl. SBA workout signal)|P1 (2010–12) -> P2 (2013–15)|3,256|1,152 / 1,191|35.38%|96.7%|0.9667|70.76x|
|With TermInMonths (Backward-Learned P1+2)|P1+2 (2010–15) -> P3 (2016–19)|3,909|1,284 / 1,464|32.85%|87.7%|0.9484|65.69x|
|Strict Day-0 (No TermInMonths — Origination Only)|P1 (2010–12) -> P2 (2013–15)|3,256|351 / 1,191|10.78%|29.5%|0.6432|6.88x|
|Strict Day-0 (Frozen P1)|P1 (2010–12) -> P3 (2016–19)|3,909|411 / 1,464|10.51%|28.1%|0.6133|4.19x|
|Strict Day-0 (Backward-Learned P1+2)|P1+2 (2010–15) -> P3 (2016–19)|3,909|553 / 1,464|14.15%|37.8%|0.6535|5.32x|

---

## 4. Multi-Year Audit #2: Medtronic FDA Medical Device Safety — 10 Years (`2015–2024`, `20,000` Events, 3 Parts)
- **Non-Monetary Honesty**: `cost_col=None`, `operating_model=healthcare_clinical`, `playbook=healthcare_clinical` (zero false `web_cro_crm_funnel` classification!).
- **Preset Direction Accuracy (`P1->P2` & `P12->P3`)**: `2/2` and `2/2` accurate on sealed future periods.
- **Real Concept Drift Lesson**: Severe injury/death share halved across the decade (`35.52% -> 27.82% -> 16.15%`), pushing frozen P1 over-prediction to `+21.08 pp`; Backward Learning (`P1+2 -> P3`) cut calibration drift to **`+13.63 pp`**.

|Training Stage|Evaluated On|Sealed AUC|Calibration Gap|Top-20% Precision|Top-20% Capture|Lift vs Bot-20%|
|---|---|---|---|---|---|---|
|Part 1 (2015–17, n=6,000)|Part 2 (2018–20, 27.82% harm)|0.8388|+9.39 pp|64.27% (910/1416)|54.52%|45.44x|
|Part 1 (2015–17, n=6,000)|Part 3 (2021–24, 16.15% harm)|0.7369|+21.08 pp|37.81% (614/1624)|47.52%|12.35x|
|Backward-Learned P1+2 (2015–20)|Part 3 (2021–24, 16.15% harm)|0.7389|+13.63 pp|31.45% (578/1838)|44.74%|11.71x|

---

## 5. Multi-Year Audit #3: Indian Dairy — 4 Years (`2019–2022`, `4,325` Records, 4 Yearly Parts)
- **Track A — Commercial Domain & Noise Immunity (`2019` Blind)**:
  - Domain resolved accurately: `operating_model_id=agri_dairy_coldchain`, `sdm_domain=agri_dairy_quality`, `cost_col=Approx. Total Revenue(INR)` (`₹`).
  - **Honest Noise Circuit-Breaker**: On untouched Part 1 (`Reorder Quantity (liters/kg)`), flat Kaggle commercial randomness triggered `strategic_is_significant=False`, `confidence_tier=LOW`, `train_oof_auc=0.5563` — **zero fake brand or channel closures advised**. Separately, `low_revenue_risk` cleanly recovered physical volume arithmetic (`Quantity -> Revenue` `OOF AUC=0.9821`).
- **Track B — Cold-Chain Perishability (`Shelf Life <= 10d`, 4 Chronological Years) + Strict `No Product Name` Ablation**:
  - `Track B1` isolated `Product Name = Curd` (`100% <=10d` fresh shelf-life) & `Storage Condition`, verifying `2/2` preset directions on sealed `2022`; `Track B2` (strictly dropping `Product Name`) isolated pure cold-chain packaging physics (`Storage Condition = Polythene Packet`, `P1+2+3 -> 2022` AUC **`0.8928`**, Top-20% Precision **`68.12%`**, **`2/2` presets True**).

|Dairy Track|Progressive Training Window|Evaluated On|Sealed AUC|Top-20% Precision|Top-20% Capture|Lift|
|---|---|---|---|---|---|---|
|Track B1 (Cold-Chain + Product)|Part 1 (2019)|Part 2 (2020)|0.9702|88.44%|68.38%|176.89x|
|Track B1 (Cold-Chain + Product)|Part 1 (2019)|Part 4 (2022)|0.9709|91.79%|68.1%|183.57x|
|Track B1 (Backward 2yr)|Part 1+2 (2019–20)|Part 4 (2022)|0.9771|93.24%|69.18%|186.47x|
|Track B1 (Backward 3yr)|Part 1+2+3 (2019–21)|Part 4 (2022)|0.9755|93.72%|69.53%|187.44x|
|Track B2 (No Product Name Ablation)|Part 1 (2019)|Part 4 (2022)|0.8812|65.7%|48.75%|131.4x|
|Track B2 (Backward 3yr No Product)|Part 1+2+3 (2019–21)|Part 4 (2022)|0.8928|68.12%|50.54%|136.23x|

---

## 6. Customer Churn Retention Performance (70/30 Blind Holdout)
Unlike low-base-rate commercial loan defaults (~7.5%), customer churn concentrates cleanly into the Top-20% intervention queue, enabling high-ROI **surgical retention offers** instead of blocking healthy customers:

|Churn Dataset (70/30 Blind Eval)|Rows|Base Churn Rate|Sealed AUC|Top-20% Precision (Left / 100 Alert)|Top-20% Capture (Share of All Leaves)|Lift vs Bot-20%|Top Controllable Driver|
|---|---|---|---|---|---|---|---|
|Telco Customer Churn (6-Yr Tenure, 0-72m)|7,043|26.55%|0.8458|67.61% (286/423)|50.98% (286/561)|71.5x|Contract (39.0%)|
|Bank Customer Churn (10-Yr Tenure, 0-10y)|10,000|20.37%|0.8745|64.17% (385/600)|63.01% (385/611)|48.12x|NumOfProducts (36.6%)|

---

## 7. Word-Collision Immunity Audit (Across All 5 Classifiers)
All 5 internal domain classifiers (`BOKG`, `World-Model Playbook`, `Strategic Matrix`, `Narrator Vocab`, `Unified Domain Spec`) now use CamelCase-aware word-boundary tokenization, specificity tiers, and ambiguity gating — blocking single-word hijacks (`previous_use_code -> CRO`, `DEALER_NAME -> Udhaar`, `Ship Mode -> Maritime`, `Quality -> Winemaker`, `MEDICAL_ATTN -> Clinical`, `balance_flag`/`tip_note` -> Finance/Dining):

|Real Dataset|BOKG Operating Model|World-Model Playbook|Strategic Matrix Domain|Narrator Vocab|Unified Domain Spec|
|---|---|---|---|---|---|
|Medtronic FDA (10-Yr)|healthcare_clinical|healthcare_clinical|healthcare_clinical|clinical|healthcare|
|Wells Fargo SBA (10-Yr, Day-0)|fintech_credit_lending|fintech_credit_lending|fintech_banking|banking|fintech_banking|
|Ford NHTSA (10-Yr Safety)|automotive_fleet_ev|manufacturing_scada|automotive_fleet_powertrain|automotive|manufacturing_industrial|
|Indian Dairy (4-Yr Cold-Chain)|agri_dairy_coldchain|manufacturing_scada|agri_dairy_quality|dairy_ops|dairy_agri|
|Superstore Retail (4-Yr)|retail_pos_inventory|retail_pos_inventory|retail_pos|retail|retail_pos|
|Bank Churn (10-Yr Tenure)|fintech_credit_lending|fintech_credit_lending|fintech_banking|banking|fintech_banking|
|Telco Churn (6-Yr Tenure)|telecom_subscriptions|telecom_subscriptions|saas_enterprise|telecom|saas_telecom|
|Auto Insurance Claims|insurance_actuarial|insurance_actuarial|insurance_underwriting|insurance|insurance|

---

## 8. Honest Limitations & Operating Boundaries
1. **Out-of-Distribution (OOD) Probability Shift**: When regional base rates change sharply (e.g., Fraud/Default `Spain/France -> Germany` `+11.14 pp` or `Superstore -> Furniture` `+20.5 pp`, Medtronic `35.5% -> 16.2%`), **ranking stays strong** (high AUC & Lift) while **raw probability calibration lags** (`9–21 pp`) until backward-recalibrated.
2. **Post-Cutoff Regime Flips**: If operations change rule definitions completely after cutoff (Pillar `4c`), historical presets fail (`+27.07 pp`), which is why DataX-Ray mandates 14-day controlled holdout pilots (`Pilot First`) before global rollout.
3. **Cross-Sectional vs. Calendar Panel Churn**: Public churn files (`Telco 0–72m`, `Bank 0–10y`) encode cumulative tenure rather than calendar timestamps (`2015–2024`), limiting longitudinal macro-drift tests on public churn specifically.
