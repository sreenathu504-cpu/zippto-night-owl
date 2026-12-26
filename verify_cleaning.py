import pandas as pd

delivered = pd.read_csv("delivered_orders.csv")
refunds = pd.read_csv("refunds_negative.csv")

# Remove -R from refund order IDs
refunds["original_order_id"] = (
    refunds["order_id"].str.replace("-R", "", regex=False)
)

# Check whether refund IDs match delivered orders
matched = refunds["original_order_id"].isin(
    delivered["order_id"]
)

print("REFUND LINKING")
print("Matched refunds:", matched.sum())
print("Unmatched refunds:", (~matched).sum())

print("\nREFUND AMOUNTS")
print(refunds[["gmv", "discount", "delivery_fee"]].sum())

print("\nSAMPLE LINKS")
print(
    refunds[
        ["order_id", "original_order_id"]
    ].head(10).to_string(index=False)
)