from flask import Blueprint, request, jsonify
from extensions import trust_service, claim_store
from blockchain import cast_vote_on_blockchain, get_claim_from_blockchain, check_and_update_blacklist
from middleware import require_auth, require_role  # ── NEW ──

voting_bp = Blueprint("voting", __name__)


@voting_bp.route("/api/vote", methods=["POST"])
@require_auth                      # ── NEW ── must be logged in
@require_role("investigator")      # ── NEW ── and must be an investigator
def api_cast_vote():
    try:
        data = request.get_json()
        claim_id = data.get("claim_id")
        tx_hash = cast_vote_on_blockchain(claim_id, data.get("choice"), data.get("investigator"))

        try:
            updated = get_claim_from_blockchain(claim_id)
            if updated["status"] in (1, 2):
                rec = claim_store.get(claim_id)
                if rec and rec.get("username"):
                    trust_service.update(rec["username"], approved=(updated["status"] == 1))
                check_and_update_blacklist(updated["claimant"])
        except Exception:
            pass

        return jsonify({"tx_hash": tx_hash})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
