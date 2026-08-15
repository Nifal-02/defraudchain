import json
import os


class ClaimStoreService:
    def __init__(self, details_file):
        self.details_file = details_file

    def _load(self):
        if os.path.exists(self.details_file):
            with open(self.details_file, "r") as f:
                return json.load(f)
        return {}

    def save(self, claim_id, fields, top_factors, fraud_probability, username=None, explanation=None):
        store = self._load()
        store[str(claim_id)] = {
            "fields": fields, "top_factors": top_factors, "fraud_probability": fraud_probability,
            "username": username, "explanation": explanation or [],
        }
        with open(self.details_file, "w") as f:
            json.dump(store, f, indent=2)

    def get(self, claim_id):
        return self._load().get(str(claim_id))

    def get_claim_ids_for_user(self, username):
        return [int(cid) for cid, d in self._load().items() if d.get("username") == username]