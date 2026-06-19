from db import db
from datetime import datetime


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "name": self.name}


class ScreenType(db.Model):
    __tablename__ = 'screen_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    discount = db.Column(db.Float, default=0.0)

    def to_dict(self):
        discounted_price = int(self.price * (1 - self.discount))
        return {
            "id": self.id,
            "name": self.name,
            "price": self.price,
            "discounted_price": discounted_price,
            "capacity": self.capacity,
            "discount_pct": int(self.discount * 100),
        }


class Movie(db.Model):
    __tablename__ = 'movies'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    genre = db.Column(db.String(80))
    duration_mins = db.Column(db.Integer)
    showtimes = db.relationship('Showtime', backref='movie', lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "genre": self.genre,
            "duration_mins": self.duration_mins,
        }


class Showtime(db.Model):
    __tablename__ = 'showtimes'

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey('movies.id'), nullable=False)
    screen_id = db.Column(db.Integer, db.ForeignKey('screen_types.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)
    screen_type = db.relationship('ScreenType', backref='showtimes')

    __table_args__ = (
        db.Index('ix_showtimes_movie_id', 'movie_id'),
        db.Index('ix_showtimes_start_time', 'start_time'),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "movie_id": self.movie_id,
            "movie_title": self.movie.title if self.movie else None,
            "screen": self.screen_type.to_dict() if self.screen_type else None,
            "start_time": self.start_time.isoformat(),
            "available_seats": self.available_seats,
        }


class Booking(db.Model):
    __tablename__ = 'bookings'

    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(80), nullable=False, index=True)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtimes.id'), nullable=False)
    food = db.Column(db.String(20), nullable=True)
    food_price = db.Column(db.Integer, default=0)
    total_price = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(20), default='active')
    booked_at = db.Column(db.DateTime, default=datetime.utcnow)
    showtime = db.relationship('Showtime', backref='bookings')

    def to_dict(self):
        st = self.showtime
        return {
            "id": self.id,
            "user_name": self.user_name,
            "movie": st.movie.title if st and st.movie else None,
            "screen": st.screen_type.name if st and st.screen_type else None,
            "start_time": st.start_time.isoformat() if st else None,
            "food": self.food,
            "food_price": self.food_price,
            "total_price": self.total_price,
            "status": self.status,
            "booked_at": self.booked_at.isoformat(),
        }


class WaitingList(db.Model):
    __tablename__ = 'waiting_list'

    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(80), nullable=False)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtimes.id'), nullable=False)
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)
    showtime = db.relationship('Showtime', backref='waiting_list')

    __table_args__ = (
        db.Index('ix_waiting_list_showtime_id', 'showtime_id'),
    )
