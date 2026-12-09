# ENTERPRISE STAR SCHEMA & POWER BI / TABLEAU MEASURE GUIDE
## Data Model: `bi_ready_fact`

### 1. Data Model Architecture (Star Schema)
```
Fact Table: 'bi_ready_fact.parquet'
Total Verified Records: 518,556 (Zero Duplication Verified)
  ├── Linked Dimension: 'bi_dim_airports.csv'
  ├── Linked Dimension: 'bi_dim_runways.csv'
```

---

### 2. Copy-Paste Enterprise DAX Measures (Power BI)

```dax
// 1. Total Volume of Records
Total Records = 
COUNTROWS('bi_ready_fact')

// 2. Monitored Target Events (Delay)
Target Events = 
CALCULATE(
    COUNTROWS('bi_ready_fact'),
    'bi_ready_fact'[Delay] = 1
)

// 3. System Target Event Vulnerability Rate %
Event Vulnerability Rate % = 
DIVIDE([Target Events], [Total Records], 0) * 100

// 4. System Reliability / Performance Rate %
System Reliability Rate % = 
100 - [Event Vulnerability Rate %]

// 5. Total Adverse Event Footprint (Units)
Total Adverse Units = [Target Events]
```

---

### 3. Tableau Calculated Fields Equivalent
- **[Total Records]**: `COUNT([id])`
- **[Target Events]**: `SUM([Delay])`
- **[Event Rate %]**: `[Target Events] / [Total Records]`
- **[Total Financial Friction (events)]**: `SUM([0])`

---
*Generated autonomously by Enterprise DataX-Ray Core*
