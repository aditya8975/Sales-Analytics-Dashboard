"""
03_eda_analysis.py
--------------------
Exploratory Data Analysis on the cleaned sales dataset. Produces a full set of
professional, presentation-ready charts saved to ../images/ for use in the
README and portfolio write-up.

Charts produced:
    1. Monthly Sales Trend
    2. Monthly Profit Trend
    3. Category Distribution (Sales share)
    4. Region Performance (Sales & Profit)
    5. Customer Analysis (Segment distribution + order value distribution)
    6. Correlation Heatmap (numeric features)
    7. Top 10 Products by Sales
    8. Top 10 Customers by Sales
    9. Profit Margin by Category
    10. Sales by Ship Mode / Order Size

Input:  data/processed/sales_data_cleaned.csv
Output: images/*.png
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

DATA_PATH = "../data/processed/sales_data_cleaned.csv"
IMG_DIR = "../images"

sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams.update({
    "figure.dpi": 120,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
    "font.family": "DejaVu Sans",
})

BRAND_COLORS = ["#2C3E50", "#2980B9", "#27AE60", "#E67E22", "#8E44AD", "#C0392B", "#16A085"]


def millions_formatter(x, pos):
    if abs(x) >= 1e6:
        return f"${x/1e6:.1f}M"
    if abs(x) >= 1e3:
        return f"${x/1e3:.0f}K"
    return f"${x:.0f}"


def load_data():
    df = pd.read_csv(DATA_PATH, parse_dates=["Order Date", "Ship Date"])
    print(f"Loaded cleaned data: {df.shape[0]:,} rows")
    return df


def chart_sales_trend(df):
    monthly = df.groupby(df["Order Date"].dt.to_period("M"))["Sales"].sum()
    monthly.index = monthly.index.to_timestamp()

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(monthly.index, monthly.values, color=BRAND_COLORS[1], linewidth=2.2, marker="o", markersize=3)
    ax.fill_between(monthly.index, monthly.values, alpha=0.12, color=BRAND_COLORS[1])
    ax.set_title("Monthly Sales Trend (2021-2024)")
    ax.set_ylabel("Total Sales")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    ax.set_xlabel("")
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/01_monthly_sales_trend.png")
    plt.close(fig)


def chart_profit_trend(df):
    monthly = df.groupby(df["Order Date"].dt.to_period("M"))["Profit"].sum()
    monthly.index = monthly.index.to_timestamp()

    fig, ax = plt.subplots(figsize=(12, 5))
    colors = [BRAND_COLORS[2] if v >= 0 else BRAND_COLORS[5] for v in monthly.values]
    ax.bar(monthly.index, monthly.values, width=20, color=colors)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_title("Monthly Profit Trend (2021-2024)")
    ax.set_ylabel("Total Profit")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/02_monthly_profit_trend.png")
    plt.close(fig)


def chart_category_distribution(df):
    cat_sales = df.groupby("Category")["Sales"].sum().sort_values(ascending=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    axes[0].pie(
        cat_sales.values, labels=cat_sales.index, autopct="%1.1f%%",
        colors=BRAND_COLORS, startangle=90, wedgeprops={"edgecolor": "white", "linewidth": 1.5},
        textprops={"fontsize": 10},
    )
    axes[0].set_title("Sales Share by Category")

    subcat = df.groupby("Sub Category")["Sales"].sum().sort_values(ascending=True).tail(10)
    axes[1].barh(subcat.index, subcat.values, color=BRAND_COLORS[1])
    axes[1].set_title("Top 10 Sub-Categories by Sales")
    axes[1].xaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))

    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/03_category_distribution.png")
    plt.close(fig)


def chart_region_performance(df):
    region_perf = df.groupby("Region").agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).sort_values("Sales", ascending=False)

    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(region_perf))
    width = 0.35
    ax.bar(x - width/2, region_perf["Sales"], width, label="Sales", color=BRAND_COLORS[1])
    ax.bar(x + width/2, region_perf["Profit"], width, label="Profit", color=BRAND_COLORS[2])
    ax.set_xticks(x)
    ax.set_xticklabels(region_perf.index, rotation=15)
    ax.set_title("Regional Performance: Sales vs Profit")
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    ax.legend()
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/04_region_performance.png")
    plt.close(fig)


def chart_customer_analysis(df):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    seg = df.groupby("Segment")["Sales"].sum().sort_values(ascending=False)
    axes[0].bar(seg.index, seg.values, color=BRAND_COLORS[:len(seg)])
    axes[0].set_title("Sales by Customer Segment")
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))

    order_values = df.groupby("Order ID")["Sales"].sum()
    axes[1].hist(order_values[order_values < order_values.quantile(0.98)], bins=40, color=BRAND_COLORS[3], edgecolor="white")
    axes[1].set_title("Distribution of Order Values")
    axes[1].set_xlabel("Order Value ($)")
    axes[1].set_ylabel("Number of Orders")

    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/05_customer_analysis.png")
    plt.close(fig)


def chart_correlation_heatmap(df):
    numeric_cols = ["Sales", "Quantity", "Discount", "Profit", "Profit Margin", "Shipping Delay (Days)"]
    corr = df[numeric_cols].corr()

    fig, ax = plt.subplots(figsize=(8, 6.5))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax,
                linewidths=0.5, cbar_kws={"shrink": 0.8})
    ax.set_title("Correlation Heatmap: Numeric Features")
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/06_correlation_heatmap.png")
    plt.close(fig)


def chart_top_products(df):
    top_products = df.groupby("Product Name")["Sales"].sum().sort_values(ascending=True).tail(10)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top_products.index, top_products.values, color=BRAND_COLORS[4])
    ax.set_title("Top 10 Products by Sales")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/07_top_products.png")
    plt.close(fig)


def chart_top_customers(df):
    top_customers = df.groupby("Customer Name")["Sales"].sum().sort_values(ascending=True).tail(10)

    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(top_customers.index, top_customers.values, color=BRAND_COLORS[0])
    ax.set_title("Top 10 Customers by Sales")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/08_top_customers.png")
    plt.close(fig)


def chart_profit_margin_by_category(df):
    margin = df.groupby("Category").apply(lambda g: g["Profit"].sum() / g["Sales"].sum()).sort_values()

    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [BRAND_COLORS[5] if v < 0 else BRAND_COLORS[2] for v in margin.values]
    ax.barh(margin.index, margin.values * 100, color=colors)
    ax.set_title("Profit Margin (%) by Category")
    ax.set_xlabel("Profit Margin (%)")
    ax.axvline(0, color="black", linewidth=0.8)
    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/09_profit_margin_by_category.png")
    plt.close(fig)


def chart_shipmode_ordersize(df):
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))

    ship = df.groupby("Ship Mode")["Sales"].sum().sort_values(ascending=False)
    axes[0].bar(ship.index, ship.values, color=BRAND_COLORS[1])
    axes[0].set_title("Sales by Ship Mode")
    axes[0].yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    axes[0].tick_params(axis="x", rotation=15)

    size_cat = df.groupby("Order Size Category", observed=True)["Sales"].sum()
    axes[1].bar(size_cat.index.astype(str), size_cat.values, color=BRAND_COLORS[3])
    axes[1].set_title("Sales by Order Size Category")
    axes[1].yaxis.set_major_formatter(mticker.FuncFormatter(millions_formatter))
    axes[1].tick_params(axis="x", rotation=15)

    fig.tight_layout()
    fig.savefig(f"{IMG_DIR}/10_shipmode_ordersize.png")
    plt.close(fig)


def print_summary_insights(df):
    print("\n--- Key Business Insights ---")
    print(f"Total Sales: ${df['Sales'].sum():,.0f}")
    print(f"Total Profit: ${df['Profit'].sum():,.0f}")
    print(f"Overall Profit Margin: {df['Profit'].sum() / df['Sales'].sum() * 100:.2f}%")
    print(f"Total Orders: {df['Order ID'].nunique():,}")
    print(f"Average Order Value: ${df.groupby('Order ID')['Sales'].sum().mean():,.2f}")

    best_cat = df.groupby("Category")["Sales"].sum().idxmax()
    worst_margin_cat = df.groupby("Category").apply(lambda g: g["Profit"].sum()/g["Sales"].sum()).idxmin()
    print(f"Best-selling category: {best_cat}")
    print(f"Lowest-margin category: {worst_margin_cat}")

    top_region = df.groupby("Region")["Sales"].sum().idxmax()
    print(f"Top-performing region: {top_region}")


def main():
    df = load_data()
    chart_sales_trend(df)
    chart_profit_trend(df)
    chart_category_distribution(df)
    chart_region_performance(df)
    chart_customer_analysis(df)
    chart_correlation_heatmap(df)
    chart_top_products(df)
    chart_top_customers(df)
    chart_profit_margin_by_category(df)
    chart_shipmode_ordersize(df)
    print_summary_insights(df)
    print(f"\nAll charts saved to {IMG_DIR}/")


if __name__ == "__main__":
    main()
