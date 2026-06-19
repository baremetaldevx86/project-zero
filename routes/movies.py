from flask import Blueprint, jsonify
from models import Movie

movies_bp = Blueprint("movies", __name__, url_prefix="/api")


@movies_bp.route("/movies", methods=["GET"])
def list_movies():
    movies = Movie.query.all()
    return jsonify([m.to_dict() for m in movies])
