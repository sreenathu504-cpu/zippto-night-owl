import pandas as pd

delivered = pd.read_csv("delivered_orders.csv")
refunds = pd.read_csv("refunds_negative.csv")

print("DELIVERED ORDER ID SAMPLES")
print(delivered["order_id"].head(10).to_list())

print("\nREFUND ORDER ID SAMPLES")
print(refunds["order_id"].head(10).to_list())

print("\nREFUND RAW VALUES")
print(refunds[["order_id", "gmv", "status"]].head(10).to_string(index=False))

print("\nREFUND STATUS COUNTS")
print(refunds["status"].value_counts())