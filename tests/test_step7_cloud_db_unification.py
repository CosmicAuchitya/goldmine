"""
Step 7 Regression & Parity Gate — Cloud DB Unification via DatabaseAdapter:
1. AST gate: ZERO files in `autonomous_engine/` outside `db_adapter.py` import `sqlite3`.
2. `RunManager`: SQLite WAL + FK-enforced telemetry before finalize + UPSERT idempotency +
   legacy schema auto-upgrade + PostgreSQL 16 dialect parity with dict rows.
3. `PacedGeminiClient`: SQLite WAL + PostgreSQL 16 dict-row access (`cnt`/`oldest` without
   tuple-unpacking dict keys) + saturation `oldest` calculation without `TypeError`.
4. `cloud_preflight_verifier`: All 9 DB modules audited (`>= 90` queries, 0 violations) and
   unified DDL includes `pipeline_runs`, `stage_telemetry`, and `api_calls`.
"""

from __future__ import annotations

import ast
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

import pytest

from autonomous_engine.cloud_preflight_verifier import (
    audit_postgres_sql_dialect_parity,
    verify_postgres_unified_ddl,
)
from autonomous_engine.db_adapter import generate_postgres_unified_schema_sql
from autonomous_engine.rate_limiter import PacedGeminiClient
from autonomous_engine.run_manager import RunManager
from scripts.migrate_sqlite_to_postgres import SQLITE_TABLE_SOURCES

ENGINE_DIR = Path(__file__).resolve().parents[1] / "autonomous_engine"


class _FakeDictPGCursor:
    """Translates Postgres `%s` back to `?`, rejects SQLite-only traps, and returns dict rows."""

    _FORBIDDEN_SQLITE_TRAPS = (
        "autoincrement",
        "insert or replace",
        "insert or ignore",
        "sqlite_master",
        "pragma ",
    )

    def __init__(self, sqlite_conn: sqlite3.Connection, executed_sql: List[str]):
        self._cur = sqlite_conn.cursor()
        self._executed_sql = executed_sql

    @property
    def rowcount(self) -> int:
        return int(self._cur.rowcount or 0)

    @property
    def description(self):
        return self._cur.description

    def execute(self, pg_sql: str, params=None):
        low = pg_sql.lower()
        for trap in self._FORBIDDEN_SQLITE_TRAPS:
            assert trap not in low, f"Forbidden SQLite dialect leak sent to Postgres cursor: {trap} -> {pg_sql}"
        self._executed_sql.append(pg_sql)
        sql = pg_sql.replace("%s", "?").replace("%%", "%")
        if params is not None:
            self._cur.execute(sql, params)
        else:
            self._cur.execute(sql)
        return self

    def fetchone(self):
        row = self._cur.fetchone()
        if row is None:
            return None
        return dict(row)

    def fetchall(self):
        return [dict(r) for r in self._cur.fetchall()]


class _FakeDictPGConnection:
    def __init__(self, backing_db: Path, executed_sql: List[str]):
        self._conn = sqlite3.connect(str(backing_db), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys=ON;")
        self._executed_sql = executed_sql

    def cursor(self):
        return _FakeDictPGCursor(self._conn, self._executed_sql)

    def commit(self):
        self._conn.commit()

    def rollback(self):
        self._conn.rollback()

    def close(self):
        self._conn.close()


def test_zero_raw_sqlite3_imports_outside_db_adapter():
    sqlite_importers: List[str] = []
    for py_file in sorted(ENGINE_DIR.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        imports_sqlite = False
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(alias.name == "sqlite3" for alias in node.names):
                imports_sqlite = True
            elif isinstance(node, ast.ImportFrom) and node.module == "sqlite3":
                imports_sqlite = True
        if imports_sqlite:
            sqlite_importers.append(py_file.relative_to(ENGINE_DIR).as_posix())

    assert sqlite_importers == ["db_adapter.py"], f"Raw sqlite3 imports outside db_adapter.py: {sqlite_importers}"


def test_run_manager_sqlite_and_postgres_dialect_parity(tmp_path: Path):
    # 1. Local SQLite WAL: FK integrity + telemetry before finalize + UPSERT idempotency
    runs_dir = tmp_path / "runs_sqlite"
    mgr = RunManager(dataset_name="RetailPOS", base_runs_dir=str(runs_dir), database_url="")
    assert mgr.db.is_postgres is False
    assert mgr.db_path.exists()

    mgr.log_stage_telemetry(1, "Topology Profiler", 0.35, "SUCCESS", {"tables": 3})
    mgr.log_stage_telemetry(2, "Blueprint Architect", 0.55, "SUCCESS", {"fact": "orders"})
    m1 = mgr.finalize_run(status="RUNNING_CHECK", initial_rows=500, final_fact_rows=500)
    m2 = mgr.finalize_run(status="COMPLETED", initial_rows=500, final_fact_rows=500, assertion_status="PASSED")

    assert (mgr.run_dir / "run_manifest.json").exists()
    manifest_disk = json.loads((mgr.run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    assert manifest_disk["status"] == "COMPLETED"
    assert m1["run_id"] == m2["run_id"] == mgr.run_id

    with mgr.db.connect() as conn:
        pr_rows = conn.execute("SELECT * FROM pipeline_runs WHERE run_id = ?", (mgr.run_id,)).fetchall()
        tel_rows = conn.execute("SELECT * FROM stage_telemetry WHERE run_id = ?", (mgr.run_id,)).fetchall()
        assert len(pr_rows) == 1
        assert pr_rows[0]["status"] == "COMPLETED"
        assert len(tel_rows) == 2
        assert all(r["event_id"] for r in tel_rows)

    # 2. Legacy SQLite upgrade: real pre-Step-7 schema with INTEGER AUTOINCREMENT id & no event_id
    legacy_dir = tmp_path / "runs_legacy"
    legacy_dir.mkdir(parents=True, exist_ok=True)
    legacy_db = legacy_dir / "execution_catalog.db"
    raw_conn = sqlite3.connect(str(legacy_db))
    raw_conn.execute(
        """
        CREATE TABLE pipeline_runs (
            run_id TEXT PRIMARY KEY,
            dataset_name TEXT,
            start_timestamp TEXT,
            end_timestamp TEXT,
            total_duration_sec REAL,
            status TEXT,
            initial_rows INTEGER,
            final_fact_rows INTEGER,
            cartesian_drift INTEGER,
            duplicate_ids INTEGER,
            assertion_status TEXT,
            domain_invariants_status TEXT,
            run_directory TEXT
        );
        """
    )
    raw_conn.execute(
        """
        CREATE TABLE stage_telemetry (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id TEXT,
            stage_number INTEGER,
            stage_name TEXT,
            duration_sec REAL,
            status TEXT,
            details TEXT,
            FOREIGN KEY(run_id) REFERENCES pipeline_runs(run_id)
        );
        """
    )
    raw_conn.execute(
        "INSERT INTO pipeline_runs (run_id, dataset_name, status) VALUES ('run_old_1', 'OldDS', 'COMPLETED');"
    )
    raw_conn.execute(
        "INSERT INTO stage_telemetry (run_id, stage_number, stage_name, duration_sec, status, details) "
        "VALUES ('run_old_1', 1, 'LegacyStage', 0.1, 'SUCCESS', '{}');"
    )
    raw_conn.commit()
    raw_conn.close()

    upgraded_mgr = RunManager(dataset_name="UpgradedDS", base_runs_dir=str(legacy_dir), database_url="")
    upgraded_mgr.log_stage_telemetry(1, "NewStage", 0.2, "SUCCESS", {"upgraded": True})
    with upgraded_mgr.db.connect() as conn:
        old_ev = conn.execute("SELECT event_id FROM stage_telemetry WHERE run_id = 'run_old_1'").fetchone()["event_id"]
        new_ev = conn.execute("SELECT event_id FROM stage_telemetry WHERE run_id = ?", (upgraded_mgr.run_id,)).fetchone()["event_id"]
        assert old_ev == "run_old_1_legacy_1"
        assert new_ev.startswith(upgraded_mgr.run_id)

    # 3. PostgreSQL 16 dialect parity with dict rows & FK enforcement
    executed_sql: List[str] = []
    pg_backing = tmp_path / "pg_run_manager.sqlite"
    pg_mgr = RunManager(
        dataset_name="CloudPG",
        base_runs_dir=str(tmp_path / "runs_pg"),
        database_url="postgresql://dx:secret@pg.internal:5432/dataxray",
        pg_connect_fn=lambda _url: _FakeDictPGConnection(pg_backing, executed_sql),
    )
    assert pg_mgr.db.is_postgres is True
    pg_mgr.log_stage_telemetry(1, "Topology", 0.4, "SUCCESS", {"backend": "pg"})
    pg_mgr.finalize_run(status="COMPLETED", initial_rows=1200, final_fact_rows=1200)

    assert len(executed_sql) >= 5
    with pg_mgr.db.connect() as conn:
        pr = conn.execute("SELECT * FROM pipeline_runs WHERE run_id = ?", (pg_mgr.run_id,)).fetchone()
        tel = conn.execute("SELECT * FROM stage_telemetry WHERE run_id = ?", (pg_mgr.run_id,)).fetchall()
        assert pr is not None and pr["status"] == "COMPLETED"
        assert len(tel) == 1 and json.loads(tel[0]["details"])["backend"] == "pg"


def test_rate_limiter_db_adapter_sqlite_and_postgres_dict_rows(tmp_path: Path):
    # 1. SQLite WAL mode
    rl_sqlite_db = tmp_path / "rl_sqlite" / "api_rate_limit.db"
    pacer_sq = PacedGeminiClient(
        api_key="dummy_step7_key_1",
        max_calls_per_minute=4,
        quiet=True,
        db_path=rl_sqlite_db,
        database_url="",
    )
    assert rl_sqlite_db.exists()
    assert pacer_sq.get_pool_status()["db_backend"] == "sqlite_wal"
    idx0 = pacer_sq._wait_for_slot()
    idx1 = pacer_sq._wait_for_slot()
    assert idx0 == 0 and idx1 == 0
    assert pacer_sq.total_calls_made == 2
    with pacer_sq.db.connect() as conn:
        cnt = conn.execute("SELECT COUNT(*) AS cnt FROM api_calls WHERE key_id = ?", ("key_0",)).fetchone()["cnt"]
        assert cnt == 2

    # 2. PostgreSQL 16 dialect + dict-row handling + saturation check (no tuple-unpacking bug!)
    executed_sql: List[str] = []
    pg_backing = tmp_path / "pg_rate_limit.sqlite"
    pacer_pg = PacedGeminiClient(
        api_key="dummy_step7_key_pg",
        max_calls_per_minute=2,
        quiet=True,
        db_path=tmp_path / "unused_pg_rl.db",
        database_url="postgresql://dx:secret@pg.internal:5432/dataxray",
        pg_connect_fn=lambda _url: _FakeDictPGConnection(pg_backing, executed_sql),
    )
    assert pacer_pg.db.is_postgres is True
    assert pacer_pg.get_pool_status()["db_backend"] == "postgresql"

    assert pacer_pg._wait_for_slot() == 0
    assert pacer_pg._wait_for_slot() == 0
    assert pacer_pg.total_calls_made == 2

    with pacer_pg.db.connect() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt, MIN(call_time) AS oldest FROM api_calls WHERE key_id = ?", ("key_0",)).fetchone()
        assert row["cnt"] == 2 and row["oldest"] is not None

    # Window is now full (2/2): bounded queue wait must inspect row["oldest"] (float) and raise TimeoutError cleanly
    pacer_pg.max_queue_wait_seconds = 0.25
    with pytest.raises(TimeoutError):
        pacer_pg._wait_for_slot()
    # Crucially, no PRAGMA dropped api_calls and no silent fallback incremented total_calls_made past 2
    assert pacer_pg.total_calls_made == 2


def test_cloud_preflight_verifier_audits_all_9_db_modules_and_unified_ddl():
    dialect_audit = audit_postgres_sql_dialect_parity()
    assert dialect_audit["passed"] is True, dialect_audit
    assert dialect_audit["violations"] == []
    assert dialect_audit["total_queries_audited"] >= 90

    ddl_audit = verify_postgres_unified_ddl()
    assert ddl_audit["passed"] is True, ddl_audit
    assert ddl_audit["missing_tables"] == []

    ddl_sql = generate_postgres_unified_schema_sql()
    for tbl in ("pipeline_runs", "stage_telemetry", "api_calls"):
        assert f"CREATE TABLE IF NOT EXISTS {tbl}" in ddl_sql

    migrated_tables = {tbl for _, tbl in SQLITE_TABLE_SOURCES}
    assert {"pipeline_runs", "stage_telemetry"}.issubset(migrated_tables)
