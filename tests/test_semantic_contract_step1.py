"""
Step 1 Refactoring Regression Suite — Single Semantic Contract (Stage 4.5).

Verifies:
1. `build_and_persist_semantic_contract` locks target, polarity, ledger, domain,
   column semantics, and feature governance in `semantic_contract.json`.
2. Stale fingerprint invalidation triggers when physical parquet bytes or blueprint
   semantic overrides change.
3. Enriched Stage 5 DataFrames adding `_is_target_event`, `*_tier`, and dimension
   labels still validate against the persisted Stage 4.5 contract.
4. Full-pipeline cross-stage parity (Stage 4.5 -> Stage 5 -> Stage 6 -> Stage 7 ->
   Action Exporter -> Conversational Q&A -> Anti-Hallucination Guard) across:
   (a) ADVERSE_FAILURE verified-currency financial dataset
   (b) UNRESOLVED ambiguous binary target dataset
   (c) POSITIVE_CONVERSION unverified-currency campaign dataset (`MU`, zero `$`)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.business_action_exporter import (
    generate_actionable_priority_worklist,
    generate_plain_business_summary,
)
from autonomous_engine.conversational_qa_engine import ConversationalBusinessQAEngine
from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.semantic_contract import (
    SEMANTIC_CONTRACT_FILENAME,
    build_and_persist_semantic_contract,
    load_semantic_contract,
    resolve_canonical_with_contract,
    resolve_financial_ledger_with_contract,
)


def _extract_dashboard_payload(html_path: Path) -> dict:
    txt = html_path.read_text(encoding="utf-8")
    idx = txt.find("DASHBOARD_PAYLOAD")
    assert idx >= 0
    brace = txt.find("{", idx)
    obj, _ = json.JSONDecoder().raw_decode(txt[brace:])
    return obj


def _make_adverse_financial_df(n: int = 80) -> pd.DataFrame:
    rows = []
    for i in range(n):
        seg = "Enterprise" if i % 4 == 0 else "SMB"
        default_flag = 1 if (seg == "Enterprise" and i % 8 == 0) or i % 10 == 0 else 0
        rows.append({
            "loan_id": f"LN-{1000 + i}",
            "segment": seg,
            "loan_amount_usd": 12000.0 + (i % 7) * 1500.0,
            "default": default_flag,
        })
    return pd.DataFrame(rows)


def _make_unresolved_df(n: int = 80) -> pd.DataFrame:
    return pd.DataFrame({
        "record_id": [f"REC-{i}" for i in range(n)],
        "region": ["North", "South", "East", "West"] * (n // 4),
        "signal_x": [1 if i % 5 == 0 else 0 for i in range(n)],
        "metric_val": [100.0 + (i % 9) * 10.0 for i in range(n)],
    })


def _make_positive_unverified_currency_df(n: int = 80) -> pd.DataFrame:
    return pd.DataFrame({
        "customer_id": [f"C-{i}" for i in range(n)],
        "campaign_channel": ["Email", "SMS", "Push", "Social"] * (n // 4),
        "Z_CostContact": [3.0] * n,
        "Z_Revenue": [11.0] * n,
        "Income": [52000.0 + (i % 5) * 4000.0 for i in range(n)],
        "Response": [1 if i % 4 == 0 else 0 for i in range(n)],
    })


def test_semantic_contract_persistence_invalidation_and_enriched_compat(tmp_path: Path):
    out_dir = tmp_path / "artifacts"
    out_dir.mkdir()
    df = _make_adverse_financial_df(60)
    pq_path = out_dir / "bi_ready_fact.parquet"
    df.to_parquet(pq_path, index=False)

    bp = {"fact_table": "loans", "target_metric": "default", "primary_id_column": "loan_id"}
    (out_dir / "execution_blueprint.json").write_text(json.dumps(bp), encoding="utf-8")

    contract = build_and_persist_semantic_contract(out_dir, blueprint=bp)
    c_path = out_dir / SEMANTIC_CONTRACT_FILENAME
    assert c_path.exists()
    assert contract["canonical"]["target_col"] == "default"
    assert contract["canonical"]["target_polarity"] == "ADVERSE_FAILURE"
    assert contract["canonical"]["cost_col"] == "loan_amount_usd"
    assert contract["financial_semantic_ledger"]["currency_verified"] is True
    assert contract["column_semantics"]["domain_contract"]
    assert isinstance(contract["feature_governance"], dict)

    # Enriched Stage 5 DataFrame adding `_is_target_event`, tier & dim columns stays valid
    df_enriched = df.copy()
    df_enriched["_is_target_event"] = df_enriched["default"].astype(int)
    df_enriched["loan_amount_usd_tier"] = "Tier 1 (Low)"
    df_enriched["dim_label"] = "Active"

    resolved = resolve_canonical_with_contract(df_enriched, output_dir=out_dir, blueprint=bp)
    assert resolved.get("_from_semantic_contract") is True
    assert resolved["target_col"] == "default"
    assert int(resolved["binary_target"].sum()) == int(df["default"].sum())

    ledger = resolve_financial_ledger_with_contract(
        df_enriched,
        resolved["binary_target"],
        resolved["target_col"],
        resolved["cost_col"],
        canonical=resolved,
        output_dir=out_dir,
        target_polarity=resolved["target_polarity"],
    )
    assert ledger.get("_from_semantic_contract") is True

    # Stale invalidation check 1: blueprint semantic override change invalidates persisted contract
    bp_changed = dict(bp, target_polarity="POSITIVE_CONVERSION")
    assert load_semantic_contract(out_dir, df_fact=df_enriched, blueprint=bp_changed) is None

    # Stale invalidation check 2: modified parquet bytes invalidate persisted contract
    df_mod = df.copy()
    df_mod.loc[0, "loan_amount_usd"] = 999999.0
    df_mod.to_parquet(pq_path, index=False)
    assert load_semantic_contract(out_dir, blueprint=bp) is None


def test_step1_end_to_end_single_contract_parity_adverse_financial(tmp_path: Path):
    raw_dir = tmp_path / "raw_adv"
    out_dir = tmp_path / "out_adv"
    cache_dir = tmp_path / "cache_adv"
    raw_dir.mkdir(); out_dir.mkdir(); cache_dir.mkdir()

    _make_adverse_financial_df(80).to_csv(raw_dir / "loans.csv", index=False)
    ok = run_master_pipeline(
        data_dir=str(raw_dir),
        output_dir=str(out_dir),
        cache_dir=str(cache_dir),
        mode="dag",
    )
    assert ok is True

    sc_path = out_dir / SEMANTIC_CONTRACT_FILENAME
    assert sc_path.exists()
    sc = json.loads(sc_path.read_text(encoding="utf-8"))
    assert sc["canonical"]["target_col"] == "default"
    assert sc["canonical"]["target_polarity"] == "ADVERSE_FAILURE"

    manifest = json.loads((out_dir / "semantic_metrics_manifest.json").read_text(encoding="utf-8"))
    ceg = json.loads((out_dir / "canonical_evidence_graph.json").read_text(encoding="utf-8"))
    payload = _extract_dashboard_payload(out_dir / "bespoke_executive_dashboard.html")

    assert manifest["target_outcome"]["column_name"] == sc["canonical"]["target_col"]
    assert manifest["target_outcome"]["target_polarity"] == sc["canonical"]["target_polarity"]
    assert ceg["dataset_scope"]["target_polarity"] == sc["canonical"]["target_polarity"]
    assert payload["meta"]["target_polarity"] == sc["canonical"]["target_polarity"]

    qa = ConversationalBusinessQAEngine(out_dir)
    assert qa.canonical.get("_from_semantic_contract") is True
    assert qa.target_col == sc["canonical"]["target_col"]

    audit = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"))
    assert audit["hallucination_rate_percent"] == 0.0
    assert audit["physics_invariant_violations"] == []

    # Mutate semantic_contract.json target_col -> Guard MUST detect drift!
    sc_bad = dict(sc)
    sc_bad["canonical"] = dict(sc["canonical"], target_col="nonexistent_tampered_target")
    sc_path.write_text(json.dumps(sc_bad), encoding="utf-8")
    tamper_audit = run_anti_hallucination_audit(str(out_dir), str(out_dir / "execution_blueprint.json"))
    assert any("Semantic Contract Drift" in v for v in tamper_audit["physics_invariant_violations"])


def test_step1_end_to_end_single_contract_parity_unresolved_and_positive_mu(tmp_path: Path):
    # Case A: UNRESOLVED ambiguous binary target
    raw_u = tmp_path / "raw_unres"
    out_u = tmp_path / "out_unres"
    cache_u = tmp_path / "cache_unres"
    raw_u.mkdir(); out_u.mkdir(); cache_u.mkdir()

    _make_unresolved_df(80).to_csv(raw_u / "signals.csv", index=False)
    ok_u = run_master_pipeline(
        data_dir=str(raw_u),
        output_dir=str(out_u),
        cache_dir=str(cache_u),
        mode="dag",
    )
    assert ok_u is True
    sc_u = json.loads((out_u / SEMANTIC_CONTRACT_FILENAME).read_text(encoding="utf-8"))
    assert sc_u["canonical"]["target_polarity"] == "UNRESOLVED"

    # Also verify business_action_exporter consumes contract cleanly on enriched parquet
    df_u = pd.read_parquet(out_u / "bi_ready_fact.parquet")
    bp_u = json.loads((out_u / "execution_blueprint.json").read_text(encoding="utf-8"))
    wl_u = generate_actionable_priority_worklist(df_u, out_u, blueprint=bp_u)
    assert len(pd.read_csv(wl_u)) == 0
    ps_u = generate_plain_business_summary(df_u, out_u, blueprint=bp_u)
    assert "UNRESOLVED" in ps_u.read_text(encoding="utf-8")

    # Case B: POSITIVE_CONVERSION with unverified currency (`MU`, zero `$`)
    raw_p = tmp_path / "raw_pos"
    out_p = tmp_path / "out_pos"
    cache_p = tmp_path / "cache_pos"
    raw_p.mkdir(); out_p.mkdir(); cache_p.mkdir()

    _make_positive_unverified_currency_df(80).to_csv(raw_p / "campaign.csv", index=False)
    ok_p = run_master_pipeline(
        data_dir=str(raw_p),
        output_dir=str(out_p),
        cache_dir=str(cache_p),
        mode="dag",
    )
    assert ok_p is True
    sc_p = json.loads((out_p / SEMANTIC_CONTRACT_FILENAME).read_text(encoding="utf-8"))
    assert sc_p["canonical"]["target_col"] == "Response"
    assert sc_p["canonical"]["target_polarity"] == "POSITIVE_CONVERSION"
    assert sc_p["financial_semantic_ledger"]["currency_verified"] is False
    assert sc_p["financial_semantic_ledger"]["currency_unit"] == "MU"

    qa_p = ConversationalBusinessQAEngine(out_p)
    assert qa_p.canonical.get("_from_semantic_contract") is True
    assert qa_p.target_col == "Response"
