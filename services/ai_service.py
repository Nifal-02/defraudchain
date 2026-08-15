from abc import ABC, abstractmethod
import pickle
import pandas as pd
import shap


class BaseFraudModel(ABC):
    @abstractmethod
    def predict_claim(self, claim_data: dict) -> dict:
        raise NotImplementedError


class GradientBoostingFraudModel(BaseFraudModel):
    def __init__(self, model_path, encoders_path, scaler_path, features_path):
        with open(model_path, "rb") as f:
            self.model = pickle.load(f)
        with open(encoders_path, "rb") as f:
            self.label_encoders = pickle.load(f)
        with open(scaler_path, "rb") as f:
            self.scaler = pickle.load(f)
        with open(features_path, "rb") as f:
            self.feature_columns = pickle.load(f)
        self.explainer = shap.TreeExplainer(self.model)
        print("✅ AI service ready (Gradient Boosting + SHAP explainer)")

    def _prepare_input(self, claim_data: dict) -> pd.DataFrame:
        input_df = pd.DataFrame([claim_data])
        input_df = input_df[self.feature_columns]
        for col, le in self.label_encoders.items():
            if col in input_df.columns:
                input_df[col] = le.transform(input_df[col].astype(str))
        return input_df

    def _compute_shap(self, input_scaled, claim_data, top_n=8):
        try:
            shap_vals = self.explainer.shap_values(input_scaled)
            if isinstance(shap_vals, list):
                shap_vals = shap_vals[1]
            shap_vals = shap_vals[0]
            pairs = sorted(zip(self.feature_columns, shap_vals), key=lambda x: abs(x[1]), reverse=True)
            return [
                {
                    "feature": feat,
                    "submitted_value": str(claim_data.get(feat, "")),
                    "impact": round(float(val), 4),
                    "direction": "fraud" if val > 0 else "legitimate",
                }
                for feat, val in pairs[:top_n]
            ]
        except Exception as e:
            print("SHAP explanation failed:", e)
            return []

    def predict_claim(self, claim_data: dict) -> dict:
        input_df = self._prepare_input(claim_data)
        input_scaled = self.scaler.transform(input_df)

        prediction = self.model.predict(input_scaled)[0]
        probability = self.model.predict_proba(input_scaled)[0][1]
        fraud_probability_percent = round(float(probability) * 100, 2)

        importances = self.model.feature_importances_
        top_features = sorted(zip(self.feature_columns, importances), key=lambda x: x[1], reverse=True)[:3]

        return {
            "prediction": "FRAUD" if prediction == 1 else "LEGITIMATE",
            "fraud_probability": fraud_probability_percent,
            "top_factors": [f[0] for f in top_features],
            "explanation": self._compute_shap(input_scaled, claim_data),
        }