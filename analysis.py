
import pandas as pd
from pandas.errors import EmptyDataError


def guess_column(df, keywords):
    # Convert all keywords to lowercase
    keywords = [word.lower() for word in keywords]

    # Check each column name
    for column in df.columns:
        column_name = str(column).lower()

        # Check whether any keyword appears in the column name
        if any(word in column_name for word in keywords):
            return column

    # Return None if no column matches
    return None


def kpis(
    df,
    sales_col,
    profit_col=None,
    order_col=None,
    date_col=None
):

    # Skip business KPIs if no sales column is available
    if sales_col is None or sales_col == "None" or sales_col not in df.columns:
        return {
            "total_sales": None,
            "total_profit": None,
            "margin_percent": None,
            "number_of_orders": None,
            "aov": None,
            "growth_percent": None
        }

    
    # Convert selected columns safely to numbers
    sales = pd.to_numeric(
        df[sales_col], errors="coerce"
    )

    total_sales = sales.sum()

    # Calculate total profit if a profit column is selected
    total_profit = None
    if profit_col and profit_col != "None":
        profit = pd.to_numeric(
            df[profit_col], errors="coerce"
        )
        total_profit = profit.sum()

    # Calculate profit margin
    margin_percent = None
    if total_profit is not None and total_sales != 0:
        margin_percent = total_profit / total_sales * 100

    # Count distinct orders, or rows if no order column
    if order_col and order_col != "None":
        number_of_orders = df[order_col].nunique()
    else:
        number_of_orders = len(df)

    # Calculate Average Order Value
    aov = None
    if number_of_orders > 0:
        aov = total_sales / number_of_orders

    # Calculate monthly sales growth
    growth_percent = None

    if date_col and date_col != "None":
        dates = pd.to_datetime(
            df[date_col], errors="coerce"
        )

        monthly_data = pd.DataFrame({
            "Month": dates.dt.to_period("M"),
            "Sales": sales
        }).dropna(subset=["Month"])

        if not monthly_data.empty:
            monthly_sales = monthly_data.groupby(
                "Month"
            )["Sales"].sum()

            latest_month = monthly_sales.index.max()
            previous_month = latest_month - 1

            current_sales = monthly_sales.loc[latest_month]
            previous_sales = monthly_sales.get(
                previous_month, 0
            )

            if previous_sales != 0:
                growth_percent = (
                    (current_sales - previous_sales)
                    / abs(previous_sales)
                    * 100
                )

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "margin_percent": margin_percent,
        "number_of_orders": number_of_orders,
        "aov": aov,
        "growth_percent": growth_percent
    }


def load_csv(uploaded_file):
    # Try reading the CSV using Pandas' default encoding.
    try:
        df = pd.read_csv(uploaded_file)

    except UnicodeDecodeError:
        # Go back to the beginning before trying again.
        uploaded_file.seek(0)

        try:
            df = pd.read_csv(
                uploaded_file,
                encoding="latin-1"
            )
        except EmptyDataError:
            raise ValueError("The file is empty")

    except EmptyDataError:
        raise ValueError("The file is empty")

    # Check whether the file contains column names but no rows.
    if len(df) == 0:
        raise ValueError("The file has columns but no rows")

    # Return the successfully loaded DataFrame.
    return df


def profile(df, sample_size=100_000):
    # Count the number of rows and columns
    rows = df.shape[0]
    cols = df.shape[1]

    # Count fully duplicated rows using the complete dataset
    duplicates = df.duplicated().sum()

    # Calculate missing values using the complete dataset
    missing_count = df.isna().sum()
    missing_percent = (missing_count / len(df)) * 100

    missing = pd.DataFrame({
        "Column": df.columns,
        "Missing": missing_count.values,
        "Missing %": missing_percent.round(1).values
    })

    missing = missing.sort_values(
        by="Missing %",
        ascending=False
    )

    # Take a sample for expensive statistical calculations
    if len(df) > sample_size:
        sample_df = df.sample(
            n=sample_size,
            random_state=42
        )
    else:
        sample_df = df

    # Create column information using the sample
    types = pd.DataFrame({
        "Column": df.columns,
        "Type": df.dtypes.astype(str).values,
        "Non-null": df.notna().sum().values,
        "Unique (sample)": sample_df.nunique().values
    })

    # Select numeric columns from the sample
    numeric_df = sample_df.select_dtypes(include="number")

    outlier_rows = []

    # Calculate potential outliers using sampled values
    for column in numeric_df.columns:
        q1 = numeric_df[column].quantile(0.25)
        q3 = numeric_df[column].quantile(0.75)

        iqr = q3 - q1

        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        outlier_count = (
            (numeric_df[column] < lower) |
            (numeric_df[column] > upper)
        ).sum()

        outlier_rows.append({
            "Column": column,
            "Q1": round(q1, 2),
            "Q3": round(q3, 2),
            "IQR": round(iqr, 2),
            "Lower": round(lower, 2),
            "Upper": round(upper, 2),
            "Outliers in sample": int(outlier_count)
        })

    outliers = pd.DataFrame(
        outlier_rows,
        columns=[
            "Column", "Q1", "Q3", "IQR",
            "Lower", "Upper", "Outliers in sample"
        ]
    )

    # Calculate statistical summary using the sample
    summary = sample_df.describe()

    return {
        "rows": rows,
        "cols": cols,
        "duplicates": duplicates,
        "missing": missing,
        "types": types,
        "outliers": outliers,
        "describe": summary,
        "sampled_rows": len(sample_df),
        "is_sampled": len(sample_df) < len(df)
    }

def rfm(df, customer_col, date_col, amount_col, invoice_col=None):

    # Make a copy so that the original dataframe is not changed
    data = df.copy()

    # Convert date column into datetime format
    data[date_col] = pd.to_datetime(data[date_col], errors="coerce")

    # Convert amount column into numeric format
    data[amount_col] = pd.to_numeric(data[amount_col], errors="coerce")

    # Remove rows where customer, date, or amount is missing
    data = data.dropna(subset=[customer_col, date_col, amount_col])

    # Check whether we have enough unique customers
    if data[customer_col].nunique() < 5:
        return None
    
    # Set snapshot date as one day after the latest purchase
    snapshot_date = data[date_col].max() + pd.Timedelta(days=1)

    # Calculate Recency, Frequency and Monetary for each customer
    if invoice_col is not None:
        rfm_table = data.groupby(customer_col).agg(
            Recency=(date_col, lambda x: (snapshot_date - x.max()).days),
            Frequency=(invoice_col, "nunique"),
            Monetary=(amount_col, "sum")
        ).reset_index()

    else:
        rfm_table = data.groupby(customer_col).agg(
            Recency=(date_col, lambda x: (snapshot_date - x.max()).days),
            Frequency=(date_col, "count"),
            Monetary=(amount_col, "sum")
        ).reset_index()

    # Calculate RFM scores from 1 to 5

    # Recency: lower number of days is better
    rfm_table["R_score"] = pd.qcut(
        rfm_table["Recency"].rank(method="first"),
        q=5,
        labels=[5, 4, 3, 2, 1],
        duplicates="drop"
    ).astype(int)

    # Frequency: higher number of purchases is better
    rfm_table["F_score"] = pd.qcut(
        rfm_table["Frequency"].rank(method="first"),
        q=5,
        labels=[1, 2, 3, 4, 5],
        duplicates="drop"
    ).astype(int)

    # Monetary: higher spending is better
    rfm_table["M_score"] = pd.qcut(
        rfm_table["Monetary"].rank(method="first"),
        q=5,
        labels=[1, 2, 3, 4, 5],
        duplicates="drop"
    ).astype(int)

    # Calculate total RFM score
    rfm_table["RFM_score"] = (
        rfm_table["R_score"]
        + rfm_table["F_score"]
        + rfm_table["M_score"]
    )

    # Assign customer segments based on total RFM score
    def assign_segment(score):
        if score >= 12:
            return "Champions"
        elif score >= 9:
            return "Loyal"
        elif score >= 6:
            return "Potential"
        else:
            return "At Risk"

    rfm_table["Segment"] = rfm_table["RFM_score"].apply(assign_segment)

    return rfm_table