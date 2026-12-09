"""
=============================================================================
ENTERPRISE MULTI-KEY RATE LIMITER & LOAD BALANCER FOR GEMINI API
=============================================================================
Architecture:
1. Multi-Key Pooling: Automatically aggregates GEMINI_API_KEY and
   GEMINI_API_KEY_SECONDARY (and any GEMINI_API_KEY_N in .env).
2. Throughput Multiplier: Safe quota scales linearly:
   1 Key = 14 RPM | 2 Keys = 28 RPM | 3 Keys = 42 RPM.
3. Zero-Wait Key Balancing: If Key 1 reaches 14 calls in the last 60s,
   automatically routes the request to Key 2 with 0 seconds wait time.
4. Instant Failover: On HTTP 429 (Resource Exhausted) or 503, immediately
   switches to the next available healthy key.
5. Cross-Process State: Uses SQLite ledger (`runs/api_rate_limit.db`) to ensure
   Streamlit and CLI share quotas seamlessly.
=============================================================================
"""

import os
import sys
import time
import random
import threading
from collections import deque
from pathlib import Path
from typing import Any, Callable, Optional
from dotenv import load_dotenv
from google import genai

try:
    from .db_adapter import DatabaseAdapter
except ImportError:
    from db_adapter import DatabaseAdapter

try:
    from .token_usage_ledger import record_persisted_token_usage
except ImportError:
    try:
        from token_usage_ledger import record_persisted_token_usage
    except ImportError:
        record_persisted_token_usage = None

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

_ENGINE_DIR = Path(__file__).resolve().parent
_WORKSPACE_ROOT = _ENGINE_DIR.parent if _ENGINE_DIR.name == "autonomous_engine" else _ENGINE_DIR
load_dotenv(_WORKSPACE_ROOT / ".env")
load_dotenv()

_LOGGED_POOL_BANNER = False
_DEAD_GEMINI_MODELS = set()

# Official Google Gemini API 2026 per-1M-token USD pricing table (Input / Output incl. thinking)
_MODEL_PRICING_PER_1M_USD = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.5-flash": (0.30, 2.50),
    "gemini-3.8-flash": (0.75, 3.75),
    "gemini-2.5-flash": (0.30, 2.50),
    "gemini-2.5-pro": (1.25, 10.00),
}
_DEFAULT_MODEL_PRICING_USD = (0.30, 2.50)
_USD_TO_INR_RATE = 85.0
_USAGE_LOCK = threading.Lock()
_GLOBAL_TOKEN_LEDGER = {
    "calls": [],
    "total_calls": 0,
    "prompt_tokens": 0,
    "output_tokens": 0,
    "thoughts_tokens": 0,
    "total_tokens": 0,
    "total_cost_usd": 0.0,
    "total_cost_inr": 0.0,
}


def reset_token_usage_ledger() -> None:
    with _USAGE_LOCK:
        _GLOBAL_TOKEN_LEDGER["calls"].clear()
        _GLOBAL_TOKEN_LEDGER["total_calls"] = 0
        _GLOBAL_TOKEN_LEDGER["prompt_tokens"] = 0
        _GLOBAL_TOKEN_LEDGER["output_tokens"] = 0
        _GLOBAL_TOKEN_LEDGER["thoughts_tokens"] = 0
        _GLOBAL_TOKEN_LEDGER["total_tokens"] = 0
        _GLOBAL_TOKEN_LEDGER["total_cost_usd"] = 0.0
        _GLOBAL_TOKEN_LEDGER["total_cost_inr"] = 0.0


def get_token_usage_summary() -> dict:
    with _USAGE_LOCK:
        return {
            "total_calls": _GLOBAL_TOKEN_LEDGER["total_calls"],
            "prompt_tokens": _GLOBAL_TOKEN_LEDGER["prompt_tokens"],
            "output_tokens": _GLOBAL_TOKEN_LEDGER["output_tokens"],
            "thoughts_tokens": _GLOBAL_TOKEN_LEDGER["thoughts_tokens"],
            "total_tokens": _GLOBAL_TOKEN_LEDGER["total_tokens"],
            "total_cost_usd": round(_GLOBAL_TOKEN_LEDGER["total_cost_usd"], 6),
            "total_cost_inr": round(_GLOBAL_TOKEN_LEDGER["total_cost_inr"], 4),
            "calls": list(_GLOBAL_TOKEN_LEDGER["calls"]),
        }


def _record_usage_metadata(
    model: str,
    resp,
    latency_sec: float,
    key_slot: str = "key_0",
    provider: str = "gemini",
    ledger_db_path: Optional[Path] = None,
) -> None:
    um = getattr(resp, "usage_metadata", None)
    p_tok = int(getattr(um, "prompt_token_count", 0) or 0) if um else 0
    c_tok = int(getattr(um, "candidates_token_count", 0) or 0) if um else 0
    t_tok = int(getattr(um, "thoughts_token_count", 0) or 0) if um else 0
    tot_tok = int(getattr(um, "total_token_count", 0) or (p_tok + c_tok + t_tok)) if um else 0
    in_rate, out_rate = _MODEL_PRICING_PER_1M_USD.get(model, _DEFAULT_MODEL_PRICING_USD)
    cost_usd = (p_tok / 1_000_000.0) * in_rate + ((c_tok + t_tok) / 1_000_000.0) * out_rate
    cost_inr = cost_usd * _USD_TO_INR_RATE
    with _USAGE_LOCK:
        _GLOBAL_TOKEN_LEDGER["total_calls"] += 1
        _GLOBAL_TOKEN_LEDGER["prompt_tokens"] += p_tok
        _GLOBAL_TOKEN_LEDGER["output_tokens"] += c_tok
        _GLOBAL_TOKEN_LEDGER["thoughts_tokens"] += t_tok
        _GLOBAL_TOKEN_LEDGER["total_tokens"] += tot_tok
        _GLOBAL_TOKEN_LEDGER["total_cost_usd"] += cost_usd
        _GLOBAL_TOKEN_LEDGER["total_cost_inr"] += cost_inr
        _GLOBAL_TOKEN_LEDGER["calls"].append({
            "model": model,
            "prompt_tokens": p_tok,
            "output_tokens": c_tok,
            "thoughts_tokens": t_tok,
            "total_tokens": tot_tok,
            "latency_sec": round(latency_sec, 2),
            "cost_usd": round(cost_usd, 6),
            "cost_inr": round(cost_inr, 4),
        })
    if record_persisted_token_usage is not None:
        record_persisted_token_usage(
            provider=provider,
            model=model,
            prompt_tokens=p_tok,
            output_tokens=c_tok,
            thoughts_tokens=t_tok,
            total_tokens=tot_tok,
            cost_usd=cost_usd,
            cost_inr=cost_inr,
            latency_sec=latency_sec,
            key_slot=key_slot,
            db_path=ledger_db_path,
        )


def _resolve_default_rpm(explicit_rpm=None) -> int:
    """
    Resolves per-key RPM limit cleanly:
      - Uses explicit_rpm when caller specifies a positive integer.
      - Otherwise reads GEMINI_MAX_RPM from environment (default: 14 for Free Tier keys).
    """
    if explicit_rpm is not None:
        return max(1, int(explicit_rpm))
    raw_env = str(os.getenv("GEMINI_MAX_RPM", "") or "").strip()
    if raw_env:
        try:
            parsed = int(raw_env)
            if parsed >= 1:
                return parsed
        except ValueError:
            pass
    return 14


class PacedGeminiClient:
    def __init__(
        self,
        api_key: str = None,
        max_calls_per_minute: int = None,
        model: str = "gemini-3.5-flash-lite",
        quiet: bool = False,
        db_path: Optional[Path] = None,
        database_url: Optional[str] = None,
        pg_connect_fn: Optional[Callable[[str], Any]] = None,
    ):
        # 1. Discover all configured API keys
        keys = []
        if api_key:
            keys.append(api_key.strip())
        else:
            primary = os.getenv("GEMINI_API_KEY")
            secondary = os.getenv("GEMINI_API_KEY_SECONDARY")
            if primary:
                keys.append(primary.strip())
            if secondary and secondary.strip() not in keys:
                keys.append(secondary.strip())
            # Scan for any additional GEMINI_API_KEY_3, etc.
            for k, v in os.environ.items():
                if k.startswith("GEMINI_API_KEY_") and k != "GEMINI_API_KEY_SECONDARY":
                    if v and v.strip() not in keys:
                        keys.append(v.strip())

        if not keys:
            raise ValueError("No Gemini API keys found! Please configure GEMINI_API_KEY in .env.")

        self.api_keys = keys
        self.num_keys = len(keys)
        
        from google.genai import types
        # Initialize an independent API client for each key
        self.clients = [
            genai.Client(api_key=k, http_options=types.HttpOptions(timeout=90000))
            for k in self.api_keys
        ]
        
        eff_rpm = _resolve_default_rpm(max_calls_per_minute)
        self.model = model
        self.max_calls_per_key = eff_rpm
        self.total_max_calls = eff_rpm * self.num_keys
        self.window_seconds = 60.0
        self.total_calls_made = 0
        self._lock = threading.Lock()
        self._thread_local = threading.local()
        try:
            self.max_queue_wait_seconds = max(5.0, float(os.getenv("GEMINI_MAX_QUEUE_WAIT_SEC", "90.0")))
        except ValueError:
            self.max_queue_wait_seconds = 90.0

        # Cross-process shared rate-limit ledger (anchored to workspace root, dual SQLite/PostgreSQL via DatabaseAdapter)
        self.db_dir = (_WORKSPACE_ROOT / "runs").resolve()
        self.db_path = Path(db_path).resolve() if db_path is not None else (self.db_dir / "api_rate_limit.db")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.db = DatabaseAdapter(self.db_path, database_url=database_url, pg_connect_fn=pg_connect_fn)
        self._init_shared_db()
        
        global _LOGGED_POOL_BANNER
        if not quiet and not _LOGGED_POOL_BANNER:
            print(f"[*] [Rate Limiter] Initialized Multi-Key Pool with {self.num_keys} Key(s) (Total Capacity: {self.total_max_calls} RPM, Model: {self.model})")
            _LOGGED_POOL_BANNER = True

    @property
    def _override_models(self):
        """Thread-local model override list so concurrent FastAPI requests never bleed tiers."""
        if not hasattr(self._thread_local, "override_models"):
            raise AttributeError("_override_models")
        return self._thread_local.override_models

    @_override_models.setter
    def _override_models(self, models) -> None:
        self._thread_local.override_models = list(models) if models is not None else None

    @_override_models.deleter
    def _override_models(self) -> None:
        if hasattr(self._thread_local, "override_models"):
            delattr(self._thread_local, "override_models")

    def _init_shared_db(self):
        try:
            with self.db.connect() as conn:
                conn.execute("CREATE TABLE IF NOT EXISTS api_calls (key_id TEXT NOT NULL, call_time REAL NOT NULL);")
                conn.execute("CREATE INDEX IF NOT EXISTS idx_api_calls_key_time ON api_calls(key_id, call_time);")
                if not self.db.is_postgres:
                    cols = [c["name"] for c in conn.execute("PRAGMA table_info(api_calls);").fetchall()]
                    if "key_id" not in cols:
                        conn.execute("DROP TABLE IF EXISTS api_calls;")
                        conn.execute("CREATE TABLE api_calls (key_id TEXT NOT NULL, call_time REAL NOT NULL);")
                        conn.execute("CREATE INDEX IF NOT EXISTS idx_api_calls_key_time ON api_calls(key_id, call_time);")
        except Exception:
            pass

    def _wait_for_slot(self, preferred_key_idx: int = None) -> int:
        """
        Enforces sliding-window rate limit across all keys and processes.
        Returns the index of the key client with an immediately available slot,
        or raises TimeoutError if the bounded queue wait ceiling is exceeded.
        """
        deadline = time.monotonic() + float(getattr(self, "max_queue_wait_seconds", 90.0))
        while True:
            min_sleep_needed = float('inf')
            with self._lock:
                now = time.time()
                try:
                    with self.db.connect() as conn:
                        # Evict entries older than window_seconds
                        conn.execute("DELETE FROM api_calls WHERE call_time <= ?;", (now - self.window_seconds,))
                        
                        # Order of key evaluation: preferred first if given, else round-robin
                        key_indices = list(range(self.num_keys))
                        if preferred_key_idx is not None and preferred_key_idx in key_indices:
                            key_indices.remove(preferred_key_idx)
                            key_indices.insert(0, preferred_key_idx)
                        
                        for idx in key_indices:
                            key_tag = f"key_{idx}"
                            row = conn.execute(
                                "SELECT COUNT(*) AS cnt, MIN(call_time) AS oldest FROM api_calls WHERE key_id = ?;",
                                (key_tag,),
                            ).fetchone()
                            cnt = int((row["cnt"] if row is not None else 0) or 0)
                            oldest = row["oldest"] if row is not None else None
                            
                            if cnt < self.max_calls_per_key:
                                # Slot available on this key! Register and return immediately!
                                conn.execute("INSERT INTO api_calls (key_id, call_time) VALUES (?, ?);", (key_tag, now))
                                self.total_calls_made += 1
                                return idx
                            else:
                                # Key is full; calculate when its next slot will free up
                                if oldest is not None:
                                    key_sleep = (oldest + self.window_seconds) - now + 0.5
                                    if key_sleep < min_sleep_needed:
                                        min_sleep_needed = key_sleep
                except Exception:
                    # Enforce conservative pacing sleep if ledger is transiently locked
                    fallback_sleep = max(self.window_seconds / max(self.total_max_calls, 1), 2.1)
                    time.sleep(fallback_sleep)
                    idx_fallback = self.total_calls_made % self.num_keys
                    self.total_calls_made += 1
                    return idx_fallback

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(
                    f"Gemini rate-limit queue wait exceeded {self.max_queue_wait_seconds:.1f}s "
                    f"({self.num_keys} key(s), {self.total_max_calls} RPM cap). "
                    "Set GEMINI_MAX_RPM for paid API keys or retry shortly."
                )

            # If all keys in the pool are at capacity, sleep until the earliest key clears a slot (bounded by deadline)
            sleep_for = min_sleep_needed if (min_sleep_needed < float('inf') and min_sleep_needed > 0) else 1.0
            sleep_for = min(sleep_for, max(0.1, remaining))
            if min_sleep_needed < float('inf') and min_sleep_needed > 0:
                print(f"\n[RATE-LIMIT PACER] All {self.num_keys} API keys at capacity ({self.total_max_calls} RPM).", flush=True)
                print(f"[RATE-LIMIT PACER] Sleeping {sleep_for:.1f}s for next available slot...", flush=True)
            time.sleep(sleep_for)

    def generate_content(self, contents, system_instruction: str = None, max_retries: int = 5) -> str:
        """
        Calls Gemini API with multi-key load balancing, auto-failover, and resilience.
        """
        last_error = None
        preferred_idx = self.total_calls_made % self.num_keys
        preferred_models = getattr(self, "_override_models", None) or [
            self.model,
            "gemini-2.5-flash",
            "gemini-3.5-flash-lite",
            "gemini-3.8-flash",
            "gemini-3.5-flash",
        ]
        candidate_models = [
            m for m in dict.fromkeys(preferred_models)
            if m not in _DEAD_GEMINI_MODELS
        ] or ["gemini-2.5-flash"]
        
        for attempt in range(1, max_retries + 1):
            client_idx = self._wait_for_slot(preferred_key_idx=preferred_idx)
            active_client = self.clients[client_idx]
            live_models = [m for m in candidate_models if m not in _DEAD_GEMINI_MODELS] or ["gemini-2.5-flash"]
            current_model = live_models[(attempt - 1) % len(live_models)]
            
            try:
                kwargs = {"model": current_model, "contents": contents}
                if system_instruction:
                    kwargs["config"] = {"system_instruction": system_instruction}
                
                t_call0 = time.time()
                resp = active_client.models.generate_content(**kwargs)
                _record_usage_metadata(
                    current_model,
                    resp,
                    time.time() - t_call0,
                    key_slot=f"key_{client_idx}",
                    provider="gemini",
                    ledger_db_path=self.db_path,
                )
                return resp.text.strip()
                
            except Exception as e:
                last_error = e
                err_str = str(e)
                is_not_found = "404" in err_str or "not_found" in err_str.lower()
                is_rate_limit = any(k in err_str.lower() for k in ["429", "quota", "resource_exhausted", "rate_limit"])
                is_server_error = any(k in err_str.lower() for k in ["503", "unavailable", "deadline", "504"])
                if is_not_found:
                    _DEAD_GEMINI_MODELS.add(current_model)
                    preferred_idx = (client_idx + 1) % self.num_keys
                    continue
                if is_server_error:
                    # Transient server blip (503/504): switch key, cycle model, and pause briefly
                    wait_time = min(1.0 * attempt, 2.5)
                    next_idx = (client_idx + 1) % self.num_keys
                    next_models = [m for m in candidate_models if m not in _DEAD_GEMINI_MODELS] or ["gemini-2.5-flash"]
                    next_model = next_models[attempt % len(next_models)]
                    print(f"\n[!] Server/Endpoint notice: {err_str[:60]}... (Attempt {attempt}/{max_retries}). Switching to Key #{next_idx + 1}, Model '{next_model}' and pausing {wait_time:.1f}s...", flush=True)
                    preferred_idx = next_idx
                    time.sleep(wait_time)
                    continue

                if is_rate_limit:
                    if self.num_keys > 1 and attempt <= self.num_keys:
                        next_idx = (client_idx + 1) % self.num_keys
                        print(f"\n[!] Quota 429 on Key #{client_idx + 1}. Instant failover to Key #{next_idx + 1}!", flush=True)
                        preferred_idx = next_idx
                        continue
                    wait_time = (2 ** attempt) * 4 + random.uniform(1.0, 3.0)
                    print(f"\n[!] Quota Warning across pool (Attempt {attempt}/{max_retries}). Backing off {wait_time:.1f}s...", flush=True)
                    time.sleep(wait_time)
                else:
                    wait_time = 2.0 * attempt
                    print(f"\n[!] Transient API notice: {e}. Retrying in {wait_time:.1f}s (Attempt {attempt}/{max_retries})...", flush=True)
                    time.sleep(wait_time)
                    
        # Multi-Provider Failover: Only route to free OpenRouter endpoints if explicitly permitted by privacy config
        allow_free_failover = (
            os.getenv("ALLOW_FREE_OPENROUTER_FAILOVER", "false").strip().lower() in ("1", "true", "yes")
            or os.getenv("LLM_PROVIDER", "gemini").strip().lower() in ("nemotron", "openrouter")
        )
        if allow_free_failover and os.getenv("OPENROUTER_API_KEY"):
            print("\n[!] Gemini Pool Exhausted! Explicit OpenRouter Failover Permitted — Routing...", flush=True)
            try:
                try:
                    from .pii_scrubber import scrub_text
                except ImportError:
                    try:
                        from pii_scrubber import scrub_text
                    except ImportError:
                        scrub_text = lambda s: s
                safe_contents = scrub_text(contents) if isinstance(contents, str) else contents
                return call_openrouter_model(safe_contents, system_instruction=system_instruction)
            except Exception as ore:
                print(f"[X] OpenRouter failover notice: {ore}", flush=True)

        raise RuntimeError(f"Failed to complete Gemini API call after {max_retries} attempts. Last error: {last_error}")

    def generate_content_tiered(self, contents, system_instruction: str = None, tier: str = "fast", max_retries: int = 5) -> str:
        """
        Cost-smart tiered routing:
          - tier='fast': uses low-cost Hydrogen/Flash models for routine tasks & Attempt 1 fixes.
          - tier='reasoning': escalates to Carbon/Pro deep-reasoning model when fast retries fail.
        """
        if str(tier).lower() == "reasoning":
            self._override_models = ["gemini-2.5-pro", "gemini-3.5-flash", "gemini-2.5-flash"]
        try:
            return self.generate_content(contents=contents, system_instruction=system_instruction, max_retries=max_retries)
        finally:
            if hasattr(self, "_override_models"):
                delattr(self, "_override_models")

    def generate_text(self, prompt: str = "", system_instruction: str = None, max_retries: int = 3, **kwargs) -> str:
        """Convenience alias used by Q&A and Bespoke Dashboard engines."""
        contents = prompt if prompt else kwargs.get("contents", "")
        return self.generate_content(contents=contents, system_instruction=system_instruction, max_retries=max_retries)

    def get_pool_status(self) -> dict:
        """Returns live health and capacity telemetry for the multi-key pool."""
        return {
            "num_keys": self.num_keys,
            "max_calls_per_key": self.max_calls_per_key,
            "total_max_calls_rpm": self.total_max_calls,
            "model": self.model,
            "total_calls_made": self.total_calls_made,
            "db_path": str(self.db_path),
            "db_backend": self.db.backend_name,
        }

def call_openrouter_model(
    prompt: str,
    system_instruction: str = None,
    model: str = "nvidia/nemotron-3-ultra-550b-a55b:free",
    api_key: str = None
) -> str:
    """
    Direct call to OpenRouter API with multi-model fallback.
    """
    import urllib.request
    import json
    
    key = api_key or os.getenv("OPENROUTER_API_KEY")
    if not key:
        raise ValueError("OPENROUTER_API_KEY not configured in .env!")
    
    candidate_models = [
        model,
        "nvidia/nemotron-3-ultra-550b-a55b:free",
        "google/gemini-2.0-flash-exp:free",
        "meta-llama/llama-3.3-70b-instruct:free",
    ]
    seen = set()
    models_to_try = [m for m in candidate_models if not (m in seen or seen.add(m))]
    
    messages = []
    if system_instruction:
        messages.append({"role": "system", "content": system_instruction})
    messages.append({"role": "user", "content": prompt})

    last_err = None
    for cand in models_to_try:
        try:
            payload = json.dumps({
                "model": cand,
                "messages": messages,
                "temperature": 0.2
            }).encode("utf-8")

            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=payload,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://github.com/datax-ray/autonomous-engine",
                    "X-Title": "DataX-Ray Autonomous AI Engine"
                }
            )
            t_or0 = time.time()
            with urllib.request.urlopen(req, timeout=75) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if "choices" in data and len(data["choices"]) > 0:
                    msg = data["choices"][0].get("message", {})
                    content = msg.get("content", "").strip()
                    if content:
                        or_usage = data.get("usage") or {}
                        p_or = int(or_usage.get("prompt_tokens") or 0)
                        c_or = int(or_usage.get("completion_tokens") or 0)
                        tot_or = int(or_usage.get("total_tokens") or (p_or + c_or))
                        if record_persisted_token_usage is not None:
                            record_persisted_token_usage(
                                provider="openrouter",
                                model=cand,
                                prompt_tokens=p_or,
                                output_tokens=c_or,
                                thoughts_tokens=0,
                                total_tokens=tot_or,
                                cost_usd=0.0,
                                cost_inr=0.0,
                                latency_sec=time.time() - t_or0,
                                key_slot="openrouter",
                            )
                        print(f"[+] [OpenRouter] Succeeded via model: {cand}", flush=True)
                        return content
                if "error" in data:
                    print(f"[!] OpenRouter candidate {cand} error: {data['error']}", flush=True)
                    last_err = data["error"]
        except Exception as e:
            print(f"[!] OpenRouter candidate {cand} exception: {e}", flush=True)
            last_err = e
            time.sleep(1.0)
            continue

    raise RuntimeError(f"All OpenRouter fallback models failed. Last error: {last_err}")

if __name__ == "__main__":
    pacer = PacedGeminiClient()
    print(f"\n[*] Testing Multi-Key Pool with {pacer.num_keys} keys on model '{pacer.model}'...")
    res = pacer.generate_content("Say 'Multi-Key Load Balancer Operational!' in one short sentence.")
    print(f"[+] Output: {res}")

