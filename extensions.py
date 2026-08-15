from config import Config
from services.ai_service import GradientBoostingFraudModel
from services.auth_service import AuthService
from services.trust_service import TrustService
from services.claim_store_service import ClaimStoreService
from services.model_registry_service import ModelRegistryService

ai_service = GradientBoostingFraudModel(
    Config.MODEL_PATH, Config.ENCODERS_PATH, Config.SCALER_PATH, Config.FEATURES_PATH
)
auth_service = AuthService(Config.DB_FILE, Config.STAFF_PASSWORD)
trust_service = TrustService(Config.DB_FILE)
claim_store = ClaimStoreService(Config.DETAILS_FILE)
model_registry = ModelRegistryService()

print("✅ All services initialised")