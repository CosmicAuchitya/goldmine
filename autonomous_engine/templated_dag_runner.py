"""
=============================================================================
ENTERPRISE DETERMINISTIC RELATIONAL DAG RUNNER & SCAFFOLDING
=============================================================================
Solves Autopsy Flaw #1: Code-Gen Fragility & LLM Non-Determinism.
Guarantees:
1. Deterministic Scaffolding: Pre-compiled, rock-solid execution structure
   guaranteed to run without random LLM syntax or import hallucinations.
2. Hybrid Execution: Leverages DuckDB out-of-core streaming when available,
   with vectorized Pandas memory fallback.
3. Automated Key Harmonization: Strips whitespace, uppercases identifiers,
   and synthesizes grain surrogate keys.
4. Mathematical Cardinality Defense: Pre-aggregates 1:N dimensions to 1:1.
5. Strict Invariant & Assertion Gates built-in.
=============================================================================
"""

import os
import re
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List
import pandas as pd
import numpy as np

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

try:
    from .duckdb_engine import DuckDBRelationalEngine
except (ImportError, ModuleNotFoundError):
    try:
        from duckdb_engine import DuckDBRelationalEngine
    except (ImportError, ModuleNotFoundError):
        try:
            from autonomous_engine.duckdb_engine import DuckDBRelationalEngine
        except (ImportError, ModuleNotFoundError):
            try:
                DuckDBRelationalEngine = globals().get('DuckDBRelationalEngine', None)
            except Exception:
                DuckDBRelationalEngine = None

def load_entity_dataframe(file_path: Path, cache_path: Path = None) -> pd.DataFrame:
    """
    Robust multi-format entity loader:
    1. Fast-path: Pre-cached Parquet in cache_dir (sub-second load).
    2. Native Parquet (.parquet).
    3. Multi-encoding CSV (.csv) with fallback to latin-1.
    4. Binary Excel (.xlsx/.xls) using openpyxl with automatic Parquet caching.
    """
    stem = file_path.stem
    if cache_path:
        cache_candidates = [
            cache_path / f"{stem}.parquet",
            cache_path / f"{stem.lower()}.parquet",
            cache_path / f"{stem.replace(' ', '_').lower()}.parquet"
        ]
        for cand in cache_candidates:
            if cand.exists():
                try:
                    if file_path.exists() and file_path.stat().st_mtime > cand.stat().st_mtime:
                        continue  # Raw file is newer than cache, invalidate
                    df = pd.read_parquet(cand)
                    df.columns = [str(c).strip() for c in df.columns]
                    return df
                except Exception:
                    pass

    suffix = file_path.suffix.lower()
    if suffix == '.parquet':
        df = pd.read_parquet(file_path)
    elif suffix == '.pdf':
        try:
            from .tally_pdf_ingestion import extract_table_from_pdf
        except ImportError:
            from tally_pdf_ingestion import extract_table_from_pdf
        df = extract_table_from_pdf(file_path)
    elif suffix in ['.xlsx', '.xls']:
        try:
            try:
                from .robust_excel_scanner import detect_optimal_header_row
            except ImportError:
                from robust_excel_scanner import detect_optimal_header_row
            import openpyxl
            wb = openpyxl.load_workbook(file_path, read_only=True)
            sheet_names = wb.sheetnames
            skip_words = (
                'readme', 'cover', 'instruction', 'dictionary', 'metadata', 'notes',
                'summary_only', 'exec_summary', 'executive_summary', 'pivot', 'dashboard', 'overview', 'kpi', 'totals', 'rollup', 'chart'
            )
            best_sheet = sheet_names[0]
            best_score = -1
            for s in sheet_names:
                ws = wb[s]
                r_cnt = int(ws.max_row or 0)
                c_cnt = int(ws.max_column or 0)
                is_cover = any(w in s.lower() for w in skip_words)
                score = (r_cnt * max(c_cnt, 1)) if not is_cover else -1
                if score > best_score:
                    best_score = score
                    best_sheet = s
            if best_score <= 0:
                best_sheet = max(sheet_names, key=lambda s: int(wb[s].max_row or 0))
            wb.close()
            h_row = detect_optimal_header_row(file_path, sheet_name=best_sheet)
            df = pd.read_excel(file_path, sheet_name=best_sheet, header=h_row)
        except Exception:
            df = pd.read_excel(file_path)
            
        if cache_path:
            try:
                parquet_cache = cache_path / f"{stem}.parquet"
                df.to_parquet(parquet_cache, index=False)
            except Exception:
                pass
    else:
        # Workstream 4: DuckDB out-of-core CSV -> ZSTD Parquet fast-path for large CSVs (>=15 MB)
        _streamed_via_duckdb = False
        try:
            from .duckdb_streaming_engine import (
                LARGE_FILE_STREAM_THRESHOLD_BYTES,
                stream_csv_to_parquet_duckdb,
            )
        except ImportError:
            from duckdb_streaming_engine import (
                LARGE_FILE_STREAM_THRESHOLD_BYTES,
                stream_csv_to_parquet_duckdb,
            )
        if suffix in ('.csv', '.tsv', '.txt') and file_path.exists() and file_path.stat().st_size >= LARGE_FILE_STREAM_THRESHOLD_BYTES:
            try:
                try:
                    from .robust_csv_sniffer import detect_encoding_and_delimiter
                    from .robust_excel_scanner import detect_optimal_header_row
                except ImportError:
                    from robust_csv_sniffer import detect_encoding_and_delimiter
                    from robust_excel_scanner import detect_optimal_header_row
                enc_det, delim_det = detect_encoding_and_delimiter(file_path)
                skip_h = int(detect_optimal_header_row(file_path) or 0)
                if str(enc_det or "").lower().replace("-", "") in ("utf8", "utf8sig", "ascii"):
                    pq_target = (cache_path / f"{stem}_stream.parquet") if cache_path else (file_path.parent / f".{stem}_stream.parquet")
                    stream_csv_to_parquet_duckdb(file_path, pq_target, delimiter=delim_det, skip_rows=skip_h)
                    df = pd.read_parquet(pq_target)
                    _streamed_via_duckdb = True
                    if not cache_path and pq_target.exists():
                        try:
                            pq_target.unlink()
                        except Exception:
                            pass
            except Exception:
                _streamed_via_duckdb = False

        if not _streamed_via_duckdb:
            try:
                try:
                    from .robust_csv_sniffer import smart_read_csv
                except ImportError:
                    from robust_csv_sniffer import smart_read_csv
                df = smart_read_csv(file_path)
            except Exception:
                try:
                    df = pd.read_csv(file_path, low_memory=False)
                except UnicodeDecodeError:
                    df = pd.read_csv(file_path, low_memory=False, encoding='latin-1')

    df.columns = [str(c).strip() for c in df.columns]
    try:
        try:
            from .tally_pdf_ingestion import flatten_grouped_accounting_ledger
        except ImportError:
            from tally_pdf_ingestion import flatten_grouped_accounting_ledger
        df, _ = flatten_grouped_accounting_ledger(df)
    except Exception:
        pass
    try:
        from .robust_csv_sniffer import normalize_european_decimal_columns
    except ImportError:
        from robust_csv_sniffer import normalize_european_decimal_columns
    df = normalize_european_decimal_columns(df)

    try:
        from .robust_excel_scanner import strip_accounting_summary_rows, clean_accounting_series
    except ImportError:
        from robust_excel_scanner import strip_accounting_summary_rows, clean_accounting_series
    df = strip_accounting_summary_rows(df)

    _MONETARY_COL_HINTS = (
        'price', 'cost', 'amount', 'amt', 'fee', 'charge', 'rev', 'revenue',
        'sales', 'salary', 'wage', 'income', 'budget', 'spend', 'tax', 'margin',
        'profit', 'loss', 'balance', 'credit', 'debit', 'payment', 'bill',
        'invoice', 'total', 'discount', 'fare', 'rent', 'emi', 'mrp', 'value',
    )
    _ACCOUNTING_PATTERN = re.compile(
        r'(?:[₹$€£¥]|/-\s*$|^\(\s*[₹$€£¥]?\s*\d[\d,\.]*\s*\)$|\b(?:rs\.?|cr|dr|inr|usd|eur|gbp)\b)',
        re.IGNORECASE,
    )

    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            c_low = col.lower()
            has_monetary_hint = any(m in c_low for m in _MONETARY_COL_HINTS)
            is_id_or_code = (
                c_low in ('id', 'udi')
                or c_low.endswith(('_id', '_key', '_code'))
                or any(k in c_low for k in ('zip', 'postal', 'phone', 'ssn'))
                or (
                    not has_monetary_hint
                    and any(k in c_low for k in ('class', 'grade', 'tier', 'type'))
                )
            )
            if is_id_or_code:
                continue

            sample_vals = df[col].dropna().astype(str).head(50)
            has_explicit_accounting_fmt = (
                not sample_vals.empty
                and float(sample_vals.str.contains(_ACCOUNTING_PATTERN, na=False).mean()) >= 0.30
            )
            # Only skip low-cardinality bare-code strings; NEVER skip explicitly formatted currency/accounting columns!
            if df[col].nunique(dropna=True) <= 10 and not has_explicit_accounting_fmt:
                continue

            s_cleaned = clean_accounting_series(df[col])
            if pd.api.types.is_numeric_dtype(s_cleaned):
                df[col] = s_cleaned
                continue
            s_clean = s_cleaned.astype(str).str.replace(',', '').str.strip()
            s_num = pd.to_numeric(s_clean, errors='coerce')
            if s_num.notna().mean() >= 0.85 and (s_num.nunique() > 10 or has_explicit_accounting_fmt):
                df[col] = s_num.fillna(s_num.median())
            else:
                df[col] = s_cleaned

    # Universal Categorical and Date Sanitization (Vectorized object+np.nan — zero '<NA>' pollution!)
    for col in df.columns:
        if pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_string_dtype(df[col]):
            orig_na = df[col].isna()
            s_v = df[col].astype("string").str.strip()
            bad_mask = orig_na | s_v.isna() | (s_v == "") | s_v.str.lower().isin(("nan", "none", "null", "<na>"))
            df[col] = s_v.astype(object).where(~bad_mask, np.nan)
            s_str = df[col].dropna().astype(str)
            if s_str.empty:
                continue
            c_low = col.lower()

            # 1. Safe Mixed/Non-ISO Date normalization (e.g. mixed YYYY-MM-DD + DD/MM/YYYY -> 100% YYYY-MM-DD without corrupting ISO rows)
            is_date_cand = any(k in c_low for k in ('date', 'created', 'timestamp')) and not any(k in c_low for k in ('id', 'code', 'status', 'type', 'name', 'charge', 'cost', 'price', 'state'))
            if is_date_cand:
                iso_mask = s_str.str.match(r'^(?:19|20)\d{2}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?$', na=False)
                non_iso_mask = s_str.str.match(r'^\d{1,2}[/-]\d{1,2}[/-](?:19|20)\d{2}', na=False)
                if (iso_mask | non_iso_mask).mean() >= 0.80 and non_iso_mask.any():
                    s_non_iso = s_str.loc[non_iso_mask]
                    # Vectorized empirical DMY vs MDY proof: avoids format='mixed' silently accepting both and swapping day/month!
                    parts = s_non_iso.str.extract(r'^(\d{1,2})[/-](\d{1,2})[/-]')
                    p1 = pd.to_numeric(parts[0], errors='coerce')
                    p2 = pd.to_numeric(parts[1], errors='coerce')
                    dmy_proof = int(((p1 > 12) & (p2 <= 12)).sum())
                    mdy_proof = int(((p2 > 12) & (p1 <= 12)).sum())
                    if mdy_proof > dmy_proof:
                        s_dt = pd.to_datetime(s_non_iso, dayfirst=False, format='mixed', errors='coerce')
                    elif dmy_proof > mdy_proof:
                        s_dt = pd.to_datetime(s_non_iso, dayfirst=True, format='mixed', errors='coerce')
                    else:
                        dt_dmy = pd.to_datetime(s_non_iso, dayfirst=True, format='mixed', errors='coerce')
                        dt_mdy = pd.to_datetime(s_non_iso, dayfirst=False, format='mixed', errors='coerce')
                        if dt_dmy.notna().mean() > dt_mdy.notna().mean():
                            s_dt = dt_dmy
                        elif dt_mdy.notna().mean() > dt_dmy.notna().mean():
                            s_dt = dt_mdy
                        elif dt_dmy.notna().any() and dt_mdy.notna().any():
                            span_dmy = (dt_dmy.max() - dt_dmy.min()).days
                            span_mdy = (dt_mdy.max() - dt_mdy.min()).days
                            s_dt = dt_dmy if span_dmy <= span_mdy else dt_mdy
                        else:
                            s_dt = dt_dmy
                    if s_dt.notna().mean() >= 0.80:
                        has_time = ((s_dt.dt.hour != 0) | (s_dt.dt.minute != 0) | (s_dt.dt.second != 0)).any()
                        valid_dt = s_dt.dropna()
                        df.loc[valid_dt.index, col] = valid_dt.dt.strftime('%Y-%m-%d %H:%M:%S' if has_time else '%Y-%m-%d')
                        continue

            # 2. Categorical synonym & case harmonization
            if s_str.nunique() <= 100:
                s_mod = s_str.copy()
                if any(k in c_low for k in ('payment', 'pay_mode', 'pay_type', 'payment_method')):
                    s_mod = s_mod.replace({
                        r'(?i)^cash on delivery$': 'COD',
                        r'(?i)^c\.?o\.?d\.?$': 'COD',
                        r'(?i)^pre-?paid$': 'Prepaid'
                    }, regex=True)
                if any(k in c_low for k in ('state', 'region', 'territory', 'province', 'geography')):
                    s_mod = s_mod.replace({
                        r'(?i)^u\.?p\.?$': 'Uttar Pradesh',
                        r'(?i)^uttar pradesh$': 'Uttar Pradesh',
                        r'(?i)^bihar$': 'Bihar',
                        r'(?i)^mh$': 'Maharashtra',
                        r'(?i)^maharashtra$': 'Maharashtra',
                        r'(?i)^hr$': 'Haryana',
                        r'(?i)^haryana$': 'Haryana',
                        r'(?i)^new delhi$': 'Delhi',
                        r'(?i)^delhi$': 'Delhi',
                        r'(?i)^wb$': 'West Bengal',
                        r'(?i)^west bengal$': 'West Bengal',
                        r'(?i)^tn$': 'Tamil Nadu',
                        r'(?i)^tamil nadu$': 'Tamil Nadu',
                        r'(?i)^ka$': 'Karnataka',
                        r'(?i)^karnataka$': 'Karnataka',
                        r'(?i)^rj$': 'Rajasthan',
                        r'(?i)^rajasthan$': 'Rajasthan',
                        r'(?i)^gj$': 'Gujarat',
                        r'(?i)^gujarat$': 'Gujarat',
                        r'(?i)^pb$': 'Punjab',
                        r'(?i)^punjab$': 'Punjab',
                        r'(?i)^mp$': 'Madhya Pradesh',
                        r'(?i)^madhya pradesh$': 'Madhya Pradesh'
                    }, regex=True)

                # Standardize case-folds: vectorized map (100x faster than row-wise apply on 500k+ rows)
                lower_to_orig = {}
                for val, cnt in s_mod.value_counts().items():
                    val_low = str(val).lower()
                    if val_low not in lower_to_orig:
                        lower_to_orig[val_low] = str(val)
                s_mod = s_mod.str.lower().map(lower_to_orig).fillna(s_mod)
                df.loc[s_str.index, col] = s_mod
    try:
        try:
            from .duckdb_streaming_engine import optimize_dataframe_memory
        except ImportError:
            from duckdb_streaming_engine import optimize_dataframe_memory
        df, _ = optimize_dataframe_memory(df)
    except Exception:
        pass
    return df

def execute_templated_pipeline(
    blueprint_path: str,
    raw_data_dir: str,
    output_dir: str,
    cache_dir: str = "cache"
) -> Dict[str, Any]:
    """
    Executes an enterprise relational pipeline deterministically using the blueprint specifications.
    """
    start_time = time.time()
    with open(blueprint_path, 'r', encoding='utf-8') as f:
        blueprint = json.load(f)

    raw_path = Path(raw_data_dir).resolve()
    out_path = Path(output_dir).resolve()
    cache_path = Path(cache_dir).resolve()
    
    out_path.mkdir(parents=True, exist_ok=True)
    cache_path.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 80)
    print("  ENTERPRISE DETERMINISTIC DAG EXECUTION CORE")
    print(f"  Project: {blueprint.get('project_title', 'Analytics Pipeline')}")
    print("=" * 80)

    fact_table_name = blueprint.get("fact_table", "")
    target_metric = blueprint.get("target_metric", "")
    primary_id_col = blueprint.get("primary_id_column", "id")

    # Auto-consolidate partitioned Parquet shards + unpack multi-tab Excel workbooks
    unpacked_xlsx = set()
    try:
        try:
            from .stage1_topology_profiler import (
                consolidate_partitioned_parquet_shards,
                unpack_multisheet_excel_workbooks,
            )
        except ImportError:
            from stage1_topology_profiler import (
                consolidate_partitioned_parquet_shards,
                unpack_multisheet_excel_workbooks,
            )
        consolidate_partitioned_parquet_shards(raw_path)
        unpacked_xlsx = unpack_multisheet_excel_workbooks(raw_path)
    except Exception:
        unpacked_xlsx = set()
    # Also detect already-unpacked container .xlsx files (if <stem>__*.csv exists in raw_path)
    for f in raw_path.iterdir():
        if f.suffix.lower() in ('.xlsx', '.xls') and any(raw_path.glob(f"{f.stem}__*.csv")):
            unpacked_xlsx.add(f.resolve())

    # Ingest tables (recursive so nested Parquet/Excel folders work; exclude docs/dictionaries)
    _doc_skip_kw = ('dictionary', 'datadictionary', 'codebook', 'metadata', 'data_description', 'field_description', 'readme')
    raw_files = {
        f.stem: f for f in raw_path.rglob("*")
        if f.is_file()
        and f.suffix.lower() in ['.csv', '.parquet', '.xlsx', '.xls', '.pdf']
        and f.resolve() not in unpacked_xlsx
        and not f.name.startswith(('~', '.'))
        and not any(dk in f.stem.lower() for dk in _doc_skip_kw)
    }
    print(f"[*] Discovered {len(raw_files)} raw data entities in: {raw_path.name}")

    # Determine central fact table
    fact_file = None
    if fact_table_name in raw_files:
        fact_file = raw_files[fact_table_name]
    else:
        # Match case-insensitively or fallback to largest file
        for stem, f in raw_files.items():
            if stem.lower() == fact_table_name.lower():
                fact_file = f
                fact_table_name = stem
                break
        if not fact_file:
            fact_file = max(raw_files.values(), key=lambda f: f.stat().st_size)
            fact_table_name = fact_file.stem

    print(f"[*] Central Fact Entity: '{fact_table_name}' ({fact_file.name})")

    # Load Fact Table
    df_fact = load_entity_dataframe(fact_file, cache_path=cache_path)
    initial_count = len(df_fact)
    print(f"[+] Loaded base fact records: {initial_count:,}")

    # Check if candidate primary key is strictly unique at the fact grain
    is_pk_unique = (primary_id_col in df_fact.columns) and (df_fact[primary_id_col].nunique() == initial_count)

    # Synthesize surrogate key if grain requires it or if specified column has duplicate keys
    if not is_pk_unique:
        if "order_id" in df_fact.columns and "order_item_id" in df_fact.columns:
            primary_id_col = "fact_surrogate_id"
            df_fact[primary_id_col] = (
                df_fact["order_id"].astype(str).str.strip().str.upper() + "_" +
                df_fact["order_item_id"].astype(str).str.strip()
            )
            print(f"[+] Synthesized grain surrogate key '{primary_id_col}' from (order_id + order_item_id)")
        elif all(k in df_fact.columns for k in ["Store", "Dept", "Date"]):
            primary_id_col = "fact_surrogate_id"
            df_fact[primary_id_col] = (
                df_fact["Store"].astype(str).str.strip() + "_" +
                df_fact["Dept"].astype(str).str.strip() + "_" +
                df_fact["Date"].astype(str).str.strip()
            )
            print(f"[+] Synthesized grain surrogate key '{primary_id_col}' from (Store + Dept + Date)")
        elif "id" in df_fact.columns and df_fact["id"].nunique() == initial_count:
            primary_id_col = "id"
            df_fact[primary_id_col] = df_fact[primary_id_col].astype(str).str.strip().str.upper()
        else:
            unique_cols = [c for c in df_fact.columns if df_fact[c].nunique() == initial_count]
            if unique_cols:
                primary_id_col = unique_cols[0]
                print(f"[+] Selected unique primary key column '{primary_id_col}'")
            else:
                primary_id_col = "fact_surrogate_id"
                df_fact[primary_id_col] = (df_fact.index + 1).astype(str)
                print(f"[+] Synthesized grain surrogate key '{primary_id_col}' from DataFrame row index")
    else:
        df_fact[primary_id_col] = df_fact[primary_id_col].astype(str).str.strip().str.upper()

    # Process and Join Dimension Tables (Layer 2: Multi-Hop Snowflake Graph + Post-Join Coverage Gate)
    dimension_exports = {}
    join_audit_records = []
    # Sort so bridge dimensions (e.g. airports, customers, products) merge BEFORE leaf dimensions (e.g. runways)
    _dim_items = [
        (tbl_stem, fp) for tbl_stem, fp in raw_files.items()
        if tbl_stem != fact_table_name
    ]
    _dim_items.sort(key=lambda kv: (1 if any(leaf in kv[0].lower() for leaf in ("runway", "detail", "item", "line", "event", "log")) else 0, kv[0].lower()))
    _temp_bridge_cols: list = []

    for tbl_stem, file_path in _dim_items:
        # Skip ML holdout/test partitions and submission templates
        if tbl_stem.lower() in ['test', 'holdout', 'submission', 'sample_submission']:
            print(f"    [*] Notice: Skipping ML evaluation split / competition artifact '{tbl_stem}' from dimension joins.")
            continue
            
        print(f"[*] Ingesting & harmonizing dimension: '{tbl_stem}'...")
        df_dim = load_entity_dataframe(file_path, cache_path=cache_path)

        # 1. Check for role-playing foreign keys (Airlines AirportFrom / AirportTo -> airports.iata_code or ident)
        if "AirportFrom" in df_fact.columns and "AirportTo" in df_fact.columns and any(k in df_dim.columns for k in ["iata_code", "ident"]):
            match_col = "iata_code" if "iata_code" in df_dim.columns else "ident"
            # Deduplicate dimension on match_col
            df_dim_clean = df_dim.dropna(subset=[match_col]).drop_duplicates(subset=[match_col]).copy()
            df_dim_clean[match_col] = df_dim_clean[match_col].astype(str).str.strip().str.upper()
            df_fact["AirportFrom"] = df_fact["AirportFrom"].astype(str).str.strip().str.upper()
            df_fact["AirportTo"] = df_fact["AirportTo"].astype(str).str.strip().str.upper()

            # Select informative attributes PLUS retain `ident` temporarily as a 2-hop bridge for leaf tables like `runways`
            informative_cols = [c for c in df_dim_clean.columns if c in ['name', 'type', 'elevation_ft', 'iso_country', 'municipality', 'ident']]
            if not informative_cols:
                informative_cols = [c for c in df_dim_clean.columns if c != match_col][:5]

            # Origin airport merge
            df_orig = df_dim_clean[[match_col] + [c for c in informative_cols if c != match_col]].rename(
                columns={c: f"origin_airport_{c}" for c in informative_cols if c != match_col}
            )
            df_fact = pd.merge(df_fact, df_orig, left_on="AirportFrom", right_on=match_col, how="left")
            if match_col in df_fact.columns:
                df_fact = df_fact.drop(columns=[match_col])

            # Destination airport merge
            df_dest = df_dim_clean[[match_col] + [c for c in informative_cols if c != match_col]].rename(
                columns={c: f"dest_airport_{c}" for c in informative_cols if c != match_col}
            )
            df_fact = pd.merge(df_fact, df_dest, left_on="AirportTo", right_on=match_col, how="left")
            if match_col in df_fact.columns:
                df_fact = df_fact.drop(columns=[match_col])

            for bc in ("origin_airport_ident", "dest_airport_ident"):
                if bc in df_fact.columns:
                    _temp_bridge_cols.append(bc)

            orig_match_pct = round(float(df_fact["origin_airport_name"].notna().mean() * 100.0), 2) if "origin_airport_name" in df_fact.columns else 100.0
            join_audit_records.append({
                "table": tbl_stem,
                "join_type": "ROLE_PLAYING_STAR_JOIN",
                "join_key": f"AirportFrom/AirportTo -> {match_col}",
                "match_rate_pct": orig_match_pct,
                "status": "VERIFIED",
                "columns_added": [f"origin_airport_{c}" for c in informative_cols if c not in (match_col, "ident")] + [f"dest_airport_{c}" for c in informative_cols if c not in (match_col, "ident")],
            })
            print(f"    [+] Successfully role-merged '{tbl_stem}' on Origin & Destination ({orig_match_pct:.1f}% match, Fact count: {len(df_fact):,})")
            dim_csv_name = f"bi_dim_{tbl_stem}.csv"
            df_dim_clean.to_csv(out_path / dim_csv_name, index=False)
            dimension_exports[dim_csv_name] = len(df_dim_clean)
            continue

        # 1B. 2-Hop Snowflake Bridge Join (e.g. Airlines -> origin_airport_ident -> runways.airport_ident)
        if "origin_airport_ident" in df_fact.columns and "airport_ident" in df_dim.columns:
            _rw = df_dim.dropna(subset=["airport_ident"]).copy()
            _rw["_bridge_ident"] = _rw["airport_ident"].astype(str).str.strip().str.upper()
            _agg_cols = {"_bridge_ident": "size"}
            _rw_summary = pd.DataFrame({"_bridge_ident": _rw["_bridge_ident"].unique()})
            _grp = _rw.groupby("_bridge_ident", as_index=False)
            _rw_agg = _grp.size().rename(columns={"size": "runway_count"})
            if "length_ft" in _rw.columns:
                _rw["length_ft"] = pd.to_numeric(_rw["length_ft"], errors="coerce")
                _rw_len = _rw.groupby("_bridge_ident", as_index=False)["length_ft"].max().rename(columns={"length_ft": "max_runway_length_ft"})
                _rw_agg = _rw_agg.merge(_rw_len, on="_bridge_ident", how="left")
            if "lighted" in _rw.columns:
                _rw["lighted"] = pd.to_numeric(_rw["lighted"], errors="coerce")
                _rw_lgt = _rw.groupby("_bridge_ident", as_index=False)["lighted"].mean().rename(columns={"lighted": "pct_lighted_runways"})
                _rw_agg = _rw_agg.merge(_rw_lgt, on="_bridge_ident", how="left")
            _fact_bridge = df_fact["origin_airport_ident"].astype(str).str.strip().str.upper()
            _match_rate = float(_fact_bridge.isin(set(_rw_agg["_bridge_ident"])).mean())
            if _match_rate >= 0.25:
                _orig_rw = _rw_agg.rename(columns={
                    "runway_count": "origin_runway_count",
                    "max_runway_length_ft": "origin_max_runway_length_ft",
                    "pct_lighted_runways": "origin_pct_lighted_runways",
                })
                df_fact["_tmp_orig_ident"] = _fact_bridge
                df_fact = pd.merge(df_fact, _orig_rw, left_on="_tmp_orig_ident", right_on="_bridge_ident", how="left").drop(columns=["_tmp_orig_ident", "_bridge_ident"], errors="ignore")
                _added_rw_cols = [c for c in ("origin_runway_count", "origin_max_runway_length_ft", "origin_pct_lighted_runways") if c in df_fact.columns]
                join_audit_records.append({
                    "table": tbl_stem,
                    "join_type": "TWO_HOP_SNOWFLAKE_AGGREGATED",
                    "join_key": "origin_airport_ident -> airport_ident (1:N pre-aggregated)",
                    "match_rate_pct": round(_match_rate * 100.0, 2),
                    "status": "VERIFIED",
                    "columns_added": _added_rw_cols,
                })
                print(f"    [+] 2-Hop Snowflake Bridge merged '{tbl_stem}' via origin_airport_ident ({_match_rate*100:.1f}% match, pre-aggregated 1:1, Fact count: {len(df_fact):,})")
                dim_csv_name = f"bi_dim_{tbl_stem}.csv"
                df_dim.to_csv(out_path / dim_csv_name, index=False)
                dimension_exports[dim_csv_name] = len(df_dim)
                continue

        # 2. Check for candidate direct, primary-key (1:1 order enrichment), or case-insensitive join keys
        # First normalize case-mismatched matching column names on df_dim so merge never KeyErrors
        fact_col_lower = {c.lower().strip(): c for c in df_fact.columns}
        dim_case_renames = {}
        for dc in df_dim.columns:
            dc_low = dc.lower().strip()
            if dc_low in fact_col_lower and dc != fact_col_lower[dc_low] and fact_col_lower[dc_low] not in df_dim.columns:
                dim_case_renames[dc] = fact_col_lower[dc_low]
        if dim_case_renames:
            df_dim = df_dim.rename(columns=dim_case_renames)

        common_keys = [c for c in df_fact.columns if c in df_dim.columns and c != primary_id_col]
        # Allow 1:1 / 1:N fact-grain enrichment on primary_id_col (e.g., Orders + Shiprocket_RTO on order_id!)
        # Layer 2 Semantic Join Guard: NEVER blindly join on bare generic surrogate PK 'id' across distinct entities
        # unless >= 50% of fact rows actually match! (Prevents Airlines.id == runways.id garbage joins!)
        if primary_id_col in df_dim.columns and primary_id_col in df_fact.columns:
            _is_generic_bare_id = primary_id_col.lower().strip() in ("id", "row_id", "index", "sno", "sr_no", "uid")
            if _is_generic_bare_id:
                _f_keys = set(df_fact[primary_id_col].dropna().astype(str).str.strip().str.upper().head(50000))
                _d_keys = set(df_dim[primary_id_col].dropna().astype(str).str.strip().str.upper())
                _pk_match_ratio = len(_f_keys & _d_keys) / float(max(len(_f_keys), 1))
                if _pk_match_ratio >= 0.50:
                    common_keys = [primary_id_col] + common_keys
                else:
                    print(f"    [!] Layer 2 Join Guard: Blocked bare '{primary_id_col} == {primary_id_col}' collision on '{tbl_stem}' (overlap {_pk_match_ratio*100:.1f}% < 50% threshold).")
            else:
                common_keys = [primary_id_col] + common_keys

        # Exclude continuous monetary/price/metric columns from join keys when genuine entity/ID keys exist
        if len(common_keys) > 1:
            metric_join_block = (
                "mrp", "price", "amount", "cost", "revenue", "sales_val", "spend",
                "discount", "tax", "fee", "margin", "profit", "delay", "salary",
                "_inr", "_usd", "_eur", "_gbp",
            )
            non_metric_keys = [c for c in common_keys if not any(mt in c.lower() for mt in metric_join_block)]
            if non_metric_keys:
                common_keys = non_metric_keys

        # Value-Overlap Semantic Join-Key Discovery when column names differ completely
        # (e.g., `order_id` vs `client_ref_no` / `awb_order_ref`, or `acquisition_channel` vs `utm_source`)
        if not common_keys:
            import re as _re
            bool_tokens = {'0', '1', '0.0', '1.0', 'TRUE', 'FALSE', 'YES', 'NO', 'Y', 'N', 'NAN', 'NONE', 'NULL', ''}
            best_pair = None
            best_score = 0.0
            for fc in df_fact.columns:
                if fc == "fact_surrogate_id":
                    continue
                f_vals = {str(x).strip().upper() for x in df_fact[fc].dropna().unique()[:500] if str(x).strip()} - bool_tokens
                if len(f_vals) < 2:
                    continue
                for dc in df_dim.columns:
                    if dc in df_fact.columns:
                        continue
                    d_vals = {str(x).strip().upper() for x in df_dim[dc].dropna().unique()[:500] if str(x).strip()} - bool_tokens
                    if len(d_vals) < 2:
                        continue
                    shared = f_vals & d_vals
                    if len(shared) < 2:
                        continue
                    all_num = all(bool(_re.match(r'^-?\d+(?:\.\d+)?$', v)) for v in shared)
                    if all_num:
                        min_dig = min(len(v.split('.')[0].lstrip('-')) for v in shared)
                        if min_dig < 4 or len(shared) < 10:
                            continue
                    overlap = len(shared) / float(min(len(f_vals), len(d_vals)))
                    # Weight by overlap and bonus for matching primary_id_col or higher shared cardinality
                    score = overlap + (0.25 if fc == primary_id_col else 0.0) + min(0.20, len(shared) / 500.0)
                    if overlap >= 0.50 and score > best_score:
                        best_score = score
                        best_pair = (fc, dc, overlap, len(shared))
            if best_pair:
                fc_match, dc_match, ov_ratio, sh_cnt = best_pair
                print(f"    [+] Value-Overlap Join Key Discovered: '{tbl_stem}.{dc_match}' -> '{fc_match}' ({ov_ratio*100:.1f}% overlap across {sh_cnt} distinct values)")
                df_dim = df_dim.rename(columns={dc_match: fc_match})
                common_keys = [fc_match]
        clean_tbl_prefix = tbl_stem.replace("olist_", "").replace("_dataset", "")

        # Composite join fast-path: ONLY when multiple keys are needed together to be unique (no single key is already unique in df_dim)
        single_unique_keys = [k for k in common_keys if df_dim.duplicated(subset=[k]).sum() == 0]
        if len(common_keys) > 1 and not single_unique_keys and primary_id_col not in common_keys and df_dim.duplicated(subset=common_keys).sum() == 0:
            for jk in common_keys:
                df_fact[jk] = df_fact[jk].astype(str).str.strip().str.upper()
                df_dim[jk] = df_dim[jk].astype(str).str.strip().str.upper()
            df_dim_clean = df_dim.drop_duplicates(subset=common_keys)

            rename_map = {c: f"{clean_tbl_prefix}_{c}" for c in df_dim_clean.columns if c not in common_keys and c in df_fact.columns}
            df_dim_merge = df_dim_clean.rename(columns=rename_map) if rename_map else df_dim_clean

            df_fact = pd.merge(df_fact, df_dim_merge, on=common_keys, how="left")
            print(f"    [+] Successfully composite-merged '{tbl_stem}' on {common_keys} (Fact count: {len(df_fact):,})")
            dim_csv_name = f"bi_dim_{tbl_stem}.csv"
            df_dim_clean.to_csv(out_path / dim_csv_name, index=False)
            dimension_exports[dim_csv_name] = len(df_dim_clean)
            continue

        if common_keys:
            # Prefer explicit ID/key columns or primary_id_col over generic low-cardinality columns
            def _key_priority(col_name: str) -> tuple:
                cl = col_name.lower()
                if col_name == primary_id_col:
                    return (0, cl)
                if cl.endswith(("_id", "_key", "_code", "_no")):
                    return (1, cl)
                if any(k in cl for k in ("channel", "sku", "product", "customer", "vendor", "warehouse", "store")):
                    return (2, cl)
                return (3, cl)
            common_keys.sort(key=_key_priority)
            join_key = common_keys[0]
            is_id_join_key = join_key == primary_id_col or join_key.lower().endswith(("_id", "_key", "_code", "_no"))
            orig_case_map = {}
            if not is_id_join_key:
                for v in df_fact[join_key].dropna().unique():
                    vs = str(v).strip()
                    if vs and vs.upper() not in orig_case_map:
                        orig_case_map[vs.upper()] = vs
            # Standardize join key
            df_fact[join_key] = df_fact[join_key].astype(str).str.strip().str.upper()
            df_dim[join_key] = df_dim[join_key].astype(str).str.strip().str.upper()

            # Cardinality defense: If dimension has duplicates on join key, pre-aggregate 1:1!
            dup_dim_keys = df_dim.duplicated(subset=[join_key]).sum()
            if dup_dim_keys > 0:
                print(f"    [!] Cardinality Defense: Pre-aggregating '{tbl_stem}' on '{join_key}' ({dup_dim_keys:,} duplicates neutralized)...")
                # Numeric aggregations (max for binary flags, mean for non-additive rates/scores/ratios, sum for additive quantities/amounts)
                num_cols = [c for c in df_dim.select_dtypes(include=[np.number]).columns if c != join_key]
                agg_dict = {}
                for c in num_cols:
                    cl = c.lower()
                    if cl.startswith(("is_", "has_")) or any(k in cl for k in ("_flag", "breach", "rto", "cancel", "churn", "default", "fraud")):
                        agg_dict[c] = "max"
                    elif any(k in cl for k in ("score", "rating", "rate", "pct", "ratio", "index", "avg_", "mean_", "_mean", "age", "bmi", "temp", "pressure", "mpg", "latitude", "longitude")):
                        agg_dict[c] = "mean"
                    else:
                        agg_dict[c] = "sum"
                # Non-numeric dominant values
                cat_cols = [
                    c for c in df_dim.columns
                    if c != join_key and (
                        pd.api.types.is_object_dtype(df_dim[c])
                        or pd.api.types.is_string_dtype(df_dim[c])
                        or str(df_dim[c].dtype) == 'category'
                    )
                ]
                for c in cat_cols[:4]:
                    agg_dict[c] = "first"
                
                if agg_dict:
                    df_dim_agg = df_dim.groupby(join_key, as_index=False).agg(agg_dict)
                else:
                    df_dim_agg = df_dim.drop_duplicates(subset=[join_key])
                df_dim_clean = df_dim_agg
            else:
                df_dim_clean = df_dim.drop_duplicates(subset=[join_key])

            # Summary/Pivot Rollup Join Guard: Never LEFT-JOIN an aggregate regional/category summary table
            # (e.g., Pivot_Summary with Region/Orders/Revenue) onto transaction rows — doing so multiplies
            # summary revenue totals by N rows per group! Export as standalone dimension instead.
            _dim_name_is_summary = any(k in tbl_stem.lower() for k in ("pivot", "summary", "rollup", "totals", "dashboard", "overview"))
            _dim_other_cols = [c for c in df_dim_clean.columns if c != join_key]
            _dim_has_agg_rev = any(any(k in c.lower() for k in ("revenue", "sales", "total_amount", "orders", "order_count")) for c in _dim_other_cols)
            _dim_has_spend_pool = any(any(k in c.lower() for k in ("ad_spend", "marketing_spend", "campaign_cost", "lease", "rent", "overhead", "budget")) for c in _dim_other_cols)
            _fact_has_money = any(any(k in c.lower() for k in ("amount", "revenue", "sales", "price", "billing", "invoiced", "value")) for c in df_fact.columns)
            if (not is_id_join_key) and len(df_dim_clean) <= 50 and _fact_has_money and not _dim_has_spend_pool and (_dim_name_is_summary or (_dim_has_agg_rev and len(_dim_other_cols) <= 4)):
                if orig_case_map:
                    df_fact[join_key] = df_fact[join_key].map(lambda x: orig_case_map.get(str(x), x))
                dim_csv_name = f"bi_dim_{tbl_stem}.csv"
                df_dim_clean.to_csv(out_path / dim_csv_name, index=False)
                dimension_exports[dim_csv_name] = len(df_dim_clean)
                print(f"    [!] Rollup Isolation Guard: Skipped joining summary/pivot table '{tbl_stem}' onto fact (prevented N-times revenue inflation). Exported standalone '{dim_csv_name}'.")
                continue

            # Proportional Pool/Overhead Allocation Guard (Zero Double-Counting on N:1 channel/hub spend & lease tables!)
            # If joining a group-level spend/lease/overhead sheet (like Meta Ads by channel or Hub Monthly Lease) onto
            # multiple fact rows per group, allocate total group pool across matching rows so sum(col) == exact true total!
            is_many_to_one = df_fact[join_key].nunique() < max(1, int(len(df_fact) * 0.5))
            if is_many_to_one:
                pool_kw = (
                    "ad_spend", "marketing_spend", "campaign_cost", "media_spend", "overhead",
                    "monthly_lease", "annual_lease", "lease_", "_lease", "monthly_rent", "annual_rent",
                    "fixed_cost", "payroll", "salary_pool", "budget", "opex", "capex", "retainer",
                )
                unit_block = ("unit_", "per_unit", "price", "mrp", "rate", "terms", "days", "capacity", "tons", "sqft", "score", "rating", "pct")
                spend_cols = [
                    c for c in df_dim_clean.select_dtypes(include=[np.number]).columns
                    if c != join_key
                    and any(k in c.lower() for k in pool_kw)
                    and not any(ub in c.lower() for ub in unit_block)
                ]
                if spend_cols:
                    grp_counts = df_fact.groupby(join_key)[join_key].count().to_dict()
                    df_dim_clean = df_dim_clean.copy()
                    for sc in spend_cols:
                        denom = df_dim_clean[join_key].map(grp_counts).fillna(1).clip(lower=1)
                        df_dim_clean[sc] = df_dim_clean[sc] / denom
                    print(f"    [*] Proportional Pool Allocation applied on {spend_cols} across '{join_key}' (0x overcounting guaranteed).")

            # Merge safely 1:1 into fact table
            # Prevent column collision & silent drops: rename conflicting columns with entity prefix
            clean_tbl_prefix = tbl_stem.replace("olist_", "").replace("_dataset", "")
            rename_map = {}
            for c in df_dim_clean.columns:
                if c != join_key and c in df_fact.columns:
                    rename_map[c] = f"{clean_tbl_prefix}_{c}"
            
            if rename_map:
                df_dim_merge = df_dim_clean.rename(columns=rename_map)
                print(f"    [*] Resolved {len(rename_map)} column collision(s) with '{clean_tbl_prefix}_' prefix: {list(rename_map.values())}")
            else:
                df_dim_merge = df_dim_clean

            # Layer 2 Post-Join Coverage Gate: Reject sparse/garbage joins (<20% match on fact rows)
            _dim_key_set = set(df_dim_merge[join_key].dropna().unique())
            _fact_match_rate = float(df_fact[join_key].isin(_dim_key_set).mean()) if len(df_fact) > 0 else 0.0
            if _fact_match_rate < 0.20:
                print(f"    [!] Layer 2 Join Coverage Gate: QUARANTINED '{tbl_stem}' on '{join_key}' (only {_fact_match_rate*100:.1f}% fact match < 20% minimum). Exporting standalone.")
                join_audit_records.append({
                    "table": tbl_stem,
                    "join_type": "DIRECT_LEFT_JOIN",
                    "join_key": join_key,
                    "match_rate_pct": round(_fact_match_rate * 100.0, 2),
                    "status": "QUARANTINED_LOW_COVERAGE",
                    "columns_added": [],
                })
                if orig_case_map:
                    df_fact[join_key] = df_fact[join_key].map(lambda x: orig_case_map.get(str(x), x))
                dim_csv_name = f"bi_dim_{tbl_stem}.csv"
                df_dim_clean.to_csv(out_path / dim_csv_name, index=False)
                dimension_exports[dim_csv_name] = len(df_dim_clean)
                continue

            _added_cols = [c for c in df_dim_merge.columns if c != join_key]
            df_fact = pd.merge(df_fact, df_dim_merge, on=join_key, how="left")
            if orig_case_map:
                df_fact[join_key] = df_fact[join_key].map(lambda x: orig_case_map.get(str(x), x))
                df_dim_clean = df_dim_clean.copy()
                df_dim_clean[join_key] = df_dim_clean[join_key].map(lambda x: orig_case_map.get(str(x), x))
            join_audit_records.append({
                "table": tbl_stem,
                "join_type": "DIRECT_LEFT_JOIN",
                "join_key": join_key,
                "match_rate_pct": round(_fact_match_rate * 100.0, 2),
                "status": "VERIFIED",
                "columns_added": _added_cols,
            })
            print(f"    [+] Successfully merged '{tbl_stem}' on '{join_key}' ({_fact_match_rate*100:.1f}% match, Fact count: {len(df_fact):,})")

            # Save clean dimension CSV
            dim_csv_name = f"bi_dim_{tbl_stem}.csv"
            df_dim_clean.to_csv(out_path / dim_csv_name, index=False)
            dimension_exports[dim_csv_name] = len(df_dim_clean)
        else:
            # Standalone dimension/lookup table (e.g. runways, data dictionary)
            join_audit_records.append({
                "table": tbl_stem,
                "join_type": "STANDALONE_UNJOINED",
                "join_key": None,
                "match_rate_pct": 0.0,
                "status": "STANDALONE",
                "columns_added": [],
            })
            dim_csv_name = f"bi_dim_{tbl_stem}.csv"
            df_dim.to_csv(out_path / dim_csv_name, index=False)
            dimension_exports[dim_csv_name] = len(df_dim)
            print(f"    [+] Exported standalone dimension '{dim_csv_name}' ({len(df_dim):,} records)")

    # Drop temporary internal 2-hop bridge columns so they don't pollute downstream analytics
    for _tbc in _temp_bridge_cols:
        if _tbc in df_fact.columns:
            df_fact = df_fact.drop(columns=[_tbc])

    # Persist Layer 2 Join Audit Report for Canonical Evidence Graph & Guard Check 16
    try:
        with open(out_path / "join_audit_report.json", "w", encoding="utf-8") as _jf:
            json.dump({
                "fact_table": fact_table_name,
                "fact_rows": int(len(df_fact)),
                "joins": join_audit_records,
            }, _jf, indent=2)
    except Exception:
        pass

    # Compute Forensic Metrics
    print("[*] Computing vectorized forensic enrichments...")
    # SLA variance if date columns exist
    deliv_cols = [c for c in df_fact.columns if 'delivered' in c.lower() and 'customer' in c.lower()]
    est_cols = [c for c in df_fact.columns if 'estimated' in c.lower() and 'delivery' in c.lower()]
    if deliv_cols and est_cols:
        d_deliv = pd.to_datetime(df_fact[deliv_cols[0]], utc=True, errors='coerce')
        d_est = pd.to_datetime(df_fact[est_cols[0]], utc=True, errors='coerce')
        df_fact["sla_fulfillment_variance_days"] = (d_deliv - d_est).dt.total_seconds() / 86400.0

    # Freight ratio
    if "freight_value" in df_fact.columns and "price" in df_fact.columns:
        p = pd.to_numeric(df_fact["price"], errors='coerce').fillna(0)
        f_val = pd.to_numeric(df_fact["freight_value"], errors='coerce').fillna(0)
        df_fact["freight_friction_ratio"] = np.where(p > 0, f_val / p, 0.0)

    # Universal POS / ERP Line-Revenue Synthesis (when raw table has Quantity + UnitPrice without a pre-computed LineTotal/Sales column)
    def _camel_to_snake_pos(col_name: str) -> str:
        s_c = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(col_name).strip())
        return re.sub(r'[\s\-]+', '_', s_c).lower()

    _existing_line_rev = [
        c for c in df_fact.columns
        if any(k in _camel_to_snake_pos(c) for k in (
            "sales", "revenue", "turnover", "line_total", "line_value", "order_value",
            "order_amount", "order_total", "invoice_amount", "invoiced_amount",
            "invoice_total", "bill_amount", "billing_amount", "grand_total",
            "net_amount", "net_billed", "total_amount", "total_bill", "total_price",
            "gross_billing", "amount", "bikri"
        ))
        and not any(bad in _camel_to_snake_pos(c) for bad in ("unit_price", "cost", "discount", "tax", "fee", "due", "outstanding", "credit_limit", "penalty", "loan_amount", "claim"))
        and pd.api.types.is_numeric_dtype(df_fact[c])
    ]
    if not _existing_line_rev and "line_revenue" not in df_fact.columns:
        _pos_qty_cols = [
            c for c in df_fact.columns
            if _camel_to_snake_pos(c) in ("quantity", "qty", "units", "units_sold", "sold_qty", "order_qty", "billed_qty")
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        _pos_up_cols = [
            c for c in df_fact.columns
            if _camel_to_snake_pos(c) in ("unit_price", "selling_price", "sale_price", "item_price", "price", "rate", "mrp")
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        if _pos_qty_cols and _pos_up_cols:
            _q_s = pd.to_numeric(df_fact[_pos_qty_cols[0]], errors='coerce').fillna(0.0)
            _p_s = pd.to_numeric(df_fact[_pos_up_cols[0]], errors='coerce').fillna(0.0)
            df_fact["line_revenue"] = np.round(_q_s * _p_s, 2)
            print(f"    [*] Synthesized physical POS `line_revenue` = `{_pos_qty_cols[0]}` * `{_pos_up_cols[0]}` (Net Total: {float(df_fact['line_revenue'].sum()):,.2f}).")
            if (_q_s < 0).any():
                df_fact["line_gross_value"] = np.round(_q_s.abs() * _p_s.abs(), 2)
                print(f"    [*] Synthesized unsigned `line_gross_value` = ABS(`{_pos_qty_cols[0]}` * `{_pos_up_cols[0]}`) for credit-note return exposure auditing.")

    # Order/Shipment-Level P&L Net Contribution Margin Synthesis (Cross-Industry: Retail COGS + B2B/Logistics Direct Operating Costs & Penalties)
    existing_margin_cols = [
        c for c in df_fact.columns
        if any(k in c.lower() for k in ("net_contribution_margin", "contribution_margin", "net_margin", "net_profit", "profit"))
    ]
    if not existing_margin_cols:
        rev_cands = [
            c for c in df_fact.columns
            if any(k in c.lower() for k in (
                "invoiced_amount", "net_billed", "selling_price", "net_sales", "net_revenue", "order_value", "revenue",
                "invoice_amount", "freight_revenue", "bill_amount", "billing_amount", "order_bill", "gross_billing", "gross_sales"
            ))
            and not any(bad in c.lower() for bad in ("mrp", "cost", "expense", "penalty", "lease", "rent", "discount", "tax", "fee", "credit_limit", "credit_note", "outstanding", "collected"))
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        # Rank net invoiced/billed revenue strictly ahead of pre-discount gross_billing / gross_sales (IFRS/GAAP)
        rev_cands.sort(key=lambda c: (1 if "gross" in c.lower() else 0, 0 if any(k in c.lower() for k in ("invoiced_amount", "net_billed", "selling_price", "net_revenue", "net_sales")) else 1))
        cogs_cands = [
            c for c in df_fact.columns
            if any(k in c.lower() for k in ("unit_cogs", "cogs", "product_cost", "unit_cost", "cost_price", "buying_price"))
            and not any(bad in c.lower() for bad in ("mrp", "selling_price", "revenue", "sales"))
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        op_cost_cands = [
            c for c in df_fact.columns
            if any(k in c.lower() for k in (
                "fuel_and_toll_cost", "fuel_cost", "toll_cost", "operating_cost", "direct_cost",
                "freight_cost", "service_cost", "delivery_cost", "processing_cost", "fulfillment_cost", "handling_cost"
            ))
            and not any(bad in c.lower() for bad in ("mrp", "selling_price", "revenue", "sales", "lease", "rent"))
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        pen_fee_cands = [
            c for c in df_fact.columns
            if any(k in c.lower() for k in ("sla_penalty", "penalty_inr", "penalty_usd", "penalty_amount", "gateway_fee", "chargeback_amount", "damage_cost", "spoilage_cost"))
            and pd.api.types.is_numeric_dtype(df_fact[c])
        ]
        if rev_cands and cogs_cands:
            rev_c = rev_cands[0]
            cogs_c = cogs_cands[0]
            s_rev = pd.to_numeric(df_fact[rev_c], errors='coerce').fillna(0.0)
            s_cogs = pd.to_numeric(df_fact[cogs_c], errors='coerce').fillna(0.0)
            ship_cands = [
                c for c in df_fact.columns
                if any(k in c.lower() for k in ("shipping_cost", "shipping_charge", "freight_value", "delivery_fee", "shipping_fee"))
                and pd.api.types.is_numeric_dtype(df_fact[c])
            ]
            s_ship = pd.to_numeric(df_fact[ship_cands[0]], errors='coerce').fillna(0.0) if ship_cands else pd.Series(0.0, index=df_fact.index)
            ad_cands = [
                c for c in df_fact.columns
                if any(k in c.lower() for k in ("ad_spend", "marketing_spend", "campaign_cost", "media_spend"))
                and pd.api.types.is_numeric_dtype(df_fact[c])
            ]
            s_ads = pd.to_numeric(df_fact[ad_cands[0]], errors='coerce').fillna(0.0) if ad_cands else pd.Series(0.0, index=df_fact.index)
            cn_cands = [
                c for c in df_fact.columns
                if any(k in c.lower() for k in ("credit_note", "rebate_amount", "refund_amount"))
                and pd.api.types.is_numeric_dtype(df_fact[c])
            ]
            s_cn = pd.to_numeric(df_fact[cn_cands[0]], errors='coerce').fillna(0.0).abs() if cn_cands else pd.Series(0.0, index=df_fact.index)
            st_cands = [
                c for c in df_fact.columns
                if c.lower() in ("order_status", "status", "delivery_status", "fulfillment_status", "invoice_status")
            ]
            margin_col_name = "net_contribution_margin_inr" if ("_inr" in rev_c.lower() or "_inr" in cogs_c.lower()) else "net_contribution_margin"
            if st_cands:
                st_low = df_fact[st_cands[0]].astype(str).str.lower().str.strip().str.replace(r'[_\-/]+', ' ', regex=True)
                is_rto_ret = st_low.str.contains(r'\b(?:rto|returned|return|refunded)\b', regex=True, na=False)
                is_canc = st_low.str.contains(r'\b(?:cancelled|canceled|voided)\b', regex=True, na=False) & ~is_rto_ret
                df_fact[margin_col_name] = np.round(
                    np.where(
                        is_rto_ret,
                        -(s_ship * 1.8) - s_ads,
                        np.where(is_canc, -s_ads, s_rev - s_cogs - s_ship - s_ads - s_cn),
                    ),
                    2,
                )
            else:
                df_fact[margin_col_name] = np.round(s_rev - s_cogs - s_ship - s_ads - s_cn, 2)
            print(f"    [+] Synthesized physical order-level P&L column '{margin_col_name}' from ({rev_c} - {cogs_c} - shipping - ad_spend - credit_notes).")
        elif rev_cands and (op_cost_cands or pen_fee_cands):
            rev_c = rev_cands[0]
            s_rev = pd.to_numeric(df_fact[rev_c], errors='coerce').fillna(0.0)
            cost_terms = list(dict.fromkeys(op_cost_cands + pen_fee_cands))
            total_direct_cost = pd.Series(0.0, index=df_fact.index)
            for cc in cost_terms:
                total_direct_cost = total_direct_cost + pd.to_numeric(df_fact[cc], errors='coerce').fillna(0.0)
            has_inr_clue = any("_inr" in c.lower() for c in [rev_c] + cost_terms)
            margin_col_name = "net_contribution_margin_inr" if has_inr_clue else "net_contribution_margin"
            df_fact[margin_col_name] = np.round(s_rev - total_direct_cost, 2)
            print(f"    [+] Synthesized physical transaction-level P&L column '{margin_col_name}' from ({rev_c} - {' - '.join(cost_terms)}).")

    # Strict Assertion Gates
    final_count = len(df_fact)
    print(f"[*] Evaluating assertion gates: initial={initial_count:,}, final={final_count:,}...")
    assert final_count == initial_count, f"Cartesian explosion detected! {final_count - initial_count:,} duplicate rows created!"
    
    dup_pks = int(df_fact.duplicated(subset=[primary_id_col]).sum())
    assert dup_pks == 0, f"Duplicate primary IDs detected in '{primary_id_col}'! Count: {dup_pks}"
    print("[+] All strict assertion gates PASSED: Exactly 0 Cartesian drift & 0 duplicate IDs.")

    # Cast key columns to string for PyArrow safety
    for col in df_fact.columns:
        if col.endswith('_id') or 'key' in col.lower() or col == primary_id_col:
            df_fact[col] = df_fact[col].astype(str)

    # Vectorized Arrow-safe string conversion preserving None nulls (never literal '<NA>')
    for col in df_fact.select_dtypes(include=['object', 'string']).columns:
        na_m = df_fact[col].isna()
        df_fact[col] = df_fact[col].astype(str).astype(object).where(~na_m, None)

    # Export Fact Parquet with ZSTD compression for compact disk & fast DuckDB scans
    fact_parquet_path = out_path / "bi_ready_fact.parquet"
    df_fact.to_parquet(fact_parquet_path, engine="pyarrow", compression="zstd", index=False)
    print(f"[+] Persisted Star Schema Parquet: {fact_parquet_path.name} ({len(df_fact):,} rows)")
    try:
        try:
            from .duckdb_streaming_engine import release_memory
        except ImportError:
            from duckdb_streaming_engine import release_memory
        release_memory()
    except Exception:
        pass

    total_time = round(time.time() - start_time, 2)
    summary = {
        "status": "PASSED",
        "total_runtime_sec": total_time,
        "fact_table": fact_table_name,
        "primary_key": primary_id_col,
        "initial_rows": initial_count,
        "final_fact_rows": final_count,
        "cartesian_drift": final_count - initial_count,
        "duplicate_ids": dup_pks,
        "dimension_tables_exported": dimension_exports
    }

    print("-" * 80)
    print(f"[+] Deterministic DAG Execution Completed in {total_time}s!")
    print("-" * 80 + "\n")
    return summary

if __name__ == "__main__":
    bp = sys.argv[1] if len(sys.argv) > 1 else "kaggle_complex_test/execution_blueprint.json"
    raw = sys.argv[2] if len(sys.argv) > 2 else "kaggle_complex_test/raw_data"
    out = sys.argv[3] if len(sys.argv) > 3 else "kaggle_complex_test/output_dag_test"
    if Path(bp).exists() and Path(raw).exists():
        res = execute_templated_pipeline(bp, raw, out)
        print("DAG Execution Result:", res["status"])
