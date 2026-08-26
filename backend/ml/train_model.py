# backend/ml/train_model.py
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report
import joblib
import os

DATA_PATH = "backend/processed/train_features.csv"
MODEL_DIR = "backend/models"
MODEL_PATH = os.path.join(MODEL_DIR, "risk_model.pkl")
ENCODERS_PATH = os.path.join(MODEL_DIR, "label_encoders.pkl")

df = pd.read_csv(DATA_PATH)

# Leakage-free feature set: excludes Average_Delay(min), the 4 delay
# percentage columns, Delay_Risk_Score, On_Time_Score, Cancellation_Risk,
# and Delay_Category — all derived from the same delay outcome as Risk_Category.
FEATURES = [
    "Type",
    "Route_Position",
    "Total_Stations",
    "From_Station",
    "To_Station",
]
TARGET = "Risk_Category"
CATEGORICAL = ["Type", "From_Station", "To_Station"]

data = df[FEATURES + [TARGET]].copy()

# Split BEFORE encoding to avoid any leakage from test data into encoders
X = data[FEATURES]
y = data[TARGET]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

UNKNOWN_TOKEN = "__unknown__"

def fit_encoder(train_col: pd.Series) -> LabelEncoder:
    le = LabelEncoder()
    le.fit(list(train_col.astype(str).unique()) + [UNKNOWN_TOKEN])
    return le

def safe_transform(le: LabelEncoder, col: pd.Series) -> pd.Series:
    col = col.astype(str)
    known = set(le.classes_)
    col = col.apply(lambda v: v if v in known else UNKNOWN_TOKEN)
    return le.transform(col)

encoders = {}
X_train_enc = X_train.copy()
X_test_enc = X_test.copy()

for col in CATEGORICAL:
    le = fit_encoder(X_train[col])          # fit on train only
    encoders[col] = le
    X_train_enc[col] = safe_transform(le, X_train[col])
    X_test_enc[col] = safe_transform(le, X_test[col])  # safely handles unseen values

model = RandomForestClassifier(n_estimators=200, random_state=42)
model.fit(X_train_enc, y_train)

y_pred = model.predict(X_test_enc)
print("Accuracy:", accuracy_score(y_test, y_pred))
print(classification_report(y_test, y_pred))

os.makedirs(MODEL_DIR, exist_ok=True)
joblib.dump(model, MODEL_PATH)
joblib.dump({"encoders": encoders, "features": FEATURES, "unknown_token": UNKNOWN_TOKEN}, ENCODERS_PATH)
print(f"Model saved to {MODEL_PATH}")
print(f"Encoders saved to {ENCODERS_PATH}")