import json
import os


class ModelRegistryService:
    def __init__(self, metrics_path="ml_model/model_comparison.json"):
        self.metrics_path = metrics_path

    def get_all_model_results(self) -> list:
        if not os.path.exists(self.metrics_path):
            return []
        with open(self.metrics_path, "r") as f:
            return json.load(f)