# Power BI — DAX Measures Library

This file contains every DAX measure used across the Sales Analytics Dashboard.
Create a dedicated measures table (`_Measures`) in Power BI and paste these in —
keeping measures out of your data tables makes the model much easier to navigate.

Data model assumption: tables are named `FactSales`, `DimCustomer`, `DimProduct`,
`DimRegion`, `DimDate`, `DimSalesperson` (imported from the MySQL views/tables,
or from `vw_sales_full` as a single flattened table — adjust table/column
references below to match whichever you imported).

---

## Core KPIs

```dax
Total Sales =
SUM ( FactSales[Sales] )
```

```dax
Total Profit =
SUM ( FactSales[Profit] )
```

```dax
Total Orders =
DISTINCTCOUNT ( FactSales[OrderID] )
```

```dax
Total Quantity =
SUM ( FactSales[Quantity] )
```

```dax
Profit Margin % =
DIVIDE ( [Total Profit], [Total Sales], 0 )
```

```dax
Average Order Value =
DIVIDE ( [Total Sales], [Total Orders], 0 )
```

```dax
Average Discount % =
AVERAGE ( FactSales[Discount] )
```

---

## Time Intelligence
> Requires a marked Date Table (`DimDate[FullDate]`, contiguous, marked as
> the official date table via Table Tools → Mark as Date Table).

```dax
Sales PY =
CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( DimDate[FullDate] ) )
```

```dax
Sales Growth % =
DIVIDE ( [Total Sales] - [Sales PY], [Sales PY], 0 )
```

```dax
Previous Month Sales =
CALCULATE ( [Total Sales], DATEADD ( DimDate[FullDate], -1, MONTH ) )
```

```dax
Sales MoM Growth % =
DIVIDE ( [Total Sales] - [Previous Month Sales], [Previous Month Sales], 0 )
```

```dax
YTD Sales =
TOTALYTD ( [Total Sales], DimDate[FullDate] )
```

```dax
YTD Profit =
TOTALYTD ( [Total Profit], DimDate[FullDate] )
```

```dax
Running Total Sales =
CALCULATE (
    [Total Sales],
    FILTER (
        ALLSELECTED ( DimDate[FullDate] ),
        DimDate[FullDate] <= MAX ( DimDate[FullDate] )
    )
)
```

```dax
3-Month Moving Avg Sales =
AVERAGEX (
    DATESINPERIOD ( DimDate[FullDate], MAX ( DimDate[FullDate] ), -3, MONTH ),
    [Total Sales]
)
```

---

## Customer Insights

```dax
Total Customers =
DISTINCTCOUNT ( FactSales[CustomerKey] )
```

```dax
Repeat Customers =
CALCULATE (
    DISTINCTCOUNT ( FactSales[CustomerKey] ),
    FILTER (
        VALUES ( FactSales[CustomerKey] ),
        CALCULATE ( DISTINCTCOUNT ( FactSales[OrderID] ) ) > 1
    )
)
```

```dax
Repeat Customer Rate % =
DIVIDE ( [Repeat Customers], [Total Customers], 0 )
```

```dax
Customer Lifetime Value =
DIVIDE ( [Total Sales], [Total Customers], 0 )
```

---

## Product Analysis

```dax
Total Products Sold =
DISTINCTCOUNT ( FactSales[ProductKey] )
```

```dax
Best Selling Category =
CALCULATE (
    SELECTCOLUMNS ( TOPN ( 1, VALUES ( DimProduct[Category] ), [Total Sales] ), DimProduct[Category] )
)
```

```dax
Rank Product by Sales =
RANKX ( ALL ( DimProduct[ProductName] ), [Total Sales], , DESC )
```

---

## Conditional Formatting Helper Measures

```dax
Profit Margin Color =
SWITCH (
    TRUE(),
    [Profit Margin %] < 0, "#C0392B",       -- red: loss
    [Profit Margin %] < 0.10, "#E67E22",     -- orange: thin margin
    [Profit Margin %] < 0.20, "#F1C40F",     -- yellow: healthy
    "#27AE60"                                 -- green: strong margin
)
```

```dax
Sales Growth Icon =
IF ( [Sales Growth %] >= 0, "▲", "▼" )
```

---

## Dynamic Titles (used with Format → Title → Conditional Formatting → fx)

```dax
Dynamic Title - Executive =
"Executive Dashboard — " &
SELECTEDVALUE ( DimDate[YearNumber], "All Years" ) &
" | Total Sales: " & FORMAT ( [Total Sales], "$#,##0,,\"M\"" )
```

```dax
Dynamic Title - Region Filter =
"Sales Performance" &
IF (
    ISFILTERED ( DimRegion[Region] ),
    " — " & SELECTEDVALUE ( DimRegion[Region], "Multiple Regions" ),
    " — All Regions"
)
```

---

## Tooltip Page Measures (for Top Products / Customers tooltip pages)

```dax
Tooltip Sales =
[Total Sales]
```

```dax
Tooltip Profit Margin =
FORMAT ( [Profit Margin %], "0.0%" )
```

```dax
Tooltip Orders =
[Total Orders]
```

---

## Notes on Usage

- All measures use `DIVIDE()` instead of `/` to safely handle divide-by-zero
  without breaking visuals.
- Time intelligence measures require `DimDate` to be a continuous calendar
  table (already generated in `sql/03_populate_dimensions_fact.sql`) marked
  as the official Date Table in Power BI.
- `RANKX` and `TOPN` measures are used for the Top Products / Top Customers
  visuals as an alternative to simply sorting a table visual, and support
  dynamic Top-N slicers if you add a "What-If" parameter.
