import pandas as pd
import os

# -----------------------------------------
# File paths
# -----------------------------------------

train_file = "backend/raw/train_list.csv"
route_file = "backend/processed/train_routes_combined.csv"

output_folder = "backend/processed"
output_file = os.path.join(output_folder, "master_train_dataset.csv")


# -----------------------------------------
# Create output folder if needed
# -----------------------------------------

os.makedirs(output_folder, exist_ok=True)


# -----------------------------------------
# Load train information
# -----------------------------------------

train_df = pd.read_csv(train_file, sep="\t")

print("Train dataset loaded:")
print("Rows:", len(train_df))
print("Columns:", train_df.columns.tolist())


# -----------------------------------------
# Load combined route information
# -----------------------------------------

route_df = pd.read_csv(route_file)

print("\nRoute dataset loaded:")
print("Rows:", len(route_df))
print("Columns:", route_df.columns.tolist())


# -----------------------------------------
# Prepare Train_Number for merging
# -----------------------------------------

train_df["Train_Number"] = (
    train_df["Train_Number"]
    .astype(str)
    .str.strip()
    .str.zfill(5)
)

route_df["Train_Number"] = (
    route_df["Train_Number"]
    .astype(str)
    .str.strip()
    .str.zfill(5)
)


# -----------------------------------------
# Merge train information + route information
# -----------------------------------------

master_df = route_df.merge(
    train_df,
    on="Train_Number",
    how="left"
)


# -----------------------------------------
# Reorder columns
# -----------------------------------------

columns = [
    "Train_Number",
    "Train_Name",
    "From_Station",
    "To_Station",
    "Type",
    "Station",
    "Station_Name",
    "Average_Delay(min)",
    "Right Time (0-15 min's)",
    "Slight Delay (15-60 min's)",
    "Significant Delay (>1 Hour)",
    "Cancelled/Unknown"
]

master_df = master_df[columns]


# -----------------------------------------
# Save master dataset
# -----------------------------------------

master_df.to_csv(output_file, index=False)


# -----------------------------------------
# Validation
# -----------------------------------------

print("\n========================================")
print("MASTER DATASET CREATED SUCCESSFULLY")
print("========================================")

print("Total rows:", len(master_df))
print("Total columns:", len(master_df.columns))

print("\nColumns:")
print(master_df.columns.tolist())

print("\nMissing values:")
print(master_df.isna().sum())

print("\nFirst 5 rows:")
print(master_df.head().to_string(index=False))

print("\nOutput file:")
print(output_file)