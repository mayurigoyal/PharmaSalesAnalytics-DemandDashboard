import pandas as pd

REQUIRED_COLUMNS = ["date", "drug_id", "drug_name", "atc_category", "units_sold", "unit_price", "sales_amount"]

def clean_sales_data(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate, standardize and clean a pharmacy transaction dataset."""
    df = frame.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))
    if "region" not in df.columns:
        df["region"] = "Unknown"
    if "transaction_id" not in df.columns:
        df["transaction_id"] = [f"ROW-{i+1}" for i in range(len(df))]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in ["units_sold", "unit_price", "sales_amount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["date", "drug_id", "drug_name", "atc_category", "units_sold", "unit_price"])
    df = df.drop_duplicates(subset=["transaction_id"])
    df = df[(df["units_sold"] >= 0) & (df["unit_price"] >= 0)]
    # Recalculate sales to keep the measure consistent with units and price.
    df["sales_amount"] = (df["units_sold"] * df["unit_price"]).round(2)
    df["atc_category"] = df["atc_category"].astype(str).str.strip().str.upper()
    df["region"] = df["region"].fillna("Unknown").astype(str).str.strip()
    return df.sort_values("date").reset_index(drop=True)

def summarize_sales(df):
    sales = float(df["sales_amount"].sum())
    transactions = int(df["transaction_id"].nunique())
    return {
        "sales": sales,
        "units": int(df["units_sold"].sum()),
        "transactions": transactions,
        "avg_transaction": sales / transactions if transactions else 0.0
    }

def monthly_trend(df):
    out = df.assign(month=df["date"].dt.to_period("M").dt.to_timestamp())
    return out.groupby("month", as_index=False).agg(
        sales_amount=("sales_amount", "sum"),
        units_sold=("units_sold", "sum"),
        transactions=("transaction_id", "nunique")
    ).sort_values("month")

def category_summary(df):
    return df.groupby("atc_category", as_index=False).agg(
        sales_amount=("sales_amount", "sum"),
        units_sold=("units_sold", "sum")
    ).sort_values("sales_amount", ascending=False)

def top_drugs(df, limit=10):
    return (df.groupby("drug_name", as_index=False)
            .agg(sales_amount=("sales_amount", "sum"), units_sold=("units_sold", "sum"))
            .sort_values("sales_amount", ascending=False).head(limit))

def seasonal_summary(df):
    out = df.copy()
    month = out["date"].dt.month
    out["season"] = month.map({
        12:"Winter", 1:"Winter", 2:"Winter",
        3:"Spring", 4:"Spring", 5:"Spring",
        6:"Summer", 7:"Summer", 8:"Summer",
        9:"Autumn", 10:"Autumn", 11:"Autumn"
    })
    order = ["Winter", "Spring", "Summer", "Autumn"]
    return (out.groupby("season", as_index=False)["sales_amount"].sum()
            .assign(season=lambda x: pd.Categorical(x["season"], categories=order, ordered=True))
            .sort_values("season"))

def inventory_recommendations(df):
    """Simple planning signal based on recent monthly average units; not a medical forecast."""
    recent = df[df["date"] >= df["date"].max() - pd.Timedelta(days=89)]
    if recent.empty:
        recent = df
    monthly = (recent.groupby(["drug_id", "drug_name"], as_index=False)
               .agg(units_last_period=("units_sold", "sum"),
                    sales=("sales_amount", "sum")))
    monthly["avg_monthly_units_estimate"] = (monthly["units_last_period"] / 3).round(1)
    monthly["suggested_stock_for_next_month"] = (monthly["avg_monthly_units_estimate"] * 1.2).apply(lambda x: int(round(x)))
    monthly["planning_note"] = monthly["avg_monthly_units_estimate"].apply(
        lambda x: "Review higher demand" if x >= monthly["avg_monthly_units_estimate"].quantile(0.75)
        else "Routine monitoring"
    )
    return monthly.sort_values("avg_monthly_units_estimate", ascending=False).head(15)
