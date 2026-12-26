import pandas as pd
import os

print("ZIPTTO NIGHT OWL PROJECT")
print("------------------------")

files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]

for file in files:
    if os.path.exists(file):
        data = pd.read_csv(file)
        print(f"\nFile: {file}")
        print("Rows:", len(data))
        print("Columns:", list(data.columns))
    else:
        print("Missing:", file)