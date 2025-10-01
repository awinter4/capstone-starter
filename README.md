# Sales Performance Dashboard

A concise, executive-ready dashboard that surfaces how we sell, who we sell to, and how quickly we deliver. The app is built with Streamlit, Pandas, and Plotly and reads directly from `data/sales.csv`.

## What Leaders See at a Glance
- **Total Sales** with trend line and optional 3-month rolling view to spot growth or softness.
- **Average Order Value, Order Count, and Days to Ship** for a quick pulse on revenue quality and operational speed.
- **Category & Sub-Category Sales** so you can drill from broad performance into specific product lines in one click.
- **Regional Fulfillment Heatmap** highlighting where shipping is fast versus lagging by segment.
- **Top Products Leaderboard** color-coded by ship-time to surface best-sellers and fulfillment friction simultaneously.
- **Sales vs. Days to Ship Scatter** to isolate slow deliveries on high-dollar orders for immediate follow-up.
- **State-Specific Small Multiples** (auto-appear when a single state is selected) to track product trends over time.

All tiles, charts, and tables react instantly to filters and cross-selections, keeping decision-making in sync.

## Using the Dashboard
1. *(Optional)* Create and activate a virtual environment.
2. Install the dependencies:
   ```bash
   pip install streamlit pandas plotly streamlit-plotly-events
   ```
3. Launch the app from the project root:
   ```bash
   streamlit run app.py
   ```
4. Open the provided local URL (default `http://localhost:8501`). Leave the terminal running; stop with `Ctrl+C` when finished.

## Filter Playbook
- Date range, geography, customer/product search, and segment/category pickers sit across the top.
- Clicking bars, heatmap cells, product rows, or scatter points applies cross-filters for deeper inspection.
- Use the **Reset** button to clear everything back to the full data view.
- Download the exact filtered order list at any time via the **Download CSV** button in the Orders table.

## Data Snapshot
- Source: `data/sales.csv` (18 columns, 9,800 rows of U.S. orders).
- Core fields: order/ship dates, ship mode, customer details, geography, product hierarchy, and sales dollars.
- Derived in-app: order month, ship-speed buckets, days-to-ship, and aggregated metrics for the visuals.

## Tech Stack
- Streamlit for the interactive experience.
- Pandas for data prep and aggregation.
- Plotly for charts with rich hover states and drill-downs.

The application is designed for leaders who want immediate insight into revenue and fulfillment without needing to touch a spreadsheet.
