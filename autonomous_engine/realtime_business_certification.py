"""
Backward-compatibility shim (K-11). Relocated to `benchmarks.realtime_business_certification`.
"""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from benchmarks.realtime_business_certification import (
    _ApiCaller,
    _evaluate_sealed_future_solution,
    _pick_best_controllable_fix,
    _poll_job_to_completion,
    get_realtime_business_portfolio,
    run_realtime_business_certification,
)

__all__ = [
    "_ApiCaller",
    "_evaluate_sealed_future_solution",
    "_pick_best_controllable_fix",
    "_poll_job_to_completion",
    "get_realtime_business_portfolio",
    "run_realtime_business_certification",
]
