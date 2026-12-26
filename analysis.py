import pandas as pd
import json

print("=" * 60)
print("ZIPTTO NIGHT OWL - BUSINESS ANALYSIS")
print("=" * 60)

# 1. LOAD DATASETS
delivered = pd.read_csv("delivered_orders.csv")
refunds = pd.read_csv("refunds_negative.csv")
all_orders = pd.read_csv("clean_orders.csv")
stores = pd.read_csv("stores.csv")
riders = pd.read_csv("cost_rider_by_hour.csv")
experiment = pd.read_csv("experiment_assignment.csv")
raw = pd.read_csv("orders.csv")

with open("cost_sheet.json", "r") as file:
    costs = json.load(file)

# 2. CHALLENGE SETTINGS
launch_date = pd.Timestamp("2026-09-28 00:00:00")

gross_margin = costs["gross_margin_on_goods"]
packaging_cost = costs["packaging_cost_per_order"]
store_night_cost = costs["night_store_cost_per_store_per_night_inr"]

# 3. CONVERT CLEANED TIMESTAMPS
delivered["created_at"] = pd.to_datetime(delivered["created_at"])
refunds["created_at"] = pd.to_datetime(refunds["created_at"])
all_orders["created_at"] = pd.to_datetime(all_orders["created_at"])

# 4. FILTER DELIVERED ORDERS SINCE LAUNCH
delivered["hour"] = delivered["created_at"].dt.hour

d = delivered[
    delivered["created_at"] >= launch_date
].copy()

d["period"] = "day"
d.loc[d["hour"] < 4, "period"] = "night"

# 5. MATCH REFUNDS TO ALL ORIGINAL ORDERS
# This avoids treating pre-launch orders as unmatched.

original_orders = all_orders[
    all_orders["status"] != "REFUNDED"
].copy()

original_orders = original_orders[
    [
        "order_id",
        "city",
        "created_at",
        "status"
    ]
].drop_duplicates(subset="order_id")

original_orders = original_orders.rename(
    columns={
        "order_id": "original_order_id",
        "city": "original_city",
        "created_at": "original_created_at",
        "status": "original_status"
    }
)

refund_linked = refunds.merge(
    original_orders,
    on="original_order_id",
    how="left",
    indicator=True
)

matched_count = (refund_linked["_merge"] == "both").sum()
unmatched_count = (refund_linked["_merge"] == "left_only").sum()

print("\nREFUND MATCHING CHECK")
print("Total refund rows:", len(refunds))
print("Matched refunds:", matched_count)
print("Unmatched refunds:", unmatched_count)

# Keep refunds linked to original orders since launch
refund_linked = refund_linked[
    (refund_linked["_merge"] == "both")
    & (refund_linked["original_created_at"] >= launch_date)
].copy()

refund_linked["hour"] = (
    refund_linked["original_created_at"].dt.hour
)

refund_linked["period"] = "day"
refund_linked.loc[
    refund_linked["hour"] < 4,
    "period"
] = "night"

print(
    "Refunds linked to original orders since launch:",
    len(refund_linked)
)

# 6. ADD RIDER COST TO DELIVERED ORDERS
riders["hour"] = riders["hour"].astype(int)

d = d.merge(
    riders,
    on="hour",
    how="left"
)

if d["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders are missing rider costs")

# 7. CALCULATE NET REVENUE
d["net_revenue"] = (
    gross_margin * (d["gmv"] - d["discount"])
    + d["delivery_fee"]
)

refund_linked["refund_revenue"] = (
    gross_margin
    * (refund_linked["gmv"] - refund_linked["discount"])
    + refund_linked["delivery_fee"]
)

night = d[d["period"] == "night"].copy()
day = d[d["period"] == "day"].copy()

# 8. QUESTION 1: TOTAL DELIVERED ORDERS
q1 = len(delivered)

# 9. QUESTION 2: NET GMV BY CITY
city_gmv = d.groupby("city")["gmv"].sum()

city_refunds = (
    refund_linked.groupby("original_city")["gmv"].sum()
)

city_net_gmv = city_gmv.add(
    city_refunds,
    fill_value=0
).sort_values(ascending=False)

# 10. QUESTION 3: NIGHT ORDER SHARE
q3 = (
    len(night) / len(d) * 100
    if len(d) else 0
)

# 11. QUESTION 4: AVERAGE ORDER VALUE
q4_night = night["gmv"].mean()
q4_day = day["gmv"].mean()

# 12. QUESTION 5: ON-TIME DELIVERY
def on_time_percentage(frame):
    valid = frame.dropna(
        subset=["delivered_minutes", "promised_minutes"]
    )

    if len(valid) == 0:
        return 0

    return (
        valid["delivered_minutes"]
        .le(valid["promised_minutes"])
        .mean() * 100
    )

q5_night = on_time_percentage(night)
q5_day = on_time_percentage(day)

# 13. QUESTION 6: CONTRIBUTION MARGIN
refund_revenue = (
    refund_linked.groupby("period")["refund_revenue"].sum()
)

night_revenue = night["net_revenue"].sum()
day_revenue = day["net_revenue"].sum()

night_rider = night["rider_cost_per_order"].sum()
day_rider = day["rider_cost_per_order"].sum()

night_packaging = len(night) * packaging_cost
day_packaging = len(day) * packaging_cost

# Identify night-enabled stores
stores["night_enabled"] = (
    stores["night_enabled"]
    .astype(str)
    .str.strip()
    .str.lower()
    .isin(["true", "1", "yes"])
)

enabled_stores = stores[
    stores["night_enabled"]
].copy()

# Count every calendar night since launch,
# including nights with zero orders.
last_order_date = d["created_at"].max().normalize()

night_dates = pd.date_range(
    start=launch_date.normalize(),
    end=last_order_date,
    freq="D"
)

number_of_nights = len(night_dates)

total_store_night_cost = (
    len(enabled_stores)
    * number_of_nights
    * store_night_cost
)

night_margin_total = (
    night_revenue
    + refund_revenue.get("night", 0)
    - night_packaging
    - night_rider
    - total_store_night_cost
)

day_margin_total = (
    day_revenue
    + refund_revenue.get("day", 0)
    - day_packaging
    - day_rider
)

q6_night = (
    night_margin_total / len(night)
    if len(night) else 0
)

q6_day = (
    day_margin_total / len(day)
    if len(day) else 0
)

# 14. QUESTION 7: WORST NIGHT CITY
night_city = night.groupby("city").agg(
    revenue=("net_revenue", "sum"),
    orders=("order_id", "count"),
    rider_cost=("rider_cost_per_order", "sum")
)

night_city["refund_revenue"] = (
    refund_linked[
        refund_linked["period"] == "night"
    ]
    .groupby("original_city")["refund_revenue"]
    .sum()
    .reindex(night_city.index)
    .fillna(0)
)

# Allocate store-night costs to each city
store_counts = enabled_stores.groupby("city").size()

night_city["store_cost"] = (
    store_counts.reindex(night_city.index).fillna(0)
    * number_of_nights
    * store_night_cost
)

night_city["margin"] = (
    night_city["revenue"]
    + night_city["refund_revenue"]
    - night_city["orders"] * packaging_cost
    - night_city["rider_cost"]
    - night_city["store_cost"]
)

night_city["margin_per_order"] = (
    night_city["margin"] / night_city["orders"]
)

q7 = night_city["margin_per_order"].idxmin()

# 15. QUESTION 8: NIGHT REPEAT RATE
night_customer_counts = (
    night.groupby("customer_id")["order_id"].count()
)

q8 = (
    (night_customer_counts >= 2).mean() * 100
    if len(night_customer_counts) else 0
)

# 16. QUESTION 9: REFUND RATE
night_refund_gmv = abs(
    refund_linked[
        refund_linked["period"] == "night"
    ]["gmv"].sum()
)

day_refund_gmv = abs(
    refund_linked[
        refund_linked["period"] == "day"
    ]["gmv"].sum()
)

night_gmv = night["gmv"].sum()
day_gmv = day["gmv"].sum()

q9_night = (
    night_refund_gmv / night_gmv * 100
    if night_gmv else 0
)

q9_day = (
    day_refund_gmv / day_gmv * 100
    if day_gmv else 0
)

# 17. QUESTION 10 AND 11: RAW DATA QUALITY
duplicate_rows = raw.duplicated(
    subset=["order_id"]
).sum()

utc_rows = (
    raw["created_at"]
    .astype(str)
    .str.strip()
    .str.endswith("Z")
    .sum()
)

# 18. QUESTION 12: EXPERIMENT
experiment = experiment.drop_duplicates(
    subset="customer_id"
)

experiment_data = d.merge(
    experiment[["customer_id", "experiment_group"]],
    on="customer_id",
    how="inner"
)

night_experiment = experiment_data[
    experiment_data["period"] == "night"
]

experiment_summary = (
    night_experiment.groupby("experiment_group")["order_id"]
    .count()
)

assigned_users = (
    experiment.groupby("experiment_group")["customer_id"]
    .nunique()
)

free_users = assigned_users.get("free_delivery", 0)
control_users = assigned_users.get("control", 0)

free_orders_per_user = (
    experiment_summary.get("free_delivery", 0) / free_users
    if free_users else 0
)

control_orders_per_user = (
    experiment_summary.get("control", 0) / control_users
    if control_users else 0
)

q12_lift = (
    (free_orders_per_user / control_orders_per_user - 1) * 100
    if control_orders_per_user else 0
)

# 19. PRINT ALL ANSWERS
print("\n" + "=" * 60)
print("FINAL BUSINESS ANSWERS")
print("=" * 60)

print("\nQ1. TOTAL DELIVERED ORDERS - ALL 16 WEEKS")
print(q1)

print("\nQ2. NET GMV BY CITY SINCE LAUNCH")
print(city_net_gmv.round(2))

print("\nQ3. NIGHT ORDER SHARE")
print(round(q3, 2), "%")

print("\nQ4. AVERAGE ORDER VALUE")
print("Night: Rs.", round(q4_night, 2))
print("Day: Rs.", round(q4_day, 2))

print("\nQ5. ON-TIME DELIVERY")
print("Night:", round(q5_night, 2), "%")
print("Day:", round(q5_day, 2), "%")

print("\nQ6. CONTRIBUTION MARGIN PER ORDER")
print("Night: Rs.", round(q6_night, 2))
print("Day: Rs.", round(q6_day, 2))

print("\nQ7. CITY WITH WORST NIGHT MARGIN PER ORDER")
print(q7)
print(night_city["margin_per_order"].round(2))

print("\nQ8. NIGHT REPEAT RATE")
print(round(q8, 2), "%")

print("\nQ9. REFUND RATE")
print("Night:", round(q9_night, 2), "%")
print("Day:", round(q9_day, 2), "%")

print("\nQ10. DUPLICATE ORDER ROWS REMOVED")
print(duplicate_rows)

print("\nQ11. RAW UTC TIMESTAMP ROWS")
print(utc_rows)

print("\nQ12. NIGHT EXPERIMENT")
print(
    "Free delivery orders per assigned user:",
    round(free_orders_per_user, 4)
)
print(
    "Control orders per assigned user:",
    round(control_orders_per_user, 4)
)
print("Percentage lift:", round(q12_lift, 2), "%")

print("\n" + "=" * 60)
print("ANALYSIS COMPLETED")
print("=" * 60)