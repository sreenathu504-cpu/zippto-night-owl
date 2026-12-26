import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🌙",
    layout="wide"
)

st.title("🌙 Zippto Night Owl")
st.subheader("Are late-night orders making or losing money?")

LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")


@st.cache_data
def load_data():
    orders = pd.read_csv("delivered_orders.csv")

    orders["created_at"] = pd.to_datetime(
        orders["created_at"]
    )

    orders = orders[
        orders["created_at"] >= LAUNCH_DATE
    ].copy()

    orders["hour"] = orders["created_at"].dt.hour

    orders["period"] = "Day"

    orders.loc[
        orders["hour"] < 4, "period"
    ] = "Night"

    return orders


try:
    orders = load_data()

    night_orders = orders[
        orders["period"] == "Night"
    ]

    day_orders = orders[
        orders["period"] == "Day"
    ]

    night_share = (
        len(night_orders) / len(orders) * 100
    )

    st.success("Order data loaded successfully!")

    # Overall Performance
    st.header("Overall Performance")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Delivered Orders",
        f"{len(orders):,}"
    )

    col2.metric(
        "Night Orders",
        f"{len(night_orders):,}"
    )

    col3.metric(
        "Night Order Share",
        f"{night_share:.2f}%"
    )

    # Night vs Day Chart
    st.header("Night vs Day Orders")

    chart_data = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Orders": [
            len(night_orders),
            len(day_orders)
        ]
    })

    fig, ax = plt.subplots(figsize=(8, 4))

    ax.bar(
        chart_data["Period"],
        chart_data["Orders"]
    )

    ax.set_ylabel("Number of Orders")
    ax.set_xlabel("Order Period")
    ax.set_ylim(
        0,
        max(chart_data["Orders"]) * 1.15
    )

    ax.set_title(
        "Night vs Day Delivered Orders"
    )

    ax.bar_label(
        ax.containers[0],
        fmt="%.0f"
    )

    st.pyplot(fig)
    plt.close(fig)

    # Business Findings
    st.header("Business Findings")

    col1, col2 = st.columns(2)

    col1.metric(
        "Night Contribution Margin / Order",
        "-₹24.36"
    )

    col2.metric(
        "Day Contribution Margin / Order",
        "₹94.88"
    )

    st.warning(
        "Night orders currently have negative "
        "contribution margin. The business should "
        "review late-night operating costs."
    )

    # City-wise Orders
    st.header("City-wise Delivered Orders")

    if "city" in orders.columns:

        city_data = (
            orders.groupby("city")
            .size()
            .sort_values(ascending=False)
        )

        st.bar_chart(city_data)

    # Data Preview
    st.header("Data Preview")

    st.dataframe(
        orders.head(20),
        use_container_width=True
    )

    st.caption(
        "Night = 12:00 AM to before 4:00 AM. "
        "Analysis starts on 28 September 2026."
    )

except Exception as error:

    st.error(
        f"Unable to load data: {error}"
    )

    st.info(
        "Check that delivered_orders.csv "
        "is available in the project folder."
    )