"""
Backward-compatibility shim for `autonomous_engine.kaggle_harvester` (K-11).

Production ZIP security (`safe_extract_zip`, `MAX_UNCOMPRESSED_BYTES`) now lives in
`autonomous_engine.common_utils`. Dataset downloading lives in `benchmarks.kaggle_harvester`.
"""

try:
    from .common_utils import MAX_UNCOMPRESSED_BYTES, safe_extract_zip
except ImportError:
    from common_utils import MAX_UNCOMPRESSED_BYTES, safe_extract_zip  # type: ignore

try:
    from benchmarks.kaggle_harvester import download_and_prepare_kaggle_dataset
except ImportError:
    download_and_prepare_kaggle_dataset = None  # type: ignore

__all__ = [
    "MAX_UNCOMPRESSED_BYTES",
    "safe_extract_zip",
    "download_and_prepare_kaggle_dataset",
]
