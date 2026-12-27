import pandas as pd

# Load Dataset
df = pd.read_csv("dataset/cleaned_inventory.csv")

df["Date"] = pd.to_datetime(df["Date"])
print("Dataset Shape:", df.shape)
print("Minimum Date:", df["Date"].min())
print("Maximum Date:", df["Date"].max())

# Get latest record for each Store and Product
latest_date = df["Date"].max()

latest_data = df[df["Date"] == latest_date].copy()
print("Latest Dataset Date:", latest_date)

# Calculate Reorder Quantity
latest_data["Reorder Quantity"] = (
    latest_data["Demand Forecast"] - latest_data["Inventory Level"]
).clip(lower=0)

# Identify Priority
def priority(row):
    if row["Inventory Level"] <= row["Demand Forecast"]:
        return "Urgent"
    elif row["Inventory Level"] <= 1.5 * row["Demand Forecast"]:
        return "Moderate"
    else:
        return "Normal"

latest_data["Priority"] = latest_data.apply(priority, axis=1)

# Filter Products Requiring Reorder
reorder_data = latest_data[latest_data["Reorder Quantity"] > 0]
print("Total Reorder Records:", len(reorder_data))

# Sort by Priority and Reorder Quantity
reorder_data = reorder_data.sort_values(
    by=["Reorder Quantity"],
    ascending=False
)

# Display Results
print("\n===== REORDER RECOMMENDATIONS =====")

print(
    reorder_data[
        ["Date", "Store ID", "Product ID",
         "Inventory Level", "Demand Forecast",
         "Reorder Quantity", "Priority"]
    ].head(20).to_string(index=False)
)

# Save Results
reorder_data.to_csv(
    "dataset/reorder_recommendations.csv",
    index=False
)

print("\nReorder Recommendations Generated Successfully!")