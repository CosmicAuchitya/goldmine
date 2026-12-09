"""
Step 6 Refactoring Regression Suite — Standalone Utilities, Content-Hash Caching,
Atomic Windows I/O, Boolean-Safe JSON Guard, Normalized Certification Status, and
Structured Rotating Pipeline Audit Logging (K-03 Closure).

Verifies:
1. `safe_math_and_json_guard.clean_for_json` preserves Python/NumPy booleans strictly
   before integers (`True`/`False` never become `1`/`0`), `atomic_write_json` exists and
   is shared by `cashflow_udhaar_engine`, `proactive_anomaly_radar`,
   `voice_brief_synthesizer`, and `semantic_contract`, and atomic staging files never leak.
2. `content_hash_cache.get_isolated_cache_path` isolates same-named Excel workbooks
   (`proj_a/sales.xlsx` vs `proj_b/sales.xlsx`) inside a shared `cache_dir` and preserves
   null cells verbatim (never coercing `None` to literal `'nan'`).
3. `anti_hallucination_guard.run_anti_hallucination_audit` + `master_orchestrator` emit
   normalized `layer1_status`, `layer2_status`, and `certification_status` (`FULLY_VERIFIED`,
   `NEEDS_HUMAN_CONFIRMATION`, `STILL_INCORRECT`) via `certification_status.py`.
4. `master_orchestrator` emits structured rotating audit entries to `logger.DEFAULT_LOG_FILE`
   without duplicating console stdout lines.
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

from autonomous_engine import cashflow_udhaar_engine
from autonomous_engine import logger as pipeline_logger
from autonomous_engine import proactive_anomaly_radar
from autonomous_engine import safe_math_and_json_guard as smjg
from autonomous_engine import voice_brief_synthesizer
from autonomous_engine.anti_hallucination_guard import run_anti_hallucination_audit
from autonomous_engine.master_orchestrator import run_master_pipeline
from autonomous_engine.templated_dag_runner import load_entity_dataframe


def test_safe_math_and_json_guard_preserves_booleans_and_atomic_write_json(tmp_path: Path):
    payload = {
        "flag_t": True,
        "flag_f": False,
        "np_b": np.bool_(True),
        "n": np.int64(7),
        "bad": float("inf"),
        "nested": [{"ok": np.bool_(False), "nan_val": float("nan")}],
    }

    cleaned = smjg.clean_for_json(payload)
    assert cleaned["flag_t"] is True and type(cleaned["flag_t"]) is bool
    assert cleaned["flag_f"] is False and type(cleaned["flag_f"]) is bool
    assert cleaned["np_b"] is True and type(cleaned["np_b"]) is bool
    assert cleaned["n"] == 7 and type(cleaned["n"]) is int
    assert cleaned["bad"] is None
    assert cleaned["nested"][0]["ok"] is False and type(cleaned["nested"][0]["ok"]) is bool
    assert cleaned["nested"][0]["nan_val"] is None

    p1 = tmp_path / "atomic_test.json"
    p2 = tmp_path / "safe_dump_test.json"
    smjg.atomic_write_json(p1, payload)
    smjg.safe_dump_json(payload, p2)

    for p in (p1, p2):
        loaded = json.loads(p.read_text(encoding="utf-8"))
        assert loaded["flag_t"] is True
        assert loaded["flag_f"] is False
        assert loaded["np_b"] is True
        assert loaded["n"] == 7
        assert loaded["bad"] is None

    # No lingering temporary staging files
    assert list(tmp_path.glob("*_tmp_*")) == []

    # Previously broken sibling imports must all resolve to the real atomic_write_json
    assert cashflow_udhaar_engine.atomic_write_json is smjg.atomic_write_json
    assert proactive_anomaly_radar.atomic_write_json is smjg.atomic_write_json
    assert voice_brief_synthesizer.atomic_write_json is smjg.atomic_write_json


def test_content_hash_cache_isolates_same_named_excels_and_preserves_nulls(tmp_path: Path):
    proj_a = tmp_path / "proj_a"
    proj_b = tmp_path / "proj_b"
    cache_dir = tmp_path / "shared_cache"
    proj_a.mkdir()
    proj_b.mkdir()
    cache_dir.mkdir()

    xlsx_a = proj_a / "sales.xlsx"
    xlsx_b = proj_b / "sales.xlsx"

    pd.DataFrame({
        "order_id": ["A-1", "A-2"],
        "amount": [100, 100],
        "notes": ["ok", None],
    }).to_excel(xlsx_a, index=False)

    pd.DataFrame({
        "order_id": ["B-1", "B-2"],
        "amount": [999, 999],
        "notes": ["x", "y"],
    }).to_excel(xlsx_b, index=False)

    df_a_miss = load_entity_dataframe(xlsx_a, cache_path=cache_dir)
    df_a_hit = load_entity_dataframe(xlsx_a, cache_path=cache_dir)
    df_b = load_entity_dataframe(xlsx_b, cache_path=cache_dir)

    cached_files = list(cache_dir.glob("sales_*.parquet"))
    assert len(cached_files) == 2, f"Expected 2 hash-isolated cache files, found: {cached_files}"

    assert df_a_miss["amount"].tolist() == [100, 100]
    assert df_a_hit["amount"].tolist() == [100, 100]
    assert df_b["amount"].tolist() == [999, 999]
    assert pd.isna(df_a_miss.loc[1, "notes"])
    assert pd.isna(df_a_hit.loc[1, "notes"])


def test_anti_hallucination_guard_emits_normalized_certification_status(tmp_path: Path):
    # 1. Clean resolved run -> FULLY_VERIFIED
    raw_ok = tmp_path / "raw_ok"
    out_ok = tmp_path / "out_ok"
    cache_ok = tmp_path / "cache_ok"
    raw_ok.mkdir()
    out_ok.mkdir()
    cache_ok.mkdir()

    pd.DataFrame({
        "account_id": [f"ACC-{i:03d}" for i in range(60)],
        "region": ["North", "South", "East", "West"] * 15,
        "order_value_usd": [100.0 + (i * 5.0) for i in range(60)],
        "churn_events": [1 if (i % 3 == 0 and i < 30) else 0 for i in range(60)],
    }).to_csv(raw_ok / "accounts.csv", index=False)

    ok_clean = run_master_pipeline(
        data_dir=str(raw_ok),
        output_dir=str(out_ok),
        cache_dir=str(cache_ok),
        mode="dag",
        region_profile="US",
    )
    assert ok_clean is True

    audit_clean = run_anti_hallucination_audit(
        str(out_ok),
        str(out_ok / "execution_blueprint.json"),
        require_complete_evidence=True,
    )
    assert audit_clean["layer1_status"] == "PASS"
    assert audit_clean["layer2_status"] == "PASS"
    assert audit_clean["certification_status"] == "FULLY_VERIFIED"

    sh_clean = json.loads((out_ok / "self_healing_report.json").read_text(encoding="utf-8"))
    assert sh_clean["certification_audit"]["certification_status"] == "FULLY_VERIFIED"

    # 2. UNRESOLVED polarity run -> NEEDS_HUMAN_CONFIRMATION (never conflated with FULLY_VERIFIED)
    raw_unres = tmp_path / "raw_unres"
    out_unres = tmp_path / "out_unres"
    cache_unres = tmp_path / "cache_unres"
    raw_unres.mkdir()
    out_unres.mkdir()
    cache_unres.mkdir()

    pd.DataFrame({
        "record_id": [f"REC-{i:03d}" for i in range(60)],
        "region": ["North", "South", "East", "West"] * 15,
        "metric_val": [50.0 + i for i in range(60)],
        "flag_z": [1 if i % 4 == 0 else 0 for i in range(60)],
    }).to_csv(raw_unres / "signals.csv", index=False)

    ok_unres = run_master_pipeline(
        data_dir=str(raw_unres),
        output_dir=str(out_unres),
        cache_dir=str(cache_unres),
        mode="dag",
    )
    assert ok_unres is True

    audit_unres = run_anti_hallucination_audit(
        str(out_unres),
        str(out_unres / "execution_blueprint.json"),
        require_complete_evidence=True,
    )
    assert audit_unres["layer1_status"] == "PASS"
    assert audit_unres["layer2_status"] == "NEEDS_HUMAN_CONFIRMATION"
    assert audit_unres["certification_status"] == "NEEDS_HUMAN_CONFIRMATION"
    assert audit_unres["certification_status"] != "FULLY_VERIFIED"

    # 3. Missing parquet dir -> FAIL / STILL_INCORRECT
    empty_dir = tmp_path / "empty_dir"
    empty_dir.mkdir()
    audit_empty = run_anti_hallucination_audit(str(empty_dir))
    assert audit_empty["layer1_status"] == "FAIL"
    assert audit_empty["certification_status"] == "STILL_INCORRECT"


def test_master_orchestrator_emits_structured_pipeline_log_without_stdout_duplication(
    tmp_path: Path, monkeypatch, capsys
):
    log_path = tmp_path / "test_pipeline.log"
    monkeypatch.setattr(pipeline_logger, "DEFAULT_LOG_FILE", log_path)
    pipeline_logger._INITIALIZED_LOGGERS.clear()

    raw_dir = tmp_path / "raw_log"
    out_dir = tmp_path / "out_log"
    cache_dir = tmp_path / "cache_log"
    raw_dir.mkdir()
    out_dir.mkdir()
    cache_dir.mkdir()

    pd.DataFrame({
        "ticket_id": [f"TK-{i:03d}" for i in range(50)],
        "channel": ["Email", "Chat", "Phone", "Web", "Email"] * 10,
        "sla_breach": [1 if i % 4 == 0 else 0 for i in range(50)],
    }).to_csv(raw_dir / "support.csv", index=False)

    ok = run_master_pipeline(
        data_dir=str(raw_dir),
        output_dir=str(out_dir),
        cache_dir=str(cache_dir),
        mode="dag",
    )
    assert ok is True

    captured = capsys.readouterr().out
    assert captured.count("[STEP 1/7]") == 1

    # Flush file handlers cleanly before inspection on Windows
    log_obj = pipeline_logger.get_pipeline_logger("master_orchestrator", console=False)
    for h in list(log_obj.handlers):
        h.flush()

    log_text = log_path.read_text(encoding="utf-8")
    assert "[INFO   ] [master_orchestrator ]" in log_text
    assert "Run started:" in log_text
    assert "Stage 4.5 Semantic Contract locked:" in log_text
    assert "Stage 5 completed" in log_text
    assert "Anti-Hallucination Guard result:" in log_text
    assert "Run finalized:" in log_text
