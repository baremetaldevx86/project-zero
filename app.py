from flask import Flask
from db import db
from models import User, ScreenType, Booking, WaitingList
from dotenv import load_dotenv
import os

load_dotenv()

def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # Register Blueprints
    from routes.user import user_bp
    from routes.booking import booking_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)

    # Create tables in the database
    with app.app_context():
        db.create_all()
        from routes.booking import initialize_screen_types
        initialize_screen_types()

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)

