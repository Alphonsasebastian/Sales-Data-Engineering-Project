
import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

DEFAULT_SOURCE_DIR = PROJECT_ROOT / "data" / "source"
BRONZE_DIR = PROJECT_ROOT / "data" / "bronze"


# ============================================================
# COUNT CSV DATA ROWS
# ============================================================

def count_rows(file_path):

    with open(file_path, "r", encoding="utf-8-sig") as file:
        return max(sum(1 for _ in file) - 1, 0)


# ============================================================
# BRONZE INGESTION
# ============================================================

def ingest_batch(source_dir, batch_id=None):

    source_dir = Path(source_dir)

    if not source_dir.is_absolute():
        source_dir = PROJECT_ROOT / source_dir

    if not source_dir.exists():
        raise FileNotFoundError(
            f"Source folder not found: {source_dir}"
        )

    required_files = [
        "customers.csv",
        "products.csv",
        "stores.csv",
        "orders.csv",
        "sales_details.csv"
    ]

    missing_files = [
        filename for filename in required_files
        if not (source_dir / filename).exists()
    ]

    if missing_files:
        raise FileNotFoundError(
            f"Missing required files: {missing_files}"
        )

    # Create unique batch ID
    if batch_id is None:
        batch_id = datetime.now().strftime(
            "batch_%Y%m%d_%H%M%S"
        )

    batch_dir = BRONZE_DIR / batch_id

    if batch_dir.exists():
        raise FileExistsError(
            f"Bronze batch already exists: {batch_dir}"
        )

    batch_dir.mkdir(parents=True, exist_ok=False)

    ingestion_time = datetime.now(
        timezone.utc
    ).isoformat()

    print("\nStarting Bronze batch ingestion...")
    print(f"Source folder: {source_dir}")
    print(f"Batch ID: {batch_id}")

    file_records = []

    # Copy all five CSV files unchanged
    for filename in required_files:

        source_file = source_dir / filename
        destination_file = batch_dir / filename

        shutil.copy2(
            source_file,
            destination_file
        )

        row_count = count_rows(destination_file)

        file_records.append({
            "batch_id": batch_id,
            "ingested_at": ingestion_time,
            "source_file": filename,
            "row_count": row_count
        })

        print(
            f"{filename}: {row_count:,} rows copied"
        )

    # Copy original generator manifest if available
    source_manifest = source_dir / "_manifest.json"

    if source_manifest.exists():

        shutil.copy2(
            source_manifest,
            batch_dir / "source_manifest.json"
        )

    # Create Bronze manifest
    manifest = {
        "batch_id": batch_id,
        "ingested_at": ingestion_time,
        "source_directory": str(source_dir),
        "files": file_records
    }

    manifest_path = batch_dir / "batch_manifest.json"

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4
        )

    print("\nBronze ingestion completed!")
    print(f"Output folder: {batch_dir}")

    return batch_id


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Ingest source CSV files into Bronze"
    )

    parser.add_argument(
        "--source-dir",
        default=str(DEFAULT_SOURCE_DIR)
    )

    parser.add_argument(
        "--batch-id",
        default=None
    )

    args = parser.parse_args()

    try:

        ingest_batch(
            source_dir=args.source_dir,
            batch_id=args.batch_id
        )

    except Exception as error:

        print("\nBRONZE INGESTION FAILED!")
        print(error)
        raise
