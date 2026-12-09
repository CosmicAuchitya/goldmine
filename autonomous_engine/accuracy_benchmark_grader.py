"""
Backward-compatibility shim (K-11). Relocated to `benchmarks.accuracy_benchmark_grader`.
"""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from benchmarks.accuracy_benchmark_grader import (
    get_10_company_registry,
    run_full_accuracy_benchmark,
)

__all__ = [
    "get_10_company_registry",
    "run_full_accuracy_benchmark",
]
