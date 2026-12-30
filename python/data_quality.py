
from pathlib import Path
import argparse
import json
import sys


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent

BRONZE_FOLDER = ROOT / "data" / "bronze"
QUALITY_FOLDER = ROOT / "data" / "quality_reports"

REQUIRED_TABLES = [
    "customers",
    "products",
    "stores",
    "orders",
    "sales_details"
]


# --------------------------------------------------
# ARGUMENTS
# --------------------------------------------------

parser = argparse.ArgumentParser(
    description="Validate Bronze manifest against Silver quality report."
)

parser.add_argument(
    "--batch-id",
    required=True,
    help="Batch ID to validate"
)

args = parser.parse_args()
batch_id = args.batch_id


# --------------------------------------------------
# LOAD JSON FILES
# --------------------------------------------------

manifest_path = (
    BRONZE_FOLDER / batch_id / "batch_manifest.json"
)

report_path = (
    QUALITY_FOLDER / f"{batch_id}_report.json"
)


def load_json(path):
    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def validate_data():

    print("=" * 60)
    print("INDEPENDENT DATA QUALITY VALIDATION")
    print("=" * 60)

    print(f"Batch ID: {batch_id}")

    manifest = load_json(manifest_path)
    report = load_json(report_path)

    errors = []

    # --------------------------------------------------
    # CHECK BATCH IDS
    # --------------------------------------------------

    if manifest.get("batch_id") != batch_id:
        errors.append("Manifest batch ID does not match.")

    if report.get("batch_id") != batch_id:
        errors.append("Quality report batch ID does not match.")

    # --------------------------------------------------
    # READ BRONZE SOURCE COUNTS
    # --------------------------------------------------

    source_counts = {}

    for item in manifest.get("files", []):

        source_file = item.get("source_file", "")
        table_name = Path(source_file).stem

        if table_name in source_counts:
            errors.append(
                f"Duplicate source file entry: {source_file}"
            )
            continue

        source_counts[table_name] = item.get("row_count")

    # --------------------------------------------------
    # VALIDATE ALL TABLES
    # --------------------------------------------------

    report_tables = report.get("tables", {})

    print("\nTABLE VALIDATION")
    print("-" * 60)

    for table in REQUIRED_TABLES:

        if table not in source_counts:
            errors.append(
                f"{table}: Missing from Bronze manifest."
            )
            continue

        if table not in report_tables:
            errors.append(
                f"{table}: Missing from quality report."
            )
            continue

        source_rows = source_counts[table]
        table_report = report_tables[table]

        silver_rows = table_report.get("silver_rows")
        quarantine_rows = table_report.get("quarantine_rows")
        accounted_rows = table_report.get("accounted_rows")
        difference = table_report.get("difference")
        passed = table_report.get("passed")

        # Check required numeric values
        numeric_values = [
            source_rows,
            silver_rows,
            quarantine_rows,
            accounted_rows,
            difference
        ]

        if any(
            not isinstance(value, int) or isinstance(value, bool)
            for value in numeric_values
        ):
            errors.append(
                f"{table}: Invalid or missing row-count values."
            )
            print(f"{table}: INVALID COUNTS")
            continue

        calculated_rows = silver_rows + quarantine_rows

        # Independent calculations
        actual_difference = source_rows - calculated_rows

        checks_passed = (
            actual_difference == 0
            and accounted_rows == calculated_rows
            and difference == actual_difference
            and passed is True
        )

        print(
            f"{table}: "
            f"Source={source_rows:,} | "
            f"Silver={silver_rows:,} | "
            f"Quarantine={quarantine_rows:,} | "
            f"Difference={actual_difference:,}"
        )

        if checks_passed:
            print("  STATUS: PASS")
        else:
            print("  STATUS: FAIL")
            errors.append(
                f"{table}: Reconciliation validation failed."
            )

    # --------------------------------------------------
    # CHECK OVERALL REPORT
    # --------------------------------------------------

    if report.get("overall_passed") is not True:
        errors.append(
            "Quality report overall_passed is not true."
        )

    # --------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------

    print("\n" + "=" * 60)

    if errors:
        print("DATA QUALITY VALIDATION FAILED")

        for error in errors:
            print(f"- {error}")

        print("=" * 60)
        return False

    print("DATA QUALITY VALIDATION PASSED")
    print("All five datasets passed independent reconciliation.")
    print("=" * 60)

    return True


# --------------------------------------------------
# EXECUTION
# --------------------------------------------------

try:
    success = validate_data()
    sys.exit(0 if success else 1)

except (FileNotFoundError, json.JSONDecodeError, KeyError) as error:
    print(f"\nERROR: {error}")
    sys.exit(1)
