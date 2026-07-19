"""
01_data_generation.py
----------------------
Generates a realistic synthetic retail sales dataset (55,000+ records) that mimics
a global retail/superstore operation. The data is intentionally seeded with real-world
data quality problems (nulls, duplicates, inconsistent types, outliers) so that the
cleaning pipeline (02_data_cleaning.py) has genuine work to do.

Output: data/raw/sales_data_raw.csv

Run:
    python 01_data_generation.py
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

RNG_SEED = 42
np.random.seed(RNG_SEED)
random.seed(RNG_SEED)

N_RECORDS = 55000
OUTPUT_PATH = "../data/raw/sales_data_raw.csv"

# ----------------------------------------------------------------------------
# Reference / lookup data
# ----------------------------------------------------------------------------

REGIONS_COUNTRIES_STATES_CITIES = {
    "North America": {
        "United States": {
            "California": ["Los Angeles", "San Francisco", "San Diego"],
            "New York": ["New York City", "Buffalo", "Albany"],
            "Texas": ["Houston", "Austin", "Dallas"],
            "Illinois": ["Chicago", "Springfield"],
            "Florida": ["Miami", "Orlando", "Tampa"],
        },
        "Canada": {
            "Ontario": ["Toronto", "Ottawa"],
            "Quebec": ["Montreal", "Quebec City"],
            "British Columbia": ["Vancouver", "Victoria"],
        },
    },
    "Europe": {
        "United Kingdom": {
            "England": ["London", "Manchester", "Birmingham"],
            "Scotland": ["Edinburgh", "Glasgow"],
        },
        "Germany": {
            "Bavaria": ["Munich", "Nuremberg"],
            "Berlin": ["Berlin"],
        },
        "France": {
            "Ile-de-France": ["Paris"],
            "Provence": ["Marseille", "Nice"],
        },
    },
    "Asia Pacific": {
        "India": {
            "Maharashtra": ["Mumbai", "Pune", "Nashik"],
            "Karnataka": ["Bangalore", "Mysore"],
            "Delhi": ["New Delhi"],
        },
        "Australia": {
            "New South Wales": ["Sydney", "Newcastle"],
            "Victoria": ["Melbourne", "Geelong"],
        },
        "Japan": {
            "Tokyo": ["Tokyo"],
            "Osaka": ["Osaka"],
        },
    },
    "Middle East & Africa": {
        "United Arab Emirates": {
            "Dubai": ["Dubai"],
            "Abu Dhabi": ["Abu Dhabi"],
        },
        "South Africa": {
            "Gauteng": ["Johannesburg", "Pretoria"],
            "Western Cape": ["Cape Town"],
        },
    },
}

CATEGORY_TREE = {
    "Furniture": {
        "Chairs": ["Executive Chair", "Mesh Office Chair", "Recliner", "Bar Stool"],
        "Tables": ["Conference Table", "Study Desk", "Coffee Table", "Dining Table"],
        "Bookcases": ["5-Shelf Bookcase", "Corner Bookcase"],
        "Furnishings": ["Desk Lamp", "Wall Clock", "Photo Frame"],
    },
    "Technology": {
        "Phones": ["Smartphone X200", "Smartphone Lite", "Landline Phone"],
        "Machines": ["Laser Printer", "All-in-One Printer", "Label Maker"],
        "Accessories": ["Wireless Mouse", "Mechanical Keyboard", "USB Hub", "Webcam"],
        "Copiers": ["Desktop Copier", "Industrial Copier"],
    },
    "Office Supplies": {
        "Storage": ["File Cabinet", "Storage Box", "Binder Clips Set"],
        "Art": ["Sketch Pad", "Marker Set", "Color Pencils"],
        "Binders": ["Ring Binder", "Report Cover"],
        "Paper": ["A4 Ream", "Sticky Notes", "Notebook"],
        "Envelopes": ["Manila Envelope", "Padded Mailer"],
        "Fasteners": ["Stapler", "Paper Clips Box"],
        "Labels": ["Shipping Labels", "Barcode Labels"],
        "Supplies": ["Scissors", "Tape Dispenser", "Glue Stick"],
    },
}

SEGMENTS = ["Consumer", "Corporate", "Home Office"]
SHIP_MODES = ["Standard Class", "Second Class", "First Class", "Same Day"]

FIRST_NAMES = ["Amit", "Priya", "John", "Emma", "Wei", "Fatima", "Carlos", "Sophia",
               "Liam", "Olivia", "Noah", "Ava", "Raj", "Anita", "Chen", "Yuki",
               "Mohammed", "Sara", "Lucas", "Mia", "Arjun", "Kavya", "David", "Laura"]
LAST_NAMES = ["Sharma", "Patel", "Smith", "Johnson", "Zhang", "Khan", "Garcia", "Brown",
              "Wilson", "Taylor", "Kumar", "Singh", "Lee", "Tanaka", "Ali", "Davis",
              "Martin", "Clark", "Reddy", "Nair", "Rossi", "Muller", "Dubois", "Cohen"]

SALESPEOPLE = [f"{f} {l}" for f, l in zip(
    random.sample(FIRST_NAMES, 18), random.sample(LAST_NAMES, 18)
)]

# Flatten region/country/state/city into a weighted list for sampling
LOCATION_ROWS = []
for region, countries in REGIONS_COUNTRIES_STATES_CITIES.items():
    for country, states in countries.items():
        for state, cities in states.items():
            for city in cities:
                LOCATION_ROWS.append((region, country, state, city))

# Flatten category tree into product master
PRODUCT_ROWS = []
pid = 1000
for category, subcats in CATEGORY_TREE.items():
    for subcat, products in subcats.items():
        for product in products:
            PRODUCT_ROWS.append((f"PROD-{pid}", product, category, subcat))
            pid += 1

# Base unit price per category (used to make Sales/Profit realistic)
CATEGORY_BASE_PRICE = {
    "Furniture": (80, 1200),
    "Technology": (50, 2000),
    "Office Supplies": (2, 150),
}
CATEGORY_MARGIN_RANGE = {
    "Furniture": (0.02, 0.28),
    "Technology": (0.05, 0.35),
    "Office Supplies": (0.10, 0.45),
}

# ----------------------------------------------------------------------------
# Customer master (unique customers reused across many orders)
# ----------------------------------------------------------------------------

N_CUSTOMERS = 3200
customers = []
for i in range(N_CUSTOMERS):
    cust_id = f"CUST-{10000 + i}"
    name = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
    segment = random.choices(SEGMENTS, weights=[0.55, 0.30, 0.15])[0]
    loc = random.choice(LOCATION_ROWS)
    customers.append((cust_id, name, segment, *loc))

customers_df = pd.DataFrame(
    customers,
    columns=["Customer ID", "Customer Name", "Segment", "Region", "Country", "State", "City"],
)

# ----------------------------------------------------------------------------
# Generate transactional records
# ----------------------------------------------------------------------------

start_date = datetime(2021, 1, 1)
end_date = datetime(2024, 12, 31)
date_range_days = (end_date - start_date).days

records = []
order_counter = 1

for _ in range(N_RECORDS):
    order_id = f"ORD-{100000 + order_counter}"
    order_counter += 1

    order_offset = random.randint(0, date_range_days)
    order_date = start_date + timedelta(days=order_offset)

    ship_mode = random.choices(SHIP_MODES, weights=[0.55, 0.20, 0.15, 0.10])[0]
    ship_lag = {"Same Day": 0, "First Class": random.randint(1, 2),
                "Second Class": random.randint(2, 4), "Standard Class": random.randint(4, 8)}[ship_mode]
    ship_date = order_date + timedelta(days=ship_lag)

    customer_row = customers_df.sample(1).iloc[0]
    product = random.choice(PRODUCT_ROWS)
    product_id, product_name, category, subcategory = product

    quantity = random.randint(1, 14)
    low, high = CATEGORY_BASE_PRICE[category]
    unit_price = round(np.random.uniform(low, high), 2)
    discount = random.choices([0, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5],
                               weights=[0.35, 0.2, 0.15, 0.12, 0.1, 0.05, 0.03])[0]

    sales = round(unit_price * quantity * (1 - discount), 2)
    margin_low, margin_high = CATEGORY_MARGIN_RANGE[category]
    margin_pct = np.random.uniform(margin_low, margin_high)
    # occasionally simulate a loss-making order (common in real retail data)
    if random.random() < 0.08:
        margin_pct = -abs(np.random.uniform(0.02, 0.15))
    profit = round(sales * margin_pct, 2)

    salesperson = random.choice(SALESPEOPLE)

    records.append({
        "Order ID": order_id,
        "Order Date": order_date.strftime("%Y-%m-%d"),
        "Ship Date": ship_date.strftime("%Y-%m-%d"),
        "Ship Mode": ship_mode,
        "Customer ID": customer_row["Customer ID"],
        "Customer Name": customer_row["Customer Name"],
        "Segment": customer_row["Segment"],
        "Country": customer_row["Country"],
        "State": customer_row["State"],
        "City": customer_row["City"],
        "Region": customer_row["Region"],
        "Product ID": product_id,
        "Product Name": product_name,
        "Category": category,
        "Sub Category": subcategory,
        "Sales": sales,
        "Quantity": quantity,
        "Discount": discount,
        "Profit": profit,
        "Salesperson": salesperson,
    })

df = pd.DataFrame(records)

# ----------------------------------------------------------------------------
# Inject realistic data quality issues (so cleaning script has real work to do)
# ----------------------------------------------------------------------------

n = len(df)

# 1. Missing values scattered across several columns
for col, frac in [("Customer Name", 0.01), ("City", 0.008), ("Discount", 0.015),
                   ("Profit", 0.01), ("Ship Date", 0.005), ("Salesperson", 0.02)]:
    idx = df.sample(frac=frac, random_state=random.randint(1, 9999)).index
    df.loc[idx, col] = np.nan

# 2. Duplicate rows (exact duplicates of existing orders)
dup_rows = df.sample(frac=0.01, random_state=7)
df = pd.concat([df, dup_rows], ignore_index=True)

# 3. Inconsistent text casing / whitespace
mask = df.sample(frac=0.05, random_state=11).index
df.loc[mask, "Category"] = df.loc[mask, "Category"].str.upper()
mask2 = df.sample(frac=0.05, random_state=12).index
df.loc[mask2, "Region"] = df.loc[mask2, "Region"].str.lower()
mask3 = df.sample(frac=0.03, random_state=13).index
df.loc[mask3, "Customer Name"] = "  " + df.loc[mask3, "Customer Name"].astype(str) + "  "

# 4. Wrong / inconsistent data types (numbers stored as strings with symbols)
df["Sales"] = df["Sales"].astype(object)
df["Discount"] = df["Discount"].astype(object)

mask4 = df.sample(frac=0.04, random_state=14).index
df.loc[mask4, "Sales"] = df.loc[mask4, "Sales"].apply(lambda x: f"${x}")

mask5 = df.sample(frac=0.03, random_state=15).index
df.loc[mask5, "Discount"] = df.loc[mask5, "Discount"].apply(
    lambda x: f"{float(x)*100:.0f}%" if pd.notnull(x) else x
)

# 5. Outliers in Sales / Quantity / Profit
outlier_idx = df.sample(frac=0.004, random_state=16).index
df.loc[outlier_idx, "Sales"] = df.loc[outlier_idx, "Sales"].apply(
    lambda x: float(str(x).replace("$", "")) * random.uniform(15, 40) if pd.notnull(x) else x
)
outlier_idx2 = df.sample(frac=0.003, random_state=17).index
df.loc[outlier_idx2, "Quantity"] = df.loc[outlier_idx2, "Quantity"] * random.randint(20, 50)

# 6. Invalid / malformed dates (typos)
bad_date_idx = df.sample(frac=0.003, random_state=18).index
df.loc[bad_date_idx, "Order Date"] = "0000-00-00"

# 7. Negative quantities (data entry errors)
neg_idx = df.sample(frac=0.002, random_state=19).index
df.loc[neg_idx, "Quantity"] = -df.loc[neg_idx, "Quantity"]

# Shuffle rows so injected dirty rows aren't clustered at the end
df = df.sample(frac=1, random_state=99).reset_index(drop=True)

df.to_csv(OUTPUT_PATH, index=False)

print(f"Generated {len(df):,} raw records -> {OUTPUT_PATH}")
print(df.dtypes)
print(df.isnull().sum())
