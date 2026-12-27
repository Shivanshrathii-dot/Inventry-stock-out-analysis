import pandas as pd
import matplotlib.pyplot as plt

# Load Dataset
df = pd.read_csv("dataset/cleaned_inventory.csv")

# Calculate Inventory Coverage Ratio
df["Inventory Coverage"] = (
    df["Inventory Level"] / df["Demand Forecast"].replace(0, float("nan"))
)

# Identify Stock-Out Risk
def identify_risk(row):
    if row["Inventory Level"] <= row["Demand Forecast"]:
        return "High Risk"

    elif row["Inventory Level"] <= 1.5 * row["Demand Forecast"]:
        return "Medium Risk"

    else:
        return "Low Risk"


df["Stock-Out Risk"] = df.apply(identify_risk, axis=1)

# Risk Summary
risk_summary = df["Stock-Out Risk"].value_counts()

print("\n===== STOCK-OUT RISK SUMMARY =====")
print(risk_summary)

# Top 10 High Risk Products
high_risk = df[df["Stock-Out Risk"] == "High Risk"]

top_risk_products = (
    high_risk.groupby("Product ID")
    .size()
    .sort_values(ascending=False)
    .head(10)
)

print("\n===== TOP 10 HIGH RISK PRODUCTS =====")
print(top_risk_products)

# Risk Visualization
risk_summary.plot(kind="bar", title="Inventory Stock-Out Risk Analysis")

plt.xlabel("Risk Category")
plt.ylabel("Number of Records")
plt.tight_layout()
plt.show()

# Save Results
df.to_csv("dataset/stockout_risk_results.csv", index=False)

print("\nStock-Out Analysis Completed!")
print("Results saved successfully!")