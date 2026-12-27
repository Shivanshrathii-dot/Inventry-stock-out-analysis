import pandas as pd
import matplotlib.pyplot as plt

# Load cleaned dataset
df = pd.read_csv("dataset/cleaned_inventory.csv")
df["Date"] = pd.to_datetime(df["Date"])

# 1. Category-wise Sales
category_sales = df.groupby("Category")["Units Sold"].sum().sort_values(ascending=False)

print("\n===== CATEGORY-WISE SALES =====")
print(category_sales)

category_sales.plot(kind="bar", title="Category Wise Sales")
plt.ylabel("Total Units Sold")
plt.tight_layout()
plt.show()


# 2. Top 10 Selling Products
top_products = df.groupby("Product ID")["Units Sold"].sum().nlargest(10)

print("\n===== TOP 10 SELLING PRODUCTS =====")
print(top_products)

top_products.plot(kind="bar", title="Top 10 Selling Products")
plt.ylabel("Total Units Sold")
plt.tight_layout()
plt.show()


# 3. Store-wise Sales
store_sales = df.groupby("Store ID")["Units Sold"].sum().sort_values(ascending=False)

print("\n===== STORE-WISE SALES =====")
print(store_sales)

store_sales.plot(kind="bar", title="Store Wise Sales")
plt.ylabel("Total Units Sold")
plt.tight_layout()
plt.show()


# 4. Monthly Sales Trend
df["Month"] = df["Date"].dt.to_period("M").astype(str)
monthly_sales = df.groupby("Month")["Units Sold"].sum()

print("\n===== MONTHLY SALES =====")
print(monthly_sales)

monthly_sales.plot(kind="line", figsize=(12, 5), marker="o",
                   title="Monthly Sales Trend")
plt.ylabel("Total Units Sold")
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()


# 5. Average Inventory by Category
category_inventory = df.groupby("Category")["Inventory Level"].mean()

print("\n===== AVERAGE INVENTORY BY CATEGORY =====")
print(category_inventory)

category_inventory.plot(kind="bar", title="Average Inventory by Category")
plt.ylabel("Average Inventory")
plt.tight_layout()
plt.show()

print("\nEDA COMPLETED SUCCESSFULLY!")