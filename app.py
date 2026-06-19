from flask import Flask
from db import db
from flask_migrate import Migrate
from flask_cors import CORS
from dotenv import load_dotenv
import os

load_dotenv()


def create_app():
    app = Flask(__name__, static_folder="static", static_url_path="")

    env = os.getenv("FLASK_ENV", "development")
    from config import config as cfg
    app.config.from_object(cfg.get(env, cfg["default"]))

    db.init_app(app)
    Migrate(app, db)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    from routes.user import user_bp
    from routes.booking import booking_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)

    @app.errorhandler(404)
    def not_found(e):
        from flask import jsonify
        return jsonify({"error": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(e):
        from flask import jsonify
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_error(e):
        from flask import jsonify
        return jsonify({"error": "Internal server error"}), 500

    with app.app_context():
        db.create_all()
        from routes.booking import initialize_screen_types
        initialize_screen_types()

    return app


app = create_app()

@app.cli.command("seed")
def seed_command():
    """Populate the database with sample movies and showtimes."""
    from seed import seed
    seed()


if __name__ == "__main__":
    app.run(debug=True)
