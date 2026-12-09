"""
Regression & adversarial verification suite ensuring single-word / substring
collisions (e.g., `previous_use_code` -> CRO, `DEALER_NAME` -> B2B Udhaar,
`Ship Mode` -> Maritime Safety, `Quality` -> Winemaker, `Tenure` -> Telecom on
Bank Churn, `MEDICAL_ATTN` on Ford -> Clinical, `balance_flag`/`tip_note` poison)
cannot hijack domain classification across ANY of DataX-Ray's 5 classifiers.
"""

from __future__ import annotations

import pandas as pd

from autonomous_engine.business_operations_knowledge_graph import resolve_business_operating_model
from autonomous_engine.column_semantic_profiler import resolve_unified_domain
from autonomous_engine.domain_causal_world_model import build_domain_world_model, classify_entity_grain_and_channels
from autonomous_engine.human_analyst_narrator import infer_domain_vocab
from autonomous_engine.strategic_decision_matrix import StrategicDecisionEngine


def _classify_all(df: pd.DataFrame, target_col: str) -> dict:
    pb = classify_entity_grain_and_channels(df, target_col=target_col)
    bm = resolve_business_operating_model(df, playbook_id=pb["playbook_id"], target_col=target_col)
    sdm = StrategicDecisionEngine(df, blueprint={"target_override": target_col})._classify_domain()
    voc = infer_domain_vocab(list(df.columns), target_col=target_col)
    uni = resolve_unified_domain(list(df.columns), sample_df=df, target_col=target_col)
    return {
        "bokg": bm["vertical_id"],
        "playbook": pb["playbook_id"],
        "sdm": sdm["domain_key"],
        "vocab": voc["domain"],
        "unified": uni["domain_key"],
    }


def _make_df(cols_and_vals: dict, n: int = 30) -> pd.DataFrame:
    out = {}
    for k, vals in cols_and_vals.items():
        out[k] = [vals[i % len(vals)] for i in range(n)]
    return pd.DataFrame(out)


def test_adversarial_ambiguous_poison_tokens_default_to_general():
    poison = _make_df({
        "id": list(range(30)),
        "previous_step": [0, 1, 2],
        "dealer_notes": ["ok", "check"],
        "ship_label": ["A", "B"],
        "balance_flag": [0, 1],
        "distance_score": [1.5, 2.5],
        "shelf_tag": ["X", "Y"],
        "tip_note": ["Y", "N"],
        "address_line": ["Main Rd", "Park Ave"],
        "target_flag": [0, 1],
    })
    res = _classify_all(poison, "target_flag")
    assert res["bokg"] == "general_enterprise_operations"
    assert res["playbook"] == "general_enterprise_operations"
    assert res["sdm"] == "enterprise_operations"
    assert res["vocab"] == "general"
    assert res["unified"] == "general_operations"


def test_medtronic_fda_never_misclassified_as_web_cro():
    df = _make_df({
        "previous_use_code": ["U", "I", "R"],
        "brand_name": ["INFUSE BONE GRAFT", "INTERSTIM II"],
        "source_type": ["Health Professional", "Foreign"],
        "device_availability": ["No", "Device was returned to manufacturer"],
        "device_operator": ["HEALTH PROFESSIONAL", "PHYSICIAN"],
        "patient_age": ["00065 YR", "00052 YR"],
        "patient_sex": ["Female", "Male"],
        "severe_patient_harm": [1, 0, 0],
    })
    res = _classify_all(df, "severe_patient_harm")
    assert res["bokg"] == "healthcare_clinical"
    assert res["playbook"] == "healthcare_clinical"
    assert res["sdm"] == "healthcare_clinical"
    assert res["vocab"] == "clinical"
    assert res["unified"] == "healthcare"


def test_ford_nhtsa_never_b2b_udhaar_or_clinical():
    df = _make_df({
        "CMPLID": [101, 102, 103],
        "ODINO": [9001, 9002, 9003],
        "MAKETXT": ["FORD", "LINCOLN"],
        "MODELTXT": ["F-150", "ESCAPE"],
        "DEALER_NAME": ["Downtown Motors", "Metro Auto"],
        "DRIVE_TRAIN": ["4WD", "FWD"],
        "FUEL_TYPE": ["Gas", "Hybrid"],
        "MEDICAL_ATTN": ["N", "Y"],
        "DEATHS": [0, 0],
        "CRASH": [0, 1, 0],
    })
    res = _classify_all(df, "CRASH")
    assert res["bokg"] == "automotive_fleet_ev"
    assert res["sdm"] == "automotive_fleet_powertrain"
    assert res["vocab"] == "automotive"
    assert res["bokg"] != "b2b_wholesale_udhaar"
    assert res["sdm"] != "healthcare_clinical"


def test_superstore_ship_mode_never_maritime_safety():
    df = _make_df({
        "Order ID": ["CA-1", "CA-2"],
        "Ship Mode": ["Standard Class", "Second Class"],
        "Segment": ["Consumer", "Corporate"],
        "Category": ["Office Supplies", "Furniture"],
        "Sub-Category": ["Binders", "Chairs"],
        "Sales": [250.0, 400.0],
        "Discount": [0.0, 0.5],
        "Profit": [45.0, -30.0],
    })
    res = _classify_all(df, "Profit")
    assert res["bokg"] == "retail_pos_inventory"
    assert res["playbook"] == "retail_pos_inventory"
    assert res["sdm"] == "retail_pos"
    assert res["vocab"] == "retail"
    assert res["unified"] == "retail_pos"


def test_indian_dairy_and_apple_quality_never_winemaker_or_retail():
    dairy = _make_df({
        "Farm Size": ["Large", "Small", "Medium"],
        "Number of Cows": [45, 12, 28],
        "Product Name": ["Paneer", "Curd", "Ghee"],
        "Brand": ["Amul", "Mother Dairy", "Dodla Dairy"],
        "Shelf Life (days)": [10, 6, 90],
        "Storage Condition": ["Refrigerated", "Tetra Pack", "Ambient"],
        "Sales Channel": ["Retail", "Wholesale", "Online"],
        "Approx. Total Revenue(INR)": [5200.0, 3100.0, 8400.0],
        "Reorder Quantity (liters/kg)": [120, 40, 200],
    })
    res_d = _classify_all(dairy, "Reorder Quantity (liters/kg)")
    assert res_d["bokg"] == "agri_dairy_coldchain"
    assert res_d["sdm"] == "agri_dairy_quality"
    assert res_d["vocab"] == "dairy_ops"
    assert res_d["unified"] == "dairy_agri"

    apple = _make_df({
        "Size": [1.1, -0.8],
        "Weight": [0.9, -1.2],
        "Sweetness": [2.1, -1.5],
        "Crunchiness": [1.3, -0.4],
        "Juiciness": [0.8, -1.1],
        "Ripeness": [1.0, -0.9],
        "Acidity": [0.4, -0.7],
        "Quality": ["good", "bad"],
    })
    res_a = _classify_all(apple, "Quality")
    assert res_a["bokg"] == "agri_dairy_coldchain"
    assert res_a["sdm"] == "agri_dairy_quality"
    assert "Winemaker" not in StrategicDecisionEngine(apple, blueprint={"target_override": "Quality"})._classify_domain()["persona"]
    assert res_a["unified"] == "dairy_agri"


def test_bank_churn_vs_telco_and_wellsfargo_and_insurance():
    bank = _make_df({
        "CreditScore": [620, 740],
        "Geography": ["France", "Germany"],
        "Age": [42, 31],
        "Tenure": [3, 8],
        "Balance": [85000.0, 0.0],
        "NumOfProducts": [1, 3],
        "EstimatedSalary": [95000.0, 60000.0],
        "Exited": [0, 1],
    })
    res_b = _classify_all(bank, "Exited")
    assert res_b["bokg"] == "fintech_credit_lending"
    assert res_b["playbook"] == "fintech_credit_lending"
    assert res_b["sdm"] == "fintech_banking"
    assert res_b["vocab"] == "banking"

    wf = _make_df({
        "GrossApproval": [50000.0, 250000.0],
        "SBAGuaranteedApproval": [25000.0, 187500.0],
        "InitialInterestRate": [6.5, 9.2],
        "RevolverStatus": ["Y", "N"],
        "CollateralInd": ["N", "Y"],
        "ProcessingMethod": ["SBA Express Program", "Preferred Lenders Program"],
        "BusinessAge": ["Startup", "Existing, 5 or more years"],
        "LoanStatus": ["PIF", "CHGOFF"],
    })
    res_w = _classify_all(wf, "LoanStatus")
    assert res_w["bokg"] == "fintech_credit_lending"
    assert res_w["playbook"] == "fintech_credit_lending"
    assert res_w["sdm"] == "fintech_banking"
    assert res_w["vocab"] == "banking"

    ins = _make_df({
        "policy_number": [1001, 1002],
        "policy_annual_premium": [1200.0, 1850.0],
        "policy_deductable": [500, 1000],
        "total_claim_amount": [15000.0, 0.0],
        "bodily_injuries": [1, 0],
        "fraud_reported": ["Y", "N"],
    })
    res_i = _classify_all(ins, "fraud_reported")
    assert res_i["bokg"] == "insurance_actuarial"
    assert res_i["sdm"] == "insurance_underwriting"
    assert res_i["vocab"] == "insurance"
    assert res_i["unified"] == "insurance"


def test_world_model_consensus_sync_with_bokg():
    df = _make_df({
        "store": [1, 2, 3],
        "item": [10, 20, 30],
        "sales": [50, 12, 85],
        "low_velocity": [0, 1, 0],
    })
    wm = build_domain_world_model(df, pd.Series([0, 1, 0] * 10), target_col="low_velocity")
    assert wm["operating_model_id"] == "retail_pos_inventory"
    assert wm["playbook_id"] == "retail_pos_inventory"
