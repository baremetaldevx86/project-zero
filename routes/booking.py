from flask import Blueprint, request, jsonify
from db import db
from models import User, ScreenType, Booking, WaitingList
from datetime import datetime, timedelta

booking_bp = Blueprint("booking", __name__)

PRICING = {
    "Gold":    {"price": 400, "discount": 0.10, "capacity": 50},
    "IMAX":    {"price": 300, "discount": 0.05, "capacity": 100},
    "General": {"price": 200, "discount": 0.00, "capacity": 150},
}

FOOD_PRICES = {
    "popcorn": 100,
    "sandwich": 100
}

# Initialize screen types if they don't exist in the database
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

@booking_bp.route("/book", methods=["POST"])
def book_ticket():
    data = request.get_json()
    name = data.get("name")
    print(f"Received booking request for user: {name}")

    try:
        user = User.query.filter_by(name=name).first()
        if not user:
            print(f"User {name} not found.")
            return jsonify({"error": "User not found"}), 404

        screen = user.screen
        food = user.food
        if screen not in PRICING:
            print(f"Invalid screen: {screen}")
            return jsonify({"error": "Invalid screen"}), 400

        seat_limit = PRICING[screen]["seats"]
        price = PRICING[screen]["price"]
        discount = PRICING[screen]["discount"]

        # Check seat availability
        screen_type = ScreenType.query.filter_by(name=screen).first()
        if not screen_type:
            print(f"Screen type {screen} not found in database.")
            return jsonify({"error": "Screen type not found."}), 404
        
        # Update the seat count
        if screen_type.total_seats <= 0:
            print(f"Screen {screen} is full. Adding {name} to the waiting list.")
            # Add user to waiting list
            waiting_list = WaitingList(user_id=user.id, screen_id=screen_type.id, movie_time=datetime.utcnow())
            db.session.add(waiting_list)
            db.session.commit()
            return jsonify({"message": "Screen full. Added to waiting list."}), 200

        # Calculate the total price
        total = price * (1 - discount)
        if food in FOOD_PRICES:
            total += FOOD_PRICES[food]
        print(f"Booking details: Screen: {screen}, Food: {food}, Total Price: {total}")

        # Decrement available seats
        screen_type.total_seats -= 1
        db.session.commit()

        # Create the booking
        new_booking = Booking(
            user_id=user.id,
            screen_id=screen_type.id,
            food=food,
            food_price=FOOD_PRICES.get(food, 0),
            movie_time=datetime.utcnow(),
            booking_time=datetime.utcnow()
        )
        db.session.add(new_booking)
        db.session.commit()

        print(f"Booking successful for {name} in screen {screen}.")
        return jsonify({
            "message": f"Booking successful for {name}.",
            "screen": screen,
            "food": food,
            "final_price": total
        }), 200

    except Exception as e:
        print(f"Error during booking process for {name}: {e}")
        db.session.rollback()  # Rollback the transaction if error occurs
        return jsonify({"error": "An error occurred during the booking process."}), 500



@booking_bp.route("/cancel", methods=["POST"])
def cancel_ticket():
    data = request.get_json()
    name = data.get("name")

    user = User.query.filter_by(name=name).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    user.screen = None
    user.food = None
    db.session.commit()
    return jsonify({"message": f"{name}'s booking cancelled successfully."}), 200

