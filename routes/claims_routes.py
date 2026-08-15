from flask import Blueprint, request, jsonify
from extensions import ai_service, trust_service, claim_store, model_registry
from blockchain import (
    submit_claim_to_blockchain, get_all_claims, get_claim_from_blockchain,
    get_vote_counts, get_claim_count, record_trust_outcome,
    check_and_update_blacklist, ACCOUNTS,
)

claims_bp = Blueprint("claims", __name__)


@claims_bp.route("/api/claims", methods=["GET"])
def api_get_claims():
    return jsonify(get_all_claims())


@claims_bp.route("/api/claims/<int:claim_id>", methods=["GET"])
def api_get_claim(claim_id):
    claim = get_claim_from_blockchain(claim_id)
    claim["votes"] = get_vote_counts(claim_id)
    return jsonify(claim)


@claims_bp.route("/api/claims/<int:claim_id>/details", methods=["GET"])
def api_claim_details(claim_id):
    details = claim_store.get(claim_id)
    if details is None:
        return jsonify({"error": "No extended details stored for this claim"}), 404
    return jsonify(details)


@claims_bp.route("/api/my-claims/<username>", methods=["GET"])
def api_my_claims(username):
    ids = claim_store.get_claim_ids_for_user(username)
    claims = []
    for cid in sorted(ids, reverse=True):
        try:
            c = get_claim_from_blockchain(cid)
            c["votes"] = get_vote_counts(cid)
            claims.append(c)
        except Exception:
            pass
    return jsonify(claims)


@claims_bp.route("/api/my-status/<username>", methods=["GET"])
def api_my_status(username):
    status = trust_service.get_status(username)
    if status is None:
        return jsonify({"error": "User not found"}), 404
    return jsonify(status)


@claims_bp.route("/api/model-comparison", methods=["GET"])
def api_model_comparison():
    return jsonify(model_registry.get_all_model_results())


@claims_bp.route("/test", methods=["GET"])
def test_predict():
    sample_data = {
        "Month": "Dec", "WeekOfMonth": 5, "DayOfWeek": "Wednesday", "Make": "Honda",
        "AccidentArea": "Urban", "DayOfWeekClaimed": "Tuesday", "MonthClaimed": "Jan",
        "WeekOfMonthClaimed": 1, "Sex": "Female", "MaritalStatus": "Single", "Age": 25,
        "Fault": "Policy Holder", "PolicyType": "Sedan - Liability", "VehicleCategory": "Sedan",
        "VehiclePrice": "20000 to 29000", "RepNumber": 12, "Deductible": 400, "DriverRating": 1,
        "Days_Policy_Accident": "more than 30", "Days_Policy_Claim": "more than 30",
        "PastNumberOfClaims": "none", "AgeOfVehicle": "3 years", "AgeOfPolicyHolder": "26 to 30",
        "PoliceReportFiled": "No", "WitnessPresent": "No", "AgentType": "External",
        "NumberOfSuppliments": "none", "AddressChange_Claim": "1 year", "NumberOfCars": "3 to 4",
        "Year": 1994, "BasePolicy": "Liability",
    }
    result = ai_service.predict_claim(sample_data)
    return jsonify({"prediction": result["prediction"], "fraud_probability": result["fraud_probability"],
                     "top_factors": result["top_factors"]})


@claims_bp.route("/predict", methods=["POST"])
def predict():
    try:
        data = request.get_json()
        username = data.get("username")

        if username:
            status = trust_service.get_status(username)
            if status and status["blacklisted"]:
                return jsonify({"error": "Your account has been flagged due to repeated rejected claims and cannot submit new claims at this time."}), 403

        result = ai_service.predict_claim(data)
        fraud_probability_percent = result["fraud_probability"]

        tx_hash = submit_claim_to_blockchain(
            description=data.get("description", "No description provided"),
            fraud_score=int(fraud_probability_percent),
        )
        claim_id = get_claim_count()

        if fraud_probability_percent > 65 or fraud_probability_percent < 50:
            approved = fraud_probability_percent < 50
            try:
                record_trust_outcome(ACCOUNTS["claimant"]["address"], approved)
            except Exception:
                pass
            if username:
                trust_service.update(username, approved)
            if not approved:
                try:
                    check_and_update_blacklist(ACCOUNTS["claimant"]["address"])
                except Exception:
                    pass

        claim_store.save(
            claim_id,
            {k: v for k, v in data.items() if k not in ("description", "username")},
            result["top_factors"], fraud_probability_percent, username, result["explanation"],
        )

        return jsonify({
            "claim_id": claim_id, "prediction": result["prediction"],
            "fraud_probability": fraud_probability_percent, "top_factors": result["top_factors"],
            "blockchain_tx_hash": tx_hash,
        })
    except Exception as e:
        print("Error in /predict:", e)  # logged server-side, not leaked to the client
        return jsonify({"error": "Could not process this claim. Please check the submitted data and try again."}), 400
