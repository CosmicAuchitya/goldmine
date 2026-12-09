## 🇬🇧 Executive Business Summary (Plain English — Zero Jargon)

### 1. Business Health Snapshot
Across **110,527 patient cases** audited in your dataset, our system found **22,319 problem patient cases (about 2 out of 10 (20%))**, generating **22,319 critical quality/failure events** (20.19% defect rate).
- **Time Trend (8 periods)**: The defect rate is currently **IMPROVING** (recent period shift: -7.38 percentage points).

### 2. Where Is the Bottleneck?
- **Main Bottleneck Identified**: Group `SMS_received` = **'1'** has the highest failure rate at **27.57%** (compared to 16.70% across the rest of the business).
- **In Plain Words**: In **High / Active Sms Received**, **about 3 out of 10 (28%)** patient cases show high clinical risk — vs only **about 2 out of 10 (17%)** in the rest of your business.
- **What to Focus On First**: Fix **High / Active Sms Received** first — this single change delivers the fastest improvement for your clinical care & safety team.

### 3. Danger Threshold (Red-Line)
- **Key Operational Red-Line**: In metric `Age`, when values reach **(18.0, 37.0]**, failure risk surges abruptly to **23.54%** (compared to **15.64%** in range (55.0, 115.0]).
- **In Plain Words**: Once **Age** crosses **above 18 (up to 37)**, **about 2 out of 10 (24%)** patient cases show high clinical risk — vs only **about 1 in 10 (16%)** when kept at **above 55 (up to 115)**. Set an early alert before patient cases cross this line.

### 4. Your 3 Strategic Choices (You Decide — We Don't Force Dictates)
- **Pathway A (Low-Risk Pilot)**: **964 events prevented** (25% Excess-Risk Compression). Est. Cost: Low / Internal Ops Workflow (Budget TBD by Finance), Timeline: 1 - 2 Weeks. *Advantage*: Zero disruption to daily operations; uses simple early-warning queue alerts on `SMS_received = 1` to stop the first 25% of avoidable excess failures. *Trade-Off*: Leaves 75% of excess losses in `SMS_received = 1` unaddressed.
- **Pathway B (Focused Operational Fix)**: **2,314 events prevented** (60% Excess-Risk Compression). Est. Cost: Moderate / Targeted Process & SLA Upgrade (Budget TBD by Finance), Timeline: 30 - 45 Days. *Advantage*: Highest return on operational effort; directly fixes the `SMS_received = 1` bottleneck (27.57% failure rate vs 16.70% across the rest of the business). *Trade-Off*: Requires frontline team training on targeted outreach protocols.
- **Pathway C (Deep Structural Overhaul)**: **3,857 events prevented** (100% Baseline Parity). Est. Cost: Structural Program / CapEx (CFO Budget Sign-Off Required), Timeline: 90 - 180 Days. *Advantage*: Brings `SMS_received = 1` down from 27.57% to normal rest-of-business parity (16.70%), eliminating all 3,857 avoidable excess failures. *Trade-Off*: Higher upfront investment and 90 to 180 days payback timeline.

### 5. Immediate Team Action Worklist (`actionable_priority_worklist.csv`)
- **Preventive Watch (250 high-risk patient cases)**: Active patient cases queued for immediate outreach/review by your clinical care & safety team.
- **Root-Cause & Recovery Audit (250 patient cases)**: Audited patient cases ranked by impact so your team moves fast.

### 6. 360° Complete Hidden Leakage & Profit Audit (A-to-Z Deep Scan)
- **All 4 Confirmed Problem Areas (Out of 5 Checked Factors)**:
  - **High / Active Sms Received**: **about 3 out of 10 (28%)** run into problems vs about 2 out of 10 (17%) normally (**about 1.5× higher than usual**, ~3,857 avoidable cases across 35,482 checked).
  - **Low / Absent Hipertension**: **about 2 out of 10 (21%)** run into problems vs about 2 out of 10 (17%) normally (**noticeably higher than usual**, ~3,196 avoidable cases across 88,726 checked).
  - **High / Active Scholarship**: **about 2 out of 10 (24%)** run into problems vs about 2 out of 10 (20%) normally (**noticeably higher than usual**, ~427 avoidable cases across 10,861 checked).
  - **ITARARÉ (Neighbourhood)**: **about 3 out of 10 (26%)** run into problems vs about 2 out of 10 (20%) normally (**noticeably higher than usual**, ~220 avoidable cases across 3,514 checked).
- **Safe / Low-Leverage Dimensions (Zero Extra Targeted Spend Needed)**: Failure rates across `Diabetes` show no high-leverage bottleneck — do not waste targeted budget cherry-picking inside these columns.

### 7. Multivariate Causal Chain & Capacity-Aware Focus Plan (Principal Data Science Audit)
- **Joint Multivariate Model Discrimination**: Controlling simultaneously across `SMS_received, Neighbourhood, AppointmentDay, Hipertension, Scholarship, Diabetes, Handcap` (ROC-AUC: **0.616**) separates true independent drivers from overlapping proxy mirrors.
- 1. Primary Independent Driver: `SMS_received = 1` (27.6% rate vs 16.7% rest; Adjusted OR 2.21×)
- 2. Amplifying Mechanism: `Neighbourhood = ITARARÉ` (Adjusted OR 1.37×)
- 3. Compounding Failure Hotspot: When `SMS_received = 1` + `Neighbourhood = ITARARÉ` combine (1,151 records), adverse rate spikes to **36.7%** (vs 20.2% overall baseline).
- 4. False-Alarm Shield (Confounder Defense): `Hipertension = 0` looks high unadjusted (20.9%), but multivariate control reveals Adjusted OR = 1.07× — do not over-react to it in isolation.
- **Smart Capacity-Aware Triage (Top 10% Focus Queue)**: Instead of flagging half the business, focusing team capacity on just the **top 10% highest joint-risk patients (~11,053)** achieves **33.1% precision** (**1.64× lift** over 20.2% baseline), capturing **16.4%** of all adverse events.
- **Honest Unit-Economics Scope**: No verified monetary ledger exists in this dataset (identifiers/codes are strictly excluded from currency sums). All impact is reported in physical **patients**; multiply avoidable events by your finance team's unit cost per adverse patient to price exact ROI.
- **Channel & Entity Reality (`CLINICAL_PATIENT_RECORD`)**: Clinical records require high-sensitivity early screening protocols — zero commercial pricing/promo framing.
- **End-to-End Business Value Chain**: Operating Model: Hospitals, Clinics, Diagnostic Labs & Patient Care Operations (20% end-to-end value-chain visibility: 1/5 stages observed [Triage Intake, Diagnostics & Biomarker Screens]; blind-spot stages outside sheet [Clinical Staffing, Reagents & Blood/Pharma Supply, Inpatient Ward, ICU Monitoring & Protocols, TPA Insurance Packages & Diagnostic Capacity, Mortality/Readmission Audit & Patient Follow-Up]).
- **Supply Origin & Cash Cycle**: Clinical delivery relies on specialist doctors, nursing shifts, ICU beds/diagnostics, calibrated medical consumables, and sterile pharmacy/oxygen supply chains.

### 8. Universal Principal Business Strategist Playbook (V10.0 — Execution-Ready)
- **Operational Physics Archetype**: **Process & Physical Tolerance Cliff** | *Business Model*: Clinical Operations & Outpatient Care Delivery (Hospital Network / Public Health Systems)
- **Real-World Operational Mechanism**: Across 110,527 appointment records with an overall baseline no-show rate of 20.19% (22,319 adverse events), the primary independent driver of missed appointments is `SMS_received = 1`, which suffers from a 27.6% failure rate (Adjusted OR 2.21× vs 16.68% for rest, accounting for ~3,849 excess missed appointments). Risk compounds severely in `Neighbourhood = ITARARÉ` (Adjusted OR 1.37×), where patients receiving SMS notifications reach a peak no-show rate of 36.66% across 1,151 appointments (1.82× baseline). Conversely, `Hipertension = 0` is a major confounded proxy whose apparent unadjusted risk (20.89% vs 17.21%) attenuates by 71.7% down to an Adjusted OR of 1.07× once multivariate controls are applied.
- **What NOT To Do (Confounder Guardrail)**: Do NOT deprioritize or isolate clinical outreach based on `Hipertension = 0`. Although its unadjusted no-show rate appears elevated at 20.89% (vs 17.21% rest; unadjusted OR 1.27×), 71.7% of this apparent effect is confounded by overlapping variables, leaving a negligible independent Adjusted OR of 1.07×.
- **Phase 1: Quick Win (Week 1-2) — Targeted SMS Timing Audit & Hotspot Triage** *(Owner: Head of Patient Scheduling & Outpatient Operations)*: Audit and audit-fix the SMS dispatch rules for appointments in ITARARÉ. Transition from generic SMS text dispatches to early clinical screening protocols and specialist follow-up pathways, re-verifying appointment times 48 hours prior. **Impact**: Surgical resolution of the 1,151-patient hotspot and reduction of excess missed visits stemming from the 2.21× Adjusted OR of `SMS_received = 1`. *Trade-Off*: Manual follow-up and screening protocol adjustments for ITARARÉ will temporarily increase front-desk and triage nurse administrative load. *Guardrail KPI*: `Compound Hotspot No-Show Rate (target reduction from 36.66% toward 20.19% baseline)`.
- **Phase 2: Operational Lever (Day 30-45) — Top-10% Priority Triage & Social Welfare Layering** *(Owner: Director of Community Healthcare Operations)*: Deploy a multi-factor risk triage queue capped at top-10% operational capacity (~11,053 flagged records). Combine SMS notifications with direct community health worker verification for social welfare beneficiaries (`Scholarship = 1`). **Impact**: Captures 3,657 missed appointments with 33.09% precision, reducing baseline patient non-attendance. *Trade-Off*: Reallocating community health worker time to confirmation calls reduces capacity for routine field demographic surveys. *Guardrail KPI*: `10% Capacity Adverse Events Caught (Baseline target: 3,657 caught; Precision: 33.09%)`.
- **Phase 3: Structural Transformation (Day 90-180) — End-to-End Clinical Scheduling & Supply Chain Synchronization** *(Owner: Chief Operating Officer & Chief Medical Officer)*: Overhaul the appointment scheduling engine to incorporate unobserved supply chain stages (`sourcing_procurement`, `core_production_fulfillment`). Dynamic reminder workflows will align SMS dispatch timing with doctor shift availability, lab consumable stock, and patient transport accessibility. **Impact**: Drives population-wide attendance convergence, recovering a large portion of the 3,848.7 excess missed appointments associated with flawed SMS dispatches. *Trade-Off*: Cross-departmental IT re-engineering requires substantial initial staff training and workflow adaptation periods. *Guardrail KPI*: `Systemic Baseline No-Show Rate (Target reduction from 20.19% toward the healthy 16.68% non-SMS baseline)`.
- **Next-Level Data Unlocks (Add These Columns Next Time for 10× Deeper Causality)**:
  - `Travel_Distance_KM_To_Clinic`: Measures the physical distance from patient residence in neighbourhoods like ITARARÉ (26.05% rate) to the assigned clinic, separating transit accessibility barriers from patient non-compliance.
  - `Timestamped Pre-Failure Sensor / Stage Logs`: Shows exact lead-time minutes/hours before tolerance breach occurs
  - `Machine / Shift / Supplier Lot Identifier`: Isolates whether defects stem from raw input lot, equipment wear, or shift execution

---

## 🇮🇳 Business X-Ray Summary (Simple Hinglish — Seedhi Bhasha Mein)

### 1. Aaj Business Ki Asli Halat (Health Snapshot)
Aapke check kiye gaye **110,527 मरीज़ों के केस** mein se, system ne **22,319 samasya wale मरीज़ों के केस (हर 10 में से 2 (20%))** pakde hain, jisse kul **22,319 critical failure/defect events** (20.19% defect rate) ho raha hai.
- **Time Trend (8 periods)**: Defect rate abhi **IMPROVING** trend mein hai (recent period change: -7.38 percentage points).

### 2. Sabse Bada Nuksan Kahan Ho Raha Hai?
- **Sabse Bada Problem Kahan Hai?**: **जब Sms Received हाँ / ज़्यादा (1) हो** (`SMS_received` = **'1'**) mein **हर 10 में से 3 (28%)** मरीज़ों के केस हाई रिस्क में आ रहे हैं (27.57% vs baaki business mein sirf 16.70% · हर 10 में से 2 (17%)).
- **Team Ka Focus**: Sabse pehle **जब Sms Received हाँ / ज़्यादा (1) हो** par dhyan dein — yahin se sabse tez sudhar milega.

### 3. Khatre Ki Laal Rekha (Danger Limit)
- **Khatre Ki Laal Rekha (Danger Limit)**: Jaise hi **Age** (`Age`) **18 से 37 के बीच** pahunchta hai, **हर 10 में से 2 (24%)** मरीज़ों के केस हाई रिस्क में आ रहे हैं (23.54% — jabki **55 से 115 के बीच** mein yeh sirf **15.64%** rehta hai).
- **Bachav Ka Tarika**: मरीज़ों के केस ko is **Age** seema se upar jaane se pehle hi alert lagayein.

### 4. Aapke Paas 3 Imandar Raste Hain (Faisla Aapka — Koi Jabardasti Nahi)
- **Pathway A (Chhota / Low-Risk Trial)**: **964 events prevented** (25% Excess-Risk Compression). Kharcha: Low / Internal Ops Workflow (Budget TBD by Finance), Samay: 1 - 2 Weeks. *Fayda*: Daily kaam mein bina kisi rukawat ke `SMS_received = 1` par simple early-warning alerts lagakar shuruati 25% avoidable nuksan turant roka ja sakta hai. *Nuksan*: Is group ka baaki 75% extra risk abhi bhi bacha rahega.
- **Pathway B (Focused / Targeted Fix)**: **2,314 events prevented** (60% Excess-Risk Compression). Kharcha: Moderate / Targeted Process & SLA Upgrade (Budget TBD by Finance), Samay: 30 - 45 Days. *Fayda*: Mehnat aur paise par sabse behtar return (Best ROI); seedha `SMS_received = 1` bottleneck (27.57% failure rate vs baaki business mein 16.70%) ko theek karke 60% extra nuksan kam karta hai. *Nuksan*: Frontline team ko naye targeted follow-up process ki training deni hogi.
- **Pathway C (Bada / Structural Badlav)**: **3,857 events prevented** (100% Baseline Parity). Kharcha: Structural Program / CapEx (CFO Budget Sign-Off Required), Samay: 90 - 180 Days. *Fayda*: `SMS_received = 1` ke 27.57% failure rate ko ghata kar baaki business ke normal 16.70% level par le aata hai, jisse poore 3,857 avoidable excess failures khatam ho jate hain. *Nuksan*: Shuruati kharcha zyada hai aur poora asar aane mein 90 se 180 din lagenge.

### 5. Aaj Subah Team Ko Kya Kaam Dein? (`actionable_priority_worklist.csv`)
- **Bachav Soochi - Preventive Watch (250 मरीज़ों के केस)**: आप की क्लीनिकल व सेफ्टी टीम के लिए तुरंत कार्रवाई/रिव्यू सूची।
- **Root-Cause Audit (250 मरीज़ों के केस)**: असर के हिसाब से चुने गए केस जिन पर टीम तुरंत काम कर सकती है।

### 6. 360° Chhupe Hue Nuksan Aur Munafe Ka Poora X-Ray (A-to-Z Deep Scan)
- **Sabhi 4 Asli Samasya Wale Hisse (5 check kiye gaye columns mein se)**:
  - **जब Sms Received हाँ / ज़्यादा (1) हो**: **हर 10 में से 3 (28%)** mein samasya aa rahi hai jabki baaki jagah हर 10 में से 2 (17%) hai (**सामान्य से लगभग डेढ़ गुना ज़्यादा**, 35,482 mein se ~3,857 cases bachaye ja sakte hain).
  - **जब Hipertension नहीं / कम (0) हो**: **हर 10 में से 2 (21%)** mein samasya aa rahi hai jabki baaki jagah हर 10 में से 2 (17%) hai (**सामान्य से काफ़ी ज़्यादा**, 88,726 mein se ~3,196 cases bachaye ja sakte hain).
  - **जब Scholarship हाँ / ज़्यादा (1) हो**: **हर 10 में से 2 (24%)** mein samasya aa rahi hai jabki baaki jagah हर 10 में से 2 (20%) hai (**सामान्य से काफ़ी ज़्यादा**, 10,861 mein se ~427 cases bachaye ja sakte hain).
  - **ITARARÉ (Neighbourhood)**: **हर 10 में से 3 (26%)** mein samasya aa rahi hai jabki baaki jagah हर 10 में से 2 (20%) hai (**सामान्य से काफ़ी ज़्यादा**, 3,514 mein se ~220 cases bachaye ja sakte hain).
- **Safe / Normal Columns (Yahan Zero Extra Kharch Karein)**: `Diabetes` ke alag-alag groups mein koi bada bottleneck nahi hai — in par alag se targeted budget waste na karein.

### 7. असली कारणों की कड़ी (Multivariate Causal Chain) और स्मार्ट फोकस प्लान
- **संयुक्त मल्टीवेरिएट मॉडल जाँच**: `SMS_received, Neighbourhood, AppointmentDay, Hipertension, Scholarship, Diabetes, Handcap` को एक साथ कंट्रोल करने पर (ROC-AUC: **0.616**) असली स्वतंत्र कारण और सिर्फ़ दिखावटी (proxy) कॉलम अलग हो जाते हैं।
- 1. मुख्य स्वतंत्र कारण: `SMS_received = 1` (27.6% vs बाकी 16.7%; Adjusted OR 2.21×)
- 2. बढ़ावा देने वाला कारण: `Neighbourhood = ITARARÉ` (Adjusted OR 1.37×)
- 3. संयुक्त हॉटस्पॉट: जब `SMS_received = 1` और `Neighbourhood = ITARARÉ` एक साथ आते हैं (1,151 रिकॉर्ड), तो समस्या दर बढ़कर **36.7%** हो जाती है (सामान्य औसत 20.2%)।
- 4. गलत अलार्म से बचाव: `Hipertension = 0` ऊपर से ज़्यादा (20.9%) दिखता है, लेकिन अन्य कारक कंट्रोल करने पर इसका स्वतंत्र असर सिर्फ़ 1.07× रह जाता है — इसे अकेले ब्लॉक न करें।
- **स्मार्ट फोकस प्लान (Top 10% प्रायोरिटी)**: आधे बिज़नेस को अलर्ट भेजने के बजाय सिर्फ़ **सबसे ज़्यादा जोखिम वाले Top 10% मरीज़ (~11,053)** पर ध्यान देने से **33.1% सटीकता** (**1.64× लिफ़्ट**) के साथ कुल समस्याओं का **16.4%** हिस्सा पकड़ा जा सकता है।
- **ईमानदार वित्तीय दायरा**: इस डेटा में कोई प्रमाणित रुपया/डॉलर कॉलम नहीं है (ID या फ्लाइट नंबर को नकली पैसा नहीं बनाया गया)। पूरा असर असली **मरीज़** में है — सटीक ROI के लिए इसे अपनी प्रति-मरीज़ औसत लागत से गुणा करें।
- **चैनल व डेटा वास्तविकता (`CLINICAL_PATIENT_RECORD`)**: क्लीनिकल डेटा में समय पर मरीज़ स्क्रीनिंग और मेडिकल प्रोटोकॉल लागू करें — कोई कमर्शियल ऑफ़र भाषा नहीं।
- **संपूर्ण बिज़नेस वैल्यू चेन**: बिज़नेस मॉडल: अस्पताल, क्लिनिक, डायग्नोस्टिक लैब व मरीज़ देखभाल (संपूर्ण सप्लाई-चेन दृश्यता 20%: 1/5 चरण शीट में मौजूद [ट्रायज प्रवेश व बायोमार्कर जांच]; अदृश्य ब्लाइंड-स्पॉट चरण [डॉक्टर/नर्स शिफ़्ट व मेडिकल सप्लाई, वार्ड, ICU निगरानी व ट्रीटमेंट प्रोटोकॉल, TPA पैकेज, बीमा व बेड उपयोग, री-एडमिशन, रिकवरी व मरीज़ फॉलो-अप])।
- **आपूर्ति स्रोत व कैश चक्र**: इलाज व्यवस्था डॉक्टरों, नर्सिंग शिफ़्ट, ICU बेड/लैब मशीनों, जीवन-रक्षक दवाओं व ऑक्सीजन/कंज्यूमेबल सप्लाई चेन पर निर्भर करती है।

### 8. असली बिज़नेस सॉल्यूशन और एक्शन प्लेबुक (V10.0 Principal Strategist)
- **ऑपरेशनल पैटर्न**: **प्रोसेस और क्वालिटी टॉलरेंस क्लिफ़** | *बिज़नेस मॉडल*: Clinical Operations & Outpatient Care Delivery (Hospital Network / Public Health Systems)
- **ज़मीनी कारण (Operational Mechanism)**: कुल 110,527 अपॉइंटमेंट रिकॉर्ड्स में Baseline No-show Rate 20.19% (22,319 adverse events) है। सबसे मुख्य Independent Driver `SMS_received = 1` है, जहाँ No-show rate 27.6% तक पहुंचती है (Adjusted OR 2.21× vs 16.68% rest, जो ~3,849 excess missed appointments के लिए जिम्मेदार है)। जब `Neighbourhood = ITARARÉ` (Adjusted OR 1.37×) में SMS प्राप्त होता है, तो No-show Risk compound होकर 36.66% (1,151 अपॉइंटमेंट्स, 1.82× baseline) हो जाता है। दूसरी तरफ, `Hipertension = 0` (20.89% unadjusted) एक Confounded Proxy है जिसकी जोखिम दर 71.7% अटैन्यूएशन के बाद सिर्फ 1.07× Adjusted OR रह जाती है।
- **क्या नहीं करना है (Confounder Guardrail)**: `Hipertension = 0` के आधार पर क्लिनिकल आउटरीच रोकने या बदलने की गलती न करें। हालांकि इसका unadjusted no-show rate 20.89% (vs 17.21% rest) दिखता है, 71.7% प्रभाव अन्य कारकों के कारण Confounded है और इसका स्वतंत्र Adjusted OR केवल 1.07× है।
- **Phase 1: Quick Win (Week 1-2) — टारगेटेड SMS टाइमिंग ऑडिट और हॉटस्पॉट ट्रियाज** *(ज़िम्मेदारी: Head of Patient Scheduling & Outpatient Operations)*: ITARARÉ के अपॉइंटमेंट्स के लिए SMS भेजने के नियमों का ऑडिट करें। सामान्य SMS के बजाय अर्ली क्लिनिकल स्क्रीनिंग प्रोटोकॉल और 48 घंटे पहले स्पेशलिस्ट फॉलो-अप पाथवे शुरू करें। **असर**: 1,151 मरीजों वाले हॉटस्पॉट की समस्या का समाधान होगा और `SMS_received = 1` (2.21× Adjusted OR) से होने वाले नुकसान में कमी आएगी। *ट्रेड-ऑफ़*: ITARARÉ के लिए मैनुअल फॉलो-अप से क्लिनिक फ्रंट-डेस्क और नर्सों पर प्रशासनिक बोझ थोड़ा बढ़ेगा। *गार्डरेल KPI*: `Compound Hotspot No-Show Rate (target reduction from 36.66% toward 20.19% baseline)`.
- **Phase 2: Operational Lever (Day 30-45) — टॉप-10% प्रायोरिटी ट्रियाज और सोशल वेलफेयर लेयरिंग** *(ज़िम्मेदारी: Director of Community Healthcare Operations)*: टॉप-10% कैपेसिटी (11,053 फ्लैग्ड रिकॉर्ड) पर आधारित रिस्क ट्रियाज लागू करें। `Scholarship = 1` वाले लाभार्थियों के लिए SMS संदेशों के साथ कम्युनिटी हेल्थ वर्कर वेरिफिकेशन जोड़ें। **असर**: 33.09% सटीकता के साथ 3,657 छूटने वाले अपॉइंटमेंट्स को सफलतापूर्वक रिकवर करेगा। *ट्रेड-ऑफ़*: कम्युनिटी वर्कर्स को कंफर्मेशन कॉल में लगाने से सामान्य फील्ड सर्वे की गति धीमी हो सकती है। *गार्डरेल KPI*: `10% Capacity Adverse Events Caught (Baseline target: 3,657 caught; Precision: 33.09%)`.
- **Phase 3: Structural Transformation (Day 90-180) — एंड-टू-एंड क्लिनिकल शेड्यूलिंग और सप्लाई चेन सिंक्रोनाइजेशन** *(ज़िम्मेदारी: Chief Operating Officer & Chief Medical Officer)*: अपॉइंटमेंट शेड्यूलिंग इंजन को बदलें ताकि अनदेखे सप्लाई चेन चरणों (`sourcing_procurement`, `core_production_fulfillment`) को क्लिनिक क्षमता और मरीज की परिवहन पहुंच के साथ जोड़ा जा सके। **असर**: पूरे नेटवर्क में उपस्थिति में सुधार करेगा और खराब SMS वर्कफ़्लो से जुड़े 3,848.7 अतिरिक्त मिस हुए अपॉइंटमेंट्स को रोकेगा। *ट्रेड-ऑफ़*: डिपार्टमेंटल आईटी सिस्टम बदलने से स्टाफ को नए वर्कफ़्लो की ट्रेनिंग देनी होगी। *गार्डरेल KPI*: `Systemic Baseline No-Show Rate (Target reduction from 20.19% toward the healthy 16.68% non-SMS baseline)`.
- **अगली बार ये कॉलम जोड़ें (10× ज़्यादा सटीक रणनीति के लिए)**:
  - `Travel_Distance_KM_To_Clinic`: Measures the physical distance from patient residence in neighbourhoods like ITARARÉ (26.05% rate) to the assigned clinic, separating transit accessibility barriers from patient non-compliance.
  - `Timestamped Pre-Failure Sensor / Stage Logs`: Shows exact lead-time minutes/hours before tolerance breach occurs
  - `Machine / Shift / Supplier Lot Identifier`: Isolates whether defects stem from raw input lot, equipment wear, or shift execution
