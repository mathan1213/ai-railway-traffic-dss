import pandas as pd
import glob
import os

# Input folder
input_folder = "backend/raw/train_route.csv"

# Output folder
output_folder = "backend/processed"
output_file = os.path.join(output_folder, "train_routes_combined.csv")

# Create output folder if it doesn't exist
os.makedirs(output_folder, exist_ok=True)

# Find all route CSV files
files = glob.glob(os.path.join(input_folder, "*.csv"))

all_data = []

for file in files:
    # Read route CSV
    df = pd.read_csv(file)

    # Extract train number from filename
    train_number = os.path.splitext(os.path.basename(file))[0]

    # Add train number column
    df.insert(0, "Train_Number", train_number)

    all_data.append(df)

# Combine all train route datasets
combined_df = pd.concat(all_data, ignore_index=True)

# Save combined dataset
combined_df.to_csv(output_file, index=False)

print("Route datasets combined successfully!")
print("Total files:", len(files))
print("Total rows:", len(combined_df))
print("Total columns:", len(combined_df.columns))
print("Output:", output_file)

print("\nColumns:")
print(combined_df.columns.tolist())

print("\nFirst 5 rows:")
print(combined_df.head())