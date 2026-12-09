"""
Backward-compatibility shim (K-11). Relocated to `tests.test_engine_statistics`.
"""

from pathlib import Path
import sys
import unittest

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tests.test_engine_statistics import TestEngineStatisticsAndGuards

__all__ = ["TestEngineStatisticsAndGuards"]

if __name__ == "__main__":
    unittest.main()
