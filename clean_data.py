import pandas as pd

print("STARTING DATA CLEANING...")

# 1. Load original orders
df = pd.read_csv("orders.csv")
raw_count = len(df)

# 2. Count timestamps originally stored in UTC
utc_count = (
    df["created_at"]
    .astype(str)
    .str.strip()
    .str.endswith("Z")
    .sum()
)

# 3. Convert timestamps into IST
def convert_to_ist(value):
    timestamp = str(value).strip()

    if timestamp.endswith("Z"):
        dt = pd.to_datetime(timestamp, utc=True)
        return dt.tz_convert("Asia/Kolkata").tz_localize(None)

    dt = pd.Timestamp(timestamp)

    if dt.tzinfo is None:
        dt = dt.tz_localize("Asia/Kolkata")
    else:
        dt = dt.tz_convert("Asia/Kolkata")

    return dt.tz_localize(None)


df["created_at"] = df["created_at"].apply(convert_to_ist)

# 4. Remove duplicate order IDs
# Prefer app records over legacy_pos records
df["_priority"] = df["source_system"].map({
    "app": 0,
    "legacy_pos": 1
}).fillna(2)

df = df.sort_values("_priority", kind="stable")

before_dedup = len(df)

df = df.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

duplicates_removed = before_dedup - len(df)

df = df.drop(columns=["_priority"])

# 5. Remove test orders
test_values = (
    df["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
)

test_mask = test_values.isin(["true", "1", "yes"])

test_removed = test_mask.sum()

df = df.loc[~test_mask].copy()

# 6. Standardize city names
city_map = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

df["city"] = (
    df["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

# 7. Separate delivered orders and refunds
delivered = df[
    df["status"] == "DELIVERED"
].copy()

refunds = df[
    df["status"] == "REFUNDED"
].copy()

# Link each refund to its original order
refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace("-R", "", regex=False)
)

# Convert refund amounts into negative values
for col in ["gmv", "discount", "delivery_fee"]:
    refunds[col] = -pd.to_numeric(
        refunds[col],
        errors="coerce"
    ).abs()

# 8. Save cleaned files
df.to_csv("clean_orders.csv", index=False)

delivered.to_csv(
    "delivered_orders.csv",
    index=False
)

refunds.to_csv(
    "refunds_negative.csv",
    index=False
)

# 9. Print cleaning summary
print("\nDATA CLEANING COMPLETED")
print("-----------------------")

print("Raw rows:", raw_count)
print("UTC timestamp rows:", utc_count)
print("Duplicate rows removed:", duplicates_removed)
print("Test rows removed:", test_removed)
print("Remaining unique non-test orders:", len(df))
print("Delivered orders:", len(delivered))
print("Refund rows:", len(refunds))

print("\nREFUND GMV:")
print(refunds["gmv"].sum())

print("\nCLEANED CITY NAMES:")
print(df["city"].value_counts())

print("\nFILES CREATED:")
print("1. clean_orders.csv")
print("2. delivered_orders.csv")
print("3. refunds_negative.csv")

print("\nDATA CLEANING FINISHED SUCCESSFULLY!")