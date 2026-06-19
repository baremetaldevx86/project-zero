from flask import Blueprint, request, jsonify
from db import db
from models import ScreenType, Showtime, Booking, WaitingList
from datetime import datetime, timedelta

booking_bp = Blueprint("booking", __name__, url_prefix="/api")

PRICING = {
    "Gold":    {"price": 400, "discount": 0.10, "capacity": 50},
    "IMAX":    {"price": 300, "discount": 0.05, "capacity": 100},
    "General": {"price": 200, "discount": 0.00, "capacity": 150},
}

FOOD_PRICES = {
    "popcorn":  100,
    "sandwich": 100,
}


def initialize_screen_types():
    for name, attrs in PRICING.items():
        if not ScreenType.query.filter_by(name=name).first():
            db.session.add(ScreenType(
                name=name,
                price=attrs["price"],
                capacity=attrs["capacity"],
                discount=attrs["discount"],
            ))
    db.session.commit()


@booking_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@booking_bp.route("/screen-types", methods=["GET"])
def list_screen_types():
    return jsonify([st.to_dict() for st in ScreenType.query.all()])
