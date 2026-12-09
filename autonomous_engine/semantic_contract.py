"""
=============================================================================
SINGLE SEMANTIC CONTRACT (DataX-Ray 360 — Stage 4.5 Single Source of Truth)
=============================================================================
Resolves canonical target, target polarity, financial semantic ledger,
column semantics, and post-event feature governance ONCE right after Stage 4
and persists `semantic_contract.json` inside the run's artifacts directory.

Every downstream consumer (Stage 5, Stage 6, Stage 7, Business Action Exporter,
Canonical Evidence Graph, Conversational Q&A, Anti-Hallucination Guard) reads
the frozen contract instead of re-deriving conflicting semantic truths.
Never imports Stage 5/6/7 or API modules (zero circular dependencies).
=============================================================================
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

try:
    from .common_utils import FACT_PARQUET_FILENAME, locate_primary_fact_parquet
    from .column_semantic_profiler import profile_dataframe_semantics
    from .feature_governance import build_feature_governance_registry
    from .financial_semantic_ledger import resolve_financial_semantic_ledger
    from .safe_math_and_json_guard import atomic_write_json
    from .target_resolver import resolve_canonical_target_and_cost
except ImportError:
    from common_utils import FACT_PARQUET_FILENAME, locate_primary_fact_parquet
    from column_semantic_profiler import profile_dataframe_semantics
    from feature_governance import build_feature_governance_registry
    from financial_semantic_ledger import resolve_financial_semantic_ledger
    from safe_math_and_json_guard import atomic_write_json
    from target_resolver import resolve_canonical_target_and_cost


def _clean_contract_json(obj: Any) -> Any:
    """Sanitizes numpy/pandas scalars for JSON while strictly preserving booleans."""
    if isinstance(obj, dict):
        return {str(k): _clean_contract_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean_contract_json(v) for v in obj]
    if isinstance(obj, (bool, np.bool_)):
        return bool(obj)
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        if np.isnan(obj) or np.isinf(obj):
            return None
        return float(obj)
    if isinstance(obj, np.ndarray):
        return _clean_contract_json(obj.tolist())
    try:
        if pd.isna(obj):
            return None
    except Exception:
        pass
    return obj


SEMANTIC_CONTRACT_FILENAME = "semantic_contract.json"
SEMANTIC_CONTRACT_VERSION = "1.0"

_BLUEPRINT_SEMANTIC_KEYS = (
    "target_metric",
    "target_override",
    "cost_override",
    "target_variable_candidate",
    "target_polarity",
    "region_profile",
    "business_category",
    "fact_table",
    "primary_id_column",
)


def _locate_primary_fact_parquet(out_dir: Path) -> Optional[Path]:
    """Locates the canonical Stage 4 physical fact parquet inside `out_dir`."""
    return locate_primary_fact_parquet(out_dir, allow_legacy=True)


def _compute_file_sha256_prefix(path: Optional[Path], length: int = 16) -> Optional[str]:
    if not path or not path.exists():
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()[:length]


def _compute_blueprint_semantic_signature(blueprint: Optional[Dict[str, Any]]) -> str:
    if not isinstance(blueprint, dict) or not blueprint:
        return ""
    payload = {k: blueprint.get(k) for k in _BLUEPRINT_SEMANTIC_KEYS if k in blueprint and blueprint.get(k) is not None}
    raw = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def _extract_base_columns(df: pd.DataFrame) -> List[str]:
    return [
        str(c) for c in df.columns
        if str(c) != "_is_target_event" and not str(c).endswith("_tier")
    ]


def _compute_sample_content_digest(df: pd.DataFrame, base_cols: List[str]) -> str:
    """Computes a lightweight deterministic digest on base columns to catch in-memory mutations."""
    if df is None or len(df) == 0 or not base_cols:
        return "empty"
    cols = [c for c in base_cols if c in df.columns]
    n = len(df)
    idx = sorted({0, min(n - 1, max(0, n // 2)), n - 1})
    sample = df.iloc[idx][cols]
    raw = f"{n}|{len(cols)}|{cols}|{sample.to_json(orient='values', default_handler=str)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def build_and_persist_semantic_contract(
    output_dir: str | Path,
    df_fact: Optional[pd.DataFrame] = None,
    blueprint: Optional[Dict[str, Any]] = None,
    fact_parquet_path: Optional[str | Path] = None,
    region_profile: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Computes and persists `semantic_contract.json` once for `output_dir`.
    Locks target resolution, polarity, financial ledger, domain semantics,
    and feature governance as the Single Source of Truth.
    """
    out = Path(output_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    parquet_path = Path(fact_parquet_path).resolve() if fact_parquet_path else _locate_primary_fact_parquet(out)
    if df_fact is None:
        if not parquet_path or not parquet_path.exists():
            raise FileNotFoundError(f"No Parquet fact table found in {out} to build semantic contract.")
        df_fact = pd.read_parquet(parquet_path)

    if blueprint is None:
        for bp_cand in (out / "execution_blueprint.json", out.parent / "execution_blueprint.json"):
            if bp_cand.exists():
                try:
                    loaded_bp = json.loads(bp_cand.read_text(encoding="utf-8"))
                    if isinstance(loaded_bp, dict):
                        blueprint = loaded_bp
                        break
                except Exception:
                    pass

    canonical = resolve_canonical_target_and_cost(
        df_fact,
        blueprint=blueprint,
        region_profile=region_profile,
    )
    s_bin = canonical.get("binary_target")
    target_col = canonical.get("target_col")
    cost_col = canonical.get("cost_col")
    target_polarity = canonical.get("target_polarity")

    fin_ledger = resolve_financial_semantic_ledger(
        df_fact=df_fact,
        binary_target=s_bin,
        target_col=target_col,
        cost_col=cost_col,
        canonical=canonical,
        target_polarity=target_polarity,
    )

    filename_hint = str((blueprint or {}).get("project_title") or (blueprint or {}).get("fact_table") or "")
    semantics = profile_dataframe_semantics(
        df_fact,
        target_col=target_col,
        blueprint=blueprint,
        filename=filename_hint,
    )
    feat_gov = build_feature_governance_registry(
        df_fact,
        target_col=target_col,
        binary_target=s_bin,
        cost_col=cost_col,
    )

    canonical_meta = {k: v for k, v in canonical.items() if k != "binary_target"}
    canonical_meta["target_event_count"] = int(s_bin.sum()) if s_bin is not None else 0
    canonical_meta["target_event_rate_pct"] = (
        round(float(s_bin.mean() * 100.0), 4) if (s_bin is not None and len(df_fact) > 0) else 0.0
    )

    base_cols = _extract_base_columns(df_fact)
    eff_region = region_profile or (blueprint.get("region_profile") if isinstance(blueprint, dict) else None)

    col_roles = {
        str(col): str((prof or {}).get("role") or "UNKNOWN")
        for col, prof in (semantics.get("columns") or {}).items()
    }
    column_semantics = {
        "domain_contract": semantics.get("domain_contract") or {},
        "column_roles": col_roles,
        "monetary_candidates": list(semantics.get("monetary_candidates") or []),
        "controllable_levers": list(semantics.get("controllable_levers") or []),
        "immutable_geo_cols": list(semantics.get("immutable_geo_cols") or []),
        "identifier_cols": list(semantics.get("identifier_cols") or []),
        "time_encoded_cols": list(semantics.get("time_encoded_cols") or []),
    }

    contract = {
        "contract_version": SEMANTIC_CONTRACT_VERSION,
        "fingerprint": {
            "parquet_name": parquet_path.name if parquet_path else None,
            "parquet_sha256": _compute_file_sha256_prefix(parquet_path),
            "row_count": int(len(df_fact)),
            "base_columns": base_cols,
            "base_content_digest": _compute_sample_content_digest(df_fact, base_cols),
            "blueprint_signature": _compute_blueprint_semantic_signature(blueprint),
            "region_profile": eff_region,
        },
        "canonical": canonical_meta,
        "financial_semantic_ledger": fin_ledger,
        "column_semantics": column_semantics,
        "feature_governance": feat_gov,
    }

    contract_clean = _clean_contract_json(contract)
    atomic_write_json(out / SEMANTIC_CONTRACT_FILENAME, contract_clean, indent=2)
    return contract_clean


def load_semantic_contract(
    output_dir: Optional[str | Path],
    df_fact: Optional[pd.DataFrame] = None,
    blueprint: Optional[Dict[str, Any]] = None,
    fact_parquet_path: Optional[str | Path] = None,
    region_profile: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Loads `semantic_contract.json` if present and still matches the physical
    fact table and semantic blueprint overrides. Returns `None` if missing or stale.
    """
    if not output_dir:
        return None
    out = Path(output_dir).resolve()
    contract_path = out / SEMANTIC_CONTRACT_FILENAME
    if not contract_path.exists():
        return None

    try:
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
    except Exception:
        return None

    if not isinstance(contract, dict) or contract.get("contract_version") != SEMANTIC_CONTRACT_VERSION:
        return None

    fp = contract.get("fingerprint") or {}
    canon = contract.get("canonical") or {}

    if blueprint is not None:
        expected_bp_sig = _compute_blueprint_semantic_signature(blueprint)
        if fp.get("blueprint_signature") != expected_bp_sig:
            return None

    if region_profile is not None and fp.get("region_profile") != region_profile:
        return None

    parquet_path = Path(fact_parquet_path).resolve() if fact_parquet_path else _locate_primary_fact_parquet(out)
    stored_sha = fp.get("parquet_sha256")
    if stored_sha and parquet_path and parquet_path.exists():
        if _compute_file_sha256_prefix(parquet_path) != stored_sha:
            return None

    if df_fact is not None:
        if fp.get("row_count") != int(len(df_fact)):
            return None
        df_cols = set(str(c) for c in df_fact.columns)
        t_col = canon.get("target_col")
        c_col = canon.get("cost_col")
        if t_col and t_col not in df_cols:
            return None
        if c_col and c_col not in df_cols:
            return None
        stored_base_cols = fp.get("base_columns") or []
        if stored_base_cols and not all(c in df_cols for c in stored_base_cols):
            return None
        stored_digest = fp.get("base_content_digest")
        if stored_digest and stored_base_cols:
            if _compute_sample_content_digest(df_fact, stored_base_cols) != stored_digest:
                return None

    return contract


def resolve_canonical_with_contract(
    df_fact: pd.DataFrame,
    output_dir: Optional[str | Path] = None,
    blueprint: Optional[Dict[str, Any]] = None,
    region_profile: Optional[str] = None,
    raw_source_cols: Optional[set] = None,
) -> Dict[str, Any]:
    """
    Reads canonical target/cost/currency truth from `semantic_contract.json` when
    valid, falling back cleanly to `resolve_canonical_target_and_cost` otherwise.
    """
    contract = load_semantic_contract(
        output_dir=output_dir,
        df_fact=df_fact,
        blueprint=blueprint,
        region_profile=region_profile,
    )
    if not contract or not isinstance(contract.get("canonical"), dict):
        return resolve_canonical_target_and_cost(
            df_fact,
            blueprint=blueprint,
            raw_source_cols=raw_source_cols,
            region_profile=region_profile,
        )

    canon_meta = dict(contract["canonical"])
    target_count = canon_meta.get("target_event_count")
    s_bin: Optional[pd.Series] = None

    if "_is_target_event" in df_fact.columns and target_count is not None:
        cand_bin = pd.to_numeric(df_fact["_is_target_event"], errors="coerce").fillna(0).astype(int)
        if len(cand_bin) == len(df_fact) and int(cand_bin.sum()) == int(target_count):
            s_bin = cand_bin

    if s_bin is None:
        eff_bp = dict(blueprint) if isinstance(blueprint, dict) else {}
        if canon_meta.get("target_col") and "target_override" not in eff_bp:
            eff_bp["target_override"] = canon_meta["target_col"]
        if canon_meta.get("cost_col") and "cost_override" not in eff_bp:
            eff_bp["cost_override"] = canon_meta["cost_col"]
        if canon_meta.get("target_polarity") and "target_polarity" not in eff_bp:
            eff_bp["target_polarity"] = canon_meta["target_polarity"]
        eff_region = region_profile if region_profile is not None else (contract.get("fingerprint") or {}).get("region_profile")
        fresh = resolve_canonical_target_and_cost(
            df_fact,
            blueprint=eff_bp or blueprint,
            raw_source_cols=raw_source_cols,
            region_profile=eff_region,
        )
        s_bin = fresh["binary_target"]

    canon_meta["binary_target"] = s_bin
    canon_meta["_from_semantic_contract"] = True
    return canon_meta


def resolve_financial_ledger_with_contract(
    df_fact: pd.DataFrame,
    binary_target: pd.Series,
    target_col: Optional[str],
    cost_col: Optional[str],
    canonical: Optional[Dict[str, Any]] = None,
    output_dir: Optional[str | Path] = None,
    target_polarity: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Reads `financial_semantic_ledger` from `semantic_contract.json` when valid
    and matching `target_col`/`cost_col`; falls back to computing it otherwise.
    """
    contract = load_semantic_contract(output_dir=output_dir, df_fact=df_fact)
    if contract and isinstance(contract.get("financial_semantic_ledger"), dict):
        c_meta = contract.get("canonical") or {}
        if c_meta.get("target_col") == target_col and c_meta.get("cost_col") == cost_col:
            ledger = dict(contract["financial_semantic_ledger"])
            ledger["_from_semantic_contract"] = True
            return ledger

    return resolve_financial_semantic_ledger(
        df_fact=df_fact,
        binary_target=binary_target,
        target_col=target_col,
        cost_col=cost_col,
        canonical=canonical,
        target_polarity=target_polarity,
    )
