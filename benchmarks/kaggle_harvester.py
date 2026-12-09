"""
=============================================================================
ENTERPRISE KAGGLE DATASET HARVESTER (RELOCATED FROM autonomous_engine — K-11)
=============================================================================
Automates downloading Kaggle datasets and safely extracting them through the
canonical Zip-Slip & Zip-Bomb guard in `autonomous_engine.common_utils`.
=============================================================================
"""

import sys
from pathlib import Path
from typing import Optional

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from autonomous_engine.common_utils import MAX_UNCOMPRESSED_BYTES, safe_extract_zip


def download_and_prepare_kaggle_dataset(dataset_ref: str, target_dir: str) -> Optional[Path]:
    """
    Downloads a Kaggle dataset via KaggleApi and safely extracts it to target_dir.
    Returns Path to raw_data directory.
    """
    dest = Path(target_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)

    existing_files = [f for f in dest.iterdir() if f.suffix.lower() in [".csv", ".parquet", ".xlsx", ".tsv", ".txt"]]
    if existing_files:
        print(f"[*] Dataset '{dataset_ref}' already present at: {dest} ({len(existing_files)} file(s))")
        return dest

    print(f"[*] Downloading Kaggle dataset '{dataset_ref}' to: {dest}...")
    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
        api = KaggleApi()
        api.authenticate()
        api.dataset_download_files(dataset_ref, path=str(dest), unzip=False)
    except Exception as e:
        print(f"[X] Kaggle API download failed: {e}")
        return None

    for z in list(dest.glob("*.zip")):
        try:
            safe_extract_zip(z, dest)
            z.unlink()
        except Exception as ze:
            print(f"[X] Archive extraction rejected for '{z.name}': {ze}")
            return None

    discovered = [f for f in dest.iterdir() if f.suffix.lower() in [".csv", ".parquet", ".xlsx", ".tsv", ".txt"]]
    print(f"[+] Download complete: {len(discovered)} data file(s) extracted.")
    for f in discovered:
        print(f"    - {f.name} ({f.stat().st_size:,} bytes)")

    return dest


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Safe Kaggle Dataset Harvester")
    parser.add_argument("pos_slug", nargs="?", default=None, help="Kaggle slug owner/dataset")
    parser.add_argument("pos_dest", nargs="?", default=None, help="Target destination directory")
    parser.add_argument("--slug", dest="flag_slug", default=None, help="Kaggle slug owner/dataset")
    parser.add_argument("--dest", dest="flag_dest", default=None, help="Target destination directory")
    args = parser.parse_args()

    slug = args.flag_slug or args.pos_slug
    out_dir = args.flag_dest or args.pos_dest
    if slug and out_dir:
        download_and_prepare_kaggle_dataset(slug, out_dir)
    else:
        print("Usage: python -m benchmarks.kaggle_harvester --slug <owner/dataset> --dest <target_dir>")
