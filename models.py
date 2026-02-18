from db import db
from datetime import datetime

class User(db.Model):
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    location = db.Column(db.String(80), nullable=True)
    screen = db.Column(db.String(80), nullable=True)
    food = db.Column(db.String(80), nullable=True)

class ScreenType(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True)
    price = db.Column(db.Integer)
    total_seats = db.Column(db.Integer)
    bookings = db.relationship('Booking', backref='screen_type', lazy=True)  # Relationship with Booking

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    screen_id = db.Column(db.Integer, db.ForeignKey('screen_type.id'))
    booking_time = db.Column(db.DateTime, default=datetime.utcnow)
    movie_time = db.Column(db.DateTime, nullable=False)
    food = db.Column(db.String(20), nullable=True)
    food_price = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default="active")  # active, cancelled, waitlisted

    user = db.relationship('User', backref='bookings', lazy=True)  # Relationship with User

class WaitingList(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    screen_id = db.Column(db.Integer, db.ForeignKey('screen_type.id'))
    request_time = db.Column(db.DateTime, default=datetime.utcnow)
    movie_time = db.Column(db.DateTime)

    user = db.relationship('User', backref='waiting_list', lazy=True)  # Relationship with User

