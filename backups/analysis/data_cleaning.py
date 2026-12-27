import pandas as pd

# Load Dataset
df = pd.read_csv("dataset/retail_store_inventory.csv")

print("Original Dataset Shape:", df.shape)

# Convert Date Column
df["Date"] = pd.to_datetime(df["Date"])

# Check Missing Values
print("\nMissing Values:")
print(df.isnull().sum())

# Check Duplicates
print("\nDuplicate Records:", df.duplicated().sum())

# Check Data Types
print("\nUpdated Data Types:")
print(df.dtypes)

# Save Cleaned Dataset
df.to_csv("dataset/cleaned_inventory.csv", index=False)

print("\nCleaned Dataset Saved Successfully!")