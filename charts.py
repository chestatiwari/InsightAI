import pandas as pd
import plotly.express as px


def top_n_bar(df, cat_col, value_col, n=10):
    # Group data by category and calculate total value
    chart_data = df.groupby(cat_col, as_index=False)[value_col].sum()

    # Sort values from highest to lowest
    chart_data = chart_data.sort_values(value_col, ascending=False)

    # Select only the top n categories
    chart_data = chart_data.head(n)

    # Create horizontal bar chart
    fig = px.bar(
        chart_data,
        x=value_col,
        y=cat_col,
        orientation="h",
        title=f"Top {n} {cat_col} by {value_col}"
    )

    return fig


def trend_line(df, date_col, value_col):
    # Make a copy of only the needed columns and drop blanks
    chart_data = df[[date_col, value_col]].dropna().copy()

    # Convert the date column into proper date format
    chart_data[date_col] = pd.to_datetime(
        chart_data[date_col], errors="coerce"
    )

    chart_data = chart_data.dropna(subset=[date_col])

    # Convert every date into its corresponding month
    chart_data["Month"] = (
        chart_data[date_col].dt.to_period("M").dt.to_timestamp()
    )

    # Group by month and calculate total value
    monthly_data = chart_data.groupby(
        "Month", as_index=False
    )[value_col].sum()

    # Create line chart
    fig = px.line(
        monthly_data,
        x="Month",
        y=value_col,
        markers=True,
        title=f"Monthly {value_col} Trend"
    )

    # Return BOTH the chart and the grouped monthly table
    return fig, monthly_data


def scatter(df, x_col, y_col):
    # Create scatter plot
    fig = px.scatter(
        df,
        x=x_col,
        y=y_col,
        opacity=0.5,
        title=f"{y_col} vs {x_col}"
    )

    return fig


def histogram(df, col, sample_size=50000):

    # Remove missing values first
    plot_df = df[[col]].dropna()

    # Sample only if enough valid rows exist
    is_sampled = len(plot_df) > sample_size

    if is_sampled:
        plot_df = plot_df.sample(
            n=sample_size,
            random_state=42
        )

    fig = px.histogram(
        plot_df,
        x=col,
        title=(
            f"Distribution of {col} (Sampled)"
            if is_sampled
            else f"Distribution of {col}"
        )
    )

    return fig