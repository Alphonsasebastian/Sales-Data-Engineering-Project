
import pandas as pd
import numpy as np
from faker import Faker
import os
import json
import argparse
from pathlib import Path


# ============================================================
# PROJECT PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SILVER_BATCH = "batch_20261227_065631"


# ============================================================
# ARGUMENTS
# ============================================================

parser = argparse.ArgumentParser(
    description="Full and incremental data generator"
)

parser.add_argument("--seed", type=int, default=42)
parser.add_argument("--lines", type=int, default=1_000_000)
parser.add_argument("--out", default="data/source/")

parser.add_argument(
    "--incremental",
    action="store_true",
    help="Generate an incremental batch"
)

parser.add_argument(
    "--date",
    default="2026-12-27",
    help="Effective date for incremental changes (YYYY-MM-DD)"
)

parser.add_argument(
    "--orders",
    type=int,
    default=10_000,
    help="Number of new orders in incremental mode"
)

parser.add_argument(
    "--customers-to-change",
    type=int,
    default=200
)

parser.add_argument(
    "--base-batch-id",
    default=DEFAULT_SILVER_BATCH
)

args = parser.parse_args()

rng = np.random.default_rng(args.seed)
fake = Faker()
Faker.seed(args.seed)


# ============================================================
# FULL DATA GENERATION
# ============================================================

def generate_full_data():

    os.makedirs(args.out, exist_ok=True)

    print("\nStarting FULL data generation...")

    # --------------------------------------------------------
    # CUSTOMERS
    # --------------------------------------------------------

    n_customers = 50_000

    customers = pd.DataFrame({
        "customer_id": [
            f"C{i:05d}" for i in range(1, n_customers + 1)
        ],
        "first_name": [
            fake.first_name() for _ in range(n_customers)
        ],
        "last_name": [
            fake.last_name() for _ in range(n_customers)
        ],
        "email": [
            fake.email() for _ in range(n_customers)
        ],
        "phone": [
            fake.phone_number() for _ in range(n_customers)
        ],
        "city": rng.choice(
            ["Kochi", "Trivandrum", "Kozhikode", "Thrissur"],
            n_customers
        ),
        "region": rng.choice(
            ["North", "Central", "South"], n_customers
        ),
        "segment": rng.choice(
            ["Regular", "Premium", "VIP"], n_customers
        ),
        "registration_date": (
            pd.to_datetime("2022-01-01")
            + pd.to_timedelta(
                rng.integers(0, 730, n_customers),
                unit="D"
            )
        )
    })

    customers = pd.concat([
        customers,
        customers.sample(frac=0.01, random_state=args.seed)
    ], ignore_index=True)

    messy_indices = rng.choice(
        customers.index,
        size=int(len(customers) * 0.02),
        replace=False
    )

    customers.loc[messy_indices, "city"] = (
        customers.loc[messy_indices, "city"].str.upper() + " "
    )

    # --------------------------------------------------------
    # PRODUCTS
    # --------------------------------------------------------

    n_products = 1_000

    products = pd.DataFrame({
        "product_id": [
            f"P{i:04d}" for i in range(1, n_products + 1)
        ],
        "product_name": [
            f"Product {i}" for i in range(1, n_products + 1)
        ],
        "category": rng.choice(
            ["Electronics", "Clothing", "Home", "Food"],
            n_products
        ),
        "sub_category": rng.choice(
            ["General", "Premium", "Basic"], n_products
        ),
        "brand": rng.choice(
            ["Brand A", "Brand B", "Brand C"], n_products
        ),
        "unit_price": np.round(
            rng.uniform(100, 5000, n_products), 2
        ),
        "unit_cost": np.round(
            rng.uniform(40, 3000, n_products), 2
        )
    })

    products["unit_cost"] = (
        products["unit_price"]
        * rng.uniform(0.4, 0.85, n_products)
    )

    bad_products = rng.choice(
        products.index, size=5, replace=False
    )

    products.loc[bad_products[:2], "unit_price"] = np.nan

    products.loc[bad_products[2:], "unit_price"] = (
        products.loc[bad_products[2:], "unit_cost"] - 10
    )

    # --------------------------------------------------------
    # STORES
    # --------------------------------------------------------

    n_stores = 25

    stores = pd.DataFrame({
        "store_id": [
            f"S{i:02d}" for i in range(1, n_stores + 1)
        ],
        "store_name": [
            f"Store {i}" for i in range(1, n_stores + 1)
        ],
        "city": rng.choice(
            ["Kochi", "Trivandrum", "Kozhikode", "Thrissur"],
            n_stores
        ),
        "region": rng.choice(
            ["North", "Central", "South"], n_stores
        ),
        "store_type": rng.choice(
            ["Flagship", "Express"], n_stores
        ),
        "opened_date": (
            pd.to_datetime("2018-01-01")
            + pd.to_timedelta(
                rng.integers(0, 2000, n_stores),
                unit="D"
            )
        )
    })

    # --------------------------------------------------------
    # ORDERS
    # --------------------------------------------------------

    n_orders = 400_000

    order_customers = rng.integers(
        0, n_customers, n_orders
    )

    order_stores = rng.integers(
        0, n_stores, n_orders
    )

    orders = pd.DataFrame({
        "order_id": [
            f"O{i:06d}" for i in range(1, n_orders + 1)
        ],
        "customer_id": [
            f"C{i+1:05d}" for i in order_customers
        ],
        "store_id": [
            f"S{i+1:02d}" for i in order_stores
        ],
        "order_date": (
            pd.to_datetime("2023-01-01")
            + pd.to_timedelta(
                rng.integers(0, 1096, n_orders),
                unit="D"
            )
        ),
        "channel": rng.choice(
            ["Online", "Offline"], n_orders
        ),
        "payment_method": rng.choice(
            ["Cash", "Card", "UPI"], n_orders
        )
    })

    missing_count = int(n_orders * 0.005)

    missing_idx = rng.choice(
        orders.index, missing_count, replace=False
    )

    orders.loc[missing_idx, "customer_id"] = None

    invalid_count = int(n_orders * 0.003)

    invalid_idx = rng.choice(
        orders.index, invalid_count, replace=False
    )

    orders.loc[invalid_idx, "store_id"] = "INVALID_STORE"

    date_count = int(n_orders * 0.003)

    date_idx = rng.choice(
        orders.index, date_count, replace=False
    )

    orders["order_date"] = orders["order_date"].astype(str)

    orders.loc[
        date_idx[:date_count // 2], "order_date"
    ] = "31/02/2025"

    orders.loc[
        date_idx[date_count // 2:], "order_date"
    ] = "bad-date"

    # --------------------------------------------------------
    # SALES DETAILS
    # --------------------------------------------------------

    n_lines = args.lines

    extra_lines = n_lines - n_orders

    if extra_lines < 0 or extra_lines > n_orders * 5:
        raise ValueError(
            "Line count must allow 1 to 6 lines per order."
        )

    slots = rng.choice(
        n_orders * 5,
        size=extra_lines,
        replace=False
    )

    line_counts = (
        1 + np.bincount(slots // 5, minlength=n_orders)
    )

    line_order_indices = np.repeat(
        np.arange(n_orders), line_counts
    )

    product_indices = rng.integers(
        0, n_products, n_lines
    )

    sales_details = pd.DataFrame({
        "line_id": [
            f"L{i:07d}" for i in range(1, n_lines + 1)
        ],
        "order_id": (
            orders.iloc[line_order_indices]["order_id"].to_numpy()
        ),
        "product_id": [
            f"P{i+1:04d}" for i in product_indices
        ],
        "quantity": rng.integers(1, 6, n_lines),
        "unit_price": (
            products.iloc[product_indices]["unit_price"].to_numpy()
        ),
        "discount_pct": rng.choice(
            [0, 5, 10, 15, 20],
            size=n_lines,
            p=[0.70, 0.10, 0.08, 0.07, 0.05]
        )
    })

    bad_qty_count = int(n_lines * 0.002)

    bad_qty_idx = rng.choice(
        sales_details.index,
        bad_qty_count,
        replace=False
    )

    sales_details.loc[
        bad_qty_idx[:bad_qty_count // 2], "quantity"
    ] = 0

    sales_details.loc[
        bad_qty_idx[bad_qty_count // 2:], "quantity"
    ] = -1

    duplicate_lines = sales_details.sample(
        frac=0.005, random_state=args.seed
    )

    sales_details = pd.concat(
        [sales_details, duplicate_lines],
        ignore_index=True
    )

    datasets = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "orders": orders,
        "sales_details": sales_details
    }

    for name, df in datasets.items():
        path = Path(args.out) / f"{name}.csv"
        df.to_csv(path, index=False)
        print(f"{name}: {len(df):,} rows saved")

    manifest = {
        "mode": "full",
        "seed": args.seed,
        "row_counts": {
            name: len(df) for name, df in datasets.items()
        },
        "injected_issues": {
            "duplicate_customers": int(n_customers * 0.01),
            "messy_city_values": len(messy_indices),
            "missing_customer_ids": missing_count,
            "invalid_store_references": invalid_count,
            "bad_dates": date_count,
            "invalid_quantities": bad_qty_count,
            "duplicate_transactions": len(duplicate_lines),
            "bad_product_prices": len(bad_products)
        }
    }

    with open(Path(args.out) / "_manifest.json", "w") as file:
        json.dump(manifest, file, indent=4, default=str)

    print("\nFULL data generation completed!")


# ============================================================
# INCREMENTAL DATA GENERATION
# ============================================================

def generate_incremental_data():

    effective_date = pd.to_datetime(args.date)

    if pd.isna(effective_date):
        raise ValueError("Invalid incremental date.")

    if args.orders <= 0:
        raise ValueError("Incremental order count must be positive.")

    if not 0 <= args.customers_to_change:
        raise ValueError("Customer change count cannot be negative.")

    if not args.orders <= args.lines <= args.orders * 6:
        raise ValueError(
            "Incremental lines must allow 1 to 6 lines per order."
        )

    batch_date = effective_date.strftime("%Y%m%d")

    output_dir = (
        PROJECT_ROOT
        / "data"
        / "incremental_source"
        / f"batch_{batch_date}"
    )

    output_dir.mkdir(parents=True, exist_ok=True)

    silver_dir = (
        PROJECT_ROOT
        / "data"
        / "silver"
        / args.base_batch_id
    )

    print("\nStarting INCREMENTAL data generation...")
    print(f"Base Silver batch: {args.base_batch_id}")
    print(f"Effective date: {effective_date.date()}")

    # --------------------------------------------------------
    # READ CLEAN SILVER DIMENSION DATA
    # --------------------------------------------------------

    required_files = [
        "customers.parquet",
        "products.parquet",
        "stores.parquet"
    ]

    for filename in required_files:
        if not (silver_dir / filename).exists():
            raise FileNotFoundError(
                f"Missing file: {silver_dir / filename}"
            )

    customers = pd.read_parquet(
        silver_dir / "customers.parquet"
    )

    products = pd.read_parquet(
        silver_dir / "products.parquet"
    )

    stores = pd.read_parquet(
        silver_dir / "stores.parquet"
    )

    customers = customers.copy()
    products = products.copy()
    stores = stores.copy()

    # --------------------------------------------------------
    # CHANGE 200 CUSTOMER CITIES
    # --------------------------------------------------------

    if args.customers_to_change > len(customers):
        raise ValueError(
            "Cannot change more customers than exist."
        )

    city_options = [
        "Kottayam",
        "Kannur",
        "Palakkad",
        "Alappuzha",
        "Kollam",
        "Kasaragod",
        "Malappuram",
        "Wayanad"
    ]

    changed_indices = rng.choice(
        customers.index,
        size=args.customers_to_change,
        replace=False
    )

    changed_customer_ids = []

    for index in changed_indices:

        old_city = str(customers.at[index, "city"])

        available_cities = [
            city for city in city_options
            if city.lower() != old_city.strip().lower()
        ]

        new_city = rng.choice(available_cities)

        customers.at[index, "city"] = new_city

        changed_customer_ids.append(
            customers.at[index, "customer_id"]
        )

    print(
        f"Customer city changes: {len(changed_customer_ids):,}"
    )

    # --------------------------------------------------------
    # GENERATE NEW ORDERS
    # --------------------------------------------------------

    customer_ids = customers["customer_id"].dropna().tolist()
    store_ids = stores["store_id"].dropna().tolist()

    product_ids = products["product_id"].dropna().tolist()

    if not customer_ids or not store_ids or not product_ids:
        raise ValueError(
            "Customer, store or product dimension is empty."
        )

    order_customer_ids = rng.choice(
        customer_ids,
        size=args.orders,
        replace=True
    )

    # Ensure every changed customer has at least one new order.
    guaranteed_count = min(
        len(changed_customer_ids), args.orders
    )

    if guaranteed_count:
        order_customer_ids[:guaranteed_count] = (
            changed_customer_ids[:guaranteed_count]
        )

    order_ids = [
        f"O_INC_{batch_date}_{i:06d}"
        for i in range(1, args.orders + 1)
    ]

    orders = pd.DataFrame({
        "order_id": order_ids,
        "customer_id": order_customer_ids,
        "store_id": rng.choice(
            store_ids, size=args.orders, replace=True
        ),
        "order_date": effective_date.strftime("%Y-%m-%d"),
        "channel": rng.choice(
            ["Online", "Offline"], args.orders
        ),
        "payment_method": rng.choice(
            ["Cash", "Card", "UPI"], args.orders
        )
    })

    # --------------------------------------------------------
    # GENERATE NEW SALES LINES
    # --------------------------------------------------------

    extra_lines = args.lines - args.orders

    slots = rng.choice(
        args.orders * 5,
        size=extra_lines,
        replace=False
    )

    line_counts = (
        1 + np.bincount(slots // 5, minlength=args.orders)
    )

    line_order_indices = np.repeat(
        np.arange(args.orders), line_counts
    )

    selected_product_indices = rng.integers(
        0, len(products), args.lines
    )

    selected_products = products.iloc[
        selected_product_indices
    ].reset_index(drop=True)

    sales_details = pd.DataFrame({
        "line_id": [
            f"L_INC_{batch_date}_{i:07d}"
            for i in range(1, args.lines + 1)
        ],
        "order_id": (
            orders.iloc[line_order_indices]["order_id"].to_numpy()
        ),
        "product_id": (
            selected_products["product_id"].to_numpy()
        ),
        "quantity": rng.integers(1, 6, args.lines),
        "unit_price": (
            pd.to_numeric(
                selected_products["unit_price"]
            ).to_numpy()
        ),
        "discount_pct": rng.choice(
            [0, 5, 10, 15, 20],
            size=args.lines,
            p=[0.70, 0.10, 0.08, 0.07, 0.05]
        )
    })

    # --------------------------------------------------------
    # SAVE ALL FIVE CSV FILES
    # --------------------------------------------------------

    datasets = {
        "customers": customers,
        "products": products,
        "stores": stores,
        "orders": orders,
        "sales_details": sales_details
    }

    for name, df in datasets.items():

        path = output_dir / f"{name}.csv"

        df.to_csv(path, index=False)

        print(f"{name}: {len(df):,} rows saved")

    # --------------------------------------------------------
    # SAVE INCREMENTAL MANIFEST
    # --------------------------------------------------------

    manifest = {
        "mode": "incremental",
        "seed": args.seed,
        "effective_date": effective_date.strftime("%Y-%m-%d"),
        "base_batch_id": args.base_batch_id,
        "changed_customer_count": len(changed_customer_ids),
        "changed_customer_ids": [
            str(customer_id)
            for customer_id in changed_customer_ids
        ],
        "row_counts": {
            name: len(df)
            for name, df in datasets.items()
        },
        "injected_issues": {
            "duplicate_customers": 0,
            "messy_city_values": 0,
            "missing_customer_ids": 0,
            "invalid_store_references": 0,
            "bad_dates": 0,
            "invalid_quantities": 0,
            "duplicate_transactions": 0,
            "bad_product_prices": 0
        }
    }

    with open(output_dir / "_manifest.json", "w") as file:
        json.dump(manifest, file, indent=4, default=str)

    print("\nINCREMENTAL data generation completed!")
    print(f"Output folder: {output_dir}")


# ============================================================
# MAIN
# ============================================================

if __name__ == "__main__":

    if args.incremental:
        generate_incremental_data()
    else:
        generate_full_data()
