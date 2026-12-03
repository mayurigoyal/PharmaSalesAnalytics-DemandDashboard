import io
import streamlit as st
import pandas as pd
import plotly.express as px
from analytics import clean_sales_data, summarize_sales, monthly_trend, category_summary, top_drugs, seasonal_summary, inventory_recommendations
from db_utils import save_to_sqlite, query_monthly_sales

st.set_page_config(page_title="Pharma Sales Analytics", page_icon="💊", layout="wide")
st.title("💊 Pharma Sales Analytics & Demand Dashboard")
st.caption("Python-based sales analysis, demand trends and inventory planning")

with st.sidebar:
    st.header("Data")
    uploaded = st.file_uploader("Upload a pharmacy sales CSV (optional)", type=["csv"])
    st.caption("Expected columns are listed in README.md. If no file is uploaded, the included sample dataset is used.")
    st.divider()
    st.header("Filters")

@st.cache_data
def load_default():
    return pd.read_csv("data/sample_pharma_sales.csv")

raw = pd.read_csv(uploaded) if uploaded is not None else load_default()
try:
    data = clean_sales_data(raw)
except Exception as exc:
    st.error(f"Could not read this dataset: {exc}")
    st.stop()

min_date, max_date = data["date"].min().date(), data["date"].max().date()
with st.sidebar:
    date_range = st.date_input("Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    categories = sorted(data["atc_category"].dropna().unique().tolist())
    selected_categories = st.multiselect("ATC categories", categories, default=categories)
    regions = sorted(data["region"].dropna().unique().tolist())
    selected_regions = st.multiselect("Regions", regions, default=regions)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered = data[
    data["date"].dt.date.between(start_date, end_date)
    & data["atc_category"].isin(selected_categories)
    & data["region"].isin(selected_regions)
].copy()

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

kpis = summarize_sales(filtered)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Total sales", f"${kpis['sales']:,.0f}")
c2.metric("Units sold", f"{kpis['units']:,.0f}")
c3.metric("Transactions", f"{kpis['transactions']:,}")
c4.metric("Average transaction", f"${kpis['avg_transaction']:,.2f}")

st.subheader("Sales performance")
left, right = st.columns(2)
monthly = monthly_trend(filtered)
left.plotly_chart(px.line(monthly, x="month", y="sales_amount", markers=True,
                          title="Monthly sales trend", labels={"month":"Month","sales_amount":"Sales ($)"}),
                  use_container_width=True)
cats = category_summary(filtered)
right.plotly_chart(px.bar(cats, x="atc_category", y="sales_amount", color="atc_category",
                          title="Sales by ATC category", labels={"atc_category":"ATC category","sales_amount":"Sales ($)"}),
                   use_container_width=True)

st.subheader("Product and seasonal insights")
left, right = st.columns(2)
left.plotly_chart(px.bar(top_drugs(filtered), x="drug_name", y="sales_amount",
                         title="Top 10 drugs by sales", labels={"drug_name":"Drug","sales_amount":"Sales ($)"}),
                  use_container_width=True)
seasonal = seasonal_summary(filtered)
right.plotly_chart(px.bar(seasonal, x="season", y="sales_amount", title="Sales by season",
                          labels={"season":"Season","sales_amount":"Sales ($)"}),
                   use_container_width=True)

st.subheader("Inventory planning recommendations")
recommendations = inventory_recommendations(filtered)
st.dataframe(recommendations, use_container_width=True, hide_index=True)

st.subheader("Monthly SQL summary")
db_path = "data/pharma_sales.db"
save_to_sqlite(filtered, db_path)
sql_monthly = query_monthly_sales(db_path)
st.dataframe(sql_monthly, use_container_width=True, hide_index=True)

csv_bytes = filtered.to_csv(index=False).encode("utf-8")
st.download_button("Download filtered data (CSV)", csv_bytes, "filtered_pharma_sales.csv", "text/csv")

excel_buffer = io.BytesIO()
with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    filtered.to_excel(writer, sheet_name="Sales Data", index=False)
    monthly.to_excel(writer, sheet_name="Monthly Summary", index=False)
    cats.to_excel(writer, sheet_name="Category Summary", index=False)
    recommendations.to_excel(writer, sheet_name="Recommendations", index=False)
st.download_button("Download analysis report (Excel)", excel_buffer.getvalue(),
                   "pharma_sales_analysis.xlsx",
                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

st.caption("Sample data is synthetic and intended for demonstration. Replace it with a real, authorized dataset before reporting business findings.")
