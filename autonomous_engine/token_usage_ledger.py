"""
=============================================================================
DATAX-RAY PERSISTENT API TOKEN USAGE LEDGER & LEAST-PRIVILEGE VIEWER AUTH
=============================================================================
Stores per-call LLM telemetry (`prompt_tokens`, `output_tokens`, `thoughts_tokens`,
`total_tokens`, `cost_usd`, `cost_inr`, `latency_sec`, opaque `key_slot`) via
`DatabaseAdapter` (zero-config SQLite WAL + Cloud PostgreSQL 16 parity) so the
owner can audit daily, 7-day, 30-day, monthly, and custom-range spend.

Security Design (Least Privilege & Customer Isolation):
  - Dedicated read-only secret: `DATAXRAY_USAGE_VIEWER_KEY` (`dx_usage_ro_...`).
  - Signs read-only HTTP-only session tokens (`dxu1.<payload>.<sig>`) strictly
    scoped to `usage_telemetry_readonly`.
  - Has ZERO authority over customer tenants, workspaces, jobs, DB backups, or
    any settings/mutation route, and is fail-closed when unconfigured.
=============================================================================
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    from .db_adapter import DatabaseAdapter
except ImportError:
    from db_adapter import DatabaseAdapter  # type: ignore

_ENGINE_DIR = Path(__file__).resolve().parent
_WORKSPACE_ROOT = _ENGINE_DIR.parent if _ENGINE_DIR.name == "autonomous_engine" else _ENGINE_DIR

USAGE_VIEWER_ENV_VAR = "DATAXRAY_USAGE_VIEWER_KEY"
USAGE_VIEWER_COOKIE_NAME = "dx_usage_ro_session"
USAGE_VIEWER_TOKEN_PREFIX = "dxu1."
USAGE_VIEWER_SCOPE = "usage_telemetry_readonly"

_LEDGER_CACHE_LOCK = threading.Lock()
_LEDGER_INSTANCES: Dict[str, "TokenUsageLedger"] = {}


def _load_usage_viewer_key_from_dotenv(env_path: Optional[Path] = None) -> str:
    target = Path(env_path) if env_path is not None else (_WORKSPACE_ROOT / ".env")
    if not target.exists():
        return ""
    try:
        for raw_line in target.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == USAGE_VIEWER_ENV_VAR:
                val = v.strip()
                if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                    val = val[1:-1]
                return val.strip()
    except Exception:
        return ""
    return ""


def resolve_configured_usage_viewer_key(expected_override: Optional[str] = None) -> str:
    if expected_override is not None:
        return str(expected_override).strip()
    env_val = str(os.environ.get(USAGE_VIEWER_ENV_VAR, "") or "").strip()
    if env_val:
        return env_val
    return _load_usage_viewer_key_from_dotenv()


def generate_usage_viewer_key() -> str:
    """Generates a 256-bit dedicated read-only usage dashboard viewer key."""
    return f"dx_usage_ro_{secrets.token_hex(32)}"


def ensure_env_usage_viewer_key(
    env_path: Optional[Path] = None,
    rotate: bool = False,
) -> Tuple[str, bool]:
    """
    Ensures `DATAXRAY_USAGE_VIEWER_KEY` exists in `.env` (or rotates it cleanly).
    Updates ONLY `DATAXRAY_USAGE_VIEWER_KEY` and leaves every other line untouched.
    Returns `(key_value, was_written)`.
    """
    target = Path(env_path) if env_path is not None else (_WORKSPACE_ROOT / ".env")
    existing = _load_usage_viewer_key_from_dotenv(target)
    if existing and not rotate:
        return existing, False

    new_key = generate_usage_viewer_key()
    lines = target.read_text(encoding="utf-8").splitlines() if target.exists() else []
    replaced = False
    out_lines: List[str] = []
    for raw in lines:
        stripped = raw.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            k, _ = stripped.split("=", 1)
            if k.strip() == USAGE_VIEWER_ENV_VAR:
                out_lines.append(f"{USAGE_VIEWER_ENV_VAR}={new_key}")
                replaced = True
                continue
        out_lines.append(raw)

    if not replaced:
        if out_lines and out_lines[-1].strip() != "":
            out_lines.append("")
        out_lines.append("# Dedicated Read-Only Usage Dashboard Key (/admin-usage ONLY; zero system/customer permissions)")
        out_lines.append(f"{USAGE_VIEWER_ENV_VAR}={new_key}")

    payload = "\n".join(out_lines) + "\n"
    tmp_path = target.with_name(f".{target.name}.tmp_{os.getpid()}_{secrets.token_hex(4)}")
    tmp_path.write_text(payload, encoding="utf-8")
    os.replace(tmp_path, target)
    os.environ[USAGE_VIEWER_ENV_VAR] = new_key
    return new_key, True


def is_valid_usage_viewer_key(provided: str, expected_override: Optional[str] = None) -> bool:
    """Constant-time validation of the dedicated read-only usage viewer key (fail-closed)."""
    if not isinstance(provided, str):
        return False
    candidate = provided.strip()
    expected = resolve_configured_usage_viewer_key(expected_override)
    if not expected or not candidate:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


def _derive_session_signing_secret(viewer_key: str) -> bytes:
    return hashlib.sha256(f"dx_usage_ro_session::{viewer_key}".encode("utf-8")).digest()


def issue_usage_viewer_session_token(
    ttl_sec: int = 14400,
    expected_override: Optional[str] = None,
) -> str:
    """Signs a strictly read-only session cookie (`dxu1.<payload>.<sig>`) bound to viewer key."""
    viewer_key = resolve_configured_usage_viewer_key(expected_override)
    if not viewer_key:
        raise RuntimeError(f"{USAGE_VIEWER_ENV_VAR} is not configured.")
    now = int(time.time())
    payload = {
        "scope": USAGE_VIEWER_SCOPE,
        "iat": now,
        "exp": now + max(60, int(ttl_sec)),
        "nonce": secrets.token_hex(12),
    }
    raw_b64 = base64.urlsafe_b64encode(
        json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    ).decode("ascii").rstrip("=")
    sig = hmac.new(
        _derive_session_signing_secret(viewer_key),
        raw_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    return f"{USAGE_VIEWER_TOKEN_PREFIX}{raw_b64}.{sig}"


def verify_usage_viewer_session_token(
    token: str,
    expected_override: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Verifies `dxu1.` read-only usage session token (constant-time HMAC + expiry + scope check)."""
    if not isinstance(token, str) or not token.startswith(USAGE_VIEWER_TOKEN_PREFIX):
        return None
    viewer_key = resolve_configured_usage_viewer_key(expected_override)
    if not viewer_key:
        return None
    body = token[len(USAGE_VIEWER_TOKEN_PREFIX):]
    if "." not in body:
        return None
    raw_b64, sig = body.rsplit(".", 1)
    expected_sig = hmac.new(
        _derive_session_signing_secret(viewer_key),
        raw_b64.encode("ascii"),
        hashlib.sha256,
    ).hexdigest()
    if not hmac.compare_digest(sig.encode("ascii"), expected_sig.encode("ascii")):
        return None
    try:
        padded = raw_b64 + "=" * (-len(raw_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    if payload.get("scope") != USAGE_VIEWER_SCOPE:
        return None
    try:
        if int(payload.get("exp", 0)) <= int(time.time()):
            return None
    except (TypeError, ValueError):
        return None
    return payload


def _parse_iso_date(value: Optional[str], field_name: str) -> date:
    raw = str(value or "").strip()
    if not raw:
        raise ValueError(f"Missing {field_name} (expected YYYY-MM-DD).")
    try:
        return date.fromisoformat(raw)
    except ValueError as ve:
        raise ValueError(f"Invalid {field_name} '{raw}' (expected YYYY-MM-DD).") from ve


def _row_to_dict(row: Any) -> Dict[str, Any]:
    return dict(row) if row is not None else {}


def _normalize_bucket_row(row: Any) -> Dict[str, Any]:
    r = _row_to_dict(row)
    return {
        "calls": int(r.get("calls") or 0),
        "prompt_tokens": int(r.get("prompt_tokens") or 0),
        "output_tokens": int(r.get("output_tokens") or 0),
        "thoughts_tokens": int(r.get("thoughts_tokens") or 0),
        "total_tokens": int(r.get("total_tokens") or 0),
        "cost_usd": round(float(r.get("cost_usd") or 0.0), 6),
        "cost_inr": round(float(r.get("cost_inr") or 0.0), 4),
    }


class TokenUsageLedger:
    """Dual SQLite WAL / PostgreSQL persistent API token & cost ledger."""

    def __init__(
        self,
        db_path: Optional[Path] = None,
        database_url: Optional[str] = None,
        pg_connect_fn: Optional[Callable[[str], Any]] = None,
    ) -> None:
        runs_dir = (_WORKSPACE_ROOT / "runs").resolve()
        self.db_path = Path(db_path).resolve() if db_path is not None else (runs_dir / "api_rate_limit.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db = DatabaseAdapter(self.db_path, database_url=database_url, pg_connect_fn=pg_connect_fn)
        self._lock = threading.Lock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self.db.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS api_token_usage (
                    event_id TEXT PRIMARY KEY,
                    usage_date TEXT NOT NULL,
                    usage_month TEXT NOT NULL,
                    created_at DOUBLE PRECISION NOT NULL,
                    provider TEXT NOT NULL DEFAULT 'gemini',
                    model TEXT NOT NULL,
                    key_slot TEXT NOT NULL DEFAULT 'key_0',
                    prompt_tokens INTEGER NOT NULL DEFAULT 0,
                    output_tokens INTEGER NOT NULL DEFAULT 0,
                    thoughts_tokens INTEGER NOT NULL DEFAULT 0,
                    total_tokens INTEGER NOT NULL DEFAULT 0,
                    cost_usd DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    cost_inr DOUBLE PRECISION NOT NULL DEFAULT 0.0,
                    latency_sec DOUBLE PRECISION NOT NULL DEFAULT 0.0
                );
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_api_token_usage_date ON api_token_usage(usage_date);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_api_token_usage_month ON api_token_usage(usage_month);")

    def record_call(
        self,
        *,
        provider: str,
        model: str,
        prompt_tokens: int,
        output_tokens: int,
        thoughts_tokens: int,
        total_tokens: int,
        cost_usd: float,
        cost_inr: float,
        latency_sec: float,
        key_slot: str = "key_0",
        timestamp_utc: Optional[float] = None,
    ) -> str:
        ts = float(timestamp_utc) if timestamp_utc is not None else time.time()
        dt_utc = datetime.fromtimestamp(ts, tz=timezone.utc)
        usage_date = dt_utc.strftime("%Y-%m-%d")
        usage_month = dt_utc.strftime("%Y-%m")
        event_id = f"tok_{uuid.uuid4().hex}"
        safe_slot = str(key_slot or "key_0")[:32]
        safe_provider = str(provider or "gemini")[:32]
        safe_model = str(model or "unknown")[:96]
        with self._lock:
            with self.db.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO api_token_usage (
                        event_id, usage_date, usage_month, created_at,
                        provider, model, key_slot,
                        prompt_tokens, output_tokens, thoughts_tokens, total_tokens,
                        cost_usd, cost_inr, latency_sec
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        event_id,
                        usage_date,
                        usage_month,
                        ts,
                        safe_provider,
                        safe_model,
                        safe_slot,
                        int(max(0, prompt_tokens)),
                        int(max(0, output_tokens)),
                        int(max(0, thoughts_tokens)),
                        int(max(0, total_tokens)),
                        float(max(0.0, cost_usd)),
                        float(max(0.0, cost_inr)),
                        float(max(0.0, latency_sec)),
                    ),
                )
        return event_id

    def _resolve_date_window(
        self,
        preset: str,
        start_date: Optional[str],
        end_date: Optional[str],
        today_utc: date,
    ) -> Tuple[str, Optional[str], Optional[str]]:
        p = str(preset or "7d").strip().lower()
        if p == "today":
            iso = today_utc.isoformat()
            return "today", iso, iso
        if p == "7d":
            return "7d", (today_utc - timedelta(days=6)).isoformat(), today_utc.isoformat()
        if p == "30d":
            return "30d", (today_utc - timedelta(days=29)).isoformat(), today_utc.isoformat()
        if p == "month":
            return "month", today_utc.replace(day=1).isoformat(), today_utc.isoformat()
        if p == "all":
            return "all", None, None
        if p == "custom":
            s_dt = _parse_iso_date(start_date, "start_date")
            e_dt = _parse_iso_date(end_date, "end_date")
            if s_dt > e_dt:
                raise ValueError("start_date cannot be after end_date.")
            return "custom", s_dt.isoformat(), e_dt.isoformat()
        raise ValueError(f"Unsupported preset '{preset}'. Expected one of: today, 7d, 30d, month, all, custom.")

    def get_dashboard_summary(
        self,
        *,
        preset: str = "7d",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        now_utc: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        ref_now = (now_utc or datetime.now(timezone.utc)).astimezone(timezone.utc)
        today_dt = ref_now.date()
        today_iso = today_dt.isoformat()
        seven_days_ago_iso = (today_dt - timedelta(days=6)).isoformat()
        month_prefix = today_dt.strftime("%Y-%m")

        eff_preset, win_start, win_end = self._resolve_date_window(preset, start_date, end_date, today_dt)

        with self.db.connect() as conn:
            row_today = conn.execute(
                """
                SELECT COUNT(*) AS calls,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(output_tokens), 0) AS output_tokens,
                       COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                       COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                FROM api_token_usage
                WHERE usage_date = ?;
                """,
                (today_iso,),
            ).fetchone()

            row_7d = conn.execute(
                """
                SELECT COUNT(*) AS calls,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(output_tokens), 0) AS output_tokens,
                       COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                       COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                FROM api_token_usage
                WHERE usage_date >= ? AND usage_date <= ?;
                """,
                (seven_days_ago_iso, today_iso),
            ).fetchone()

            row_month = conn.execute(
                """
                SELECT COUNT(*) AS calls,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(output_tokens), 0) AS output_tokens,
                       COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                       COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                FROM api_token_usage
                WHERE usage_month = ?;
                """,
                (month_prefix,),
            ).fetchone()

            row_all = conn.execute(
                """
                SELECT COUNT(*) AS calls,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(output_tokens), 0) AS output_tokens,
                       COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                       COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                FROM api_token_usage;
                """,
            ).fetchone()

            if win_start and win_end:
                selected_row = conn.execute(
                    """
                    SELECT COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr,
                           COALESCE(AVG(latency_sec), 0.0) AS avg_latency_sec
                    FROM api_token_usage
                    WHERE usage_date >= ? AND usage_date <= ?;
                    """,
                    (win_start, win_end),
                ).fetchone()

                daily_rows = conn.execute(
                    """
                    SELECT usage_date,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    WHERE usage_date >= ? AND usage_date <= ?
                    GROUP BY usage_date
                    ORDER BY usage_date ASC;
                    """,
                    (win_start, win_end),
                ).fetchall()

                by_model_rows = conn.execute(
                    """
                    SELECT provider, model,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    WHERE usage_date >= ? AND usage_date <= ?
                    GROUP BY provider, model
                    ORDER BY total_tokens DESC;
                    """,
                    (win_start, win_end),
                ).fetchall()

                by_slot_rows = conn.execute(
                    """
                    SELECT key_slot,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    WHERE usage_date >= ? AND usage_date <= ?
                    GROUP BY key_slot
                    ORDER BY total_tokens DESC;
                    """,
                    (win_start, win_end),
                ).fetchall()
            else:
                selected_row = conn.execute(
                    """
                    SELECT COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr,
                           COALESCE(AVG(latency_sec), 0.0) AS avg_latency_sec
                    FROM api_token_usage;
                    """,
                ).fetchone()

                daily_rows = conn.execute(
                    """
                    SELECT usage_date,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    GROUP BY usage_date
                    ORDER BY usage_date ASC;
                    """,
                ).fetchall()

                by_model_rows = conn.execute(
                    """
                    SELECT provider, model,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    GROUP BY provider, model
                    ORDER BY total_tokens DESC;
                    """,
                ).fetchall()

                by_slot_rows = conn.execute(
                    """
                    SELECT key_slot,
                           COUNT(*) AS calls,
                           COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                           COALESCE(SUM(output_tokens), 0) AS output_tokens,
                           COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                           COALESCE(SUM(total_tokens), 0) AS total_tokens,
                           COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                           COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                    FROM api_token_usage
                    GROUP BY key_slot
                    ORDER BY total_tokens DESC;
                    """,
                ).fetchall()

            monthly_rows = conn.execute(
                """
                SELECT usage_month,
                       COUNT(*) AS calls,
                       COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                       COALESCE(SUM(output_tokens), 0) AS output_tokens,
                       COALESCE(SUM(thoughts_tokens), 0) AS thoughts_tokens,
                       COALESCE(SUM(total_tokens), 0) AS total_tokens,
                       COALESCE(SUM(cost_usd), 0.0) AS cost_usd,
                       COALESCE(SUM(cost_inr), 0.0) AS cost_inr
                FROM api_token_usage
                GROUP BY usage_month
                ORDER BY usage_month DESC;
                """,
            ).fetchall()

        daily_by_date: Dict[str, Dict[str, Any]] = {}
        for raw_dr in daily_rows:
            dr = _row_to_dict(raw_dr)
            d_iso = str(dr.get("usage_date") or "")
            daily_by_date[d_iso] = {"usage_date": d_iso, **_normalize_bucket_row(dr)}

        daily_series: List[Dict[str, Any]] = []
        if win_start and win_end:
            s_dt = date.fromisoformat(win_start)
            e_dt = date.fromisoformat(win_end)
            if (e_dt - s_dt).days <= 366:
                cur = s_dt
                while cur <= e_dt:
                    iso = cur.isoformat()
                    daily_series.append(
                        daily_by_date.get(iso, {"usage_date": iso, **_normalize_bucket_row(None)})
                    )
                    cur += timedelta(days=1)
            else:
                daily_series = list(daily_by_date.values())
        else:
            daily_series = list(daily_by_date.values())

        sel_dict = _row_to_dict(selected_row)
        selected_totals = {
            **_normalize_bucket_row(sel_dict),
            "avg_latency_sec": round(float(sel_dict.get("avg_latency_sec") or 0.0), 3),
        }

        return {
            "scope": USAGE_VIEWER_SCOPE,
            "timezone": "UTC",
            "generated_at_utc": ref_now.isoformat(),
            "active_range": {
                "preset": eff_preset,
                "start_date": win_start,
                "end_date": win_end,
            },
            "quick_cards": {
                "today": _normalize_bucket_row(row_today),
                "last_7_days": _normalize_bucket_row(row_7d),
                "this_month": _normalize_bucket_row(row_month),
                "all_time": _normalize_bucket_row(row_all),
            },
            "selected_totals": selected_totals,
            "daily_series": daily_series,
            "monthly_series": [
                {"usage_month": str(md.get("usage_month") or ""), **_normalize_bucket_row(md)}
                for md in (_row_to_dict(mr) for mr in monthly_rows)
            ],
            "by_model": [
                {
                    "provider": str(bd.get("provider") or "gemini"),
                    "model": str(bd.get("model") or "unknown"),
                    **_normalize_bucket_row(bd),
                }
                for bd in (_row_to_dict(br) for br in by_model_rows)
            ],
            "by_key_slot": [
                {
                    "key_slot": str(sd.get("key_slot") or "key_0"),
                    **_normalize_bucket_row(sd),
                }
                for sd in (_row_to_dict(sr) for sr in by_slot_rows)
            ],
        }


def get_token_usage_ledger(db_path: Optional[Path] = None) -> TokenUsageLedger:
    """Returns a cached thread-safe `TokenUsageLedger` instance keyed by DB path."""
    runs_dir = (_WORKSPACE_ROOT / "runs").resolve()
    eff_path = Path(db_path).resolve() if db_path is not None else (runs_dir / "api_rate_limit.db")
    cache_key = str(eff_path)
    with _LEDGER_CACHE_LOCK:
        inst = _LEDGER_INSTANCES.get(cache_key)
        if inst is None:
            inst = TokenUsageLedger(db_path=eff_path)
            _LEDGER_INSTANCES[cache_key] = inst
        return inst


def record_persisted_token_usage(
    *,
    provider: str,
    model: str,
    prompt_tokens: int,
    output_tokens: int,
    thoughts_tokens: int,
    total_tokens: int,
    cost_usd: float,
    cost_inr: float,
    latency_sec: float,
    key_slot: str = "key_0",
    db_path: Optional[Path] = None,
) -> Optional[str]:
    """Best-effort persistence hook invoked by `rate_limiter.py` after each LLM response."""
    try:
        ledger = get_token_usage_ledger(db_path=db_path)
        return ledger.record_call(
            provider=provider,
            model=model,
            prompt_tokens=prompt_tokens,
            output_tokens=output_tokens,
            thoughts_tokens=thoughts_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            cost_inr=cost_inr,
            latency_sec=latency_sec,
            key_slot=key_slot,
        )
    except Exception:
        return None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Manage DataX-Ray Read-Only Usage Dashboard Key")
    parser.add_argument("--ensure-key", action="store_true", help="Create DATAXRAY_USAGE_VIEWER_KEY in .env if missing")
    parser.add_argument("--rotate-key", action="store_true", help="Rotate DATAXRAY_USAGE_VIEWER_KEY in .env")
    args = parser.parse_args()
    if args.ensure_key or args.rotate_key:
        key_val, created = ensure_env_usage_viewer_key(rotate=bool(args.rotate_key))
        action = "Created/Rotated" if created else "Already configured"
        print(f"[+] {USAGE_VIEWER_ENV_VAR} ({action}): {key_val}")
    else:
        parser.print_help()
