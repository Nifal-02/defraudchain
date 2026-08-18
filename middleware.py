from functools import wraps
from flask import request, jsonify
import jwt

from services.auth_service import JWT_SECRET, JWT_ALGORITHM


# ── require_auth ────────────────────────────────────────────────────
# Put this on any route that should only work for someone who has
# actually logged in. It looks for a header like:
#
#     Authorization: Bearer eyJhbGciOi...
#
# If that header is missing, or the token in it isn't a genuine one
# signed by this server (or it has expired), the request is stopped
# right here with a 401 and never reaches your route's actual code.
#
# If the token IS valid, we save who it belongs to onto `request`, so
# your route function (or a role check after this one) can read it as
# request.current_user = {"sub": "Investigator1", "role": "investigator", ...}
def require_auth(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "You must be logged in to do this"}), 401

        token = auth_header[len("Bearer "):]
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "Your session has expired, please log in again"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Invalid session, please log in again"}), 401

        request.current_user = payload
        return f(*args, **kwargs)
    return wrapper


# ── require_role ─────────────────────────────────────────────────────
# Put this AFTER @require_auth (i.e. below it in the code) on a route
# that only certain roles should be allowed to use, e.g.:
#
#     @voting_bp.route("/api/vote", methods=["POST"])
#     @require_auth
#     @require_role("investigator")
#     def api_cast_vote():
#         ...
#
# This must come after require_auth because it relies on
# request.current_user already being set.
def require_role(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            user = getattr(request, "current_user", None)
            if not user or user.get("role") not in allowed_roles:
                return jsonify({"error": "You don't have permission to do this"}), 403
            return f(*args, **kwargs)
        return wrapper
    return decorator
