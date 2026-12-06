"""
Phase 1.6 P0 Adversarial Regression Suite:
  1. iFood Canonical Currency Consistency (`MU` vs `$` across ALL artifacts + Check 24 tamper trap)
  2. Bank Telemarketing Forbidden Feature Governance (`duration` registry, LLM prompt & post-gen gate,
     all 4 adversarial scenarios + Check 25 tamper trap, without modifying original dataset)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.canonical_evidence_graph import build_and_persist_canonical_evidence_graph
from autonomous_engine.feature_governance import (
    audit_text_for_forbidden_features,
    build_feature_governance_registry,
    sanitize_hygiene_anomalies_for_recommendations,
)
from autonomous_engine.financial_semantic_ledger import (
    get_canonical_currency_display,
    resolve_financial_semantic_ledger,
)
from autonomous_engine.profit_loss_human_mind import (
    build_and_persist_human_profit_loss_mind,
    verify_profit_loss_grounding,
)
from autonomous_engine.stage5_bi_synthesizer import synthesize_deliverables
from autonomous_engine.stage6_semantic_viz_synthesizer import (
    generate_semantic_metrics_manifest,
    synthesize_semantic_and_viz,
)
from autonomous_engine.stage7_bespoke_dashboard_architect import synthesize_bespoke_dashboard
from autonomous_engine.target_resolver import resolve_canonical_target_and_cost
from autonomous_engine.universal_business_strategist import (
    build_and_persist_universal_strategy,
    verify_strategy_grounding,
)


def _make_ifood_df() -> pd.DataFrame:
    csv_p = ROOT / "human_vs_dataxray_benchmarks/ifood_1v1_match/marketing_campaign.csv"
    if csv_p.exists():
        return pd.read_csv(csv_p, sep=";")
    rng = np.random.RandomState(42)
    n = 180
    cmp5 = rng.choice([0, 1], size=n, p=[0.85, 0.15])
    prob = np.where(cmp5 == 1, 0.58, 0.08)
    return pd.DataFrame({
        "ID": np.arange(1, n + 1),
        "Education": rng.choice(["Graduation", "Basic", "PhD"], size=n, p=[0.6, 0.15, 0.25]),
        "Income": rng.uniform(25000, 90000, size=n),
        "AcceptedCmp5": cmp5,
        "Z_CostContact": 3,
        "Z_Revenue": 11,
        "Response": (rng.rand(n) < prob).astype(int),
    })


def _make_bank_df() -> pd.DataFrame:
    csv_p = ROOT / "kaggle_benchmarks/bank_telemarketing/raw_data/bank-additional-full.csv"
    if csv_p.exists():
        return pd.read_csv(csv_p, sep=";", nrows=1500)
    rng = np.random.RandomState(77)
    n = 240
    pout = rng.choice(["nonexistent", "failure", "success"], size=n, p=[0.65, 0.2, 0.15])
    prob = np.where(pout == "success", 0.65, 0.08)
    y_bin = (rng.rand(n) < prob).astype(int)
    dur = np.where(y_bin == 1, rng.randint(450, 1100, size=n), rng.randint(35, 220, size=n))
    return pd.DataFrame({
        "age": rng.randint(24, 65, size=n),
        "job": rng.choice(["admin.", "technician", "blue-collar", "retired"], size=n),
        "poutcome": pout,
        "duration": dur,
        "emp.var.rate": rng.choice([-1.8, 1.1], size=n),
        "y": np.where(y_bin == 1, "yes", "no"),
    })


def test_ifood_currency_zero_dollar_across_all_artifacts_and_check24_catches_injection(tmp_path: Path):
    df = _make_ifood_df()
    out_dir = tmp_path / "ifood_closure"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp = {
        "fact_table": "marketing_campaign",
        "primary_id_column": "ID",
        "target_metric": "Response",
        "target_polarity": "POSITIVE_CONVERSION",
    }
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps(bp), encoding="utf-8")

    canon = resolve_canonical_target_and_cost(df, blueprint=bp)
    ledger = resolve_financial_semantic_ledger(
        df_fact=df, binary_target=canon["binary_target"], target_col="Response", cost_col=canon["cost_col"], canonical=canon
    )
    disp = get_canonical_currency_display(ledger, canonical=canon)
    assert disp["currency_verified"] is False
    assert disp["currency_unit"] == "MU"
    assert disp["display_prefix"] == "MU "
    assert "monetary units (MU)" in disp["unit_label_en"]

    # Run deterministic Stage 5, Stage 6, Stage 7 cleanly
    synthesize_deliverables(str(out_dir))
    synthesize_semantic_and_viz(str(out_dir))
    synthesize_bespoke_dashboard(str(out_dir), use_llm=False)

    # Assert ZERO unverified '$' across ALL downstream artifacts (except benign $0 CapEx phrases if any)
    for fname in (
        "semantic_metrics_manifest.json",
        "canonical_evidence_graph.json",
        "PLAIN_BUSINESS_SUMMARY.md",
        "DATA_XRAY_EXECUTIVE_DOSSIER.md",
        "profit_loss_human_mind.json",
        "universal_strategy_playbook.json",
    ):
        txt = (out_dir / fname).read_text(encoding="utf-8")
        assert "$4,192" not in txt and "$3,046" not in txt and "$1,146" not in txt, f"Residual '$' found in {fname}"
        assert "USD" not in txt, f"USD found in {fname}"

    pl_j = json.loads((out_dir / "profit_loss_human_mind.json").read_text(encoding="utf-8"))
    assert "MU" in str(pl_j.get("currency_symbol") or "")
    assert pl_j.get("currency_verified") is False
    assert "MU " in str(pl_j.get("human_mind_verdict_en") or "")

    # Guard audit passes cleanly
    clean_audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=True)
    assert clean_audit["physics_invariant_violations"] == []
    assert clean_audit["cross_artifact_currency_audit"]["checked"] is True
    assert clean_audit["cross_artifact_currency_audit"]["violations"] == []

    # Adversarial check: verify_profit_loss_grounding rejects injected $ narrative when currency_verified=False
    ceg_j = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    bad_pl = json.loads(json.dumps(pl_j))
    bad_pl["human_mind_verdict_en"] = "Stop wasting +$4,192 in blanket campaigns and capture $1,146 net profit."
    ok_pl, viols_pl = verify_profit_loss_grounding(bad_pl, ceg_j)
    assert not ok_pl and any("MU" in v or "Unverified-currency" in v for v in viols_pl)

    # Inject dollar-formatted narrative into persisted profit_loss_human_mind.json -> Check 24 MUST catch it!
    pl_path = out_dir / "profit_loss_human_mind.json"
    orig_pl_txt = pl_path.read_text(encoding="utf-8")
    pl_path.write_text(json.dumps(bad_pl, indent=2, ensure_ascii=False), encoding="utf-8")
    bad_audit = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=True)
    assert any("Check 24" in v and "profit_loss_human_mind.json" in v for v in bad_audit["physics_invariant_violations"])
    pl_path.write_text(orig_pl_txt, encoding="utf-8")

    # Inject dollar-formatted narrative into Dossier -> Check 24 MUST catch it with exact artifact name!
    dossier_p = out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md"
    dossier_p.write_text(dossier_p.read_text(encoding="utf-8") + "\n- Injected false profit: +$4,192 USD.\n", encoding="utf-8")
    bad_audit_2 = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=True)
    assert any("Check 24" in v and "DATA_XRAY_EXECUTIVE_DOSSIER.md" in v for v in bad_audit_2["physics_invariant_violations"])


def test_bank_telemarketing_forbidden_feature_governance_and_4_adversarial_scenarios(tmp_path: Path):
    df = _make_bank_df()
    assert "duration" in df.columns  # Original dataset never mutated

    canon = resolve_canonical_target_and_cost(df)
    assert canon["target_col"] == "y"
    assert canon["target_polarity"] == "POSITIVE_CONVERSION"

    fg = build_feature_governance_registry(df, target_col="y", binary_target=canon["binary_target"])
    assert "duration" in fg["forbidden_column_names"]

    # Hygiene anomaly sanitization strips forbidden 'duration' from recommendation pool without altering df
    sanitized_hyg = sanitize_hygiene_anomalies_for_recommendations(
        {"anomalies": [{"column": "duration", "type": "OUTLIER"}, {"column": "age", "type": "OUTLIER"}]},
        fg["forbidden_column_names"],
    )
    assert [a["column"] for a in sanitized_hyg["anomalies"]] == ["age"]
    assert "duration" in df.columns

    out_dir = tmp_path / "bank_gov"
    out_dir.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_dir / "bi_ready_fact.parquet", index=False)
    bp = {"fact_table": "bank", "target_metric": "y", "target_polarity": "POSITIVE_CONVERSION"}
    bp_path = out_dir / "execution_blueprint.json"
    bp_path.write_text(json.dumps(bp), encoding="utf-8")

    ceg = build_and_persist_canonical_evidence_graph(
        df, canon["binary_target"], out_dir=out_dir, target_col="y", cost_col=None,
        blueprint=bp, target_polarity=canon["target_polarity"],
    )
    assert "duration" in (ceg.get("feature_governance") or {}).get("forbidden_column_names", [])

    # Valid deterministic roadmap MUST NOT mention duration
    valid_strat = build_and_persist_universal_strategy(ceg, out_dir=out_dir, use_llm=False)
    ok_valid, viols_valid = verify_strategy_grounding(valid_strat, ceg)
    assert ok_valid, f"Valid roadmap failed grounding: {viols_valid}"
    assert "duration" not in json.dumps(valid_strat.get("execution_roadmap", [])).lower()

    # Adversarial Scenario 1: LLM output recommends duration winsorization -> REJECTED
    adv1 = json.loads(json.dumps(valid_strat))
    adv1["execution_roadmap"][2]["title_en"] = "Macroeconomic Indicator Integration & Duration Winsorization"
    adv1["execution_roadmap"][2]["concrete_action_en"] = "Apply winsorization to extreme `duration` outliers before CRM budgeting."
    ok1, v1 = verify_strategy_grounding(adv1, ceg)
    assert not ok1 and any("duration" in msg.lower() for msg in v1)

    # Adversarial Scenario 2: LLM output recommends duration-based campaign targeting -> REJECTED
    adv2 = json.loads(json.dumps(valid_strat))
    adv2["execution_roadmap"][0]["concrete_action_en"] = "Launch duration-based campaign targeting for inbound telemarketing leads."
    ok2, v2 = verify_strategy_grounding(adv2, ceg)
    assert not ok2 and any("duration" in msg.lower() for msg in v2)

    # Adversarial Scenario 3: LLM output references duration indirectly (talk time / call length / longer calls) -> REJECTED
    adv3 = json.loads(json.dumps(valid_strat))
    adv3["execution_roadmap"][1]["concrete_action_en"] = "Prioritize leads with longer talk time and higher call length thresholds."
    ok3, v3 = verify_strategy_grounding(adv3, ceg)
    assert not ok3 and any("duration" in msg.lower() for msg in v3)

    # Post-generation audit reports exact artifact & feature name when injected into persisted strategy
    (out_dir / "universal_strategy_playbook.json").write_text(json.dumps(adv1, indent=2), encoding="utf-8")
    generate_semantic_metrics_manifest(
        out_dir=out_dir, df_fact=df, target_col="y", cost_col=None,
        prim_dim="poutcome", sec_dim=None, canonical=canon, blueprint=bp,
    )
    (out_dir / "DATA_XRAY_EXECUTIVE_DOSSIER.md").write_text("# Bank\n- Audited\n", encoding="utf-8")
    audit_bad = run_anti_hallucination_audit(str(out_dir), str(bp_path), require_complete_evidence=False)
    assert any("Check 25" in v and "universal_strategy_playbook.json" in v and "duration" in v for v in audit_bad["physics_invariant_violations"])
    assert any(
        f["artifact"] == "universal_strategy_playbook.json" and f["feature"] == "duration"
        for f in audit_bad["forbidden_feature_audit"]["violations"]
    )


def test_dunnhumby_cost_col_spend_exempt_and_multi_anomaly_hygiene_summary_sanitized(tmp_path: Path):
    """
    Phase 1.7 Regression Locks:
      1. Verified monetary ledger `cost_col='SPEND'` must NOT be flagged as `POST_EVENT_FORBIDDEN`,
         and Circuit-Breaker English prose ('$0 Extra Targeted Spend Needed' / 'Zero Targeted Spend Advised')
         must NOT false-trigger Check 25 even when other single-word leakage cols (e.g. `VISITS`) exist.
      2. When multiple hygiene anomalies exist (e.g. `duration` + `default`), stripping `duration`
         must ALSO rebuild `anomaly_count`, `summary_en`, and `summary_hi` from remaining safe entries.
    """
    from autonomous_engine.feature_governance import build_feature_governance_registry

    rng = np.random.RandomState(55)
    n = 150
    units = rng.choice([1, 2, 3, 6, 12, 20], size=n)
    visits = np.where(units <= 4, rng.randint(1, 3, size=n), rng.randint(8, 25, size=n))
    spend = np.round(units * rng.uniform(2.5, 4.5, size=n), 2)
    df_dun = pd.DataFrame({
        "STORE_NUM": rng.randint(100, 120, size=n),
        "TPR_ONLY": rng.choice([0, 1], size=n),
        "UNITS": units,
        "VISITS": visits,
        "SPEND": spend,
    })
    bin_t = (df_dun["UNITS"] <= 4).astype(int)
    reg = build_feature_governance_registry(df_dun, target_col="UNITS", binary_target=bin_t, cost_col="SPEND")
    assert "SPEND" not in reg["forbidden_column_names"]
    assert "VISITS" in reg["forbidden_column_names"]

    # Prose with 'Spend' and normal English 'visits' passes cleanly; explicit column ref/winsorize `VISITS` is blocked
    safe_prose = "Statistical Circuit-Breaker ACTIVE: $0 Extra Targeted Spend Needed across TPR_ONLY; Zero Targeted Spend Advised."
    assert audit_text_for_forbidden_features(safe_prose, reg, "PLAIN_BUSINESS_SUMMARY.md", strict_recommendation_zone=False) == []
    unsafe_action = "Filter on `VISITS` > 2 or winsorize VISITS immediately."
    assert audit_text_for_forbidden_features(unsafe_action, reg, "universal_strategy_playbook.json", strict_recommendation_zone=True)

    # Multi-anomaly hygiene summary sanitization check
    hyg = {
        "anomaly_count": 2,
        "anomalies": [
            {
                "type": "EXTREME_NUMERIC_OUTLIER",
                "column": "duration",
                "severity": "HIGH",
                "count": 276,
                "detail_en": "`duration` has **276 extreme outlier(s)** spiking to **4,918** — cap/winsorize before mean budgeting.",
                "detail_hi": "`duration` में **276 अत्यधिक आउटलायर** हैं — कैप करें।",
            },
            {
                "type": "MICRO_COUNT_JUNK_CATEGORY",
                "column": "default",
                "severity": "MEDIUM",
                "count": 1,
                "detail_en": "`default` contains noisy micro-count categories ('yes' (3)).",
                "detail_hi": "`default` में छोटे लेबल मौजूद हैं।",
            },
        ],
        "summary_en": "`duration` has **276 extreme outlier(s)** | `default` contains noisy micro-count categories ('yes' (3)).",
        "summary_hi": "`duration` में **276 अत्यधिक आउटलायर** | `default` में छोटे लेबल मौजूद हैं।",
    }
    clean_hyg = sanitize_hygiene_anomalies_for_recommendations(hyg, ["duration"])
    assert clean_hyg["anomaly_count"] == 1
    assert len(clean_hyg["anomalies"]) == 1 and clean_hyg["anomalies"][0]["column"] == "default"
    assert "duration" not in str(clean_hyg.get("summary_en") or "").lower()
    assert "duration" not in str(clean_hyg.get("summary_hi") or "").lower()
