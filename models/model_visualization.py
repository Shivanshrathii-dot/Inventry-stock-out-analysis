
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

df = pd.read_csv("dataset/cleaned_inventory.csv")

df["Date"] = pd.to_datetime(df["Date"])

df["Year"] = df["Date"].dt.year
df["Month"] = df["Date"].dt.month
df["Day"] = df["Date"].dt.day
df["DayOfWeek"] = df["Date"].dt.dayofweek

features = [
    "Inventory Level",
    "Units Ordered",
    "Price",
    "Discount",
    "Holiday/Promotion",
    "Year",
    "Month",
    "Day",
    "DayOfWeek",
    "Store ID",
    "Product ID",
    "Category",
    "Region",
    "Weather Condition",
    "Seasonality"
]

X = pd.get_dummies(df[features], drop_first=True)
y = df["Units Sold"]

split_index = int(len(df) * 0.8)

X_train = X.iloc[:split_index]
X_test = X.iloc[split_index:]

y_train = y.iloc[:split_index]
y_test = y.iloc[split_index:]

model = RandomForestRegressor(
    n_estimators=100,
    random_state=42,
    n_jobs=-1
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)

# Compare Actual vs Predicted
comparison = pd.DataFrame({
    "Actual": y_test.values,
    "Predicted": predictions
})

print(comparison.head(15))

# Plot Graph
plt.figure(figsize=(12, 5))

plt.plot(comparison["Actual"].values[:100], label="Actual")
plt.plot(comparison["Predicted"].values[:100], label="Predicted")

plt.title("Actual vs Predicted Demand")
plt.xlabel("Test Records")
plt.ylabel("Units Sold")

plt.legend()
plt.tight_layout()
plt.show()

print("Visualization Completed!")