from flask import Blueprint, jsonify
from extensions import trust_service
from blockchain import get_trust_score, is_blacklisted, check_and_update_blacklist, ACCOUNTS
from flask import request
from middleware import require_auth, require_role  # ── NEW ──

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/api/trust-score/<address>", methods=["GET"])
@require_auth
@require_role("admin")
def api_trust_score(address):
    return jsonify(get_trust_score(address))


@admin_bp.route("/api/blacklist/<address>", methods=["GET"])
@require_auth
@require_role("admin")
def api_blacklist_status(address):
    return jsonify({"blacklisted": is_blacklisted(address)})


@admin_bp.route("/api/blacklist/check", methods=["POST"])
@require_auth
@require_role("admin")
def api_blacklist_check():
    data = request.get_json()
    address = data.get("address")
    tx_hash = check_and_update_blacklist(address)
    return jsonify({"tx_hash": tx_hash, "blacklisted": is_blacklisted(address)})


@admin_bp.route("/api/investigators", methods=["GET"])
@require_auth
@require_role("admin")
def api_investigators():
    return jsonify({k: v["address"] for k, v in ACCOUNTS.items()})


@admin_bp.route("/api/admin/blacklisted-clients", methods=["GET"])
@require_auth
@require_role("admin")
def api_blacklisted_clients():
    return jsonify(trust_service.get_blacklisted_clients())
