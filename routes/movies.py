from flask import Blueprint, jsonify
from models import Movie

movies_bp = Blueprint("movies", __name__, url_prefix="/api")


@movies_bp.route("/movies", methods=["GET"])
def list_movies():
    movies = Movie.query.all()
    return jsonify([m.to_dict() for m in movies])


@movies_bp.route("/movies/<int:movie_id>", methods=["GET"])
def get_movie(movie_id):
    movie = Movie.query.get_or_404(movie_id)
    return jsonify(movie.to_dict())
