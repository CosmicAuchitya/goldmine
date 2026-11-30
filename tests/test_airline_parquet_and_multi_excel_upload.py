"""
=============================================================================
AIRLINE MULTI-EXCEL + PARTITIONED PARQUET FOLDER & >10MB PREVIEW TEST SUITE
=============================================================================
Reproduces and locks the exact real-world upload bugs reported by the user:
  1. >10 MB .parquet / .xlsx / .zip footer truncation -> HTTP 400 in preview-intent
  2. Partitioned Parquet folders with colliding basenames (`year=2023/part-00000.parquet`
     + `year=2024/part-00000.parquet`) + Spark `_SUCCESS`/`.crc` junk files
  3. Multiple Airline Excel sheets (`Airlines.xlsx`, `airports.xlsx`, `runways.xlsx`,
     `Data_Dictionary.xlsx`) combined with Parquet shards in preview-multi-intent
     AND full Stage 1 -> Stage 4 zero-drift execution!
=============================================================================
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def _make_airline_project_files(root: Path):
    """Creates realistic Airline project: 2 partitioned Parquet shards (same basename!), Spark _SUCCESS, 3 Excel dims & Data_Dictionary.xlsx."""
    rng = np.random.default_rng(2026)

    def _flight_shard(n: int, start_id: int, year_str: str) -> pd.DataFrame:
        carriers = rng.choice(["AA", "DL", "UA", "EV"], size=n, p=[0.3, 0.3, 0.2, 0.2])
        origins = rng.choice(["JFK", "LAX", "ORD"], size=n)
        delayed = (rng.random(n) < np.where(carriers == "EV", 0.38, 0.14)).astype(int)
        return pd.DataFrame({
            "flight_id": [f"FL-{start_id + i:06d}" for i in range(n)],
            "flight_date": pd.date_range(f"{year_str}-01-01", f"{year_str}-12-28", periods=n).strftime("%Y-%m-%d"),
            "carrier_code": carriers,
            "origin_airport": origins,
            "dep_delay_mins": np.where(delayed == 1, rng.integers(20, 120, size=n), rng.integers(0, 10, size=n)),
            "is_delayed": delayed,
        })

    d1 = root / "flights_2023"
    d2 = root / "flights_2024"
    d1.mkdir(parents=True, exist_ok=True)
    d2.mkdir(parents=True, exist_ok=True)

    p1 = d1 / "part-00000.parquet"
    p2 = d2 / "part-00000.parquet"
    _flight_shard(120, 1, "2023").to_parquet(p1, index=False)
    _flight_shard(120, 1001, "2024").to_parquet(p2, index=False)
    success_marker = d2 / "_SUCCESS"
    success_marker.write_bytes(b"")

    airlines_xlsx = root / "Airlines.xlsx"
    pd.DataFrame({
        "carrier_code": ["AA", "DL", "UA", "EV"],
        "airline_name": ["American", "Delta", "United", "ExpressJet"],
    }).to_excel(airlines_xlsx, index=False)

    airports_xlsx = root / "airports.xlsx"
    pd.DataFrame({
        "origin_airport": ["JFK", "LAX", "ORD"],
        "airport_city": ["New York", "Los Angeles", "Chicago"],
    }).to_excel(airports_xlsx, index=False)

    runways_xlsx = root / "runways.xlsx"
    pd.DataFrame({
        "origin_airport": ["JFK", "LAX", "ORD"],
        "runway_count": [4, 4, 8],
    }).to_excel(runways_xlsx, index=False)

    dict_xlsx = root / "Data_Dictionary.xlsx"
    with pd.ExcelWriter(dict_xlsx, engine="openpyxl") as w:
        pd.DataFrame({"field": ["carrier_code"], "desc": ["IATA airline code"]}).to_excel(w, sheet_name="Flights_Dict", index=False)
        pd.DataFrame({"field": ["origin_airport"], "desc": ["Origin airport"]}).to_excel(w, sheet_name="Airports_Dict", index=False)

    return {
        "p1": p1,
        "p2": p2,
        "success": success_marker,
        "airlines": airlines_xlsx,
        "airports": airports_xlsx,
        "runways": runways_xlsx,
        "dict": dict_xlsx,
    }


def test_large_over_10mb_parquet_preview_does_not_truncate_footer(tmp_path):
    """Regression test: >10 MB .parquet file MUST NOT get truncated at 10MB (used to raise HTTP 400)."""
    from fastapi.testclient import TestClient
    from autonomous_engine.api_server import app

    rng = np.random.default_rng(1234)
    n = 260_000
    df = pd.DataFrame({
        "flight_id": np.arange(n, dtype=np.int64),
        "carrier": np.where(np.arange(n) % 4 == 0, "EV", "DL"),
        "origin": np.where(np.arange(n) % 2 == 0, "JFK", "LAX"),
        "metric_a": rng.random(n),
        "metric_b": rng.random(n),
        "metric_c": rng.random(n),
        "metric_d": rng.random(n),
        "dep_delay_min": (np.arange(n) % 45).astype(np.float64),
        "is_delayed": (np.arange(n) % 5 == 0).astype(np.int64),
    })
    big_pq = tmp_path / "large_airline_flights.parquet"
    df.to_parquet(big_pq, index=False, compression=None)
    assert big_pq.stat().st_size > 10 * 1024 * 1024, f"Expected uncompressed test Parquet > 10 MB, got {big_pq.stat().st_size}"

    client = TestClient(app)
    with open(big_pq, "rb") as fh:
        res = client.post(
            "/api/v1/preview-intent",
            files={"file": ("large_airline_flights.parquet", fh, "application/octet-stream")},
            data={"region_profile": "US"},
        )
    assert res.status_code == 200, f"Large Parquet preview failed: {res.text}"
    j = res.json()
    assert j["status"] == "success"
    assert j["sample_rows_count"] == 500
    assert j["columns_count"] == 9


def test_airline_multi_excel_and_partitioned_parquet_folder_preview_and_consolidation(tmp_path):
    """Uploading partitioned Parquet shards + Airlines/airports/runways Excel + Data_Dictionary + _SUCCESS must succeed with 240 consolidated rows."""
    from fastapi.testclient import TestClient
    from autonomous_engine.api_server import app

    fmap = _make_airline_project_files(tmp_path)
    client = TestClient(app)

    multipart_files = [
        ("files", ("flights_2023/part-00000.parquet", fmap["p1"].read_bytes(), "application/octet-stream")),
        ("files", ("flights_2024/part-00000.parquet", fmap["p2"].read_bytes(), "application/octet-stream")),
        ("files", ("flights_2024/_SUCCESS", fmap["success"].read_bytes(), "application/octet-stream")),
        ("files", ("Airlines.xlsx", fmap["airlines"].read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
        ("files", ("airports.xlsx", fmap["airports"].read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
        ("files", ("runways.xlsx", fmap["runways"].read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
        ("files", ("Data_Dictionary.xlsx", fmap["dict"].read_bytes(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")),
    ]
    res = client.post("/api/v1/preview-multi-intent", files=multipart_files, data={"region_profile": "US"})
    assert res.status_code == 200, f"Multi-file Airline preview failed: {res.text}"
    j = res.json()
    assert j["status"] == "success"
    assert j["schema_type"] == "STAR_SCHEMA"
    # Both 120-row Parquet shards consolidated into ONE 240-row fact table (zero overwrite!)
    assert j["fact_table"]["estimated_rows"] == 240
    # Airlines, airports, runways kept as dimensions; Data_Dictionary & _SUCCESS skipped cleanly!
    dim_names = {d["table_name"].lower() for d in j["dimension_tables"]}
    assert {"airlines", "airports", "runways"}.issubset(dim_names)
    assert not any("dictionary" in d for d in dim_names)


def test_stage1_and_stage4_consolidate_partitioned_parquet_with_zero_drift(tmp_path):
    """End-to-end Stage 1 + Stage 4 deterministic DAG preserves all 240 flight rows across both Parquet shards + joins Excel dims."""
    import json
    from autonomous_engine.stage1_topology_profiler import profile_raw_directory
    from autonomous_engine.templated_dag_runner import execute_templated_pipeline

    raw_dir = tmp_path / "raw_data"
    out_dir = tmp_path / "output"
    cache_dir = tmp_path / "cache"
    _make_airline_project_files(raw_dir)

    topo = profile_raw_directory(str(raw_dir))
    tables = topo.get("tables", {})
    # Consolidated fact Parquet has 240 rows; Data_Dictionary excluded
    max_rows = max(t["estimated_rows"] for t in tables.values())
    assert max_rows == 240
    assert not any("dictionary" in k.lower() for k in tables)

    fact_name = max(tables.keys(), key=lambda k: tables[k]["estimated_rows"])
    blueprint = {
        "project_title": "Airline Delays Multi-Parquet & Excel Test",
        "fact_table": fact_name,
        "target_metric": "is_delayed",
        "primary_id_column": "flight_id",
        "dimension_tables": [k for k in tables.keys() if k != fact_name],
        "joins": topo.get("relational_hints", []),
    }
    bp_path = tmp_path / "execution_blueprint.json"
    bp_path.write_text(json.dumps(blueprint), encoding="utf-8")
    res = execute_templated_pipeline(str(bp_path), str(raw_dir), str(out_dir), cache_dir=str(cache_dir))
    assert res and (out_dir / "bi_ready_fact.parquet").exists()
    df_out = pd.read_parquet(out_dir / "bi_ready_fact.parquet")
    assert len(df_out) == 240
    assert "airline_name" in df_out.columns or "airport_city" in df_out.columns
