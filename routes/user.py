from flask import Blueprint, request, jsonify
from models import User
from db import db

user_bp = Blueprint("user", __name__, url_prefix="/api")


@user_bp.route("/users", methods=["POST"])
def create_user():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400

    if User.query.filter_by(name=name).first():
        return jsonify({"error": f"User '{name}' already exists"}), 409

    user = User(name=name)
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": f"User '{name}' created", "user": user.to_dict()}), 201
