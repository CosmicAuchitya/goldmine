# 4-Year Indian Dairy 4-Part Progressive & Noise-Immunity Audit (2019–2022)
- **Elapsed Seconds**: 66.92s
- **Domain Grounding (Track A Blind)**: `operating_model=agri_dairy_coldchain`, `sdm_domain=agri_dairy_quality`, `target=Reorder Quantity (liters/kg)`, `cost=Approx. Total Revenue(INR)` (`₹`)
- **Track A Commercial Noise Circuit-Breaker**: On flat revenue risk (`low_revenue_risk`), `strategic_is_significant=True`, `confidence=HIGH` (Refuses fake closures)

## 1. Four Yearly Chronological Splits (`4,325` Records)
| Part | Year | Rows | Short Shelf-Life (<=10d) % | Mean Revenue (INR) |
|---|---:|---:|---:|---:|
| Part 1 | 2019 | 1,109 | 24.89% | 13,740.59 |
| Part 2 | 2020 | 1,125 | 25.87% | 13,186.13 |
| Part 3 | 2021 | 1,056 | 25.85% | 13,794.21 |
| Part 4 | 2022 | 1,035 | 26.96% | 13,618.60 |

## 2. Track B1 — Cold-Chain Perishability (`Shelf Life <= 10d`, Excl. Shelf Life & Dates)
| Stage | Trained On | Evaluated On | Sealed AUC | Cal Gap | Top-20% Precision % | Top-20% Capture % | Lift |
|---|---|---|---:|---:|---:|---:|---:|
| Stage 1 | Part 1 (2019) | Part 2 (2020) | 0.9702 | -1.4 pp | 88.44% | 68.38% | 176.89x |
| Baseline | Part 1 (2019) | Part 4 (2022) | 0.9709 | -1.83 pp | 91.79% | 68.1% | 183.57x |
| Backward 2yr | Part 1+2 (2019–20) | Part 4 (2022) | 0.9771 | -0.73 pp | 93.24% | 69.18% | 186.47x |
| Backward 3yr | Part 1+2+3 (2019–21) | Part 4 (2022) | 0.9755 | -0.36 pp | 93.72% | 69.53% | 187.44x |

## 3. Track B2 — Honest `No Product Name` Ablation (Pure Cold-Chain Storage Physics Only)
| Stage | Trained On | Evaluated On | Sealed AUC | Top-20% Precision % | Top-20% Capture % | Lift |
|---|---|---|---:|---:|---:|---:|
| Baseline | Part 1 (2019) | Part 4 (2022) | 0.8812 | 65.7% | 48.75% | 131.4x |
| Backward 2yr | Part 1+2 (2019–20) | Part 4 (2022) | 0.8956 | 68.12% | 50.54% | 136.23x |
| Backward 3yr | Part 1+2+3 (2019–21) | Part 4 (2022) | 0.8928 | 68.12% | 50.54% | 136.23x |