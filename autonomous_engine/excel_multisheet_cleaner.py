"""
=============================================================================
DATAX-RAY V8.0: MESSY MULTI-SHEET EXCEL AUTO-MERGER & CLEANER
=============================================================================
Solves real-world Indian MSME / Tally / D2C messy spreadsheet chaos:
1. Reads ALL sheets of a multi-tab Excel workbook (.xlsx / .xls), e.g.,
   `Jan`, `Feb`, `Mar` or multiple branch tabs.
2. Runs per-sheet `detect_optimal_header_row()` to skip merged banner/title
   rows and blank top rows automatically.
3. Standardizes messy shorthand headers (`Amt.` -> `amount`, `Cust Nm` ->
   `customer_name`, `Inv Dt` -> `invoice_date`, `Qty` -> `quantity`, etc.).
4. Strips Tally/SAP/Marg footer summary rows (`Grand Total`, `Sub Total`,
   `Closing Balance`) via `strip_accounting_summary_rows()` so totals are
   NEVER double-counted.
5. Cleans accounting string formats (`₹ 1,25,000.00`, `(450.00)`, `5000 Dr/Cr`)
   via `clean_accounting_series()`.
6. Drops exact duplicate rows safely (reporting exact removed count), merges
   schema-compatible tabs (tagging `_source_sheet`), skips non-tabular cover
   or pivot-summary tabs cleanly, and emits a transparent bilingual Cleaning
   Audit Receipt.
=============================================================================
"""

from __future__ import annotations

import io
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

try:
    from .accounting_cleaners import (
        clean_accounting_series,
        strip_accounting_summary_rows,
    )
    from .robust_excel_scanner import detect_optimal_header_row
except ImportError:
    from accounting_cleaners import (
        clean_accounting_series,
        strip_accounting_summary_rows,
    )
    from robust_excel_scanner import detect_optimal_header_row


_HEADER_SYNONYM_MAP: Dict[str, str] = {
    "amt": "amount",
    "amt.": "amount",
    "bill amt": "amount",
    "bill_amt": "amount",
    "inv amt": "amount",
    "net amt": "net_amount",
    "tot amt": "total_amount",
    "total amt": "total_amount",
    "cust nm": "customer_name",
    "cust name": "customer_name",
    "cust_nm": "customer_name",
    "party nm": "party_name",
    "party": "party_name",
    "dt": "date",
    "dt.": "date",
    "inv dt": "invoice_date",
    "inv_dt": "invoice_date",
    "bill dt": "bill_date",
    "ord dt": "order_date",
    "qty": "quantity",
    "qty.": "quantity",
    "pcs": "quantity",
    "nos": "quantity",
    "inv no": "invoice_no",
    "inv no.": "invoice_no",
    "bill no": "bill_no",
    "bill no.": "bill_no",
    "ord id": "order_id",
    "mob": "phone",
    "mob no": "phone",
    "ph": "phone",
    "bal": "balance_due",
    "bal due": "balance_due",
    "os amt": "outstanding_amount",
    "o/s": "outstanding_amount",
    "o/s amt": "outstanding_amount",
    "pmt mode": "payment_mode",
    "pay mode": "payment_mode",
    "st": "status",
    "sts": "status",
}

_SUMMARY_SHEET_TOKENS = ("summary", "overview", "cover", "readme", "notes", "dashboard", "pivot", "chart", "index")


def standardize_column_name(raw_col: Any, idx: int) -> Tuple[str, Optional[Tuple[str, str]]]:
    """Normalizes ugly Excel header names & maps common MSME shorthand cleanly."""
    s_raw = str(raw_col or "").strip()
    if not s_raw or s_raw.lower().startswith("unnamed:"):
        return f"column_{idx + 1}", None
    s_clean = re.sub(r"\s+", " ", s_raw).strip()
    low_key = s_clean.lower()
    if low_key in _HEADER_SYNONYM_MAP:
        mapped = _HEADER_SYNONYM_MAP[low_key]
        return mapped, (s_raw, mapped) if s_raw != mapped else None

    # Clean snake_case while keeping readable alphanumeric characters
    snake = re.sub(r"[^a-zA-Z0-9]+", "_", low_key).strip("_")
    if not snake:
        return f"column_{idx + 1}", None
    if snake in _HEADER_SYNONYM_MAP:
        mapped = _HEADER_SYNONYM_MAP[snake]
        return mapped, (s_raw, mapped) if s_raw != mapped else None
    return snake, (s_raw, snake) if s_raw != snake else None


def _dedupe_columns(cols: List[str]) -> List[str]:
    seen: Dict[str, int] = {}
    out: List[str] = []
    for c in cols:
        if c not in seen:
            seen[c] = 1
            out.append(c)
        else:
            seen[c] += 1
            out.append(f"{c}_{seen[c]}")
    return out


def clean_and_merge_excel_workbook(
    file_path: Path,
    *,
    deduplicate_rows: bool = True,
    max_sheets: int = 36,
) -> Dict[str, Any]:
    """
    Autonomously inspects, cleans, standardizes, deduplicates, and merges
    compatible tabs of a messy multi-sheet Excel workbook into one clean DataFrame.
    """
    t0 = time.perf_counter()
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")

    with pd.ExcelFile(path) as xl:
        sheet_names = list(xl.sheet_names)[:max_sheets]
    if not sheet_names:
        raise ValueError("Workbook contains zero sheets.")

    parsed_sheets: List[Dict[str, Any]] = []
    skipped_sheets: List[Dict[str, Any]] = []
    header_renames: Dict[str, str] = {}
    total_raw_rows = 0
    total_subtotals_removed = 0
    total_empty_rows_removed = 0

    for sh in sheet_names:
        try:
            hdr_row = detect_optimal_header_row(path, max_scan_rows=15, sheet_name=sh)
            df_sh = pd.read_excel(path, sheet_name=sh, header=hdr_row)
        except Exception as exc:
            skipped_sheets.append({"sheet": sh, "reason": f"Unreadable tab: {exc}"})
            continue

        # Drop completely empty columns & rows
        raw_len = len(df_sh)
        total_raw_rows += raw_len
        df_sh = df_sh.dropna(how="all", axis=1)
        df_before_empty = len(df_sh)
        df_sh = df_sh.dropna(how="all", axis=0).reset_index(drop=True)
        total_empty_rows_removed += max(0, df_before_empty - len(df_sh))

        if df_sh.empty or len(df_sh.columns) < 2:
            skipped_sheets.append({"sheet": sh, "reason": "Empty or non-tabular sheet (< 2 columns)."})
            continue

        # Standardize column names
        new_cols: List[str] = []
        for c_idx, c_raw in enumerate(df_sh.columns):
            norm_c, rename_pair = standardize_column_name(c_raw, c_idx)
            new_cols.append(norm_c)
            if rename_pair:
                header_renames[rename_pair[0]] = rename_pair[1]
        df_sh.columns = _dedupe_columns(new_cols)

        # Strip Tally/SAP subtotal & grand-total footer rows
        len_before_sub = len(df_sh)
        df_sh = strip_accounting_summary_rows(df_sh)
        sub_removed = max(0, len_before_sub - len(df_sh))
        total_subtotals_removed += sub_removed

        if df_sh.empty:
            skipped_sheets.append({"sheet": sh, "reason": "Only summary/footer rows present."})
            continue

        # Clean accounting number strings vectorized per column
        for c in df_sh.columns:
            try:
                df_sh[c] = clean_accounting_series(df_sh[c])
            except Exception:
                pass

        is_summary_named = any(tok in str(sh).lower() for tok in _SUMMARY_SHEET_TOKENS)
        parsed_sheets.append({
            "sheet": sh,
            "df": df_sh,
            "cols_set": set(df_sh.columns),
            "rows": len(df_sh),
            "header_row_skipped": int(hdr_row),
            "subtotals_removed": sub_removed,
            "is_summary_named": is_summary_named,
        })

    if not parsed_sheets:
        raise ValueError("No clean tabular sheets found inside the workbook.")

    # Pick anchor schema: largest non-summary sheet (or largest sheet if all named summary)
    non_sum = [s for s in parsed_sheets if not s["is_summary_named"]]
    anchor_pool = non_sum if non_sum else parsed_sheets
    anchor = max(anchor_pool, key=lambda x: (x["rows"], len(x["cols_set"])))
    anchor_cols = anchor["cols_set"]

    merged_frames: List[pd.DataFrame] = []
    merged_meta: List[Dict[str, Any]] = []
    for item in parsed_sheets:
        overlap = len(item["cols_set"] & anchor_cols) / max(len(anchor_cols | item["cols_set"]), 1)
        if item["sheet"] == anchor["sheet"] or (overlap >= 0.50 and not item["is_summary_named"]):
            frame = item["df"].copy()
            if len(parsed_sheets) > 1:
                frame["_source_sheet"] = str(item["sheet"])
            merged_frames.append(frame)
            merged_meta.append({
                "sheet": item["sheet"],
                "rows_kept": item["rows"],
                "header_rows_skipped": item["header_row_skipped"],
                "subtotals_removed": item["subtotals_removed"],
                "schema_overlap_pct": round(overlap * 100.0, 1),
            })
        else:
            skipped_sheets.append({
                "sheet": item["sheet"],
                "reason": f"Non-matching schema ({overlap * 100:.0f}% overlap) or summary cover tab.",
            })

    merged_df = pd.concat(merged_frames, ignore_index=True, sort=False)

    # Deduplicate exact duplicate transaction rows (ignoring _source_sheet)
    dup_removed = 0
    if deduplicate_rows and len(merged_df) > 1:
        dedupe_cols = [c for c in merged_df.columns if c != "_source_sheet"]
        before_d = len(merged_df)
        merged_df = merged_df.drop_duplicates(subset=dedupe_cols, keep="first").reset_index(drop=True)
        dup_removed = max(0, before_d - len(merged_df))

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    n_merged = len(merged_meta)
    n_final = int(len(merged_df))

    summary_en = (
        f"Merged {n_merged} of {len(sheet_names)} Excel sheet(s) into {n_final:,} clean rows "
        f"(removed {total_subtotals_removed:,} subtotal/total rows, {dup_removed:,} exact duplicates, "
        f"and standardized {len(header_renames)} shorthand headers)."
    )
    summary_hi = (
        f"{len(sheet_names)} में से {n_merged} Excel शीट जोड़कर {n_final:,} साफ़ रिकॉर्ड बनाए "
        f"({total_subtotals_removed:,} टोटल/सबटोटल पंक्तियाँ और {dup_removed:,} डुप्लीकेट हटाए, "
        f"{len(header_renames)} कॉलम नाम ठीक किए)।"
    )

    # Preview rows JSON-safe
    prev_df = merged_df.head(5).copy()
    preview_rows = [
        {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else str(v) if not isinstance(v, (int, float, bool)) else v)) for k, v in row.items()}
        for row in prev_df.to_dict(orient="records")
    ]

    csv_buf = io.StringIO()
    merged_df.to_csv(csv_buf, index=False)

    return {
        "status": "cleaned",
        "filename": path.name,
        "cleaned_filename": f"{path.stem}_cleaned_merged.csv",
        "dataframe": merged_df,
        "cleaned_csv_text": csv_buf.getvalue(),
        "receipt": {
            "sheets_scanned": len(sheet_names),
            "sheets_merged": n_merged,
            "sheets_skipped": len(skipped_sheets),
            "rows_raw_total": int(total_raw_rows),
            "empty_rows_removed": int(total_empty_rows_removed),
            "subtotal_rows_removed": int(total_subtotals_removed),
            "duplicate_rows_removed": int(dup_removed),
            "rows_final": n_final,
            "columns_final": list(merged_df.columns),
            "columns_standardized": [
                {"from": k, "to": v} for k, v in list(header_renames.items())[:25]
            ],
            "merged_sheets": merged_meta,
            "skipped_sheets": skipped_sheets,
            "preview_rows": preview_rows,
            "summary_en": summary_en,
            "summary_hi": summary_hi,
            "runtime_ms": elapsed_ms,
        },
    }


__all__ = ["clean_and_merge_excel_workbook", "standardize_column_name"]
