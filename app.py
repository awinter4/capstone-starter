"""Streamlit Sales Dashboard

Setup
-----
1. Create a virtual environment (optional).
2. Install dependencies: `pip install streamlit pandas plotly streamlit-plotly-events`.
3. Run the app: `streamlit run app.py`.

The app expects the dataset at `/mnt/data/sales.csv`. If unavailable, it will fall back to `data/sales.csv` in the working directory.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

try:
    from streamlit_plotly_events import plotly_events
except ModuleNotFoundError:  # pragma: no cover - handled at runtime
    plotly_events = None

import streamlit as st


DATA_PATHS = [
    Path("/mnt/data/sales.csv"),
    Path("data/sales.csv"),
]

FILTER_KEYS = {
    "order_date_range": "order_date_range",
    "regions": "regions",
    "states": "states",
    "cities": "cities",
    "segments": "segments",
    "categories": "categories",
    "sub_categories": "sub_categories",
    "ship_modes": "ship_modes",
    "product_query": "product_query",
    "customer_query": "customer_query",
}

CROSS_FILTER_KEY = "cross_filters"
RESET_FLAG = "filters_reset_requested"
DEFAULT_CONTAINER_WIDTH = True


def _load_csv() -> pd.DataFrame:
    for path in DATA_PATHS:
        if path.exists():
            return pd.read_csv(path)
    raise FileNotFoundError("sales.csv not found. Expected at /mnt/data/sales.csv or data/sales.csv")


@st.cache_data(ttl=3600)
def load_data() -> pd.DataFrame:
    df = _load_csv()

    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y", errors="coerce")

    numeric_columns = ["Sales"]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    if "Postal Code" not in df.columns:
        df["Postal Code"] = np.nan
    df["Postal Code"] = (
        pd.to_numeric(df["Postal Code"], errors="coerce")
        .fillna(0)
        .astype(int)
        .astype(str)
    )
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").astype(str)

    week_index = df["Order Date"].dt.isocalendar()
    df["Week"] = week_index["week"].astype(str).radd(week_index["year"].astype(str) + "-W")

    df["Days to Ship"] = (df["Ship Date"] - df["Order Date"]).dt.days
    df["Ship Speed Bucket"] = pd.cut(
        df["Days to Ship"],
        bins=[-np.inf, 0, 2, 4, 7, np.inf],
        labels=["Same Day", "<=2 Days", "3-4 Days", "5-7 Days", ">7 Days"],
    )

    return df


def _ensure_session_state(df: pd.DataFrame) -> None:
    if FILTER_KEYS["order_date_range"] not in st.session_state:
        st.session_state[FILTER_KEYS["order_date_range"]] = (
            df["Order Date"].min().date(),
            df["Order Date"].max().date(),
        )

    defaults = {
        FILTER_KEYS["regions"]: [],
        FILTER_KEYS["states"]: [],
        FILTER_KEYS["cities"]: [],
        FILTER_KEYS["segments"]: [],
        FILTER_KEYS["categories"]: [],
        FILTER_KEYS["sub_categories"]: [],
        FILTER_KEYS["ship_modes"]: [],
        FILTER_KEYS["product_query"]: "",
        FILTER_KEYS["customer_query"]: "",
    }

    for key, value in defaults.items():
        st.session_state.setdefault(key, value)

    st.session_state.setdefault(CROSS_FILTER_KEY, {})
    st.session_state.setdefault(RESET_FLAG, False)


_TEXT_FILTER_KEYS = {
    FILTER_KEYS["product_query"],
    FILTER_KEYS["customer_query"],
}


def _apply_filter_reset(df: pd.DataFrame) -> None:
    if not st.session_state.get(RESET_FLAG):
        return

    st.session_state[RESET_FLAG] = False
    st.session_state[FILTER_KEYS["order_date_range"]] = (
        df["Order Date"].min().date(),
        df["Order Date"].max().date(),
    )

    for key in FILTER_KEYS.values():
        if key == FILTER_KEYS["order_date_range"]:
            continue
        if key in _TEXT_FILTER_KEYS:
            st.session_state[key] = ""
        else:
            st.session_state[key] = []

    st.session_state[CROSS_FILTER_KEY] = {}


def _render_filter_controls(df: pd.DataFrame) -> None:
    st.markdown("### Filters")
    col_date, col_product, col_customer, col_reset = st.columns([2, 1.2, 1.2, 0.7])

    with col_date:
        date_range = st.date_input(
            "Order Date",
            value=st.session_state[FILTER_KEYS["order_date_range"]],
            min_value=df["Order Date"].min().date(),
            max_value=df["Order Date"].max().date(),
            key=FILTER_KEYS["order_date_range"],
        )

    with col_product:
        st.text_input(
            "Product Name contains",
            value=st.session_state[FILTER_KEYS["product_query"]],
            key=FILTER_KEYS["product_query"],
            placeholder="e.g., Chair",
        )

    with col_customer:
        st.text_input(
            "Customer Name contains",
            value=st.session_state[FILTER_KEYS["customer_query"]],
            key=FILTER_KEYS["customer_query"],
            placeholder="e.g., Gut",
        )

    with col_reset:
        if st.button("Reset", type="secondary"):
            st.session_state[RESET_FLAG] = True
            st.rerun()

    multi_row_one = st.columns(4)
    multi_row_two = st.columns(3)

    with multi_row_one[0]:
        st.multiselect(
            "Region",
            options=sorted(df["Region"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["regions"]],
            key=FILTER_KEYS["regions"],
        )
    with multi_row_one[1]:
        st.multiselect(
            "State",
            options=sorted(df["State"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["states"]],
            key=FILTER_KEYS["states"],
        )
    with multi_row_one[2]:
        st.multiselect(
            "City",
            options=sorted(df["City"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["cities"]],
            key=FILTER_KEYS["cities"],
        )
    with multi_row_one[3]:
        st.multiselect(
            "Segment",
            options=sorted(df["Segment"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["segments"]],
            key=FILTER_KEYS["segments"],
        )

    with multi_row_two[0]:
        st.multiselect(
            "Category",
            options=sorted(df["Category"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["categories"]],
            key=FILTER_KEYS["categories"],
        )
    with multi_row_two[1]:
        st.multiselect(
            "Sub-Category",
            options=sorted(df["Sub-Category"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["sub_categories"]],
            key=FILTER_KEYS["sub_categories"],
        )
    with multi_row_two[2]:
        st.multiselect(
            "Ship Mode",
            options=sorted(df["Ship Mode"].dropna().unique()),
            default=st.session_state[FILTER_KEYS["ship_modes"]],
            key=FILTER_KEYS["ship_modes"],
        )


def _apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    filtered = df.copy()

    start_date, end_date = st.session_state[FILTER_KEYS["order_date_range"]]
    if start_date:
        filtered = filtered[filtered["Order Date"] >= pd.Timestamp(start_date)]
    if end_date:
        filtered = filtered[filtered["Order Date"] <= pd.Timestamp(end_date)]

    if st.session_state[FILTER_KEYS["regions"]]:
        filtered = filtered[filtered["Region"].isin(st.session_state[FILTER_KEYS["regions"]])]
    if st.session_state[FILTER_KEYS["states"]]:
        filtered = filtered[filtered["State"].isin(st.session_state[FILTER_KEYS["states"]])]
    if st.session_state[FILTER_KEYS["cities"]]:
        filtered = filtered[filtered["City"].isin(st.session_state[FILTER_KEYS["cities"]])]
    if st.session_state[FILTER_KEYS["segments"]]:
        filtered = filtered[filtered["Segment"].isin(st.session_state[FILTER_KEYS["segments"]])]
    if st.session_state[FILTER_KEYS["categories"]]:
        filtered = filtered[filtered["Category"].isin(st.session_state[FILTER_KEYS["categories"]])]
    if st.session_state[FILTER_KEYS["sub_categories"]]:
        filtered = filtered[filtered["Sub-Category"].isin(st.session_state[FILTER_KEYS["sub_categories"]])]
    if st.session_state[FILTER_KEYS["ship_modes"]]:
        filtered = filtered[filtered["Ship Mode"].isin(st.session_state[FILTER_KEYS["ship_modes"]])]

    product_query = st.session_state[FILTER_KEYS["product_query"]].strip()
    if product_query:
        filtered = filtered[filtered["Product Name"].str.contains(product_query, case=False, na=False)]

    customer_query = st.session_state[FILTER_KEYS["customer_query"]].strip()
    if customer_query:
        filtered = filtered[filtered["Customer Name"].str.contains(customer_query, case=False, na=False)]

    cross_filters = st.session_state.get(CROSS_FILTER_KEY, {})
    if "Category" not in cross_filters:
        cross_filters.pop("Sub-Category", None)
    for key, value in cross_filters.items():
        if key in filtered.columns:
            if isinstance(value, list):
                filtered = filtered[filtered[key].isin(value)]
            else:
                filtered = filtered[filtered[key] == value]

    return filtered


def build_filters(df: pd.DataFrame) -> pd.DataFrame:
    _ensure_session_state(df)
    _apply_filter_reset(df)
    _render_filter_controls(df)
    if st.session_state.get(CROSS_FILTER_KEY):
        chips = [f"{key}: {value}" for key, value in st.session_state[CROSS_FILTER_KEY].items()]
        st.caption("Active selections: " + ", ".join(chips))
        if st.button("Clear selections", key="clear_cross_filters"):
            st.session_state[CROSS_FILTER_KEY] = {}
            st.rerun()
    return _apply_filters(df)


def _toggle_cross_filter(field: str, value: str) -> None:
    current = st.session_state[CROSS_FILTER_KEY].get(field)
    if current == value:
        st.session_state[CROSS_FILTER_KEY].pop(field, None)
    else:
        st.session_state[CROSS_FILTER_KEY][field] = value
    st.rerun()


def _plot(fig: go.Figure, *, key: str, height: int = 420) -> List[dict]:
    if plotly_events is None:
        st.plotly_chart(fig, use_container_width=DEFAULT_CONTAINER_WIDTH)
        return []
    return plotly_events(
        fig,
        click_event=True,
        key=key,
        override_height=height,
    )


def _format_currency(value: float) -> str:
    if pd.isna(value):
        return "$0"
    return f"${value:,.0f}"


def render_kpis(df: pd.DataFrame) -> None:
    st.markdown("### Performance")
    total_sales = df["Sales"].sum()
    total_orders = df["Order ID"].nunique()
    avg_ship = df["Days to Ship"].mean()
    avg_order_value = total_sales / total_orders if total_orders else np.nan

    cards = st.columns(4)
    cards[0].metric("Total Sales", _format_currency(total_sales))
    cards[1].metric(
        "Avg Order Value",
        _format_currency(avg_order_value) if not pd.isna(avg_order_value) else "–",
    )
    cards[2].metric("Total Orders", f"{total_orders:,}")
    cards[3].metric(
        "Avg Days to Ship",
        f"{avg_ship:.1f}" if not pd.isna(avg_ship) else "–",
    )


def _render_time_series(df: pd.DataFrame) -> None:
    st.subheader("Monthly Sales Trend")
    if df.empty:
        st.info("No data for the current filters.")
        return

    monthly = (
        df.groupby(pd.Grouper(key="Order Date", freq="MS"))["Sales"]
        .sum()
        .reset_index()
        .sort_values("Order Date")
    )
    monthly["Month"] = monthly["Order Date"].dt.strftime("%Y-%m")

    show_roll = st.checkbox("Show 3M rolling average", value=True, key="roll_toggle")
    fig = make_subplots(specs=[[{"secondary_y": False}]])

    fig.add_trace(
        go.Bar(
            x=monthly["Month"],
            y=monthly["Sales"],
            name="Sales",
            marker_color="#2E86DE",
            hovertemplate="%{x}<br>Sales: %{y:$,.0f}<extra></extra>",
        )
    )

    if show_roll:
        monthly["Sales_roll"] = monthly["Sales"].rolling(window=3).mean()
        fig.add_trace(
            go.Scatter(
                x=monthly["Month"],
                y=monthly["Sales_roll"],
                mode="lines",
                name="Sales 3M Avg",
                line=dict(color="#E17055", dash="dash"),
                hovertemplate="%{x}<br>3M Avg: %{y:$,.0f}<extra></extra>",
            ),
        )

    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        bargap=0.2,
        margin=dict(t=40, l=40, r=20, b=40),
    )
    fig.update_yaxes(title_text="Sales")

    events = _plot(fig, key="time_series", height=400)
    if events:
        month_value = events[0].get("x")
        if month_value:
            _toggle_cross_filter("Order Month", month_value)


def _render_category_bar(df: pd.DataFrame) -> None:
    st.subheader("Sales by Category")
    if df.empty:
        st.info("No data for the current filters.")
        return

    category_filter = st.session_state[CROSS_FILTER_KEY].get("Category")

    if category_filter:
        base = df[df["Category"] == category_filter]
        grouped = (
            base.groupby("Sub-Category")["Sales"]
            .sum()
            .sort_values(ascending=False)
            .reset_index()
        )
        title = f"Sub-Categories in {category_filter}"
        fig = go.Figure(
            data=[
                go.Bar(
                    x=grouped["Sales"],
                    y=grouped["Sub-Category"],
                    orientation="h",
                    text=grouped["Sales"].map(lambda v: f"${v:,.0f}"),
                    hovertemplate="Sub-Category: %{y}<br>Sales: %{x:$,.0f}<extra></extra>",
                    name="Sales",
                    marker=dict(color="#6C5CE7"),
                )
            ]
        )
        fig.update_layout(margin=dict(t=40, l=120, r=20, b=40), title=title)
        events = _plot(fig, key="sub_category_bar")
        if events:
            sub_value = events[0].get("y")
            if sub_value:
                _toggle_cross_filter("Sub-Category", sub_value)
        if st.button("Back to Categories"):
            st.session_state[CROSS_FILTER_KEY].pop("Category", None)
            st.session_state[CROSS_FILTER_KEY].pop("Sub-Category", None)
            st.rerun()
    else:
        grouped = (
            df.groupby("Category")["Sales"]
            .sum()
            .reset_index()
        )
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=grouped["Category"],
                y=grouped["Sales"],
                name="Sales",
                marker_color="#0984E3",
                hovertemplate="Category: %{x}<br>Sales: %{y:$,.0f}<extra></extra>",
            )
        )
        fig.update_layout(margin=dict(t=40, l=40, r=20, b=40))
        events = _plot(fig, key="category_bar")
        if events:
            category = events[0].get("x")
            if category:
                _toggle_cross_filter("Category", category)


def _render_heatmap(df: pd.DataFrame) -> None:
    st.subheader("Avg Days to Ship by Region & Segment")
    if df.empty:
        st.info("No data for the current filters.")
        return
    pivot = (
        df.groupby(["Region", "Segment"])
        .agg(AvgShip=("Days to Ship", "mean"))
        .reset_index()
    )
    fig = px.density_heatmap(
        pivot,
        x="Segment",
        y="Region",
        z="AvgShip",
        color_continuous_scale="Blues",
        text_auto=".1f",
        labels={"AvgShip": "Avg Days"},
    )
    fig.update_coloraxes(colorbar_title="Days")
    fig.update_layout(margin=dict(t=40, l=80, r=20, b=40))

    events = _plot(fig, key="heatmap")
    if events:
        region = events[0].get("y")
        segment = events[0].get("x")
        updates = {}
        if region:
            updates["Region"] = region
        if segment:
            updates["Segment"] = segment
        for key, value in updates.items():
            current = st.session_state[CROSS_FILTER_KEY].get(key)
            if current == value:
                st.session_state[CROSS_FILTER_KEY].pop(key, None)
            else:
                st.session_state[CROSS_FILTER_KEY][key] = value
        if updates:
            st.rerun()


def _render_top_products(df: pd.DataFrame) -> None:
    st.subheader("Top 10 Products by Sales")
    if df.empty:
        st.info("No data for the current filters.")
        return
    grouped = (
        df.groupby(["Product ID", "Product Name"])
        .agg(
            Sales=("Sales", "sum"),
            AvgShip=("Days to Ship", "mean"),
            Orders=("Order ID", "nunique"),
        )
        .sort_values("Sales", ascending=False)
        .head(10)
        .reset_index()
    )
    fig = go.Figure(
        go.Bar(
            x=grouped["Sales"],
            y=grouped["Product Name"],
            orientation="h",
            marker=dict(color=grouped["AvgShip"], colorscale="Viridis"),
            customdata=np.stack(
                [grouped["Product ID"], grouped["AvgShip"], grouped["Orders"]], axis=-1
            ),
            hovertemplate=(
                "Product: %{y}<br>Sales: %{x:$,.0f}<br>Avg Days to Ship: %{customdata[1]:.1f}<br>Unique Orders: %{customdata[2]}<extra></extra>"
            ),
        )
    )
    fig.update_layout(margin=dict(t=40, l=120, r=20, b=40))
    events = _plot(fig, key="top_products")
    if events:
        custom = events[0].get("customdata")
        if custom:
            product_id = custom[0]
            _toggle_cross_filter("Product ID", product_id)


def _render_scatter(df: pd.DataFrame) -> None:
    st.subheader("Sales vs. Days to Ship")
    if df.empty:
        st.info("No data for the current filters.")
        return

    scatter_df = df.dropna(subset=["Days to Ship", "Sales"])
    if scatter_df.empty:
        st.info("Days to Ship is unavailable for the current filters.")
        return

    fig = px.scatter(
        scatter_df,
        x="Days to Ship",
        y="Sales",
        size="Sales",
        color="Ship Mode",
        hover_name="Product Name",
        custom_data=[
            "Order ID",
            "Customer Name",
            "City",
            "State",
            "Segment",
            "Category",
            "Sub-Category",
        ],
        template="plotly_white",
    )

    fig.update_traces(
        hovertemplate=(
            "Order ID: %{customdata[0]}<br>"
            "Customer: %{customdata[1]}<br>"
            "Location: %{customdata[2]}, %{customdata[3]}<br>"
            "Segment: %{customdata[4]}<br>"
            "Category: %{customdata[5]} / %{customdata[6]}<br>"
            "Days to Ship: %{x}<br>"
            "Sales: $%{y:,.0f}<extra></extra>"
        )
    )

    fig.update_layout(
        margin=dict(t=40, l=40, r=20, b=40),
        xaxis_title="Days to Ship",
        yaxis_title="Sales",
    )

    events = _plot(fig, key="shipping_scatter")
    if events:
        custom = events[0].get("customdata")
        if custom:
            order_id = custom[0]
            _toggle_cross_filter("Order ID", order_id)


def _render_small_multiples(df: pd.DataFrame) -> None:
    if df.empty:
        return
    if df["State"].nunique() != 1:
        return

    st.subheader("Sales by Sub-Category Over Time")
    grouped = (
        df.groupby(["Order Month", "Sub-Category"])["Sales"]
        .sum()
        .reset_index()
    )
    grouped["Order Month"] = pd.to_datetime(grouped["Order Month"], format="%Y-%m", errors="coerce")
    grouped = grouped.dropna(subset=["Order Month"]).sort_values("Order Month")
    fig = px.line(
        grouped,
        x="Order Month",
        y="Sales",
        color="Sub-Category",
        facet_col="Sub-Category",
        facet_col_wrap=4,
        height=500,
    )
    fig.update_xaxes(tickformat="%Y-%m")
    fig.update_yaxes(matches=None, showticklabels=False)
    fig.update_layout(margin=dict(t=40, l=40, r=20, b=80))
    st.plotly_chart(fig, use_container_width=DEFAULT_CONTAINER_WIDTH)


def render_charts(df: pd.DataFrame) -> None:
    _render_time_series(df)

    left, right = st.columns(2)
    with left:
        _render_category_bar(df)
    with right:
        _render_heatmap(df)

    bottom_left, bottom_right = st.columns(2)
    with bottom_left:
        _render_top_products(df)
    with bottom_right:
        _render_scatter(df)

    _render_small_multiples(df)


def _format_table(df: pd.DataFrame) -> pd.DataFrame:
    table_df = df[
        [
            "Order ID",
            "Order Date",
            "Customer Name",
            "Segment",
            "Ship Mode",
            "City",
            "State",
            "Sales",
            "Days to Ship",
        ]
    ].copy()
    table_df["Order Date"] = table_df["Order Date"].dt.date
    table_df["Sales"] = table_df["Sales"].map(_format_currency)
    return table_df


def render_table(df: pd.DataFrame) -> None:
    st.markdown("### Orders")
    if df.empty:
        st.info("No orders found for the selected filters.")
        return
    table_df = _format_table(df)
    st.dataframe(table_df, use_container_width=DEFAULT_CONTAINER_WIDTH)
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download CSV",
        csv_bytes,
        file_name="filtered_orders.csv",
        mime="text/csv",
    )


def render_header() -> None:
    st.set_page_config(page_title="Sales Performance Dashboard", layout="wide")
    st.title("Sales Performance Dashboard")
    st.caption("Interactive view of sales and fulfillment performance across segments.")
    if plotly_events is None:
        st.warning(
            "Install `streamlit-plotly-events` to enable cross-filter interactions (pip install streamlit-plotly-events)."
        )


def main() -> None:
    render_header()
    df = load_data()
    filtered_df = build_filters(df)
    render_kpis(filtered_df)
    render_charts(filtered_df)
    render_table(filtered_df)


if __name__ == "__main__":
    main()
