from flask import Blueprint, request, jsonify
from extensions import auth_service

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    result = auth_service.register(
        username=data.get("username"), password=data.get("password"),
        full_name=data.get("full_name"), email=data.get("email"),
        phone=data.get("phone"), nic=data.get("nic"), address=data.get("address"),
    )
    if "error" in result:
        return jsonify(result), 400
    return jsonify(result)


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    result = auth_service.login(data.get("username"), data.get("password"))
    if not result:
        return jsonify({"error": "Invalid username or password"}), 401
    return jsonify(result)
