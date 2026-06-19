from flask import Blueprint, jsonify
from models import Showtime
from datetime import datetime

showtimes_bp = Blueprint("showtimes", __name__, url_prefix="/api")


@showtimes_bp.route("/showtimes", methods=["GET"])
def list_showtimes():
    showtimes = (
        Showtime.query
        .filter(Showtime.start_time > datetime.utcnow())
        .order_by(Showtime.start_time)
        .all()
    )
    return jsonify([st.to_dict() for st in showtimes])
