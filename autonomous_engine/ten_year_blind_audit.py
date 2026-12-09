"""
Backward-compatibility shim (K-11). Relocated to `benchmarks.ten_year_blind_audit`.
"""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from benchmarks.ten_year_blind_audit import (
    BLIND_ALLOWED_COLUMNS,
    DATA_REL_DIR,
    run_ten_year_blind_audit,
)

__all__ = [
    "BLIND_ALLOWED_COLUMNS",
    "DATA_REL_DIR",
    "run_ten_year_blind_audit",
]
