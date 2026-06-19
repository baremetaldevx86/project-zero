from flask import Blueprint, request, jsonify
from models import User, Booking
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


@user_bp.route("/users/<name>", methods=["GET"])
def get_user(name):
    user = User.query.filter_by(name=name).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    bookings = Booking.query.filter_by(user_name=name, status="active").all()
    return jsonify({
        "user": user.to_dict(),
        "bookings": [b.to_dict() for b in bookings],
    })
