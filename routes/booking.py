from flask import Blueprint, request, jsonify
from db import db
from models import User, ScreenType, Booking, WaitingList
from datetime import datetime, timedelta

booking_bp = Blueprint("booking", __name__)

# Pricing
PRICING = {
    "Gold": {"price": 400, "discount": 0.10, "seats": 2},
    "IMax": {"price": 300, "discount": 0.05, "seats": 5},
    "general": {"price": 200, "discount": 0.0, "seats": 10}
}

FOOD_PRICES = {
    "popcorn": 100,
    "sandwich": 100
}

# Initialize screen types if they don't exist in the database
def initialize_screen_types():
    print("Initializing screen types...")
    try:
        for screen_name in PRICING.keys():
            print(f"Checking if screen {screen_name} exists in the database...")
            screen_type = ScreenType.query.filter_by(name=screen_name).first()
            if not screen_type:
                print(f"Screen {screen_name} not found, creating...")
                screen_type = ScreenType(
                    name=screen_name,
                    price=PRICING[screen_name]["price"],
                    total_seats=PRICING[screen_name]["seats"]
                )
                db.session.add(screen_type)
        db.session.commit()
        print("Screen types initialized successfully.")
    except Exception as e:
        print(f"Error initializing screen types: {e}")

@booking_bp.route("/book", methods=["POST"])
def book_ticket():
    data = request.get_json()
    name = data.get("name")
    print(f"Received booking request for user: {name}")

    # Ensure screen types are initialized
    initialize_screen_types()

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
            waiting_list = WaitingList(user_id=user.id, screen_id=screen_type.id, movie_time=datetime.now())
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
            movie_time=datetime.now(),  # Adjust as necessary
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
    print(f"Received cancellation request for user: {name}")

    try:
        user = User.query.filter_by(name=name).first()
        if not user:
            print(f"User {name} not found for cancellation.")
            return jsonify({"error": "User not found"}), 404

        screen = user.screen
        if not screen:
            print(f"User {name} does not have a booking.")
            return jsonify({"error": "User does not have a booking."}), 400

        # Check if the cancellation is allowed (30 minutes before movie time)
        now = datetime.now()
        if user.date - now < timedelta(minutes=30):
            print(f"Cancellation not allowed for {name}, less than 30 minutes before movie time.")
            return jsonify({"error": "Cannot cancel within 30 minutes of movie time."}), 400

        # Update seat count and remove user from booking
        if seats_booked[screen] > 0:
            seats_booked[screen] -= 1

        user.screen = None
        user.food = None
        db.session.commit()

        # Check waiting list
        if waiting_list[screen]:
            next_user_name = waiting_list[screen].pop(0)
            print(f"Transferring ticket to {next_user_name} from waiting list.")
            next_user = User.query.filter_by(name=next_user_name).first()
            if next_user:
                next_user.screen = screen
                db.session.commit()
                print(f"Ticket transferred to {next_user_name}.")
                return jsonify({"message": f"{name} cancelled. Ticket transferred to {next_user_name}."}), 200

        print(f"Cancellation successful for {name}.")
        return jsonify({"message": f"{name}'s booking cancelled successfully."}), 200

    except Exception as e:
        print(f"Error during cancellation process for {name}: {e}")
        return jsonify({"error": "An error occurred during the cancellation process."}), 500

