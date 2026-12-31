"""Dashboard. Run with: uv run streamlit run dashboard.py"""

import streamlit as st

from analysis import charts, metrics

st.set_page_config(page_title="My App", layout="wide")
st.title("My App")

everything = metrics.available_filters()
date_column, country_column = st.columns(2)
period = date_column.date_input(
    "Period",
    (everything.start, everything.end),
    min_value=everything.start,
    max_value=everything.end,
)
countries = country_column.multiselect("Countries", everything.countries, everything.countries)

if not isinstance(period, tuple) or len(period) != 2:
    st.info("Pick an end date.")
    st.stop()
if not countries:
    st.info("Pick at least one country.")
    st.stop()

filters = metrics.Filters(period[0], period[1], countries)
summary = metrics.summary(filters)
if not summary["orders"]:
    st.info("No paid orders match these filters.")
    st.stop()

tiles = st.columns(4)
tiles[0].metric("Revenue", f"${summary['revenue']:,.0f}")
tiles[1].metric("Paid orders", f"{summary['orders']:,.0f}")
tiles[2].metric("Average order", f"${summary['average_order']:,.2f}")
tiles[3].metric("Customers who ordered again", f"{summary['repeat_rate']:.0%}")

monthly, by_country = metrics.monthly_revenue(filters), metrics.revenue_by_country(filters)
left, right = st.columns([2, 1])
with left:
    st.subheader("Revenue by month")
    st.altair_chart(charts.monthly_line(monthly), theme=None)
with right:
    st.subheader("Revenue by country")
    st.altair_chart(charts.country_bars(by_country), theme=None)

with st.expander("Show the data"):
    left, right = st.columns([2, 1])
    left.dataframe(monthly, hide_index=True)
    right.dataframe(by_country, hide_index=True)
