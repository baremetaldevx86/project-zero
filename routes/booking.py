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


@booking_bp.route("/bookings", methods=["POST"])
def create_booking():
    data = request.get_json() or {}
    user_name = (data.get("user_name") or "").strip()
    showtime_id = data.get("showtime_id")
    food = (data.get("food") or "").strip().lower() or None

    if not user_name:
        return jsonify({"error": "user_name is required"}), 400
    if not showtime_id:
        return jsonify({"error": "showtime_id is required"}), 400

    showtime = Showtime.query.get(showtime_id)
    if not showtime:
        return jsonify({"error": "Showtime not found"}), 404

    if showtime.start_time <= datetime.utcnow():
        return jsonify({"error": "This showtime has already started"}), 400

    if showtime.available_seats <= 0:
        wl = WaitingList(user_name=user_name, showtime_id=showtime_id)
        db.session.add(wl)
        db.session.commit()
        return jsonify({"message": "Showtime is full. You have been added to the waiting list."}), 200

    food_price = FOOD_PRICES.get(food, 0)
    screen = showtime.screen_type
    ticket_price = int(screen.price * (1 - screen.discount))
    total_price = ticket_price + food_price

    booking = Booking(
        user_name=user_name,
        showtime_id=showtime_id,
        food=food,
        food_price=food_price,
        total_price=total_price,
    )
    showtime.available_seats -= 1
    db.session.add(booking)
    db.session.commit()

    return jsonify({
        "message": "Booking confirmed",
        "booking": booking.to_dict(),
    }), 201


@booking_bp.route("/bookings", methods=["GET"])
def list_bookings():
    name = request.args.get("name", "").strip()
    if not name:
        return jsonify({"error": "name query parameter is required"}), 400
    bookings = (
        Booking.query
        .filter_by(user_name=name)
        .order_by(Booking.booked_at.desc())
        .all()
    )
    return jsonify([b.to_dict() for b in bookings])


@booking_bp.route("/bookings/<int:booking_id>", methods=["DELETE"])
def cancel_booking(booking_id):
    data = request.get_json() or {}
    user_name = (data.get("user_name") or "").strip()

    booking = Booking.query.get(booking_id)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404
    if booking.user_name != user_name:
        return jsonify({"error": "This booking does not belong to you"}), 403
    if booking.status == "cancelled":
        return jsonify({"error": "Booking is already cancelled"}), 400

    showtime = booking.showtime
    if showtime.start_time - datetime.utcnow() < timedelta(minutes=30):
        return jsonify({"error": "Cannot cancel within 30 minutes of showtime"}), 400

    booking.status = "cancelled"
    showtime.available_seats += 1

    next_waiting = (
        WaitingList.query
        .filter_by(showtime_id=showtime.id)
        .order_by(WaitingList.requested_at)
        .first()
    )
    if next_waiting:
        screen = showtime.screen_type
        ticket_price = int(screen.price * (1 - screen.discount))
        promoted = Booking(
            user_name=next_waiting.user_name,
            showtime_id=showtime.id,
            food=None,
            food_price=0,
            total_price=ticket_price,
        )
        showtime.available_seats -= 1
        db.session.add(promoted)
        db.session.delete(next_waiting)

    db.session.commit()
    return jsonify({"message": "Booking cancelled successfully"}), 200
