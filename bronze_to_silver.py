
from pathlib import Path
from datetime import datetime, timezone
import pandas as pd
import json
import argparse

# =====================================================
# PROJECT PATHS
# =====================================================

ROOT = Path(__file__).resolve().parent.parent

BRONZE = ROOT / "data" / "bronze"
SILVER = ROOT / "data" / "silver"
QUARANTINE = ROOT / "data" / "quarantine"
REPORTS = ROOT / "data" / "quality_reports"

for folder in [SILVER, QUARANTINE, REPORTS]:
    folder.mkdir(parents=True, exist_ok=True)


# =====================================================
# FIND BRONZE BATCH
# =====================================================

def find_batch(batch_id=None):

    if batch_id:
        batch_dir = BRONZE / batch_id
        if not batch_dir.is_dir():
            raise FileNotFoundError(
                f"Batch not found: {batch_dir}"
            )
        return batch_dir

    batches = sorted(
        [
            folder for folder in BRONZE.iterdir()
            if folder.is_dir()
            and folder.name.startswith("batch_")
        ],
        key=lambda folder: folder.name,
        reverse=True
    )

    if not batches:
        raise FileNotFoundError(
            "No Bronze batch folders found."
        )

    return batches[0]


# =====================================================
# READ CSV
# =====================================================

def read_csv(batch_dir, filename):

    path = batch_dir / filename

    if not path.exists():
        raise FileNotFoundError(
            f"Missing source file: {path}"
        )

    return pd.read_csv(
        path,
        dtype={
            "customer_id": "string",
            "product_id": "string",
            "store_id": "string",
            "order_id": "string",
            "line_id": "string"
        }
    )


# =====================================================
# REJECTION HANDLING
# =====================================================

class DataCleaner:

    def __init__(self, batch_id):

        self.batch_id = batch_id
        self.rejected = {}
        self.report = {}

    def reject(self, table_name, df, mask, reason):

        mask = mask.fillna(False)

        bad = df.loc[mask].copy()
        good = df.loc[~mask].copy()

        if not bad.empty:

            bad["reject_reason"] = reason

            self.rejected.setdefault(
                table_name, []
            ).append(bad)

        return good

    def save_rejections(self):

        batch_quarantine = QUARANTINE / self.batch_id
        batch_quarantine.mkdir(
            parents=True,
            exist_ok=True
        )

        for table_name, frames in self.rejected.items():

            rejected_df = pd.concat(
                frames,
                ignore_index=True
            )

            rejected_df.to_csv(
                batch_quarantine / f"{table_name}.csv",
                index=False
            )

            print(
                f"Quarantined {table_name}: "
                f"{len(rejected_df):,} rows"
            )

    def rejected_count(self, table_name):

        frames = self.rejected.get(table_name, [])

        if not frames:
            return 0

        return sum(len(frame) for frame in frames)


# =====================================================
# MAIN PIPELINE
# =====================================================

def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--batch-id",
        default=None,
        help="Bronze batch folder to process"
    )

    args = parser.parse_args()

    batch_dir = find_batch(args.batch_id)
    batch_id = batch_dir.name

    print("=" * 55)
    print("BRONZE TO SILVER PIPELINE")
    print("=" * 55)
    print(f"Processing batch: {batch_id}")

    cleaner = DataCleaner(batch_id)

    # -------------------------------------------------
    # READ ALL FIVE DATASETS
    # -------------------------------------------------

    customers = read_csv(batch_dir, "customers.csv")
    products = read_csv(batch_dir, "products.csv")
    stores = read_csv(batch_dir, "stores.csv")
    orders = read_csv(batch_dir, "orders.csv")
    sales = read_csv(batch_dir, "sales_details.csv")

    source_data = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "orders": orders,
        "sales_details": sales
    }

    source_counts = {
        name: len(df)
        for name, df in source_data.items()
    }

    print("\nSource rows loaded:")

    for name, count in source_counts.items():
        print(f"{name}: {count:,}")

    # =================================================
    # 1. CUSTOMERS
    # =================================================

    customers = cleaner.reject(
        "customers",
        customers,
        customers["customer_id"].isna(),
        "Missing customer ID"
    )

    duplicate_customers = customers.duplicated(
        subset=["customer_id"],
        keep="first"
    )

    customers = cleaner.reject(
        "customers",
        customers,
        duplicate_customers,
        "Duplicate customer ID"
    )

    customers["city"] = (
        customers["city"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    customers["registration_date"] = pd.to_datetime(
        customers["registration_date"],
        errors="coerce"
    )

    customers = cleaner.reject(
        "customers",
        customers,
        customers["registration_date"].isna(),
        "Invalid registration date"
    )

    # =================================================
    # 2. PRODUCTS
    # =================================================

    products["unit_price"] = pd.to_numeric(
        products["unit_price"],
        errors="coerce"
    )

    products["unit_cost"] = pd.to_numeric(
        products["unit_cost"],
        errors="coerce"
    )

    invalid_products = (
        products["product_id"].isna()
        | products["unit_price"].isna()
        | products["unit_cost"].isna()
        | (products["unit_price"] < products["unit_cost"])
        | (products["unit_price"] <= 0)
        | (products["unit_cost"] < 0)
    )

    products = cleaner.reject(
        "products",
        products,
        invalid_products,
        "Missing or invalid product price/cost"
    )

    products = cleaner.reject(
        "products",
        products,
        products.duplicated(
            subset=["product_id"],
            keep="first"
        ),
        "Duplicate product ID"
    )

    # =================================================
    # 3. STORES
    # =================================================

    stores = cleaner.reject(
        "stores",
        stores,
        stores["store_id"].isna(),
        "Missing store ID"
    )

    stores = cleaner.reject(
        "stores",
        stores,
        stores.duplicated(
            subset=["store_id"],
            keep="first"
        ),
        "Duplicate store ID"
    )

    stores["opened_date"] = pd.to_datetime(
        stores["opened_date"],
        errors="coerce"
    )

    stores = cleaner.reject(
        "stores",
        stores,
        stores["opened_date"].isna(),
        "Invalid store opening date"
    )

    # =================================================
    # 4. ORDERS
    # =================================================

    orders = cleaner.reject(
        "orders",
        orders,
        orders["order_id"].isna(),
        "Missing order ID"
    )

    orders = cleaner.reject(
        "orders",
        orders,
        orders["customer_id"].isna(),
        "Missing customer ID"
    )

    orders = cleaner.reject(
        "orders",
        orders,
        orders.duplicated(
            subset=["order_id"],
            keep="first"
        ),
        "Duplicate order ID"
    )

    orders["order_date"] = pd.to_datetime(
        orders["order_date"],
        errors="coerce",
        format="mixed",
        dayfirst=True
    )

    orders = cleaner.reject(
        "orders",
        orders,
        orders["order_date"].isna(),
        "Invalid or impossible order date"
    )

    valid_customer_ids = set(
        customers["customer_id"].dropna()
    )

    orders = cleaner.reject(
        "orders",
        orders,
        ~orders["customer_id"].isin(valid_customer_ids),
        "Customer ID does not exist"
    )

    valid_store_ids = set(
        stores["store_id"].dropna()
    )

    orders = cleaner.reject(
        "orders",
        orders,
        ~orders["store_id"].isin(valid_store_ids),
        "Store ID does not exist"
    )

    # =================================================
    # 5. SALES DETAILS
    # =================================================

    sales["quantity"] = pd.to_numeric(
        sales["quantity"],
        errors="coerce"
    )

    sales["unit_price"] = pd.to_numeric(
        sales["unit_price"],
        errors="coerce"
    )

    sales["discount_pct"] = pd.to_numeric(
        sales["discount_pct"],
        errors="coerce"
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        sales["line_id"].isna(),
        "Missing sales line ID"
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        sales["quantity"].isna()
        | (sales["quantity"] <= 0),
        "Quantity must be greater than zero"
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        sales["unit_price"].isna()
        | (sales["unit_price"] <= 0),
        "Missing or invalid unit price"
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        sales["discount_pct"].isna()
        | (sales["discount_pct"] < 0)
        | (sales["discount_pct"] > 100),
        "Invalid discount percentage"
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        sales.duplicated(
            subset=["line_id"],
            keep="first"
        ),
        "Duplicate sales line ID"
    )

    valid_order_ids = set(
        orders["order_id"].dropna()
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        ~sales["order_id"].isin(valid_order_ids),
        "Order ID does not exist"
    )

    valid_product_ids = set(
        products["product_id"].dropna()
    )

    sales = cleaner.reject(
        "sales_details",
        sales,
        ~sales["product_id"].isin(valid_product_ids),
        "Product ID does not exist"
    )

    # =================================================
    # SAVE CLEAN SILVER PARQUET FILES
    # =================================================

    cleaned_data = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "orders": orders,
        "sales_details": sales
    }

    silver_batch = SILVER / batch_id
    silver_batch.mkdir(
        parents=True,
        exist_ok=True
    )

    print("\nSilver output:")

    for name, df in cleaned_data.items():

        output_path = silver_batch / f"{name}.parquet"

        df.to_parquet(
            output_path,
            index=False
        )

        print(
            f"{name}: {len(df):,} clean rows"
        )

    # =================================================
    # SAVE QUARANTINE
    # =================================================

    cleaner.save_rejections()

    # =================================================
    # RECONCILIATION
    # =================================================

    reconciliation = {}

    print("\nRECONCILIATION")
    print("-" * 55)

    for name, df in cleaned_data.items():

        source_count = source_counts[name]
        clean_count = len(df)
        rejected_count = cleaner.rejected_count(name)

        accounted = clean_count + rejected_count

        reconciliation[name] = {
            "source_rows": source_count,
            "silver_rows": clean_count,
            "quarantine_rows": rejected_count,
            "accounted_rows": accounted,
            "difference": source_count - accounted,
            "passed": source_count == accounted
        }

        print(
            f"{name}: Source={source_count:,} | "
            f"Silver={clean_count:,} | "
            f"Quarantine={rejected_count:,} | "
            f"Difference={source_count-accounted:,}"
        )

    # =================================================
    # QUALITY REPORT
    # =================================================

    report = {
        "batch_id": batch_id,
        "processed_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "tables": reconciliation,
        "overall_passed": all(
            item["passed"]
            for item in reconciliation.values()
        )
    }

    report_path = REPORTS / f"{batch_id}_report.json"

    with open(report_path, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n" + "=" * 55)

    if report["overall_passed"]:
        print("RECONCILIATION PASSED")
    else:
        print("RECONCILIATION FAILED")

    print(f"Quality report: {report_path}")
    print(f"Silver folder: {silver_batch}")
    print("BRONZE TO SILVER COMPLETED")
    print("=" * 55)

    if not report["overall_passed"]:
        raise RuntimeError(
            "Row reconciliation failed. Check the quality report."
        )


if __name__ == "__main__":
    main()
