
import streamlit as st
import plotly.express as px
import pandas as pd
import hashlib
from pathlib import Path
from io import BytesIO

from analysis import guess_column, load_csv, profile, kpis , rfm
from charts import top_n_bar, trend_line, scatter, histogram

# 1. Configure the page
st.set_page_config(
    page_title="InsightAI",
    layout="wide"
)

# 2. Display the app title and description
st.title("InsightAI - Business Analytics Copilot")
st.write(
    "Explore our sample retail dataset or upload your own "
    "CSV to uncover business insights."
)

# 3. Choose a dataset
dataset_source = st.radio(
    "Choose a dataset",
    ["Try demo dataset", "Upload your own CSV"],
    horizontal=True
)

if dataset_source == "Try demo dataset":
    demo_path = (
        Path(__file__).resolve().parent
        / "demo"
        / "retail_demo.csv"
    )

    if not demo_path.is_file():
        st.error(
            "Demo dataset is unavailable. "
            "Please upload a CSV instead."
        )
        st.stop()

    demo_bytes = demo_path.read_bytes()
    uploaded_file = BytesIO(demo_bytes)
    uploaded_file.name = demo_path.name

    st.info(
        "Demo: Online Retail II, a sample of 2011 "
        "purchase transactions. Sales are in GBP; "
        "profit data is not available."
    )

    st.markdown(
        "[Kaggle Dataset]"
        "(https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci)"
        " | "
        "[Original UCI Dataset and License]"
        "(https://archive.ics.uci.edu/dataset/502/online+retail+ii)"
    )

    st.download_button(
        "Download demo CSV (optional)",
        data=demo_bytes,
        file_name="retail_demo.csv",
        mime="text/csv"
    )

else:
    uploaded_file = st.file_uploader(
        "Upload a CSV file",
        type=["csv"]
    )

# Stop if no file is uploaded
if uploaded_file is None:
    for key in ["df", "filename", "file_signature", "profile_report"]:
        st.session_state.pop(key, None)

    st.info("Upload a CSV file to begin.")
    st.stop()


# 4. Identify the selected dataset
file_signature = (
    dataset_source,
    uploaded_file.name,
    hashlib.sha256(uploaded_file.getbuffer()).hexdigest()
)

# Load the dataset if it is new
if (
    st.session_state.get("file_signature") != file_signature
    or "df" not in st.session_state
):
    try:
        df = load_csv(uploaded_file)

        # Identify price column
        price_col = (
            "Price" if "Price" in df.columns
            else "UnitPrice" if "UnitPrice" in df.columns
            else None
        )

        # Calculate Sales if not already available
        if "Quantity" in df.columns and price_col and "Sales" not in df.columns:
            df["Sales"] = (
                pd.to_numeric(df["Quantity"], errors="coerce").fillna(0)
                * pd.to_numeric(df[price_col], errors="coerce").fillna(0)
            )

        # Save dataset and file information
        st.session_state["df"] = df
        st.session_state["filename"] = uploaded_file.name
        st.session_state["file_signature"] = file_signature

        for key in [
            "profile_report",
            "sales_col",
            "profit_col",
            "order_col",
            "date_col",
            "customer_col",
            "bar_category",
            "bar_value",
            "scatter_x",
            "scatter_y",
            "histogram_col"
        ]:
            st.session_state.pop(key, None)

    except ValueError as e:
        st.session_state.pop("df", None)
        st.session_state.pop("filename", None)
        st.session_state.pop("file_signature", None)
        st.error(str(e))
        st.stop()

    except Exception:
        st.session_state.pop("df", None)
        st.session_state.pop("filename", None)
        st.session_state.pop("file_signature", None)
        st.error("Could not read this file. Is it a valid CSV?")
        st.stop()


# 5. Stop if no usable dataset is available
if "df" not in st.session_state:
    st.info("Upload a CSV file to begin.")
    st.stop()

# 6. Retrieve the saved dataset
df = st.session_state["df"]

st.caption(
    f"Current file: {st.session_state['filename']}"
)

# 6A. Let the user map dataset columns
columns = df.columns.tolist()

if not columns:
    st.error("The uploaded dataset has no columns.")
    st.stop()

with st.sidebar:
    st.header("Column Mapping")

    # Guess the likely columns automatically
    sales_guess = guess_column(
        df, ["sales", "revenue", "amount"]
    )
    profit_guess = guess_column(
        df, ["profit"]
    )
    order_guess = guess_column(
    df,
    ["order id", "order number", "invoice no",
     "invoiceno", "invoice number", "invoice"]
    )

    # Prefer the exact Invoice column if available
    if "Invoice" in df.columns:
        order_guess = "Invoice"
    
    date_guess = guess_column(
        df, ["order date", "date"]
    )
    customer_guess = guess_column(
        df, ["customer name", "customer"]
    )

    # Required Sales column
    sales_options = ["None"] + columns

    sales_col = st.selectbox(
    "Sales column (optional)",
    sales_options,
    index=sales_options.index(sales_guess)
    if sales_guess in columns else 0,
    key="sales_col"
)
    # Optional columns: None is available as a choice
    profit_options = ["None"] + columns
    profit_col = st.selectbox(
        "Profit column (optional)",
        profit_options,
        index=(
            profit_options.index(profit_guess)
            if profit_guess in columns else 0
        ),
        key="profit_col"
    )

    order_options = ["None"] + columns
    order_col = st.selectbox(
        "Order ID column (optional)",
        order_options,
        index=(
            order_options.index(order_guess)
            if order_guess in columns else 0
        ),
        key="order_col"
    )

    date_options = ["None"] + columns
    date_col = st.selectbox(
        "Date column (optional)",
        date_options,
        index=(
            date_options.index(date_guess)
            if date_guess in columns else 0
        ),
        key="date_col"
    )

    customer_options = ["None"] + columns
    customer_col = st.selectbox(
        "Customer column (optional)",
        customer_options,
        index=(
            customer_options.index(customer_guess)
            if customer_guess in columns else 0
        ),
        key="customer_col"
    )


# 7. Create section navigation
selected_section = st.radio(
    "Navigate to:",
    ["Overview", "Dashboard", "Customers"],
    horizontal=True
)

# 8. Overview tab
if selected_section == "Overview":
    st.header("Dataset Overview")

   # Generate the data quality report only once per uploaded dataset
    if "profile_report" not in st.session_state:
        st.session_state["profile_report"] = profile(df)

    report = st.session_state["profile_report"]

    # Create four columns for summary metrics
    col1, col2, col3, col4 = st.columns(4)

    # Display the key dataset metrics
    col1.metric("Rows", report["rows"])
    col2.metric("Columns", report["cols"])
    col3.metric("Duplicate Rows", report["duplicates"])

    # Calculate overall missing-value percentage
    total_cells = df.size
    missing_cells = df.isna().sum().sum()
    missing_percent = (missing_cells / total_cells) * 100

    col4.metric("Missing Values", f"{missing_percent:.1f}%")

    
    # Show business KPIs in the Overview tab
    overview_metrics = kpis(
        df,
        sales_col,
        profit_col,
        order_col,
        date_col
    )

    st.subheader("Business KPIs")

    if date_col != "None" and sales_col != "None":
        st.caption(
            "Monthly growth compares the latest recorded month "
            "with the previous month. Incomplete months may affect this metric."
        )

    if sales_col == "None":
        st.info(
            "Select a sales column in the sidebar "
            "to calculate business KPIs."
        )

    overview_cards = [
        ("Total Sales", overview_metrics["total_sales"], "currency"),
        ("Total Profit", overview_metrics["total_profit"], "currency"),
        ("Profit Margin", overview_metrics["margin_percent"], "percent"),

        (
            "Number of Orders" if order_col != "None"
            else "Transaction Rows",
            overview_metrics["number_of_orders"],
            "integer"
        ),

        (
            "Average Order Value" if order_col != "None"
            else "Average Value per Row",
            overview_metrics["aov"],
            "currency"
        ),

        ("Monthly Sales Growth", overview_metrics["growth_percent"], "percent")
    ]

    available_overview_cards = [
        card for card in overview_cards
        if card[1] is not None
        and not (
            card[0] in ["Total Profit", "Profit Margin"]
            and profit_col == "None"
        )
        and not (
            card[0] == "Monthly Sales Growth"
            and date_col == "None"
        )
    ]

    for start in range(0, len(available_overview_cards), 3):
        row_cards = available_overview_cards[start:start + 3]
        cols = st.columns(len(row_cards))

        for col, (label, value, kind) in zip(cols, row_cards):
            if kind == "currency":
                formatted_value = f"{value:,.2f}"
            elif kind == "percent":
                formatted_value = f"{value:.2f}%"
            else:
                formatted_value = f"{value:,}"

            col.metric(label, formatted_value)


    # Show missing-value analysis
    st.subheader("Missing Values by Column")
    st.dataframe(report["missing"], hide_index=True)

    # Warn about columns with more than 30% missing values
    high_missing = report["missing"][
        report["missing"]["Missing %"] > 30
    ]

    for _, row in high_missing.iterrows():
        st.warning(
            f"'{row['Column']}' has {row['Missing %']}% "
            "missing values."
        )

    # Show column types and statistics
    st.subheader("Column Information")
    st.dataframe(report["types"], hide_index=True)

    # Show potential outliers
    st.subheader("Potential Outliers (IQR Method)")
    st.dataframe(report["outliers"], hide_index=True)

    # Show statistical summary
    st.subheader("Statistical Summary")
    st.dataframe(report["describe"])

    st.subheader("First five rows")
    st.dataframe(df.head())


# 9. Dashboard tab
elif selected_section == "Dashboard":
    st.header("Dashboard")

    if date_col != "None" and sales_col != "None":
        st.caption(
            "Monthly growth compares the latest recorded month "
            "with the previous month. Incomplete months may affect this metric."
    )

    metrics = kpis(
        df,
        sales_col,
        profit_col,
        order_col,
        date_col
    )

    # Display the KPIs that can be calculated
    cards = [
    ("Total Sales", metrics["total_sales"], "currency"),
    ("Total Profit", metrics["total_profit"], "currency"),
    ("Profit Margin", metrics["margin_percent"], "percent"),

    (
        "Number of Orders" if order_col != "None"
        else "Transaction Rows",
        metrics["number_of_orders"],
        "integer"
    ),

    (
        "Average Order Value" if order_col != "None"
        else "Average Value per Row",
        metrics["aov"],
        "currency"
    ),

    ("Monthly Sales Growth", metrics["growth_percent"], "percent")
]

    available_cards = [
        card for card in cards
        if card[1] is not None
        and not (
            card[0] in ["Total Profit", "Profit Margin"]
            and profit_col == "None"
        )
        and not (
            card[0] == "Monthly Sales Growth"
            and date_col == "None"
        )
    ]

    # Show three KPI cards per row
    for start in range(0, len(available_cards), 3):
        row_cards = available_cards[start:start + 3]
        cols = st.columns(len(row_cards))

        for col, (label, value, kind) in zip(cols, row_cards):
            if kind == "currency":
                formatted_value = f"{value:,.2f}"
            elif kind == "percent":
                formatted_value = f"{value:.2f}%"
            else:
                formatted_value = f"{value:,}"

            col.metric(label, formatted_value)

    
    # ---------------------------------
    # 5. Dashboard Charts
    # ---------------------------------

    st.divider()
    st.subheader("Data Visualizations")

    # Identify numerical columns
    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    # Identify categorical columns using a sample to keep it fast
    sample_for_cats = df.head(10000)
    category_cols = [
        col for col in sample_for_cats.select_dtypes(
            include=["object", "string", "category"]
        ).columns
        if 2 <= sample_for_cats[col].nunique() <= 50
    ]

    # ---------------------------------
    # Chart 1: Top N Bar Chart
    # ---------------------------------

    st.subheader("1. Category-wise Analysis")

    if category_cols and numeric_cols:

        col1, col2 = st.columns(2)

        with col1:
            selected_category = st.selectbox(
                "Choose a category column",
                category_cols,
                key="bar_category"
            )

        with col2:
            selected_value = st.selectbox(
                "Choose a numerical column",
                numeric_cols,
                key="bar_value"
            )

        fig = top_n_bar(
            df,
            selected_category,
            selected_value
        )

        st.plotly_chart(fig, use_container_width=True)

        # Calculate insight
        grouped_data = df.groupby(
            selected_category
        )[selected_value].sum().sort_values(ascending=False)

        if len(grouped_data) > 0:
            top_category = grouped_data.index[0]
            total_value = grouped_data.sum()

            if total_value != 0:
                percentage = (
                    grouped_data.iloc[0] / total_value
                ) * 100

                st.info(
                    f"Top category: {top_category}, "
                    f"contributing {percentage:.2f}% "
                    f"of total {selected_value}."
                )

    else:
        st.warning(
            "No suitable categorical or numerical columns found."
        )

    # ---------------------------------
    # Chart 2: Monthly Trend Line
    # ---------------------------------

    st.subheader("2. Monthly Trend Analysis")

    if (
        date_col != "None"
        and date_col in df.columns
        and sales_col in numeric_cols
    ):
        # Get both the chart and the monthly grouped data
        fig, monthly_data = trend_line(df, date_col, sales_col)

        st.plotly_chart(fig, use_container_width=True)

        # Calculate monthly insight directly from the grouped data
        if not monthly_data.empty:
            best_row = monthly_data.loc[monthly_data[sales_col].idxmax()]
            best_month = best_row["Month"]
            best_sales = best_row[sales_col]

            st.info(
                f"Highest sales were recorded in "
                f"{best_month.strftime('%B %Y')}, "
                f"with total sales of {best_sales:,.2f}."
            )

    else:
        st.warning(
            "Select a valid date column and numerical Sales column "
            "in the sidebar to display the monthly trend."
        )
    # ---------------------------------
    # Chart 3: Scatter Plot
    # ---------------------------------

    st.subheader("3. Relationship Between Numerical Columns")

    if len(numeric_cols) >= 2:

        col1, col2 = st.columns(2)

        with col1:
            x_col = st.selectbox(
                "Choose X-axis column",
                numeric_cols,
                key="scatter_x"
            )

        with col2:
            y_options = [col for col in numeric_cols if col != x_col]

            y_col = st.selectbox(
                "Choose Y-axis column",
                y_options,
                key="scatter_y"
            )

        # Use a sample for plotting large datasets
        scatter_df = df.sample(
            n=min(len(df), 10000),
            random_state=42
        )

        fig = scatter(scatter_df, x_col, y_col)

        st.plotly_chart(fig, use_container_width=True)

        # Calculate correlation using the sample
        correlation = scatter_df[[x_col, y_col]].corr().iloc[0, 1]

        if pd.notna(correlation):
            st.info(
                f"The correlation between {x_col} and {y_col} "
                f"is {correlation:.2f}."
            )

    else:
        st.warning(
            "At least two numerical columns are required for a scatter plot."
        )
    # ---------------------------------
    # Chart 4: Histogram
    # ---------------------------------

    st.subheader("4. Numerical Data Distribution")

    if numeric_cols:

        histogram_col = st.selectbox(
            "Choose a column for distribution analysis",
            numeric_cols,
            key="histogram_col"
        )

        fig = histogram(df, histogram_col)

        st.plotly_chart(fig, use_container_width=True)

        # Calculate distribution insight
        mean_value = df[histogram_col].mean()
        median_value = df[histogram_col].median()

        st.info(
            f"Average {histogram_col}: {mean_value:,.2f}. "
            f"Median {histogram_col}: {median_value:,.2f}."
        )

    else:
        st.warning("No numerical columns available for a histogram.")




# 10. Ask tab
elif selected_section == "Ask":
    st.header("Ask InsightAI")
    st.write(
        "Natural-language data questions will be added here."
    )


# 11. Customers tab
elif selected_section == "Customers":
    st.header("Customer Analysis")
    st.write("Understand customer behaviour using RFM segmentation.")
    
    # Create a working copy of the dataset
    customer_df = df.copy()

    # Calculate total purchase amount if Quantity and Price exist
    if "Quantity" in customer_df.columns and "Price" in customer_df.columns:
        customer_df["Amount"] = (
            pd.to_numeric(customer_df["Quantity"], errors="coerce")
            * pd.to_numeric(customer_df["Price"], errors="coerce")
        )
    # Guess the required columns
    guessed_customer = guess_column(
        customer_df, ["customer id", "customer", "client", "buyer"]
    )

    guessed_date = guess_column(
        customer_df, ["invoice date", "order date", "transaction date", "date"]
    )

    guessed_amount = guess_column(
        customer_df, ["sales", "amount", "revenue", "total"]
    )

    if guessed_date is None or guessed_amount is None:
        st.warning("Please check that your dataset has valid date and amount columns.")
        st.stop()

    # Check whether a customer column exists
    if guessed_customer is None:
        st.info("No customer column found, RFM needs one.")
        st.stop()

    # Create three column selectors
    customer_col = st.selectbox(
        "Select Customer Column",
        customer_df.columns,
        index=list(customer_df.columns).index(guessed_customer)
    )

    date_col = st.selectbox(
        "Select Date Column",
        customer_df.columns,
        index=list(customer_df.columns).index(guessed_date)
        if guessed_date is not None else 0
    )

    amount_col = st.selectbox(
        "Select Amount Column",
        customer_df.columns,
        index=list(customer_df.columns).index(guessed_amount)
        if guessed_amount is not None else 0
    )

    # Find the invoice column automatically
    invoice_col = guess_column(
        customer_df, ["invoice", "order id", "order number"]
    )

    # Calculate RFM
    if st.button("Generate Customer Segments"):
        rfm_df = rfm(
            customer_df,
            customer_col,
            date_col,
            amount_col,
            invoice_col
        )

        if rfm_df is None:
            st.warning("At least 5 unique customers are required.")
        else:
            st.success("Customer segmentation completed!")

            # Customer count by segment
            segment_counts = (
                rfm_df["Segment"]
                .value_counts()
                .reset_index()
            )

            segment_counts.columns = ["Segment", "Customers"]

            st.subheader("Customers by Segment")

            fig = px.bar(
                segment_counts,
                x="Segment",
                y="Customers",
                color="Segment",
                title="Customer Segmentation"
            )

            st.plotly_chart(fig, use_container_width=True)

            # Average RFM values by segment
            st.subheader("Average RFM Values by Segment")

            segment_summary = (
                rfm_df.groupby("Segment")[
                    ["Recency", "Frequency", "Monetary"]
                ]
                .mean()
                .reset_index()
            )

            st.dataframe(
                segment_summary,
                use_container_width=True
            )

            # Recommended business actions
            st.subheader("Recommended Business Actions")

            actions = {
                "Champions": "Reward these customers and ask for referrals.",
                "Loyal": "Offer upselling and cross-selling opportunities.",
                "Potential": "Encourage purchases with special offers.",
                "At Risk": "Send win-back offers or re-engagement emails."
            }

            for segment, action in actions.items():
                st.write(f"**{segment}:** {action}")

            # Download RFM results
            csv_data = rfm_df.to_csv(index=False).encode("utf-8")

            st.download_button(
                "Download segments (CSV)",
                csv_data,
                "rfm_segments.csv"
            )

