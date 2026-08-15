import os

class Config:
    DB_FILE = os.environ.get("DB_FILE", "defraudchain_users.db")
    DETAILS_FILE = os.environ.get("DETAILS_FILE", "claim_details_store.json")
    STAFF_PASSWORD = os.environ.get("STAFF_PASSWORD", "defraud123")
    MODEL_PATH = os.environ.get("MODEL_PATH", "ml_model/fraud_model.pkl")
    ENCODERS_PATH = os.environ.get("ENCODERS_PATH", "ml_model/label_encoders.pkl")
    SCALER_PATH = os.environ.get("SCALER_PATH", "ml_model/scaler.pkl")
    FEATURES_PATH = os.environ.get("FEATURES_PATH", "ml_model/feature_columns.pkl")