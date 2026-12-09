# 10-Year Real Corporate Safety 3-Part Audit (Medtronic FDA MAUDE, 2015–2024)
- **Elapsed Seconds**: 17.6s
- **Non-Monetary Honesty**: `cost_col=None`, `operating_model=healthcare_clinical`

| Split Period | Rows | Injury/Death Events | Event Rate % |
|---|---:|---:|---:|
| Part 1 (2015–2017) | 6,000 | 2,131 | 35.52% |
| Part 2 (2018–2020) | 6,000 | 1,669 | 27.82% |
| Part 3 (2021–2024) | 8,000 | 1,292 | 16.15% |

| Model | Evaluated On | Sealed AUC | Calibration Gap | Top-20% Precision % | Top-20% Capture % | Lift |
|---|---|---:|---:|---:|---:|---:|
| Part 1 (2015–17) | Part 2 (2018–20) | 0.8388 | 9.39 pp | 64.27% | 54.52% | 45.44x |
| Part 1 (2015–17) | Part 3 (2021–24) | 0.7369 | 21.08 pp | 37.81% | 47.52% | 12.35x |
| Backward-Learned (2015–20) | Part 3 (2021–24) | 0.7389 | 13.63 pp | 31.45% | 44.74% | 11.71x |