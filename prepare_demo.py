from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent

# Load the original retail dataset
try:
    df = pd.read_csv(BASE_DIR / "data" / "online_retail.csv")
except UnicodeDecodeError:
    df = pd.read_csv(
        BASE_DIR / "data" / "online_retail.csv",
        encoding="latin-1"
    )

# Convert columns into appropriate data types
df["InvoiceDate"] = pd.to_datetime(
    df["InvoiceDate"], errors="coerce"
)

df["Quantity"] = pd.to_numeric(
    df["Quantity"], errors="coerce"
)

df["Price"] = pd.to_numeric(
    df["Price"], errors="coerce"
)

# Select valid purchases within complete calendar months
df = df[
    (df["InvoiceDate"] >= "2011-01-01")
    & (df["InvoiceDate"] < "2011-12-01")
    & (df["Customer ID"].notna())
    & (df["Invoice"].notna())
    & (df["Quantity"] > 0)
    & (df["Price"] > 0)
].copy()

# Exclude cancelled invoices
df = df[
    ~df["Invoice"].astype(str).str.upper().str.startswith("C")
]

# Select 200 unique customers
customers = df["Customer ID"].drop_duplicates()

selected_customers = customers.sample(
    n=min(200, len(customers)),
    random_state=42
)

# Retain purchases belonging to selected customers
demo_df = df[
    df["Customer ID"].isin(selected_customers)
].copy()

# Calculate sales
demo_df["Sales"] = (
    demo_df["Quantity"] * demo_df["Price"]
)

# Sort by transaction date
demo_df = demo_df.sort_values("InvoiceDate")

# Create the demo folder
demo_folder = BASE_DIR / "demo"
demo_folder.mkdir(exist_ok=True)

# Save the demo dataset
demo_path = demo_folder / "retail_demo.csv"
demo_df.to_csv(demo_path, index=False)

print("Demo dataset created successfully!")
print("Rows:", len(demo_df))
print("Customers:", demo_df["Customer ID"].nunique())
print("File size (MB):", round(demo_path.stat().st_size / 1024**2, 2))