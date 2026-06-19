from flask import Blueprint, jsonify
from models import Movie, Showtime
from datetime import datetime

movies_bp = Blueprint("movies", __name__, url_prefix="/api")


@movies_bp.route("/movies", methods=["GET"])
def list_movies():
    movies = Movie.query.all()
    return jsonify([m.to_dict() for m in movies])


@movies_bp.route("/movies/<int:movie_id>", methods=["GET"])
def get_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    return jsonify(movie.to_dict())


@movies_bp.route("/movies/<int:movie_id>/showtimes", methods=["GET"])
def get_movie_showtimes(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    showtimes = (
        Showtime.query
        .filter_by(movie_id=movie_id)
        .filter(Showtime.start_time > datetime.utcnow())
        .order_by(Showtime.start_time)
        .all()
    )
    return jsonify({
        "movie": movie.to_dict(),
        "showtimes": [st.to_dict() for st in showtimes],
    })
