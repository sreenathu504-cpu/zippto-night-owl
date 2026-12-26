import pandas as pd

df = pd.read_csv("orders.csv")

print("CITY NAMES")
print(df["city"].value_counts(dropna=False))

print("\nSOURCE SYSTEMS")
print(df["source_system"].value_counts(dropna=False))

print("\nDUPLICATE ORDER EXAMPLES")
duplicates = df[df.duplicated("order_id", keep=False)]
print(duplicates.sort_values("order_id").head(20).to_string(index=False))

print("\nUTC TIMESTAMP ROW COUNT")
print(df["created_at"].astype(str).str.endswith("Z").sum())

print("\nTOTAL RAW ROWS")
print(len(df))