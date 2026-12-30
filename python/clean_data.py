
import pandas as pd
import os

SOURCE = "data/source"
SILVER = "data/silver"
QUARANTINE = "data/quarantine"

os.makedirs(SILVER, exist_ok=True)
os.makedirs(QUARANTINE, exist_ok=True)

# Read source datasets
customers = pd.read_csv(f"{SOURCE}/customers.csv")
products = pd.read_csv(f"{SOURCE}/products.csv")
stores = pd.read_csv(f"{SOURCE}/stores.csv")
orders = pd.read_csv(f"{SOURCE}/orders.csv")
sales = pd.read_csv(f"{SOURCE}/sales_details.csv")


def save_quarantine(df, filename, reason):
    """Save rejected records with a reason."""
    rejected = df.copy()
    rejected["reject_reason"] = reason
    rejected.to_csv(f"{QUARANTINE}/{filename}", index=False)


# 1. CUSTOMERS: Remove duplicate IDs
duplicate_customers = customers[
    customers.duplicated(subset="customer_id", keep="first")
]
save_quarantine(
    duplicate_customers,
    "duplicate_customers.csv",
    "Duplicate customer ID"
)

customers = customers.drop_duplicates(
    subset="customer_id", keep="first"
)

# Clean city names
customers["city"] = customers["city"].str.strip().str.title()

# 2. PRODUCTS: Check prices
bad_products = products[
    products["unit_price"].isna()
    | (products["unit_price"] < products["unit_cost"])
]

save_quarantine(
    bad_products,
    "invalid_products.csv",
    "Missing price or price lower than cost"
)

products = products.drop(bad_products.index)

# 3. ORDERS: Check customer IDs
missing_customers = orders[
    orders["customer_id"].isna()
]

save_quarantine(
    missing_customers,
    "missing_customer_ids.csv",
    "Missing customer ID"
)

orders = orders.dropna(subset=["customer_id"])

# Check date values
orders["order_date"] = pd.to_datetime(
    orders["order_date"],
    errors="coerce",
    format="mixed",
    dayfirst=True
)

bad_dates = orders[orders["order_date"].isna()]

save_quarantine(
    bad_dates,
    "invalid_dates.csv",
    "Invalid or impossible order date"
)

orders = orders.dropna(subset=["order_date"])

# Check store references
valid_store_ids = set(stores["store_id"])

invalid_stores = orders[
    ~orders["store_id"].isin(valid_store_ids)
]

save_quarantine(
    invalid_stores,
    "invalid_stores.csv",
    "Store ID does not exist"
)

orders = orders[
    orders["store_id"].isin(valid_store_ids)
]

# 4. SALES DETAILS: Check quantity
invalid_quantity = sales[sales["quantity"] <= 0]

save_quarantine(
    invalid_quantity,
    "invalid_quantities.csv",
    "Quantity must be greater than zero"
)

sales = sales[sales["quantity"] > 0]
# Check missing or invalid unit prices

invalid_prices = sales[
    sales["unit_price"].isna()
    | (sales["unit_price"] <= 0)
]

save_quarantine(
    invalid_prices,
    "invalid_sales_prices.csv",
    "Missing or invalid unit price"
)

sales = sales.drop(invalid_prices.index)

# Remove duplicate transactions
duplicate_sales = sales[
    sales.duplicated(
        subset=[
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "discount_pct"
        ],
        keep="first"
    )
]

save_quarantine(
    duplicate_sales,
    "duplicate_transactions.csv",
    "Duplicate transaction"
)

sales = sales.drop_duplicates(
    subset=[
        "order_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount_pct"
    ],
    keep="first"
)

# 5. SAVE CLEAN DATA
cleaned_data = {
    "customers": customers,
    "products": products,
    "stores": stores,
    "orders": orders,
    "sales_details": sales
}

for name, df in cleaned_data.items():
    df.to_csv(f"{SILVER}/{name}.csv", index=False)
    print(f"{name}: {len(df):,} clean rows")

print("\nData cleaning completed!")
print("Clean files saved in data/silver")
print("Rejected files saved in data/quarantine")

