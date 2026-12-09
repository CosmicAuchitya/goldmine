# 10-Year Corporate Blind Split & Backward-Learning Audit (Wells Fargo SBA 7(a), 2010–2019)

- **Elapsed Seconds**: 139.63s
- **Raw CSV Leakage Check (Part 1 untouched)**: Auto-blocked=['GrossChargeOffAmount'] | Leaked post-event cols=[] | Raw OOF AUC=0.9307

## 1. Three Chronological Corporate Periods (Real Wells Fargo Company Behavior)
| Period | Years | Loans | Actual Defaults (`CHGOFF`) | Default Rate % | Approved Volume | Gross Charge-Offs | SBA Express Share / Def% | New Business Share / Def% | Unsecured (`N`) Share / Def% |
|---|---|---:|---:|---:|---:|---:|---|---|---|
| Part 1 (Train Blind) | 8,962 | 8,962 | 527 | 5.88% | $3,398.00M | $98.89M | 42.5% / 6.01% | 32.67% / 7.75% | 40.11% / 6.04% |
| Part 2 (Future 1) | 16,277 | 16,277 | 1,191 | 7.32% | $5,098.41M | $108.59M | 59.19% / 8.93% | 50.54% / 9.26% | 60.34% / 8.88% |
| Part 3 (Future 2) | 19,542 | 19,542 | 1,464 | 7.49% | $5,419.69M | $111.97M | 67.27% / 8.76% | 42.67% / 8.11% | 70.25% / 8.7% |

## 2. Out-of-Time Accuracy & Backward Learning (Part 1 vs Part 1+2)
| Model Trained On | Evaluated Blindly On | Sealed AUC | Calibration Gap | ECE% | Top-20% vs Bot-20% Lift | Top-20% Captures % of All Future Defaults | Top-20% Captures % of Charge-Off `$` |
|---|---|---:|---:|---:|---:|---:|---:|
| Part 1 (2010–2012) | Part 2 (2013–2015) | 0.9667 | -0.99 pp | 1.99% | 70.76x | 96.7% | 91.6% |
| Part 1 (2010–2012) | Part 3 (2016–2019) | 0.9253 | -2.06 pp | 2.22% | 53.29x | 87.4% | 91.5% |
| Backward-Learned (2010–2015) | Part 3 (2016–2019) | 0.9484 | -1.46 pp | 1.52% | 65.69x | 87.7% | 92.5% |

## 3. Part 1 Brain Presets Verified Against Real Future Parts 2 & 3
| Preset (Locked on 2010–2012) | Verdict (Train) | Part 2 Future Outcome | Part 2 Accurate? | Part 3 Future Outcome | Part 3 Accurate? |
|---|---|---|---:|---|---:|
| Replace 'Startup, Loan Funds will Open Business' with 'Existing, 5 or more years' (Businessage) | STRONG_GO (1.26 pp) | 6.17 | True | 5.89 | True |
| Replace 'SOUTH FLORIDA DISTRICT OFFICE' with 'SAN FRANCISCO DISTRICT OFFICE' (Sbadistrictoffice) | STRONG_GO (1.43 pp) | 7.49 | True | 5.18 | True |
| Raise Minimum 'Terminmonths' to ≥ 84 | STRONG_GO (24.87 pp) | 44.8 | True | 57.4 | True |
| Pause / Stop 'SBA Express Program' Completely (Trade-Off Test) | LIKELY_LOSS (7.57 pp) | 8.93 | True | 8.76 | True |

## 4. Surgical What-If Impact (If Company Tightened Brain's Top-20% High-Risk Queue by 40% Excess Risk Compression)
- **Part 2 (2013–2015, using frozen 2010–2012 Brain)**: Top-20% captured **1152/1191 (96.7%)** defaults ($99.43M charge-offs); surgical 40% excess risk compression -> **~456.9 defaults averted / $39.44M saved** (vs banning blindly putting $590.29M healthy principal at risk).
- **Part 3 (2016–2019, using Backward-Learned 2010–2015 Brain)**: Top-20% captured **1284/1464 (87.7%)** defaults ($103.54M charge-offs); surgical 40% excess risk compression -> **~495.6 defaults averted / $39.96M saved**.

## 5. Honest Strict Day-0 Ablation (Excluding `TermInMonths` Modification-Hindsight Leak)
| Strict Day-0 Model | Evaluated Blindly On | Sealed AUC | Calibration Gap | Top-20% vs Bot-20% Lift | Top-20% Default Capture % | Surgical 40% Compression Saved `$` |
|---|---|---:|---:|---:|---:|---:|
| Day-0 Part 1 (2010–2012) | Part 2 (2013–2015) | 0.6432 | -1.88 pp | 6.88x | 29.5% | $4.02M |
| Day-0 Part 1 (2010–2012) | Part 3 (2016–2019) | 0.6133 | -1.72 pp | 4.19x | 28.1% | $2.92M |
| Day-0 Backward-Learned (2010–2015) | Part 3 (2016–2019) | 0.6535 | +2.80 pp | 5.32x | 37.8% | $3.47M |