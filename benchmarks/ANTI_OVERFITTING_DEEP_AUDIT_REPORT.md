# DataX-Ray Deep Anti-Overfitting, Memorization & Generalization Audit

- **Elapsed Seconds**: 158.92s

## Executive Truth Verdict

### Pillar 1 — Schema Obfuscation & Hinglish/SMB Synonym Attack (Rule Memorization Check)
- Blind Target Hits: **5/5** (100.0%)
- Domain Playbook Preserved: **5/5**
- Operating Model Preserved: **5/5**
- Top-3 Driver Preserved (with Oracle Target): **5/5**
- Mean |Oracle ML Sealed AUC Delta|: **0.0061**

| Variant | Expected Target | Blind Target Picked | Hit? | Orig AUC | Blind AUC | Oracle AUC | Playbook Preserved? | OpModel Preserved? | Top Driver Preserved? |
|---|---|---|---|---:|---:|---:|:---:|:---:|:---:|
| `telco_unseen_english` | `account_left` | `account_left` | YES | 0.8467 | 0.8457 | 0.8457 | YES (telecom_subscriptions) | YES (telecom_subscriptions) | YES |
| `telco_hinglish_smb` | `grahak_gaya` | `grahak_gaya` | YES | 0.8467 | 0.8464 | 0.8464 | YES (telecom_subscriptions) | YES (telecom_subscriptions) | YES |
| `superstore_unseen_english` | `net_item_earnings` | `net_item_earnings` | YES | 0.9845 | 0.9715 | 0.9715 | YES (retail_pos_inventory) | YES (retail_pos_inventory) | YES |
| `superstore_hinglish_smb` | `shuddh_munafa` | `shuddh_munafa` | YES | 0.9845 | 0.9706 | 0.9706 | YES (retail_pos_inventory) | YES (retail_pos_inventory) | YES |
| `hr_unseen_english` | `staff_left` | `staff_left` | YES | 0.8065 | 0.8086 | 0.8086 | YES (hr_workforce_attrition) | YES (hr_workforce_attrition) | YES |

## Pillar 2 — Strictly Unseen Real-World Kaggle Holdouts (Zero Overlap)
- Blind Target Hits: **5/5**
- Non-Monetary Honesty: **5/5**
- Mean Sealed Unseen AUC: **0.8764**
- Mean |Train OOF AUC - Sealed AUC| Gap: **0.0043**

| Dataset | Rows | Expected Target | Blind Picked | Hit? | Train OOF AUC | Sealed AUC | Gap | ECE% | Non-Monetary Honest? | Op Model |
|---|---:|---|---|---:|---:|---:|---:|---:|:---:|---|
| `adult_census` | 32561 | `income` | `income` | YES | 0.9245 | 0.9238 | 0.0007 | 0.76 | YES | `general_enterprise_operations` |
| `ad_click_prediction` | 10000 | `click` | `click` | YES | 0.6702 | 0.6694 | 0.0008 | 2.39 | YES | `web_cro_crm_funnel` |
| `apple_quality` | 4000 | `Quality` | `Quality` | YES | 0.9295 | 0.9369 | -0.0074 | 2.01 | YES | `agri_dairy_coldchain` |
| `auto_insurance_claims` | 1000 | `fraud_reported` | `fraud_reported` | YES | 0.867 | 0.8558 | 0.0112 | 7.55 | YES | `insurance_actuarial` |
| `breast_cancer` | 569 | `diagnosis` | `diagnosis` | YES | 0.9949 | 0.9961 | -0.0012 | 3.85 | YES | `healthcare_clinical` |

## Pillar 3 — Y-Scrambling / Target-Label Permutation Overfitting Detector
- PDE Noise Guards Passed: **3/3**
- Full PDE + Strategic Circuit-Breakers Passed: **3/3**

| Dataset | Train OOF AUC | Sealed AUC | Confidence Tier | Presets | Strategic Significant? | Guard Pass? |
|---|---:|---:|---|---:|:---:|:---:|
| `telco_y_scrambled` | 0.5107 | 0.5276 | LOW | 0 | NO | YES |
| `bank_y_scrambled` | 0.5071 | 0.5109 | LOW | 0 | NO | YES |
| `breast_cancer_y_scrambled` | 0.5199 | 0.4116 | LOW | 0 | NO | YES |

## Pillar 4 — OOD Subpopulation Shift, Temporal Concept Drift & MNAR Missingness
- **4a Bank Geo Shift (Train France+Spain -> Test Germany)**: Train AUC `0.8498` vs OOD AUC `0.7893` (Drop `0.0605`); Actual Rate `32.44%` vs Predicted Mean `21.22%` -> **Calibration Drift `11.23 pp`**, OOD ECE `11.23%`.
- **4b Superstore Category Shift (Train Office+Tech -> Test Furniture)**: Train AUC `0.9922` vs OOD AUC `0.9403` (Drop `0.0519`); Actual Rate `33.66%` vs Predicted Mean `13.19%` -> **Calibration Drift `20.47 pp`**, OOD ECE `20.47%`.
- **4c Synthetic Concept Drift (Past Months 1-6 vs Future Regime Flip Months 7-12)**: Past OOF AUC `0.7338` -> Future Sealed AUC `0.3528` (`delta=0.381`); Top Past Preset `replace_category: Courier_A -> Courier_B` -> Actual Future RTO Change **`+27.07 pp`** (Regime Flip Harm Exposed: `True`).
- **4d Synthetic MNAR Missingness (60% hidden on defaulters vs 15% non-defaulters)**: Sealed AUC `0.8422`, Missing-Row Actual Default Rate `68.2%` vs Predicted `70.53%` (Gap `2.34 pp`); Collinear Confounder Caught: `True` (debt_burden_ratio vs branch_risk_proxy (r=0.945)).

## Pillar 5 — Synthetic Structural Causal Models (True Interventional ATE Audit)
- **5a Confounded Coupon Simpson's Paradox**: True ATE reduces abandon by **`-14.5 pp`**, Raw observational looks **`+30.26 pp` WORSE**; Engine verdict `PILOT_FIRST`, Predicted risk reduction `12.15 pp`, Confounder Alert `True`, Recovered True Causal Sign `True`.
- **5b Discount Elasticity Backfire**: Verdict `STRONG_GO`, Risk reduction `34.89 pp`, Elasticity/Walkaway Warned: `True`.
- **5c Rare-Event Fraud (1.5% base rate)**: Actual Fraud `2.08%`, Sealed AUC `0.7851`, ECE `0.32%`, Boardroom Mobile_App Shutdown Verdict `REFUTED_BY_DATA` (Safe Refusal: `True`).
- **5d Non-Linear U-Shape Defect Cliff (`18-26 C` safe `6.71%`, `<18` `61.14%`, `>26` `60.37%`)**: Blind Target Picked `is_defect` (`pos=911`, hijacked `is_defect`!); With Oracle Target `is_defect`: Linear Pearson `r = 0.0107`, Algorithm `3-Fold Multi-Model Ensemble [HGB(70%) + ExtraTrees(30%)]`, Sealed AUC `0.7638`, Top-1 Driver `temp_celsius` (`97.5%`), Quantile Cliff Significant `True` (`chi2=324.88`), Both Tails Captured by Action Presets: `True` (Presets: `[{'action': 'keep_in_band', 'value': None, 'min_value': 17.4, 'max_value': 25.8, 'title': "Keep 'Temp Celsius' Within 17.4 – 25.8 Safe Band"}]`).
