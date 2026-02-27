from flask import Blueprint, request, jsonify, g
from auth.middleware import require_auth, require_role
from auth.models import get_user_by_id, create_user, _USER_STORE

users_bp = Blueprint("users", __name__)


@users_bp.route("/", methods=["GET"])
@require_role("hr", "admin")
def list_users():
    users = [u.to_dict() for u in _USER_STORE.values()]
    return jsonify({"users": users, "count": len(users)}), 200


@users_bp.route("/<int:user_id>", methods=["GET"])
@require_auth
def get_user(user_id: int):
    # Employees may only view their own record.
    if g.current_role == "employee" and g.current_user_id != user_id:
        return jsonify({"error": "Insufficient permissions"}), 403

    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    return jsonify(user.to_dict()), 200


@users_bp.route("/", methods=["POST"])
@require_role("hr", "admin")
def create_new_user():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "Request body required"}), 400

    required = {"username", "email", "role", "password"}
    missing = required - data.keys()
    if missing:
        return jsonify({"error": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        user = create_user(
            username=data["username"],
            email=data["email"],
            role=data["role"],
            password=data["password"],
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 409

    return jsonify(user.to_dict()), 201


@users_bp.route("/<int:user_id>", methods=["PUT"])
@require_role("hr", "admin")
def update_user(user_id: int):
    user = get_user_by_id(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(silent=True) or {}
    allowed_fields = {"email", "is_active"}

    # Admins can also change roles.
    if g.current_role == "admin":
        allowed_fields.add("role")

    for field in allowed_fields:
        if field in data:
            setattr(user, field, data[field])

    return jsonify(user.to_dict()), 200
