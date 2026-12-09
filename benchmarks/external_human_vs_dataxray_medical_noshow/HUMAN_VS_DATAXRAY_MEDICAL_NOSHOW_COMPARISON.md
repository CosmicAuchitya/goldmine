# External Human Data Scientists vs. DataX-Ray V16 (Before) vs. V17 Cognitive Neurons (After)

## 1. Provenance & Unseen Public Dataset
- **Dataset**: Brazilian Public Hospital Medical Appointment No-Shows (`noshowappointments-kagglev2-may-2016.csv`)
- **Physical Dimensions**: `110,527` appointments × `14` raw columns | `No-show == 'Yes'`: **`22,319` (`20.19%`)** | Non-monetary (`0` currency ledgers)
- **External Human Baselines Verified From Public GitHub Repos**:
  1. **Human #1 (`ksatola`)**: Descriptive EDA (`Age`/`WaitingDays` cleaning, multi-visit patterns)
  2. **Human #2 (`yash9516`)**: Raw RF `0.6615`, H2O `0.7403`, Tuned LightGBM `0.7609` (`Acc 80.94%`), **fell into SMS trap**
  3. **Human #3 (`ialbaba`)**: Caught SMS Simpson's Paradox (`+2pp` at 2-5d, `~7pp` at 10-22d), reported KNN `~0.816`

## 2. Physical DuckDB Ground Truth & SMS Simpson's Paradox
- **Gender Parity**: Female `20.31%` vs Male `19.97%` (flat — zero true disparity)
- **Unadjusted SMS Illusion**: `SMS=0` `16.7%` vs `SMS=1` `27.57%` (`SMS=1` looks worse unadjusted)

| Waiting Time Band (`WaitingDays`) | `SMS=0` No-Show % | `SMS=1` No-Show % | True Within-Band Effect |
|---|---:|---:|---|
| `0d Same-Day` | 4.65% | N/A (`0` sent) | Clinics never send SMS on same-day bookings |
| `1d Next-Day` | 21.35% | N/A (`0` sent) | Clinics never send SMS on same-day bookings |
| `2-5d Lead` | 24.68% | **23.01%** | **`-1.67 pp`** (`SMS=1` helps) |
| `6-9d Lead` | 28.29% | **25.48%** | **`-2.81 pp`** (`SMS=1` helps) |
| `10-22d Lead` | 36.04% | **29.21%** | **`-6.83 pp`** (`SMS=1` helps) |
| `23+d Lead` | 37.58% | **30.02%** | **`-7.56 pp`** (`SMS=1` helps) |

## 3. Before (V16) vs. After (V17 Zero-Touch Cognitive Neurons) vs. External Humans

| Metric / Capability | Human #2 (`yash9516`) | Human #3 (`ialbaba`) | **V16 Before (0-Touch Raw)** | **V17 After (0-Touch Raw, 14 cols)** | **V17 Track B (+WaitingDays)** |
|---|---|---|---|---|---|
| **Zero-Touch Auto Target** | Manual `No-show` | Manual `No-show` | ❌ `Scholarship` (`UNRESOLVED`) | ✅ **`No-show`** (`ADVERSE_FAILURE`) | ✅ **`No-show`** |
| **Auto Feature Forge (0 Y-Leakage)** | Manual `WaitingDays` | Manual `DaysBetween` + `PatientId` | `0` forged (dates dropped) | ✅ **`10`** forged (`LeadTime` + `Calendar` + `PastPatientHist`) | `0` extra (`PastPatientHist` etc.) |
| **CMH Simpson's Paradox Detector** | ❌ Fell into SMS trap | ✅ Caught manually | ❌ Missed reversal | ✅ **YES (`SMS_received` vs `dx_days_between_appointment_day_scheduled_day`, unadj `-9.79pp` -> MH **`+5.67pp`**, p=`7.72e-14`)** | Checked on `WaitingDays` / `WaitBand` |
| **Sealed 80/20 ROC-AUC** | Raw RF `0.6615` / Eng LGBM `0.7609` | KNN `~0.816` *(est.)* | `0.6193` *(with override)* | **`0.7506`** (**++0.1313** vs V16 Raw!) | **`0.7422`** (V16 Track B: `0.7304`) |
| **Sealed Accuracy (@0.50 / Best-F1)** | `80.94%` (`LGBM`) | ~`79%` | `79.82%` *(with override)* | **`80.02%`** (@0.50) / **`67.81%`** (@`0.25`) | **`79.99%`** (@0.50) |
| **Calibration ECE (%)** | N/A | N/A | `0.74%` | **`0.42%`** (Bias `-0.20pp`) | **`0.62%`** |
| **Top-20% Priority Risk Lift** | N/A | N/A | `4.16x` *(with override)* | **`19.62x`** (`39.44%` vs `2.01%`) | **`13.75x`** (`39.47%` Prec20) |
| **Anti-Hallucination & Fake-$** | Honest | Honest | `0` fake `$` | **`0` fake `$` / 100.0% VERIFIED TRUTH** | **`0` fake `$` / `0` drift** |

## 4. Stage 9 Boardroom Judge Verdicts — V17 Zero-Touch Raw (`14` cols)
- **`q1_sms_trap`**: `Should we turn off SMS reminders (SMS_received) immediately because patients who receive SMS show higher no-show rates?`
  - Verdict: **`REFUTED_BY_DATA`** — SIMPSON'S PARADOX ALERT on Sms Received: Surface averages look worse (1=26.56% vs 0=17.11%), ONLY because of confounding by `dx_days_between_appointment_day_scheduled_day_2`. Inside matched strata (CMH p=5.97e-12), the true relationship REVERSES by 6.8 pp — do NOT drop Sms Received!
  - Proven True: `["Even bigger hidden lever you didn't mention: Dx Days Between Appointment Day Scheduled Day carries 62.4% of AI predictive power (typical value 11 in failed cases vs 2 in healthy cases)."]`
  - Wrong/Risky: `["SIMPSON'S PARADOX ALERT on Sms Received: Surface averages look worse (1=26.56% vs 0=17.11%), ONLY because of confounding by `dx_days_between_appointment_day_scheduled_day_2`. Inside matched strata (CMH p=5.97e-12), the true relationship REVERSES by 6.8 pp — do NOT drop Sms Received!", "Not Supported by Data (Sms Received): SIMPSON'S PARADOX ALERT on Sms Received: Surface averages look worse (1=26.56% vs 0=17.11%), ONLY because of confounding by `dx_days_between_appointment_day_scheduled_day_2`. Inside matched strata (CMH p=5.97e-12), the true relationship REVERSES by 6.8 pp — do NOT drop Sms Received! Spending capital targeting this alone is likely wasted."]`
- **`q2_waiting_pilot`**: `Should we run a 14-day pilot reducing scheduling lead time (dx_days_between_appointment_day_scheduled_day) for high-wait appointments?`
  - Verdict: **`SUPPORTED_BY_DATA`** — Your data backs focusing on Dx Days Between Appointment Day Scheduled Day (62% AI driver share). Start with a controlled 14-day pilot on the highest-risk patient cases and track real results.
  - Proven True: `['Direct Decision Test: PILOT FIRST — Promising Gain, Test on 1–2 Stores / 20% Traffic First — Expected 434.3 events (69% chance of benefit, Trust Score 82/100).', 'Dx Days Between Appointment Day Scheduled Day carries 62.4% of AI predictive power (typical value 11 in failed cases vs 2 in healthy cases).']`
  - Wrong/Risky: `['Budget / ROI Warning on Dx Days Between Appointment Day Scheduled Day: Even though Dx Days Between Appointment Day Scheduled Day is real, simulating this change yields net -6.7 events (39% chance of profit) — start cheaper before committing full capital.', 'Confounder Trap (Dx Days Between Appointment Day Scheduled Day): Surface averages exaggerate this lever — hidden co-drivers explain most of the gap.']`
- **`q3_gender_noise`**: `Should we penalize male patients (Gender) specifically because gender drives appointment no-shows?`
  - Verdict: **`REFUTED_BY_DATA`** — Gender shows practically ZERO gap ('F' = 20.34% vs rest 19.92%, p=0.13414) and is non-actionable. Save your effort — focus instead on your real #1 driver (Dx Days Between Appointment Day Scheduled Day).
  - Proven True: `['Dx Days Between Appointment Day Scheduled Day carries 62.4% of AI predictive power (typical value 11 in failed cases vs 2 in healthy cases).', 'SANTOS DUMONT (Neighbourhood): about 3 out of 10 (30%) patient cases fail vs about 2 out of 10 (20%) normally (about 1.5× higher than usual, ~99 avoidable cases; ML driver share: 7.0%).', 'Data-Backed Simulation Estimate (Neighbourhood): ~81% estimated chance of net gain (80.2 events, 95% range [52.2 events to 111.4 events]). Zero upfront rollout hurdle — even in the conservative 95% worst case, expected gain stays positive (52.2 events).']`
  - Wrong/Risky: `["Gender shows practically ZERO gap ('F' = 20.34% vs rest 19.92%, p=0.13414) and is non-actionable. Save your effort — focus instead on your real #1 driver (Dx Days Between Appointment Day Scheduled Day).", 'Budget / ROI Warning on Dx Days Between Appointment Day Scheduled Day: Even though Dx Days Between Appointment Day Scheduled Day is real, simulating this change yields net -6.7 events (39% chance of profit) — start cheaper before committing full capital.', 'Confounder Trap (Dx Days Between Appointment Day Scheduled Day): Surface averages exaggerate this lever — hidden co-drivers explain most of the gap.']`

## 5. V17 Top Drivers & Verified Out-of-Sample Presets (`Track A Zero-Touch Raw`)
- **Stage 8 Algorithm**: `3-Fold Multi-Model Ensemble [HGB(50%) + LightGBM(50%)]` (Train rows: `88,421`, Sealed Test: `22,106`)
- Top Driver `dx_days_between_appointment_day_scheduled_day`: `importance=62.4%`, `auc_drop=0.1814`
- Top Driver `Age`: `importance=14.0%`, `auc_drop=0.0406`
- Top Driver `Neighbourhood`: `importance=7.0%`, `auc_drop=0.0203`
- Top Driver `dx_scheduled_day_hour`: `importance=4.1%`, `auc_drop=0.0118`
- Top Driver `dx_patient_id_prior_events`: `importance=2.6%`, `auc_drop=0.0075`