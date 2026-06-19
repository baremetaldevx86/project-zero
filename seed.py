from datetime import datetime, timedelta
from app import create_app
from db import db
from models import Movie, ScreenType, Showtime

MOVIES = [
    {
        "title": "Interstellar",
        "description": "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.",
        "genre": "Sci-Fi",
        "duration_mins": 169,
    },
    {
        "title": "The Dark Knight",
        "description": "Batman faces the Joker, a criminal mastermind who wants to plunge Gotham City into anarchy.",
        "genre": "Action",
        "duration_mins": 152,
    },
    {
        "title": "Inception",
        "description": "A thief who steals corporate secrets through dream-sharing technology is given the inverse task of planting an idea.",
        "genre": "Thriller",
        "duration_mins": 148,
    },
    {
        "title": "Parasite",
        "description": "A poor family schemes to become employed by a wealthy household, leading to an unexpected confrontation.",
        "genre": "Drama",
        "duration_mins": 132,
    },
    {
        "title": "Everything Everywhere All at Once",
        "description": "A middle-aged Chinese immigrant is swept up into an insane adventure where she alone can save the world.",
        "genre": "Comedy",
        "duration_mins": 139,
    },
]

SCREEN_TYPES = [
    {"name": "Gold",    "price": 400, "capacity": 50,  "discount": 0.10},
    {"name": "IMAX",    "price": 300, "capacity": 100, "discount": 0.05},
    {"name": "General", "price": 200, "capacity": 150, "discount": 0.00},
]

SHOW_HOURS = [10, 14, 19]


def seed():
    app = create_app()
    with app.app_context():
        # Screen types
        screens = {}
        for st_data in SCREEN_TYPES:
            st = ScreenType.query.filter_by(name=st_data["name"]).first()
            if not st:
                st = ScreenType(**st_data)
                db.session.add(st)
                db.session.flush()
            screens[st_data["name"]] = st

        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        screen_list = list(screens.values())

        for i, movie_data in enumerate(MOVIES):
            movie = Movie.query.filter_by(title=movie_data["title"]).first()
            if not movie:
                movie = Movie(**movie_data)
                db.session.add(movie)
                db.session.flush()

            for j, screen in enumerate(screen_list):
                show_day = today + timedelta(days=(i + j) % 7 + 1)
                start_time = show_day.replace(hour=SHOW_HOURS[j])

                exists = Showtime.query.filter_by(
                    movie_id=movie.id,
                    screen_id=screen.id,
                    start_time=start_time,
                ).first()
                if not exists:
                    db.session.add(Showtime(
                        movie_id=movie.id,
                        screen_id=screen.id,
                        start_time=start_time,
                        available_seats=screen.capacity,
                    ))

        db.session.commit()
        print("Seed complete: 5 movies, 3 screen types, 15 showtimes.")


if __name__ == "__main__":
    seed()
