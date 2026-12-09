"""
================================================================================
STEP 10 REGRESSION SUITE: PACKAGE HYGIENE (K-11) & PIKABO AST AUTO-SYNC (K-10)
================================================================================
Verifies:
1. Benchmark & harvester scripts live cleanly under `benchmarks/` and unit suite
   lives under `tests/test_engine_statistics.py`, while `autonomous_engine/` keeps
   `safe_extract_zip` directly in `common_utils.py` and thin backward-compat shims.
2. `pikabo/sync_pikabo.py` discovers the full AST-derived topological graph of
   70+ core modules with zero cycles, including V9-V15.1 and Steps 1-9 modules.
3. `pikabo/pikabo.py` parses cleanly via `ast.parse` and passes `--test` (7/7)
   when copied outside the workspace with `PYTHONPATH=""`.
4. Only `autonomous_engine/db_adapter.py` imports `sqlite3` across the entire
   `autonomous_engine/` package.
"""

import ast
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def _load_sync_pikabo():
    sp = WORKSPACE_ROOT / "pikabo" / "sync_pikabo.py"
    spec = importlib.util.spec_from_file_location("sync_pikabo_step10", str(sp))
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_k11_benchmark_and_test_scripts_relocated_with_thin_shims():
    expected_benchmarks = [
        "kaggle_harvester.py",
        "ten_year_blind_audit.py",
        "realtime_business_certification.py",
        "accuracy_benchmark_grader.py",
    ]
    for fn in expected_benchmarks:
        assert (WORKSPACE_ROOT / "benchmarks" / fn).exists(), f"Missing relocated benchmarks/{fn}"
    assert (WORKSPACE_ROOT / "benchmarks" / "__init__.py").exists()
    assert (WORKSPACE_ROOT / "tests" / "test_engine_statistics.py").exists()

    # All 5 legacy shims in autonomous_engine/ must be thin (<40 lines)
    for shim_name in expected_benchmarks + ["test_engine_statistics.py"]:
        shim_path = WORKSPACE_ROOT / "autonomous_engine" / shim_name
        line_count = len(shim_path.read_text(encoding="utf-8").splitlines())
        assert line_count < 40, f"Shim autonomous_engine/{shim_name} too large: {line_count} lines"

    # Production ZIP guard lives in common_utils and jobs_router binds directly to it
    common_src = (WORKSPACE_ROOT / "autonomous_engine" / "common_utils.py").read_text(encoding="utf-8")
    assert "def safe_extract_zip(" in common_src
    jobs_src = (WORKSPACE_ROOT / "autonomous_engine" / "routers" / "jobs_router.py").read_text(encoding="utf-8")
    assert 'import_engine_module("common_utils").safe_extract_zip' in jobs_src

    # Backward-compatible shim imports resolve identically
    from autonomous_engine import (
        accuracy_benchmark_grader,
        common_utils,
        kaggle_harvester,
        realtime_business_certification,
        ten_year_blind_audit,
        test_engine_statistics,
    )

    assert kaggle_harvester.safe_extract_zip is common_utils.safe_extract_zip
    assert callable(ten_year_blind_audit.run_ten_year_blind_audit)
    assert callable(realtime_business_certification.run_realtime_business_certification)
    assert callable(accuracy_benchmark_grader.run_full_accuracy_benchmark)
    assert hasattr(test_engine_statistics, "TestEngineStatisticsAndGuards")


def test_k10_pikabo_ast_auto_sync_covers_all_core_modules_zero_cycles():
    sync_mod = _load_sync_pikabo()
    ordered_mods = sync_mod.discover_core_modules_ast()
    assert len(ordered_mods) >= 70, f"Expected >=70 AST-discovered core modules, got {len(ordered_mods)}"

    required_modules = [
        "column_semantic_profiler",
        "financial_semantic_ledger",
        "feature_governance",
        "semantic_contract",
        "canonical_evidence_graph",
        "omni_leak_scanner",
        "ranked_leak_synthesizer",
        "universal_200_questions_engine",
        "profit_loss_human_mind",
        "universal_business_strategist",
        "mastermind_cognitive_brain",
        "decision_prediction_engine",
        "boardroom_decision_judge",
        "db_adapter",
        "accounting_cleaners",
        "stage7_html_renderer",
        "guard_checks_physics",
        "guard_checks_semantic_bi",
        "guard_checks_cognitive_closure",
        "master_orchestrator",
    ]
    for mod in required_modules:
        assert mod in ordered_mods, f"Core module '{mod}' missing from AST-discovered pikabo graph!"

    pikabo_src = (WORKSPACE_ROOT / "pikabo" / "pikabo.py").read_text(encoding="utf-8")
    for mod in required_modules:
        assert f"# SOURCE FILE: autonomous_engine/{mod}.py" in pikabo_src, (
            f"Compiled pikabo/pikabo.py is missing section for autonomous_engine/{mod}.py"
        )
    assert "# SOURCE FILE: tests/test_engine_statistics.py" in pikabo_src


def test_k10_pikabo_monolith_ast_valid_and_standalone_cli_test_passes(tmp_path: Path):
    pikabo_path = WORKSPACE_ROOT / "pikabo" / "pikabo.py"
    pikabo_src = pikabo_path.read_text(encoding="utf-8")
    ast.parse(pikabo_src, filename=str(pikabo_path))

    iso_path = tmp_path / "pikabo_standalone.py"
    shutil.copy2(pikabo_path, iso_path)
    env = dict(os.environ)
    env["PYTHONPATH"] = ""
    proc = subprocess.run(
        [sys.executable, str(iso_path), "--test"],
        cwd=str(tmp_path),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
    )
    assert proc.returncode == 0, f"Standalone pikabo --test failed:\n{proc.stdout}\n{proc.stderr}"
    assert "100% ALL STATISTICAL AND INVARIANT TESTS PASSED!" in proc.stdout


def test_sqlite3_isolation_preserved_after_step10():
    eng_dir = WORKSPACE_ROOT / "autonomous_engine"
    sqlite_importers = []
    for py_file in sorted(eng_dir.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(a.name == "sqlite3" for a in node.names):
                sqlite_importers.append(py_file.relative_to(eng_dir).as_posix())
            elif isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
                sqlite_importers.append(py_file.relative_to(eng_dir).as_posix())
    assert sqlite_importers == ["db_adapter.py"], f"Unexpected sqlite3 importers: {sqlite_importers}"
