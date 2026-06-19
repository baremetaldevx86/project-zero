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


@showtimes_bp.route("/showtimes/<int:showtime_id>", methods=["GET"])
def get_showtime(showtime_id):
    st = Showtime.query.get_or_404(showtime_id)
    return jsonify(st.to_dict())
