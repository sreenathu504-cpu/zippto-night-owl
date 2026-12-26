import pandas as pd

df = pd.read_csv("orders.csv")

print("STATUS COUNTS")
print(df["status"].value_counts())

print("\nORDER IDs WITH MULTIPLE STATUSES")
status_counts = df.groupby("order_id")["status"].nunique()
print("Order IDs with multiple statuses:", (status_counts > 1).sum())

print("\nDUPLICATE ORDER STATUS COMBINATIONS")
duplicates = df[df.duplicated("order_id", keep=False)]

print(
    duplicates.groupby(["order_id", "status"])
    .size()
    .value_counts()
)

print("\nEXAMPLES OF MULTIPLE-STATUS ORDERS")
ids = status_counts[status_counts > 1].index[:10]
print(
    df[df["order_id"].isin(ids)]
    [["order_id", "status", "source_system", "gmv", "created_at"]]
    .to_string(index=False)
)