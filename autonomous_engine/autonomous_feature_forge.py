"""
=============================================================================
DATAX-RAY V17 NEURO-SYMBOLIC COGNITIVE NEURONS — AUTONOMOUS FEATURE FORGE
=============================================================================
100% offline, zero-API, leak-proof feature synthesis cortex that gives DataX-Ray
the domain curiosity of a Senior Data Scientist across arbitrary unseen datasets:

  - Sub-Neuron 2.1: Date-Pair Lead-Time & Calendar Neuron
      Auto-subtracts paired date/timestamp columns (e.g. AppointmentDay -
      ScheduledDay -> WaitingDays, DeliveryDate - OrderDate -> DeliveryLeadDays)
      plus hour / day-of-week / weekend calendar decomposition.
  - Sub-Neuron 2.2: Geo Haversine Distance & Velocity Neuron
      Auto-computes great-circle km distance when Origin + Destination
      lat/lon pairs exist, and speed ratios when duration/flight-time exists.
  - Sub-Neuron 2.3: Causal Past-Only Entity History Neuron (STRICT ZERO LEAKAGE)
      For repeating entities (e.g. PatientId, CustomerId) alongside a timestamp,
      computes strictly-past event counts (< t) & days-since-previous visit
      using np.searchsorted over train-fitted timestamps (never touches `y`).
  - Sub-Neuron 2.4: Skew-Aware Log & Collinear Concept Grouping Neuron
      Adds clean log1p stabilization for heavily skewed non-negative metrics and
      registers collinear concept families (`WaitingDays` <-> `WaitBand`) so
      Stage 9 never misclassifies one half of a split concept as noise.
  - Cognitive Synapse Trace Emitter:
      Persists `cognitive_neuron_trace.json` recording fired neurons for audits.
=============================================================================
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

try:
    from .target_resolver import (
        is_index_artifact,
        is_pseudo_numeric_identifier,
        is_temporal_column,
    )
except ImportError:
    try:
        from target_resolver import (
            is_index_artifact,
            is_pseudo_numeric_identifier,
            is_temporal_column,
        )
    except ImportError:
        def is_index_artifact(col_name: str, series=None) -> bool:
            return str(col_name).lower() in ("index", "unnamed: 0")

        def is_pseudo_numeric_identifier(col_name: str, series=None) -> bool:
            return str(col_name).lower().endswith(("_id", "id", "_key", "_no", "_num"))

        def is_temporal_column(series=None, col_name: str = "") -> bool:
            return any(t in str(col_name).lower() for t in ("date", "time", "timestamp"))

try:
    from .column_semantic_profiler import is_identifier_column
except ImportError:
    try:
        from column_semantic_profiler import is_identifier_column
    except ImportError:
        def is_identifier_column(col_name: str, series=None) -> bool:
            return str(col_name).lower().endswith(("_id", "_key", "_uuid"))


def _slug(name: str) -> str:
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(name or "").strip()).lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")
    return s[:28] or "col"


def _parse_utc_datetime(series: pd.Series) -> pd.Series:
    try:
        if pd.api.types.is_datetime64_any_dtype(series):
            dt = pd.to_datetime(series, errors="coerce")
            if getattr(dt.dt, "tz", None) is None:
                return dt.dt.tz_localize("UTC")
            return dt.dt.tz_convert("UTC")
        # Never treat plain integers (e.g. Time = minutes 15..1439 or Excel integers) as nanoseconds 1970-01-01!
        if pd.api.types.is_numeric_dtype(series):
            return pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns, UTC]")
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            try:
                return pd.to_datetime(series, errors="coerce", utc=True, format="mixed")
            except TypeError:
                return pd.to_datetime(series, errors="coerce", utc=True)
    except Exception:
        return pd.Series(pd.NaT, index=series.index, dtype="datetime64[ns, UTC]")


def discretize_lead_time_for_causal(series: pd.Series) -> pd.Series:
    """
    Causal discretization helper for Simpson's Paradox auditing:
    Preserves exact `== 0` (same-day / zero-wait) stratum separately when >= 5% of
    valid rows equal 0, then splits positive values into informative quantile bands.
    """
    s = pd.to_numeric(series, errors="coerce")
    valid = s.dropna()
    out = pd.Series("Missing", index=series.index, dtype="object")
    if len(valid) < 30:
        return out
    zero_mask = s == 0
    pos_mask = s > 0
    zero_share = float((valid == 0).mean())
    if 0.05 <= zero_share <= 0.85 and int(pos_mask.sum()) >= 30:
        out.loc[zero_mask] = "0 (Same-Day / Zero)"
        pos_vals = s.loc[pos_mask]
        if int(pos_vals.nunique()) <= 6:
            # Small discrete positive levels (e.g. [4, 15, 30]): keep exact strata separate so confounding isn't pooled across heterogeneous levels!
            out.loc[pos_mask] = pos_vals.map(lambda v: f"{v:g}")
        else:
            try:
                q = min(4, max(2, int(pos_vals.nunique())))
                bins = pd.qcut(pos_vals, q=q, duplicates="drop")
                out.loc[pos_mask] = bins.astype(str)
            except Exception:
                med = float(pos_vals.median())
                out.loc[pos_mask & (s <= med)] = f"(0, {med:.1f}]"
                out.loc[pos_mask & (s > med)] = f">{med:.1f}"
    else:
        if int(valid.nunique()) <= 6:
            out.loc[valid.index] = valid.map(lambda v: f"{v:g}")
        else:
            try:
                bins = pd.qcut(valid, q=min(4, max(2, int(valid.nunique()))), duplicates="drop")
                out.loc[valid.index] = bins.astype(str)
            except Exception:
                med = float(valid.median())
                out.loc[s <= med] = f"<={med:.1f}"
                out.loc[s > med] = f">{med:.1f}"
    return out


class AutonomousFeatureForge:
    """
    Leak-proof, 100% target-free Feature Synthesis Cortex.
    Call `fit(df_train)` (or `fit_transform(df_train)`) and apply `transform(df_test)`
    without any data leakage from held-out splits or target labels.
    """

    def __init__(self, max_entity_history_keys: int = 120_000):
        self.max_entity_history_keys = max_entity_history_keys
        self.target_col: Optional[str] = None
        self.cost_col: Optional[str] = None
        self.fitted: bool = False
        self.forged_columns: List[str] = []
        self.feature_manifest: List[Dict[str, Any]] = []
        self.collinear_groups: Dict[str, List[str]] = {}

        # Internal learned specs (strictly target-free!)
        self._date_cols: List[str] = []
        self._date_pairs: List[Tuple[str, str, str, str, bool]] = []  # (col_later, col_earlier, diff_name, same_name, add_same)
        self._calendar_specs: List[Tuple[str, bool, bool, bool]] = []  # (col, has_hour, has_dow, has_wknd)
        self._geo_spec: Optional[Tuple[str, str, str, str, Optional[str]]] = None  # (o_lat, o_lon, d_lat, d_lon, dur_col)
        self._entity_spec: Optional[Tuple[str, str, Optional[str], str, str, Optional[str]]] = None
        self._entity_hist_map: Dict[str, np.ndarray] = {}
        self._log_cols: List[Tuple[str, str]] = []  # (src_col, dst_col)
        self._ratio_specs: List[Tuple[str, str, str, float, float]] = []  # (num_col, den_col, dst_col, lo, hi)

    def _detect_temporal_columns(self, df: pd.DataFrame, skip: set) -> Dict[str, pd.Series]:
        parsed: Dict[str, pd.Series] = {}
        n_rows = len(df)
        if n_rows > 3000:
            # Uniformly spaced sample across sorted/grouped datasets so dates at the tail aren't missed
            idx = np.linspace(0, n_rows - 1, 3000, dtype=int)
            df_s = df.iloc[idx]
        else:
            df_s = df
        for col in df.columns:
            if col in skip or is_index_artifact(col):
                continue
            ser = df_s[col]
            if not is_temporal_column(ser, col):
                continue
            dt_s = _parse_utc_datetime(ser)
            if float(dt_s.notna().mean()) >= 0.80 and int(dt_s.nunique(dropna=True)) >= 2:
                dt_full = _parse_utc_datetime(df[col])
                if float(dt_full.notna().mean()) >= 0.80 and int(dt_full.nunique(dropna=True)) >= 2:
                    parsed[col] = dt_full
        return parsed

    def _detect_geo_pair(self, df: pd.DataFrame, skip: set) -> Optional[Tuple[str, str, str, str, Optional[str]]]:
        o_lat = o_lon = d_lat = d_lon = None
        for col in df.columns:
            if col in skip or not pd.api.types.is_numeric_dtype(df[col]):
                continue
            cl = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", str(col)).lower()
            cl = re.sub(r"[.\-\s]+", "_", cl)
            toks = set(cl.split("_"))
            is_lat = ("lat" in toks or "latitude" in toks or "lat_deg" in cl)
            is_lon = ("lon" in toks or "lng" in toks or "longitude" in toks or "long" in toks)
            if not (is_lat or is_lon):
                continue
            is_orig = bool(toks & {"origin", "orig", "pickup", "from", "start", "source", "dep", "dept"})
            is_dest = bool(toks & {"dest", "destination", "dropoff", "to", "end", "target", "arr"})
            if is_orig and is_lat and o_lat is None:
                o_lat = col
            elif is_orig and is_lon and o_lon is None:
                o_lon = col
            elif is_dest and is_lat and d_lat is None:
                d_lat = col
            elif is_dest and is_lon and d_lon is None:
                d_lon = col
        if not (o_lat and o_lon and d_lat and d_lon):
            return None

        dur_col = None
        for col in df.columns:
            if col in skip or not pd.api.types.is_numeric_dtype(df[col]):
                continue
            cl = re.sub(r"[^a-z0-9]+", "_", str(col).lower())
            if any(k in cl for k in ("length", "duration", "elapsed", "flight_time", "air_time", "transit_hours", "transit_mins")):
                vals = pd.to_numeric(df[col], errors="coerce").dropna()
                if len(vals) >= 10 and float(vals.median()) > 0:
                    dur_col = col
                    break
        return (o_lat, o_lon, d_lat, d_lon, dur_col)

    def _detect_repeating_entity(self, df: pd.DataFrame, skip: set, dt_map: Dict[str, pd.Series]) -> Optional[Tuple[str, str, Optional[str]]]:
        if len(df) < 200 or not dt_map:
            return None
        n_rows = len(df)
        best_col = None
        best_score = -1.0
        for col in df.columns:
            if col in skip or is_index_artifact(col):
                continue
            cl = str(col).lower()
            is_id = bool(
                is_pseudo_numeric_identifier(col, df[col])
                or is_identifier_column(col, df[col])
                or cl.endswith(("_id", "id", "_key"))
            )
            if not is_id:
                continue
            nunq = int(df[col].nunique(dropna=True))
            ratio = nunq / max(1, n_rows)
            # Exclude 1:1 row primary keys (>= 0.90) & tiny low-cardinality enums (< 0.005)
            if not (0.005 <= ratio <= 0.85):
                continue
            vc = df[col].dropna().value_counts()
            repeat_share = float(vc[vc >= 2].sum() / max(1, n_rows))
            if repeat_share < 0.15:
                continue
            pref_boost = 0.25 if any(k in cl for k in ("patient", "customer", "user", "client", "member", "account", "passenger")) else 0.0
            score = repeat_share + pref_boost
            if score > best_score:
                best_score = score
                best_col = col
        if not best_col:
            return None

        # Prefer booking / scheduling timestamp (earliest median date) as history clock
        dt_items = [(c, s) for c, s in dt_map.items()]
        dt_items.sort(key=lambda kv: float(kv[1].dropna().astype("int64").median()))
        primary_dt = dt_items[0][0]
        service_dt = dt_items[1][0] if len(dt_items) >= 2 else dt_items[0][0]
        return (best_col, primary_dt, service_dt)

    def fit(
        self,
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        cost_col: Optional[str] = None,
    ) -> "AutonomousFeatureForge":
        self.target_col = target_col
        self.cost_col = cost_col
        self.forged_columns = []
        self.feature_manifest = []
        self.collinear_groups = {}
        self._date_cols = []
        self._date_pairs = []
        self._calendar_specs = []
        self._geo_spec = None
        self._entity_spec = None
        self._entity_hist_map = {}
        self._log_cols = []
        self._ratio_specs = []

        if df is None or len(df) < 20:
            self.fitted = True
            return self

        skip = {c for c in (target_col, cost_col, "_dx_y_bin", "_is_target_event") if c}
        # Also skip explicit synthetic target-leakage/post-event outcome columns
        for c in df.columns:
            cl = str(c).lower()
            if cl.startswith("dx_"):
                skip.add(c)

        # --- Sub-Neuron 2.1: Temporal & Date-Pair Lead-Time Discovery ---
        dt_map = self._detect_temporal_columns(df, skip)
        self._date_cols = list(dt_map.keys())
        used_names: set = set(df.columns)

        def _alloc_name(cand: str) -> str:
            base = cand[:56]
            out_n = base
            i = 2
            while out_n in used_names:
                out_n = f"{base}_{i}"
                i += 1
            used_names.add(out_n)
            return out_n

        # Pair temporal columns (up to 3 pairs)
        dcols = list(dt_map.keys())
        pair_count = 0
        for i in range(len(dcols)):
            for j in range(i + 1, len(dcols)):
                if pair_count >= 3:
                    break
                c1, c2 = dcols[i], dcols[j]
                dt1, dt2 = dt_map[c1], dt_map[c2]
                diff_12 = (dt2.dt.normalize() - dt1.dt.normalize()).dt.days
                valid_12 = diff_12.dropna()
                if len(valid_12) < 20 or valid_12.nunique() < 2:
                    continue
                if float(valid_12.median()) < 0:
                    c_earlier, c_later = c2, c1
                    diff_series = -diff_12
                else:
                    c_earlier, c_later = c1, c2
                    diff_series = diff_12
                # Only meaningful if non-negative span dominates >= 85%
                non_neg = diff_series[diff_series >= 0]
                if len(non_neg) < max(20, int(len(valid_12) * 0.85)):
                    continue
                diff_col = _alloc_name(f"dx_days_between_{_slug(c_later)}_{_slug(c_earlier)}")
                zero_share = float((non_neg == 0).mean())
                add_same = 0.02 <= zero_share <= 0.95
                same_col = _alloc_name(f"dx_same_day_{_slug(c_later)}_{_slug(c_earlier)}") if add_same else ""
                self._date_pairs.append((c_later, c_earlier, diff_col, same_col, add_same))
                self.forged_columns.append(diff_col)
                self.feature_manifest.append({
                    "column": diff_col,
                    "neuron": "DatePairLeadTimeNeuron",
                    "formula": f"({c_later}.date - {c_earlier}.date).days [>=0]",
                    "source_columns": [c_later, c_earlier],
                    "dtype": "float64",
                })
                if add_same:
                    self.forged_columns.append(same_col)
                    self.feature_manifest.append({
                        "column": same_col,
                        "neuron": "DatePairLeadTimeNeuron",
                        "formula": f"1 if {diff_col} == 0 else 0",
                        "source_columns": [c_later, c_earlier],
                        "dtype": "int64",
                    })
                    self.collinear_groups.setdefault(diff_col, []).append(same_col)
                    self.collinear_groups.setdefault(same_col, []).append(diff_col)
                pair_count += 1

        # Calendar hour / day-of-week / weekend on up to 2 most-informative date columns
        cal_cands = []
        for dc, dt_s in dt_map.items():
            h_unq = int(dt_s.dt.hour.nunique(dropna=True))
            d_unq = int(dt_s.dt.dayofweek.nunique(dropna=True))
            w_unq = int((dt_s.dt.dayofweek >= 5).nunique(dropna=True))
            score = (3 if h_unq >= 4 else 0) + (2 if d_unq >= 3 else 0)
            if score > 0:
                cal_cands.append((score, dc, h_unq >= 4, d_unq >= 3, w_unq == 2))
        cal_cands.sort(reverse=True)
        for _sc, dc, has_h, has_d, has_w in cal_cands[:2]:
            slug_dc = _slug(dc)
            cols_added = []
            if has_h:
                cn = _alloc_name(f"dx_{slug_dc}_hour")
                cols_added.append((cn, "hour", "int64"))
            if has_d:
                cn = _alloc_name(f"dx_{slug_dc}_dow")
                cols_added.append((cn, "dayofweek", "int64"))
            if has_w:
                cn = _alloc_name(f"dx_{slug_dc}_is_weekend")
                cols_added.append((cn, "is_weekend", "int64"))
            self._calendar_specs.append((dc, has_h, has_d, has_w, [x[0] for x in cols_added]))
            for cn, kind, dt_str in cols_added:
                self.forged_columns.append(cn)
                self.feature_manifest.append({
                    "column": cn,
                    "neuron": "CalendarDecompositionNeuron",
                    "formula": f"{dc}.{kind}",
                    "source_columns": [dc],
                    "dtype": dt_str,
                })

        # --- Sub-Neuron 2.2: Geo Haversine Distance & Speed Neuron ---
        geo_sp = self._detect_geo_pair(df, skip)
        if geo_sp is not None:
            o_lat, o_lon, d_lat, d_lon, dur_col = geo_sp
            dist_col = _alloc_name("dx_geo_distance_km")
            self.forged_columns.append(dist_col)
            self.feature_manifest.append({
                "column": dist_col,
                "neuron": "GeoHaversineNeuron",
                "formula": f"haversine_km({o_lat},{o_lon} -> {d_lat},{d_lon})",
                "source_columns": [o_lat, o_lon, d_lat, d_lon],
                "dtype": "float64",
            })
            spd_col = None
            if dur_col:
                spd_col = _alloc_name("dx_geo_speed_ratio")
                self.forged_columns.append(spd_col)
                self.feature_manifest.append({
                    "column": spd_col,
                    "neuron": "GeoHaversineNeuron",
                    "formula": f"{dist_col} / clip({dur_col}, 1.0)",
                    "source_columns": [o_lat, o_lon, d_lat, d_lon, dur_col],
                    "dtype": "float64",
                })
            self._geo_spec = (o_lat, o_lon, d_lat, d_lon, dur_col, dist_col, spd_col)

        # --- Sub-Neuron 2.3: Causal Past-Only Entity Behavioral History ---
        ent_sp = self._detect_repeating_entity(df, skip, dt_map)
        if ent_sp is not None:
            ent_col, pri_dt_col, svc_dt_col = ent_sp
            ts_ns = dt_map[pri_dt_col].astype("int64") // 1_000_000_000
            valid_ent = df[ent_col].notna() & dt_map[pri_dt_col].notna()
            if int(valid_ent.sum()) >= 50:
                ent_vals = df.loc[valid_ent, ent_col].astype(str).to_numpy()
                ts_vals = ts_ns.loc[valid_ent].to_numpy(dtype=np.int64)
                order = np.argsort(ts_vals, kind="mergesort")
                ent_sorted = ent_vals[order]
                ts_sorted = ts_vals[order]
                hist: Dict[str, np.ndarray] = {}
                for e_key, t_val in zip(ent_sorted, ts_sorted):
                    if e_key not in hist and len(hist) >= self.max_entity_history_keys:
                        continue
                    hist.setdefault(e_key, []).append(int(t_val))
                self._entity_hist_map = {k: np.asarray(v, dtype=np.int64) for k, v in hist.items()}

                eslug = _slug(ent_col)
                c_prior = _alloc_name(f"dx_{eslug}_prior_events")
                c_since = _alloc_name(f"dx_{eslug}_days_since_prev")
                c_samed = _alloc_name(f"dx_{eslug}_same_day_appts")
                self._entity_spec = (ent_col, pri_dt_col, svc_dt_col, c_prior, c_since, c_samed)
                for cname, fdesc, dtp in [
                    (c_prior, f"count({ent_col} events strictly before {pri_dt_col})", "int64"),
                    (c_since, f"days since previous {ent_col} event before {pri_dt_col}", "float64"),
                    (c_samed, f"concurrent {ent_col} records on same {svc_dt_col} date", "int64"),
                ]:
                    self.forged_columns.append(cname)
                    self.feature_manifest.append({
                        "column": cname,
                        "neuron": "CausalEntityHistoryNeuron",
                        "formula": fdesc,
                        "source_columns": [ent_col, pri_dt_col],
                        "dtype": dtp,
                    })

        # --- Sub-Neuron 2.4: Skew-Aware Log1p & Collinear Group Mapping ---
        df_tmp = self.transform(df, overwrite_existing=True, _apply_logs=False)
        log_cands: List[Tuple[float, str]] = []
        for col in df_tmp.columns:
            if col in skip or is_index_artifact(col) or is_pseudo_numeric_identifier(col, df_tmp[col]):
                continue
            cl = str(col).lower()
            if "log" in cl or cl.endswith(("_tier", "_bin", "_band", "_flag", "_hour", "_dow", "_weekend")):
                continue
            if not pd.api.types.is_numeric_dtype(df_tmp[col]):
                continue
            s_num = pd.to_numeric(df_tmp[col], errors="coerce").dropna()
            if len(s_num) < 50 or s_num.nunique() < 15 or float(s_num.min()) < 0:
                continue
            sk = float(s_num.skew())
            if sk > 3.0 and np.isfinite(sk):
                log_cands.append((sk, col))
        log_cands.sort(reverse=True)
        for _sk, src_c in log_cands[:2]:
            dst_c = _alloc_name(f"dx_log1p_{_slug(src_c)}")
            self._log_cols.append((src_c, dst_c))
            self.forged_columns.append(dst_c)
            self.feature_manifest.append({
                "column": dst_c,
                "neuron": "SkewStabilizationNeuron",
                "formula": f"log1p(max(0, {src_c}))",
                "source_columns": [src_c],
                "dtype": "float64",
            })
            self.collinear_groups.setdefault(src_c, []).append(dst_c)
            self.collinear_groups.setdefault(dst_c, []).append(src_c)

        # Register existing collinear band/tier/numeric pairs (e.g. WaitingDays <-> WaitBand)
        self._register_existing_collinear_pairs(df_tmp, skip)

        # --- Sub-Neuron 2.5: Bounded Algebraic Ratios (Zero y-Touch, Causal-Safe) ---
        geo_skip = set(self._geo_spec[:4]) if self._geo_spec else set()
        extra_budget = 2
        extra_used = 0
        raw_num_cols = [
            c for c in df.columns
            if c not in skip
            and c not in geo_skip
            and not is_index_artifact(c, df[c])
            and not is_pseudo_numeric_identifier(c, df[c])
            and pd.api.types.is_numeric_dtype(df[c])
        ]

        def _is_continuous_metric(series: pd.Series) -> bool:
            try:
                s = pd.to_numeric(series, errors="coerce").dropna()
                if len(s) < 20 or s.nunique() < 20:
                    return False
                if pd.api.types.is_integer_dtype(s):
                    uniq = s.unique()
                    if len(uniq) < 50:
                        return False
                    umin, umax = float(uniq.min()), float(uniq.max())
                    if 1900 <= umin <= umax <= 2100:
                        return False
                    if 0 <= umin <= umax <= 120 and (umax - umin) < 100:
                        return False
                return True
            except Exception:
                return False

        cont_cols = [c for c in raw_num_cols if _is_continuous_metric(df[c])]
        cont_cols.sort(key=lambda c: float(pd.to_numeric(df[c], errors="coerce").var() or 0.0), reverse=True)
        chosen_cont: List[str] = []
        for c in cont_cols:
            if len(chosen_cont) >= 4:
                break
            c_num = pd.to_numeric(df[c], errors="coerce")
            if not any(abs(float(c_num.corr(pd.to_numeric(df[sc], errors="coerce")) or 0.0)) > 0.95 for sc in chosen_cont):
                chosen_cont.append(c)

        max_ratios = min(2, extra_budget - extra_used)
        for idx_i, nc in enumerate(chosen_cont):
            if len(self._ratio_specs) >= max_ratios or extra_used >= extra_budget:
                break
            for dc in chosen_cont[idx_i + 1:]:
                if len(self._ratio_specs) >= max_ratios or extra_used >= extra_budget:
                    break
                num_s = pd.to_numeric(df[nc], errors="coerce")
                den_s = pd.to_numeric(df[dc], errors="coerce")
                ratio_s = num_s / np.clip(den_s, 1e-6, None)
                if ratio_s.nunique(dropna=True) <= 1 or float(ratio_s.var() or 0.0) < 1e-8:
                    continue
                r_num = float(ratio_s.corr(num_s) or 0.0)
                r_den = float(ratio_s.corr(den_s) or 0.0)
                if abs(r_num) >= 0.85 or abs(r_den) >= 0.85:
                    continue
                lo_b, hi_b = float(ratio_s.quantile(0.01)), float(ratio_s.quantile(0.99))
                dst_r = _alloc_name(f"dx_ratio_{_slug(str(nc))}_per_{_slug(str(dc))}")
                self._ratio_specs.append((nc, dc, dst_r, lo_b, hi_b))
                self.forged_columns.append(dst_r)
                self.feature_manifest.append({
                    "column": dst_r,
                    "neuron": "AlgebraicRatioNeuron",
                    "formula": f"clip({nc} / clip({dc}, 1e-6), q01, q99)",
                    "source_columns": [nc, dc],
                    "dtype": "float64",
                })
                extra_used += 1

        self.fitted = True
        return self

    def _register_existing_collinear_pairs(self, df: pd.DataFrame, skip: set) -> None:
        num_cols = [
            c for c in df.columns
            if c not in skip and pd.api.types.is_numeric_dtype(df[c]) and df[c].nunique(dropna=True) >= 6
        ]
        cat_cols = [
            c for c in df.columns
            if c not in skip and not pd.api.types.is_numeric_dtype(df[c]) and 2 <= df[c].nunique(dropna=True) <= 12
        ]
        # Pure stem matching + statistical eta-squared >= 0.65 (category explains >=65% variance of numeric!)
        sample_df = df.iloc[:min(len(df), 5000)]
        for cc in cat_cols:
            c_norm = _slug(cc).replace("band", "").replace("tier", "").replace("bucket", "").replace("group", "").strip("_")
            for nc in num_cols:
                n_norm = _slug(nc)
                name_hint = bool(
                    (c_norm and len(c_norm) >= 3 and (c_norm in n_norm or n_norm[:4] == c_norm[:4]))
                    or ("wait" in _slug(cc) and ("wait" in n_norm or "days_between" in n_norm))
                    or ("age" in _slug(cc) and "age" in n_norm)
                )
                if not name_hint:
                    continue
                vals = pd.to_numeric(sample_df[nc], errors="coerce")
                mask = vals.notna() & sample_df[cc].notna()
                if int(mask.sum()) < 30:
                    continue
                v_m = vals[mask]
                tot_var = float(v_m.var())
                if tot_var <= 1e-12:
                    continue
                grp_means = v_m.groupby(sample_df.loc[mask, cc].astype(str)).transform("mean")
                eta_sq = float(((grp_means - float(v_m.mean())) ** 2).mean() / tot_var)
                if eta_sq >= 0.40:
                    self.collinear_groups.setdefault(nc, [])
                    if cc not in self.collinear_groups[nc]:
                        self.collinear_groups[nc].append(cc)
                    self.collinear_groups.setdefault(cc, [])
                    if nc not in self.collinear_groups[cc]:
                        self.collinear_groups[cc].append(nc)

        # Also link numeric-numeric collinear pairs (|r| >= 0.85, excluding identical columns)
        if len(num_cols) >= 2:
            sub_num = sample_df[num_cols].apply(pd.to_numeric, errors="coerce")
            corr_m = sub_num.corr().abs()
            for i in range(len(num_cols)):
                for j in range(i + 1, len(num_cols)):
                    c1, c2 = num_cols[i], num_cols[j]
                    val_r = corr_m.loc[c1, c2]
                    if pd.notna(val_r) and float(val_r) >= 0.85:
                        self.collinear_groups.setdefault(c1, [])
                        if c2 not in self.collinear_groups[c1]:
                            self.collinear_groups[c1].append(c2)
                        self.collinear_groups.setdefault(c2, [])
                        if c1 not in self.collinear_groups[c2]:
                            self.collinear_groups[c2].append(c1)

    def transform(
        self,
        df: pd.DataFrame,
        overwrite_existing: bool = False,
        _apply_logs: bool = True,
    ) -> pd.DataFrame:
        if df is None or df.empty:
            return df.copy()
        out = df.copy()
        parsed_cache: Dict[str, pd.Series] = {}

        def _get_dt(col: str) -> Optional[pd.Series]:
            if col not in out.columns:
                return None
            if col not in parsed_cache:
                parsed_cache[col] = _parse_utc_datetime(out[col])
            return parsed_cache[col]

        # 2.1 Date-pair diffs
        for c_later, c_earlier, diff_col, same_col, add_same in self._date_pairs:
            if (diff_col in out.columns and not overwrite_existing) and (not add_same or same_col in out.columns):
                continue
            dt_l = _get_dt(c_later)
            dt_e = _get_dt(c_earlier)
            if dt_l is not None and dt_e is not None:
                diff = (dt_l.dt.normalize() - dt_e.dt.normalize()).dt.days.astype("float64")
                diff = diff.where(diff >= 0, np.nan)
                if diff_col not in out.columns or overwrite_existing:
                    out[diff_col] = diff
                if add_same and (same_col not in out.columns or overwrite_existing):
                    out[same_col] = (diff == 0).fillna(False).astype("int64")

        # Calendar decompositions
        for spec in self._calendar_specs:
            dc, has_h, has_d, has_w, col_names = spec
            dt_s = _get_dt(dc)
            if dt_s is None:
                continue
            idx = 0
            if has_h and idx < len(col_names):
                cn = col_names[idx]
                idx += 1
                if cn not in out.columns or overwrite_existing:
                    out[cn] = dt_s.dt.hour.fillna(-1).astype("int64")
            if has_d and idx < len(col_names):
                cn = col_names[idx]
                idx += 1
                if cn not in out.columns or overwrite_existing:
                    out[cn] = dt_s.dt.dayofweek.fillna(-1).astype("int64")
            if has_w and idx < len(col_names):
                cn = col_names[idx]
                if cn not in out.columns or overwrite_existing:
                    out[cn] = (dt_s.dt.dayofweek >= 5).fillna(False).astype("int64")

        # 2.2 Geo Haversine distance & speed (with strict physical coordinate bounds & Null-Island guard)
        if self._geo_spec is not None:
            o_lat, o_lon, d_lat, d_lon, dur_col, dist_col, spd_col = self._geo_spec
            if all(c in out.columns for c in (o_lat, o_lon, d_lat, d_lon)):
                if dist_col not in out.columns or overwrite_existing:
                    lat1_deg = pd.to_numeric(out[o_lat], errors="coerce").to_numpy(dtype=float)
                    lon1_deg = pd.to_numeric(out[o_lon], errors="coerce").to_numpy(dtype=float)
                    lat2_deg = pd.to_numeric(out[d_lat], errors="coerce").to_numpy(dtype=float)
                    lon2_deg = pd.to_numeric(out[d_lon], errors="coerce").to_numpy(dtype=float)
                    bad_geo = (
                        np.isnan(lat1_deg) | np.isnan(lon1_deg) | np.isnan(lat2_deg) | np.isnan(lon2_deg)
                        | (lat1_deg < -90.0) | (lat1_deg > 90.0) | (lat2_deg < -90.0) | (lat2_deg > 90.0)
                        | (lon1_deg < -180.0) | (lon1_deg > 180.0) | (lon2_deg < -180.0) | (lon2_deg > 180.0)
                        | ((np.abs(lat1_deg) < 1e-6) & (np.abs(lon1_deg) < 1e-6))
                        | ((np.abs(lat2_deg) < 1e-6) & (np.abs(lon2_deg) < 1e-6))
                    )
                    lat1 = np.radians(np.where(bad_geo, 0.0, lat1_deg))
                    lon1 = np.radians(np.where(bad_geo, 0.0, lon1_deg))
                    lat2 = np.radians(np.where(bad_geo, 0.0, lat2_deg))
                    lon2 = np.radians(np.where(bad_geo, 0.0, lon2_deg))
                    dlat = lat2 - lat1
                    dlon = lon2 - lon1
                    a = np.sin(dlat / 2.0) ** 2 + np.cos(lat1) * np.cos(lat2) * (np.sin(dlon / 2.0) ** 2)
                    a = np.clip(a, 0.0, 1.0)
                    dist_km = 6371.0 * 2.0 * np.arcsin(np.sqrt(a))
                    dist_km = np.where(bad_geo, np.nan, dist_km)
                    out[dist_col] = dist_km
                if spd_col and dur_col and dur_col in out.columns and (spd_col not in out.columns or overwrite_existing):
                    dur_v = np.clip(pd.to_numeric(out[dur_col], errors="coerce").to_numpy(dtype=float), 1.0, None)
                    out[spd_col] = pd.to_numeric(out[dist_col], errors="coerce").to_numpy(dtype=float) / dur_v

        # 2.3 Causal past-only entity history (strictly < ts using train-fitted sorted arrays!)
        if self._entity_spec is not None:
            ent_col, pri_dt_col, svc_dt_col, c_prior, c_since, c_samed = self._entity_spec
            if ent_col in out.columns and pri_dt_col in out.columns:
                need_hist = (c_prior not in out.columns or overwrite_existing) or (c_since not in out.columns or overwrite_existing)
                if need_hist:
                    dt_p = _get_dt(pri_dt_col)
                    ts_arr = (dt_p.astype("int64") // 1_000_000_000).to_numpy()
                    na_mask = dt_p.isna().to_numpy() | out[ent_col].isna().to_numpy()
                    ent_strs = out[ent_col].astype(str).tolist()
                    priors = np.zeros(len(out), dtype=np.int64)
                    since_days = np.full(len(out), np.nan, dtype=float)
                    hist_map = self._entity_hist_map
                    for idx, (ek, ts_v, is_na) in enumerate(zip(ent_strs, ts_arr, na_mask)):
                        if is_na:
                            continue
                        arr = hist_map.get(ek)
                        if arr is None or len(arr) == 0:
                            continue
                        pos = int(np.searchsorted(arr, int(ts_v), side="left"))
                        priors[idx] = pos
                        if pos > 0:
                            since_days[idx] = max(0.0, float(int(ts_v) - int(arr[pos - 1])) / 86400.0)
                    if c_prior not in out.columns or overwrite_existing:
                        out[c_prior] = priors
                    if c_since not in out.columns or overwrite_existing:
                        out[c_since] = since_days
                if (c_samed not in out.columns or overwrite_existing) and svc_dt_col and svc_dt_col in out.columns:
                    dt_s = _get_dt(svc_dt_col)
                    day_key = dt_s.dt.strftime("%Y-%m-%d").fillna("NA")
                    pair_key = out[ent_col].astype(str) + "|" + day_key
                    out[c_samed] = pair_key.map(pair_key.value_counts()).fillna(1).astype("int64")

        # 2.4 Skew-aware log1p + 2.5 Algebraic Ratios
        if _apply_logs:
            for src_c, dst_c in self._log_cols:
                if src_c in out.columns and (dst_c not in out.columns or overwrite_existing):
                    v = pd.to_numeric(out[src_c], errors="coerce")
                    out[dst_c] = np.log1p(np.clip(v, 0.0, None))
            for nc, dc, dst_r, lo_b, hi_b in self._ratio_specs:
                if nc in out.columns and dc in out.columns and (dst_r not in out.columns or overwrite_existing):
                    num_v = pd.to_numeric(out[nc], errors="coerce")
                    den_v = pd.to_numeric(out[dc], errors="coerce")
                    out[dst_r] = (num_v / np.clip(den_v, 1e-6, None)).clip(lo_b, hi_b)

        return out

    def fit_transform(
        self,
        df: pd.DataFrame,
        target_col: Optional[str] = None,
        cost_col: Optional[str] = None,
    ) -> pd.DataFrame:
        return self.fit(df, target_col=target_col, cost_col=cost_col).transform(df, overwrite_existing=True)


def emit_cognitive_neuron_trace(
    output_dir: Path | str,
    *,
    target_col: Optional[str] = None,
    target_polarity: Optional[str] = None,
    domain_consensus: Optional[Dict[str, Any]] = None,
    forged_manifest: Optional[List[Dict[str, Any]]] = None,
    simpson_reversals: Optional[List[Dict[str, Any]]] = None,
    ml_metrics: Optional[Dict[str, Any]] = None,
) -> Path:
    """Persists `cognitive_neuron_trace.json` recording all active V17 Cognitive Neurons."""
    out_p = Path(output_dir)
    out_p.mkdir(parents=True, exist_ok=True)
    trace = {
        "schema_version": "V17.0-Cognitive-Neurons",
        "neurons": {
            "neuron_1_target_intent_cortex": {
                "active": bool(target_col),
                "resolved_target": target_col,
                "target_polarity": target_polarity,
            },
            "neuron_2_autonomous_feature_forge": {
                "active": bool(forged_manifest),
                "forged_feature_count": len(forged_manifest or []),
                "features": list(forged_manifest or []),
            },
            "neuron_3_cmh_simpson_cortex": {
                "active": bool(simpson_reversals),
                "confirmed_reversals_count": len(simpson_reversals or []),
                "reversals": list(simpson_reversals or [])[:5],
            },
            "neuron_4_domain_world_consensus": dict(domain_consensus or {}),
            "neuron_5_predictive_ml_stack": dict(ml_metrics or {}),
        },
    }
    dest = out_p / "cognitive_neuron_trace.json"
    dest.write_text(json.dumps(trace, indent=2, default=str), encoding="utf-8")
    return dest
