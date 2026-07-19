"""
02_data_cleaning.py
--------------------
Complete data cleaning + feature engineering pipeline for the raw sales dataset.

Steps performed:
    1. Load raw data
    2. Standardize text fields (trim whitespace, fix casing)
    3. Fix data types (Sales, Discount stored as strings -> numeric)
    4. Handle invalid / malformed dates
    5. Handle missing values (imputation strategy per column)
    6. Remove duplicate records
    7. Detect and treat outliers (IQR method) in Sales, Quantity, Profit
    8. Feature engineering:
         - Profit Margin
         - Order Year / Month / Quarter / Month Name
         - Shipping Delay (days)
         - Order Month-Year label (for time series charts)
    9. Final validation + export cleaned dataset

Input:  data/raw/sales_data_raw.csv
Output: data/processed/sales_data_cleaned.csv
"""

import numpy as np
import pandas as pd

RAW_PATH = "../data/raw/sales_data_raw.csv"
CLEAN_PATH = "../data/processed/sales_data_cleaned.csv"


def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    print(f"Loaded raw data: {df.shape[0]:,} rows, {df.shape[1]} columns")
    return df


def clean_text_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Trim whitespace and normalize casing on categorical/text columns."""
    text_cols = [
        "Customer Name", "Segment", "Country", "State", "City", "Region",
        "Product Name", "Category", "Sub Category", "Salesperson", "Ship Mode",
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()
        df[col] = df[col].replace({"nan": np.nan, "None": np.nan})

    # Normalize casing to Title Case for consistency (fixes "OFFICE SUPPLIES", "north america" etc.)
    for col in ["Category", "Sub Category", "Region", "Country", "State", "City", "Segment"]:
        df[col] = df[col].str.title()

    return df


def fix_numeric_types(df: pd.DataFrame) -> pd.DataFrame:
    """Convert Sales and Discount columns to proper numeric types, stripping symbols."""
    df["Sales"] = (
        df["Sales"].astype(str)
        .str.replace("$", "", regex=False)
        .str.replace(",", "", regex=False)
    )
    df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")

    def parse_discount(val):
        if pd.isnull(val):
            return np.nan
        val = str(val).strip()
        if val.endswith("%"):
            return float(val.replace("%", "")) / 100.0
        return float(val)

    df["Discount"] = df["Discount"].apply(parse_discount)
    df["Profit"] = pd.to_numeric(df["Profit"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")

    return df


def fix_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Parse date columns and drop rows with unrecoverable/invalid dates."""
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], errors="coerce")

    before = len(df)
    df = df[df["Order Date"].notnull()].copy()
    print(f"Dropped {before - len(df):,} rows with invalid/malformed Order Date")

    # If Ship Date missing, impute using median shipping lag by Ship Mode
    median_lag = (
        (df["Ship Date"] - df["Order Date"]).dt.days
        .groupby(df["Ship Mode"]).transform("median")
    )
    missing_ship = df["Ship Date"].isnull()
    df.loc[missing_ship, "Ship Date"] = (
        df.loc[missing_ship, "Order Date"]
        + pd.to_timedelta(median_lag[missing_ship].fillna(3), unit="D")
    )
    return df


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """Impute or drop missing values with a documented, column-specific strategy."""
    # Customer Name: unknown -> label explicitly rather than drop the order
    df["Customer Name"] = df["Customer Name"].fillna("Unknown Customer")

    # City: impute using the most frequent city for that State
    df["City"] = df.groupby("State")["City"].transform(
        lambda s: s.fillna(s.mode().iloc[0] if not s.mode().empty else "Unknown City")
    )
    df["City"] = df["City"].fillna("Unknown City")

    # Salesperson: assign to "Unassigned" bucket rather than drop revenue-bearing rows
    df["Salesperson"] = df["Salesperson"].fillna("Unassigned")

    # Discount: assume no discount applied when missing
    df["Discount"] = df["Discount"].fillna(0.0)

    # Profit: impute using category-level average profit margin applied to Sales
    category_margin = df.groupby("Category").apply(
        lambda g: (g["Profit"] / g["Sales"]).replace([np.inf, -np.inf], np.nan).mean()
    )
    missing_profit = df["Profit"].isnull()
    df.loc[missing_profit, "Profit"] = df.loc[missing_profit].apply(
        lambda r: r["Sales"] * category_margin.get(r["Category"], 0.15), axis=1
    )

    remaining_nulls = df.isnull().sum()
    remaining_nulls = remaining_nulls[remaining_nulls > 0]
    print("Remaining nulls after imputation:\n", remaining_nulls if not remaining_nulls.empty else "None")

    return df


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates(subset=["Order ID", "Product ID", "Customer ID"], keep="first")
    df = df.drop_duplicates()
    print(f"Removed {before - len(df):,} duplicate rows")
    return df


def fix_invalid_values(df: pd.DataFrame) -> pd.DataFrame:
    """Correct logically invalid values (e.g., negative quantities from data-entry errors)."""
    neg_qty = df["Quantity"] < 0
    print(f"Corrected {neg_qty.sum():,} negative Quantity values (converted to absolute value)")
    df.loc[neg_qty, "Quantity"] = df.loc[neg_qty, "Quantity"].abs()

    # Drop rows where Sales is missing/invalid even after cleaning (unrecoverable)
    before = len(df)
    df = df[df["Sales"].notnull() & (df["Sales"] > 0)].copy()
    print(f"Dropped {before - len(df):,} rows with missing/non-positive Sales")

    return df


def treat_outliers(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detect outliers in Sales, Quantity, and Profit using the IQR method.
    Rather than deleting outliers outright (which would remove legitimate large
    B2B orders), values are capped (winsorized) at the outlier boundary. This
    preserves record count for accurate order/customer counts while preventing
    extreme values from distorting aggregate KPIs and charts.
    """
    def cap_outliers(series: pd.Series, factor: float = 3.0) -> pd.Series:
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - factor * iqr, q3 + factor * iqr
        capped = series.clip(lower=max(lower, 0), upper=upper)
        n_capped = (series != capped).sum()
        return capped, n_capped

    for col in ["Sales", "Quantity", "Profit"]:
        capped, n = cap_outliers(df[col])
        df[col] = capped
        print(f"Capped {n:,} outlier values in '{col}' using IQR (factor=3.0)")

    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create derived columns used throughout EDA, SQL modeling, and Power BI."""
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.month
    df["Order Month Name"] = df["Order Date"].dt.strftime("%b")
    df["Order Quarter"] = df["Order Date"].dt.quarter
    df["Order Month-Year"] = df["Order Date"].dt.to_period("M").astype(str)
    df["Order Weekday"] = df["Order Date"].dt.day_name()

    df["Shipping Delay (Days)"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Shipping Delay (Days)"] = df["Shipping Delay (Days)"].clip(lower=0)

    # Profit Margin = Profit / Sales, guarded against divide-by-zero
    df["Profit Margin"] = np.where(df["Sales"] > 0, df["Profit"] / df["Sales"], 0)
    df["Profit Margin"] = df["Profit Margin"].round(4)

    df["Unit Price"] = (df["Sales"] / df["Quantity"].replace(0, np.nan)).round(2)
    df["Order Size Category"] = pd.cut(
        df["Sales"], bins=[-1, 100, 500, 2000, np.inf],
        labels=["Small (<$100)", "Medium ($100-$500)", "Large ($500-$2000)", "Enterprise ($2000+)"]
    )

    return df


def final_validation(df: pd.DataFrame) -> pd.DataFrame:
    """Run sanity checks and print a data quality summary."""
    assert df["Order Date"].notnull().all(), "Null Order Dates remain!"
    assert (df["Sales"] > 0).all(), "Non-positive Sales values remain!"
    assert df["Quantity"].ge(0).all(), "Negative Quantity values remain!"
    assert df.duplicated().sum() == 0, "Duplicate rows remain!"

    print("\n--- Final Data Quality Summary ---")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {df.shape[1]}")
    print(f"Date range: {df['Order Date'].min().date()} to {df['Order Date'].max().date()}")
    print(f"Unique customers: {df['Customer ID'].nunique():,}")
    print(f"Unique products: {df['Product ID'].nunique():,}")
    print(f"Total Sales: ${df['Sales'].sum():,.2f}")
    print(f"Total Profit: ${df['Profit'].sum():,.2f}")
    return df


def main():
    df = load_data(RAW_PATH)
    df = clean_text_columns(df)
    df = fix_numeric_types(df)
    df = fix_dates(df)
    df = handle_missing_values(df)
    df = remove_duplicates(df)
    df = fix_invalid_values(df)
    df = treat_outliers(df)
    df = engineer_features(df)
    df = final_validation(df)

    df.to_csv(CLEAN_PATH, index=False)
    print(f"\nCleaned dataset saved -> {CLEAN_PATH}")


if __name__ == "__main__":
    main()
