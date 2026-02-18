from flask import Blueprint, request, jsonify
from models import User
from db import db
from datetime import datetime, timedelta

user_bp = Blueprint("user", __name__)

@user_bp.route("/add_user", methods=["POST"])
def add_user():
    data = request.get_json()
    name = data.get("name")

    if not name:
        return jsonify({"error": "Name is required"}), 400

    new_user = User(name=name)
    db.session.add(new_user)
    db.session.commit()
    return jsonify({"message": f"User '{name}' added successfully"}), 201

@user_bp.route("/add_details", methods=["POST"])
def add_details():
    data = request.get_json()

    name = data.get("name")
    movie_time_str = data.get("movie_time")
    booking_time_str = data.get("booking_time")
    loc_str = data.get("location")
    scr = data.get("screen")
    food_str = data.get("food")

    if not all([name, movie_time_str, booking_time_str, loc_str, scr]):
        return jsonify({"error": "Missing required fields"}), 400

    user = User.query.filter_by(name=name).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    try:
        movie_time = datetime.strptime(movie_time_str, "%Y-%m-%dT%H:%M")
        booking_time = datetime.strptime(booking_time_str, "%Y-%m-%dT%H:%M")
    except ValueError:
        return jsonify({"error": "Invalid datetime format. Use YYYY-MM-DDTHH:MM"}), 400

    if movie_time - booking_time < timedelta(minutes=30):
        return jsonify({"error": "Booking closed. Must be 30+ minutes before movie."}), 400

    user.date = movie_time
    user.location = loc_str
    user.screen = scr
    user.food = food_str

    db.session.commit()
    return jsonify({"message": f"Details for User {name} added successfully."})
