import pandas as pd
import os

INPUT_FILE = "backend/processed/master_train_dataset.csv"
OUTPUT_FILE = "backend/processed/train_features.csv"

# ---------------------------------------
# Load master dataset
# ---------------------------------------

df = pd.read_csv(INPUT_FILE)

print("Master dataset loaded")
print("Rows:", len(df))
print("Columns:", len(df.columns))


# ---------------------------------------
# Route position
# ---------------------------------------

df["Route_Position"] = df.groupby("Train_Number").cumcount() + 1

df["Total_Stations"] = df.groupby("Train_Number")["Station"].transform("count")


# ---------------------------------------
# Delay Risk Score
# ---------------------------------------
# Weighted score:
# Slight delay      = 1
# Significant delay = 2
# Cancellation      = 3

df["Delay_Risk_Score"] = (
    df["Slight Delay (15-60 min's)"] * 1
    + df["Significant Delay (>1 Hour)"] * 2
    + df["Cancelled/Unknown"] * 3
)


# ---------------------------------------
# On-time score
# ---------------------------------------

df["On_Time_Score"] = df["Right Time (0-15 min's)"]


# ---------------------------------------
# Cancellation risk
# ---------------------------------------

df["Cancellation_Risk"] = df["Cancelled/Unknown"]


# ---------------------------------------
# Delay category
# ---------------------------------------

def classify_delay(delay):
    if delay <= 15:
        return "Low"
    elif delay <= 60:
        return "Medium"
    else:
        return "High"


df["Delay_Category"] = df["Average_Delay(min)"].apply(classify_delay)


# ---------------------------------------
# Risk category
# ---------------------------------------

def classify_risk(score):
    if score < 30:
        return "Low"
    elif score < 100:
        return "Medium"
    else:
        return "High"


df["Risk_Category"] = df["Delay_Risk_Score"].apply(classify_risk)


# ---------------------------------------
# Save
# ---------------------------------------

os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

df.to_csv(OUTPUT_FILE, index=False)


# ---------------------------------------
# Validation
# ---------------------------------------

print("\n====================================")
print("FEATURE ENGINEERING COMPLETED")
print("====================================")

print("Rows:", len(df))
print("Columns:", len(df.columns))

print("\nNew features:")
print("Route_Position")
print("Total_Stations")
print("Delay_Risk_Score")
print("On_Time_Score")
print("Cancellation_Risk")
print("Delay_Category")
print("Risk_Category")

print("\nDelay Category:")
print(df["Delay_Category"].value_counts())

print("\nRisk Category:")
print(df["Risk_Category"].value_counts())

print("\nMissing values:")
print(df.isna().sum().sum())

print("\nOutput:")
print(OUTPUT_FILE)