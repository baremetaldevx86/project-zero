# Movie Booking Modernization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix all bugs, expand the data model with Movies/Showtimes, and add a vanilla JS frontend so students can run a fully working cinema booking app with `flask run`.

**Architecture:** Flask serves both the REST API at `/api/*` and the static frontend from `static/`. SQLite is the default local database; `DATABASE_URL` env var switches to PostgreSQL. All state lives in the DB — no in-memory dicts.

**Tech Stack:** Python 3.10+, Flask 3.x, Flask-SQLAlchemy 3.x, Flask-Migrate, Flask-CORS; Vanilla HTML5/CSS3/ES6; SQLite (dev) / PostgreSQL (prod)

## Global Constraints

- Commit after every task — no bundled commits
- No `Co-Authored-By` attribution in any commit message
- All datetimes stored as UTC (`datetime.utcnow()`) — never `datetime.now()`
- API prefix: all routes under `/api/`
- No external CSS frameworks, no JS bundler
- Food options: `"popcorn"` → ₹100, `"sandwich"` → ₹100, omit/`null` for none
- Total price formula: `floor(screen_price × (1 − discount)) + food_price`
- Cancellation allowed only if `showtime.start_time − now > 30 minutes`

---

## File Map

| File | Action | Purpose |
|---|---|---|
| `app.py` | Modify | Factory: load config, register blueprints, serve static |
| `config.py` | Create | Dev/Prod config classes |
| `db.py` | Keep | SQLAlchemy instance (no change needed) |
| `models.py` | Rewrite | User, Movie, ScreenType, Showtime, Booking, WaitingList |
| `seed.py` | Create | Populate movies, screen types, showtimes |
| `routes/__init__.py` | Create | Empty |
| `routes/user.py` | Rewrite | POST /api/users, GET /api/users/<name> |
| `routes/movies.py` | Create | GET /api/movies, GET /api/movies/<id>, GET /api/movies/<id>/showtimes |
| `routes/showtimes.py` | Create | GET /api/showtimes, GET /api/showtimes/<id> |
| `routes/booking.py` | Rewrite | POST/GET/DELETE /api/bookings, GET /api/screen-types, GET /api/health |
| `static/index.html` | Create | Single-page shell |
| `static/css/style.css` | Create | Dark cinema theme |
| `static/js/api.js` | Create | Fetch wrapper |
| `static/js/app.js` | Create | View rendering and events |
| `.env.example` | Create | Template with SQLite default |
| `.env` | Modify | Switch DATABASE_URL to SQLite |
| `requirements.txt` | Modify | Add Flask-Migrate, Flask-CORS |
| `README.md` | Create | Setup and tour |

---

### Task 1: Fix crash in cancel_ticket — undefined variables

**Files:**
- Modify: `routes/booking.py`

**Context:** `cancel_ticket()` references `seats_booked[screen]` and `waiting_list[screen]`, which were leftover in-memory dicts from before the DB was introduced. These don't exist anywhere, so any cancel request crashes with `NameError`. This task replaces them with no-op stubs so the endpoint returns valid JSON while the rest of the model is still the old schema. Full cancellation logic comes in Task 34 after the new schema is in place.

- [ ] **Step 1: Open `routes/booking.py` and locate `cancel_ticket`**

The function starts at the `@booking_bp.route("/cancel", ...)` decorator. The problem lines are:
```python
if seats_booked[screen] > 0:
    seats_booked[screen] -= 1
...
if waiting_list[screen]:
    next_user_name = waiting_list[screen].pop(0)
```

- [ ] **Step 2: Replace the body of `cancel_ticket` with a safe stub**

Replace the entire function body (keep the decorator and signature) with:
```python
@booking_bp.route("/cancel", methods=["POST"])
def cancel_ticket():
    data = request.get_json()
    name = data.get("name")

    user = User.query.filter_by(name=name).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    user.screen = None
    user.food = None
    db.session.commit()
    return jsonify({"message": f"{name}'s booking cancelled successfully."}), 200
```

- [ ] **Step 3: Commit**
```bash
git add routes/booking.py
git commit -m "fix: remove undefined seats_booked/waiting_list variables in cancel_ticket"
```

---

### Task 2: Fix user.date AttributeError in add_details

**Files:**
- Modify: `routes/user.py`

**Context:** `add_details` does `user.date = movie_time` but the `User` model has no `date` column — it would raise `AttributeError` or silently be discarded by SQLAlchemy. The field is used by `cancel_ticket` to check the 30-min window. Since `User` doesn't store a date, remove the write and the downstream check for now.

- [ ] **Step 1: In `routes/user.py`, find the `add_details` function**

Line 48: `user.date = movie_time` — this is the bug.

- [ ] **Step 2: Remove the assignment to `user.date`**

Change the block that sets user fields from:
```python
user.date = movie_time
user.location = loc_str
user.screen = scr
user.food = food_str
```
to:
```python
user.location = loc_str
user.screen = scr
user.food = food_str
```

- [ ] **Step 3: Commit**
```bash
git add routes/user.py
git commit -m "fix: remove assignment to non-existent user.date column"
```

---

### Task 3: Fix movie_time always stored as datetime.now()

**Files:**
- Modify: `routes/booking.py`

**Context:** In `book_ticket`, `Booking` is created with `movie_time=datetime.now()` ignoring the user's actual requested `movie_time`. The field exists on `User` (as `user.screen` stores the choice) but the Booking record never captures the real showtime the user picked.

- [ ] **Step 1: Locate the Booking creation in `book_ticket`**

Around line 91–99:
```python
new_booking = Booking(
    user_id=user.id,
    screen_id=screen_type.id,
    food=food,
    food_price=FOOD_PRICES.get(food, 0),
    movie_time=datetime.now(),   # ← bug
    booking_time=datetime.utcnow()
)
```

- [ ] **Step 2: Replace `datetime.now()` with `datetime.utcnow()` as a placeholder**

This is a stopgap — the full fix arrives with the Showtime model in Task 19. For now:
```python
new_booking = Booking(
    user_id=user.id,
    screen_id=screen_type.id,
    food=food,
    food_price=FOOD_PRICES.get(food, 0),
    movie_time=datetime.utcnow(),
    booking_time=datetime.utcnow()
)
```

- [ ] **Step 3: Commit**
```bash
git add routes/booking.py
git commit -m "fix: use utcnow() consistently instead of datetime.now() in book_ticket"
```

---

### Task 4: Move screen type initialization to app startup

**Files:**
- Modify: `routes/booking.py`
- Modify: `app.py`

**Context:** `initialize_screen_types()` is called at the top of `book_ticket()`, meaning it runs a query on every single booking request. It should run once at app startup.

- [ ] **Step 1: Remove the `initialize_screen_types()` call from `book_ticket`**

Delete line `initialize_screen_types()` from inside `book_ticket`.

- [ ] **Step 2: Call `initialize_screen_types()` from `app.py` after `db.create_all()`**

In `app.py`, inside the `with app.app_context():` block, after `db.create_all()`, add:
```python
from routes.booking import initialize_screen_types
initialize_screen_types()
```

- [ ] **Step 3: Commit**
```bash
git add routes/booking.py app.py
git commit -m "fix: move screen type initialization to app startup, not per-request"
```

---

### Task 5: Standardize all datetimes to utcnow

**Files:**
- Modify: `routes/booking.py`
- Modify: `models.py`

**Context:** `datetime.now()` returns local time; `datetime.utcnow()` returns UTC. Mixing them causes subtle bugs. All timestamps must use `datetime.utcnow()`.

- [ ] **Step 1: Grep for `datetime.now()` in the project**
```bash
grep -rn "datetime.now()" --include="*.py" .
```

- [ ] **Step 2: Replace every occurrence of `datetime.now()` with `datetime.utcnow()`**

In `routes/booking.py` (WaitingList creation):
```python
waiting_list = WaitingList(user_id=user.id, screen_id=screen_type.id, movie_time=datetime.utcnow())
```

- [ ] **Step 3: Verify no `datetime.now()` remains**
```bash
grep -rn "datetime.now()" --include="*.py" .
# Expected: no output
```

- [ ] **Step 4: Commit**
```bash
git add routes/booking.py models.py
git commit -m "fix: standardize all timestamps to datetime.utcnow()"
```

---

### Task 6: Add config.py with environment-based configuration

**Files:**
- Create: `config.py`
- Modify: `app.py`

- [ ] **Step 1: Create `config.py`**
```python
import os

class Config:
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-prod")

class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL", "sqlite:///movie_booking.db"
    )

class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")

config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
```

- [ ] **Step 2: Update `app.py` to use the config**
```python
from flask import Flask
from db import db
from dotenv import load_dotenv
import os

load_dotenv()

def create_app():
    app = Flask(__name__, static_folder="static", static_url_path="")
    
    env = os.getenv("FLASK_ENV", "development")
    from config import config
    app.config.from_object(config.get(env, config["default"]))

    db.init_app(app)

    from routes.user import user_bp
    from routes.booking import booking_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)

    with app.app_context():
        db.create_all()
        from routes.booking import initialize_screen_types
        initialize_screen_types()

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
```

- [ ] **Step 3: Commit**
```bash
git add config.py app.py
git commit -m "feat: add environment-based config with SQLite default for local dev"
```

---

### Task 7: Update .env and add .env.example

**Files:**
- Modify: `.env`
- Create: `.env.example`

- [ ] **Step 1: Update `.env` to use SQLite**
```
DATABASE_URL=sqlite:///movie_booking.db
FLASK_ENV=development
SECRET_KEY=dev-secret-change-in-prod
```

- [ ] **Step 2: Create `.env.example`**
```
# Copy this file to .env and fill in values
DATABASE_URL=sqlite:///movie_booking.db
FLASK_ENV=development
SECRET_KEY=change-me-in-production

# For PostgreSQL in production:
# DATABASE_URL=postgresql://user:password@localhost/movie_booking
```

- [ ] **Step 3: Commit**
```bash
git add .env.example
git commit -m "chore: add .env.example with SQLite default for local development"
```

---

### Task 8: Update .gitignore

**Files:**
- Modify: `.gitignore`

- [ ] **Step 1: Replace `.gitignore` content**
```
# Python
venv/
__pycache__/
*.pyc
*.pyo
*.pyd
*.egg-info/
dist/
build/

# Environment
.env

# Database
*.db
*.sqlite3

# OS
.DS_Store
Thumbs.db

# Flask-Migrate
# (migrations/ folder should be committed)

# IDE
.vscode/
.idea/

# Source/legacy
source/
```

- [ ] **Step 2: Commit**
```bash
git add .gitignore
git commit -m "chore: update .gitignore to cover SQLite files and common dev artifacts"
```

---

### Task 9: Update requirements.txt

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Replace `requirements.txt`**
```
Flask>=3.0.0
Flask-SQLAlchemy>=3.1.0
Flask-Migrate>=4.0.0
Flask-CORS>=4.0.0
python-dotenv>=1.0.0
psycopg2-binary>=2.9.0
```

- [ ] **Step 2: Install updated dependencies**
```bash
pip install -r requirements.txt
```

- [ ] **Step 3: Commit**
```bash
git add requirements.txt
git commit -m "chore: add Flask-Migrate and Flask-CORS to requirements"
```

---

### Task 10: Add Flask-Migrate and Flask-CORS to app factory

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Update `app.py` to initialize Migrate and CORS**
```python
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
    from config import config
    app.config.from_object(config.get(env, config["default"]))

    db.init_app(app)
    Migrate(app, db)
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    from routes.user import user_bp
    from routes.booking import booking_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)

    with app.app_context():
        db.create_all()
        from routes.booking import initialize_screen_types
        initialize_screen_types()

    return app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
```

- [ ] **Step 2: Commit**
```bash
git add app.py
git commit -m "feat: initialize Flask-Migrate and Flask-CORS in app factory"
```

---

### Task 11: Refactor User model — remove booking-state fields

**Files:**
- Modify: `models.py`

**Context:** `User` currently stores `location`, `screen`, `food` — booking-state data. This means one user can only ever have one booking. Moving this state to `Booking` enables multiple bookings per user.

- [ ] **Step 1: Replace the `User` class in `models.py`**
```python
class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

Keep all other classes unchanged for now.

- [ ] **Step 2: Update the `add_user` route in `routes/user.py` to remove unused imports**

Verify `routes/user.py` still imports correctly after the model change. The `timedelta` import can stay for now.

- [ ] **Step 3: Commit**
```bash
git add models.py
git commit -m "refactor: remove booking-state fields from User model"
```

---

### Task 12: Add Movie model

**Files:**
- Modify: `models.py`

- [ ] **Step 1: Add the `Movie` class to `models.py` after the `User` class**
```python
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
```

- [ ] **Step 2: Commit**
```bash
git add models.py
git commit -m "feat: add Movie model with title, description, genre, duration"
```

---

### Task 13: Refactor ScreenType model

**Files:**
- Modify: `models.py`

**Context:** Rename `total_seats` → `capacity` (capacity is fixed for the screen; available seats live on `Showtime`). Add `discount` column. Remove the `backref` to `Booking` (will be re-added via `Showtime`).

- [ ] **Step 1: Replace the `ScreenType` class**
```python
class ScreenType(db.Model):
    __tablename__ = 'screen_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    discount = db.Column(db.Float, default=0.0)
    showtimes = db.relationship('Showtime', backref='screen_type', lazy=True)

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
```

- [ ] **Step 2: Update `PRICING` dict in `routes/booking.py` to reference the new field name**

Change `"seats"` key to `"capacity"` and add `"discount"`:
```python
PRICING = {
    "Gold":    {"price": 400, "discount": 0.10, "capacity": 50},
    "IMAX":    {"price": 300, "discount": 0.05, "capacity": 100},
    "General": {"price": 200, "discount": 0.00, "capacity": 150},
}
```

Also update `initialize_screen_types()` to use `capacity` and `discount`:
```python
def initialize_screen_types():
    for screen_name, attrs in PRICING.items():
        if not ScreenType.query.filter_by(name=screen_name).first():
            db.session.add(ScreenType(
                name=screen_name,
                price=attrs["price"],
                capacity=attrs["capacity"],
                discount=attrs["discount"],
            ))
    db.session.commit()
```

- [ ] **Step 3: Commit**
```bash
git add models.py routes/booking.py
git commit -m "refactor: rename total_seats to capacity, add discount column to ScreenType"
```

---

### Task 14: Add Showtime model

**Files:**
- Modify: `models.py`

- [ ] **Step 1: Add `Showtime` class after `ScreenType`**
```python
class Showtime(db.Model):
    __tablename__ = 'showtimes'

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey('movies.id'), nullable=False)
    screen_id = db.Column(db.Integer, db.ForeignKey('screen_types.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "movie_id": self.movie_id,
            "screen_id": self.screen_id,
            "start_time": self.start_time.isoformat(),
            "available_seats": self.available_seats,
        }
```

- [ ] **Step 2: Commit**
```bash
git add models.py
git commit -m "feat: add Showtime model linking Movie and ScreenType with per-showing seat count"
```

---

### Task 15: Rewrite Booking model

**Files:**
- Modify: `models.py`

**Context:** `Booking` must link to `Showtime` instead of carrying its own `screen_id`/`movie_time`. User identity becomes `user_name` (a plain string, no FK).

- [ ] **Step 1: Replace the `Booking` class**
```python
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
            "movie": st.movie.title if st else None,
            "screen": st.screen_type.name if st else None,
            "start_time": st.start_time.isoformat() if st else None,
            "food": self.food,
            "food_price": self.food_price,
            "total_price": self.total_price,
            "status": self.status,
            "booked_at": self.booked_at.isoformat(),
        }
```

- [ ] **Step 2: Commit**
```bash
git add models.py
git commit -m "refactor: rewrite Booking model to use showtime_id and user_name string"
```

---

### Task 16: Rewrite WaitingList model

**Files:**
- Modify: `models.py`

- [ ] **Step 1: Replace the `WaitingList` class**
```python
class WaitingList(db.Model):
    __tablename__ = 'waiting_list'

    id = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(80), nullable=False)
    showtime_id = db.Column(db.Integer, db.ForeignKey('showtimes.id'), nullable=False)
    requested_at = db.Column(db.DateTime, default=datetime.utcnow)
    showtime = db.relationship('Showtime', backref='waiting_list')
```

- [ ] **Step 2: Commit**
```bash
git add models.py
git commit -m "refactor: update WaitingList to reference Showtime instead of ScreenType"
```

---

### Task 17: Add DB indexes for query performance

**Files:**
- Modify: `models.py`

**Context:** The most common queries are `Booking.query.filter_by(user_name=...)` and `Showtime.query.filter_by(movie_id=...)`. Indexes speed these up.

- [ ] **Step 1: Add `__table_args__` to `Booking` and `Showtime`**

In `Booking`, the `user_name` column already has `index=True` from Task 15.

Add to `Showtime`:
```python
__table_args__ = (
    db.Index('ix_showtimes_movie_id', 'movie_id'),
    db.Index('ix_showtimes_start_time', 'start_time'),
)
```

Add to `WaitingList`:
```python
__table_args__ = (
    db.Index('ix_waiting_list_showtime_id', 'showtime_id'),
)
```

- [ ] **Step 2: Commit**
```bash
git add models.py
git commit -m "perf: add database indexes on Showtime.movie_id and Booking.user_name"
```

---

### Task 18: Write the full models.py and verify import

**Files:**
- Modify: `models.py`

**Context:** After Tasks 11–17 the models.py should look like the final version below. This task assembles the clean final file and verifies it imports without error.

- [ ] **Step 1: Write the complete `models.py`**
```python
from db import db
from datetime import datetime


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False, unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {"id": self.id, "name": self.name}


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


class ScreenType(db.Model):
    __tablename__ = 'screen_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(20), unique=True, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    capacity = db.Column(db.Integer, nullable=False)
    discount = db.Column(db.Float, default=0.0)
    showtimes = db.relationship('Showtime', backref='screen_type', lazy=True)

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


class Showtime(db.Model):
    __tablename__ = 'showtimes'

    id = db.Column(db.Integer, primary_key=True)
    movie_id = db.Column(db.Integer, db.ForeignKey('movies.id'), nullable=False)
    screen_id = db.Column(db.Integer, db.ForeignKey('screen_types.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    available_seats = db.Column(db.Integer, nullable=False)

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
```

- [ ] **Step 2: Verify Python import**
```bash
python -c "from models import User, Movie, ScreenType, Showtime, Booking, WaitingList; print('OK')"
```
Expected output: `OK`

- [ ] **Step 3: Commit**
```bash
git add models.py
git commit -m "refactor: finalize all models — Movie, Showtime, Booking, WaitingList, ScreenType, User"
```

---

### Task 19: Create seed.py

**Files:**
- Create: `seed.py`

- [ ] **Step 1: Create `seed.py`**
```python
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
        "description": "A thief who steals corporate secrets through dream-sharing technology is given the inverse task.",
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

SHOW_TIMES = [10, 14, 19]  # hours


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

        # Movies
        today = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        screen_list = list(screens.values())

        for i, movie_data in enumerate(MOVIES):
            movie = Movie.query.filter_by(title=movie_data["title"]).first()
            if not movie:
                movie = Movie(**movie_data)
                db.session.add(movie)
                db.session.flush()

            # 3 showtimes per movie — one per screen type, spread across next 7 days
            for j, screen in enumerate(screen_list):
                show_day = today + timedelta(days=(i + j) % 7 + 1)
                show_hour = SHOW_TIMES[j]
                start_time = show_day.replace(hour=show_hour)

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
        print("Seed complete.")


if __name__ == "__main__":
    seed()
```

- [ ] **Step 2: Run the seed**
```bash
python seed.py
```
Expected: `Seed complete.`

- [ ] **Step 3: Commit**
```bash
git add seed.py
git commit -m "feat: add seed.py with 5 movies, 3 screen types, and 15 showtimes"
```

---

### Task 20: Register seed command with Flask CLI

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Add a `seed` CLI command to `app.py`**

After the `create_app()` function definition, add:
```python
@app.cli.command("seed")
def seed_command():
    """Populate the database with sample data."""
    from seed import seed
    seed()
```

- [ ] **Step 2: Verify the command is registered**
```bash
flask --help
```
Expected: `seed` appears in the commands list.

- [ ] **Step 3: Commit**
```bash
git add app.py
git commit -m "feat: register flask seed CLI command"
```

---

### Task 21: Create routes/__init__.py

**Files:**
- Create: `routes/__init__.py`

- [ ] **Step 1: Create empty `routes/__init__.py`**
```python
```
(empty file)

- [ ] **Step 2: Commit**
```bash
git add routes/__init__.py
git commit -m "chore: add routes/__init__.py to make routes a proper package"
```

---

### Task 22: Rewrite user routes with /api/ prefix

**Files:**
- Modify: `routes/user.py`

- [ ] **Step 1: Replace `routes/user.py` entirely**
```python
from flask import Blueprint, request, jsonify
from models import User, Booking
from db import db

user_bp = Blueprint("user", __name__, url_prefix="/api")


@user_bp.route("/users", methods=["POST"])
def create_user():
    data = request.get_json() or {}
    name = (data.get("name") or "").strip()
    if not name:
        return jsonify({"error": "name is required"}), 400

    if User.query.filter_by(name=name).first():
        return jsonify({"error": f"User '{name}' already exists"}), 409

    user = User(name=name)
    db.session.add(user)
    db.session.commit()
    return jsonify({"message": f"User '{name}' created", "user": user.to_dict()}), 201


@user_bp.route("/users/<name>", methods=["GET"])
def get_user(name):
    user = User.query.filter_by(name=name).first()
    if not user:
        return jsonify({"error": "User not found"}), 404

    bookings = Booking.query.filter_by(user_name=name, status="active").all()
    return jsonify({
        "user": user.to_dict(),
        "bookings": [b.to_dict() for b in bookings],
    })
```

- [ ] **Step 2: Commit**
```bash
git add routes/user.py
git commit -m "feat: rewrite user routes — POST /api/users, GET /api/users/<name>"
```

---

### Task 23: Add GET /api/health

**Files:**
- Modify: `routes/booking.py`

- [ ] **Step 1: Add health check route at the top of `routes/booking.py`**

After the blueprint definition, add:
```python
@booking_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200
```

- [ ] **Step 2: Commit**
```bash
git add routes/booking.py
git commit -m "feat: add GET /api/health liveness endpoint"
```

---

### Task 24: Add GET /api/screen-types

**Files:**
- Modify: `routes/booking.py`

- [ ] **Step 1: Add the screen-types route**
```python
@booking_bp.route("/screen-types", methods=["GET"])
def list_screen_types():
    screen_types = ScreenType.query.all()
    return jsonify([st.to_dict() for st in screen_types])
```

- [ ] **Step 2: Commit**
```bash
git add routes/booking.py
git commit -m "feat: add GET /api/screen-types endpoint"
```

---

### Task 25: Create movies routes

**Files:**
- Create: `routes/movies.py`
- Modify: `app.py`

- [ ] **Step 1: Create `routes/movies.py`**
```python
from flask import Blueprint, jsonify
from models import Movie, Showtime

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
    from datetime import datetime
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
```

- [ ] **Step 2: Register `movies_bp` in `app.py`**

Add inside `create_app()` alongside the other blueprint registrations:
```python
from routes.movies import movies_bp
app.register_blueprint(movies_bp)
```

- [ ] **Step 3: Commit**
```bash
git add routes/movies.py app.py
git commit -m "feat: add movies routes — GET /api/movies, /api/movies/<id>, /api/movies/<id>/showtimes"
```

---

### Task 26: Create showtimes routes

**Files:**
- Create: `routes/showtimes.py`
- Modify: `app.py`

- [ ] **Step 1: Create `routes/showtimes.py`**
```python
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
```

- [ ] **Step 2: Register `showtimes_bp` in `app.py`**
```python
from routes.showtimes import showtimes_bp
app.register_blueprint(showtimes_bp)
```

- [ ] **Step 3: Commit**
```bash
git add routes/showtimes.py app.py
git commit -m "feat: add showtimes routes — GET /api/showtimes, /api/showtimes/<id>"
```

---

### Task 27: Rewrite booking routes — POST /api/bookings

**Files:**
- Modify: `routes/booking.py`

- [ ] **Step 1: Replace the entire `routes/booking.py`**

```python
from flask import Blueprint, request, jsonify
from db import db
from models import ScreenType, Showtime, Booking, WaitingList
from datetime import datetime, timedelta

booking_bp = Blueprint("booking", __name__, url_prefix="/api")

PRICING = {
    "Gold":    {"price": 400, "discount": 0.10, "capacity": 50},
    "IMAX":    {"price": 300, "discount": 0.05, "capacity": 100},
    "General": {"price": 200, "discount": 0.00, "capacity": 150},
}

FOOD_PRICES = {
    "popcorn":  100,
    "sandwich": 100,
}


def initialize_screen_types():
    for name, attrs in PRICING.items():
        if not ScreenType.query.filter_by(name=name).first():
            db.session.add(ScreenType(
                name=name,
                price=attrs["price"],
                capacity=attrs["capacity"],
                discount=attrs["discount"],
            ))
    db.session.commit()


@booking_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@booking_bp.route("/screen-types", methods=["GET"])
def list_screen_types():
    return jsonify([st.to_dict() for st in ScreenType.query.all()])


@booking_bp.route("/bookings", methods=["POST"])
def create_booking():
    data = request.get_json() or {}
    user_name = (data.get("user_name") or "").strip()
    showtime_id = data.get("showtime_id")
    food = (data.get("food") or "").strip().lower() or None

    if not user_name:
        return jsonify({"error": "user_name is required"}), 400
    if not showtime_id:
        return jsonify({"error": "showtime_id is required"}), 400

    showtime = Showtime.query.get(showtime_id)
    if not showtime:
        return jsonify({"error": "Showtime not found"}), 404

    if showtime.start_time <= datetime.utcnow():
        return jsonify({"error": "This showtime has already started"}), 400

    if showtime.available_seats <= 0:
        wl = WaitingList(user_name=user_name, showtime_id=showtime_id)
        db.session.add(wl)
        db.session.commit()
        return jsonify({"message": "Showtime is full. You have been added to the waiting list."}), 200

    food_price = FOOD_PRICES.get(food, 0)
    screen = showtime.screen_type
    ticket_price = int(screen.price * (1 - screen.discount))
    total_price = ticket_price + food_price

    booking = Booking(
        user_name=user_name,
        showtime_id=showtime_id,
        food=food,
        food_price=food_price,
        total_price=total_price,
    )
    showtime.available_seats -= 1
    db.session.add(booking)
    db.session.commit()

    return jsonify({
        "message": "Booking confirmed",
        "booking": booking.to_dict(),
    }), 201


@booking_bp.route("/bookings", methods=["GET"])
def list_bookings():
    name = request.args.get("name", "").strip()
    if not name:
        return jsonify({"error": "name query parameter is required"}), 400
    bookings = Booking.query.filter_by(user_name=name).order_by(Booking.booked_at.desc()).all()
    return jsonify([b.to_dict() for b in bookings])


@booking_bp.route("/bookings/<int:booking_id>", methods=["DELETE"])
def cancel_booking(booking_id):
    data = request.get_json() or {}
    user_name = (data.get("user_name") or "").strip()

    booking = Booking.query.get(booking_id)
    if not booking:
        return jsonify({"error": "Booking not found"}), 404
    if booking.user_name != user_name:
        return jsonify({"error": "This booking does not belong to you"}), 403
    if booking.status == "cancelled":
        return jsonify({"error": "Booking is already cancelled"}), 400

    showtime = booking.showtime
    if showtime.start_time - datetime.utcnow() < timedelta(minutes=30):
        return jsonify({"error": "Cannot cancel within 30 minutes of showtime"}), 400

    booking.status = "cancelled"
    showtime.available_seats += 1

    # Promote from waiting list if anyone is waiting
    next_waiting = (
        WaitingList.query
        .filter_by(showtime_id=showtime.id)
        .order_by(WaitingList.requested_at)
        .first()
    )
    if next_waiting:
        screen = showtime.screen_type
        ticket_price = int(screen.price * (1 - screen.discount))
        new_booking = Booking(
            user_name=next_waiting.user_name,
            showtime_id=showtime.id,
            food=None,
            food_price=0,
            total_price=ticket_price,
        )
        showtime.available_seats -= 1
        db.session.add(new_booking)
        db.session.delete(next_waiting)

    db.session.commit()
    return jsonify({"message": "Booking cancelled successfully"}), 200
```

- [ ] **Step 2: Commit**
```bash
git add routes/booking.py
git commit -m "feat: rewrite booking routes — POST/GET/DELETE /api/bookings with waitlist promotion"
```

---

### Task 28: Update app.py — final factory wiring

**Files:**
- Modify: `app.py`

- [ ] **Step 1: Write the final `app.py`**
```python
from flask import Flask, send_from_directory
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
    from routes.movies import movies_bp
    from routes.showtimes import showtimes_bp

    app.register_blueprint(user_bp)
    app.register_blueprint(booking_bp)
    app.register_blueprint(movies_bp)
    app.register_blueprint(showtimes_bp)

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def serve_frontend(path):
        if path and os.path.exists(os.path.join(app.static_folder, path)):
            return send_from_directory(app.static_folder, path)
        return send_from_directory(app.static_folder, "index.html")

    with app.app_context():
        import models  # noqa — ensure models are registered before create_all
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
```

- [ ] **Step 2: Start Flask and verify all routes register**
```bash
flask routes
```
Expected: `/api/health`, `/api/movies`, `/api/showtimes`, `/api/bookings`, `/api/users`, `/api/screen-types` all appear.

- [ ] **Step 3: Commit**
```bash
git add app.py
git commit -m "feat: finalize app factory — all blueprints, static serving, and seed CLI"
```

---

### Task 29: Create static directory structure

**Files:**
- Create: `static/index.html` (stub)
- Create: `static/css/style.css` (stub)
- Create: `static/js/api.js` (stub)
- Create: `static/js/app.js` (stub)

- [ ] **Step 1: Create the directories**
```bash
mkdir -p static/css static/js
```

- [ ] **Step 2: Create stub `static/index.html`**
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CineBook</title>
  <link rel="stylesheet" href="/css/style.css" />
</head>
<body>
  <p>Coming soon</p>
  <script src="/js/api.js"></script>
  <script src="/js/app.js"></script>
</body>
</html>
```

- [ ] **Step 3: Create empty stubs**
```bash
touch static/css/style.css static/js/api.js static/js/app.js
```

- [ ] **Step 4: Verify Flask serves the page**
```bash
flask run &
curl -s http://127.0.0.1:5000/ | grep "Coming soon"
kill %1
```

- [ ] **Step 5: Commit**
```bash
git add static/
git commit -m "chore: scaffold static/ directory with stub index.html, css, and js files"
```

---

### Task 30: Build index.html — full page structure

**Files:**
- Modify: `static/index.html`

- [ ] **Step 1: Write the full `static/index.html`**
```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CineBook</title>
  <link rel="stylesheet" href="/css/style.css" />
</head>
<body>
  <header class="site-header">
    <div class="header-inner">
      <span class="logo">🎬 CineBook</span>
      <nav>
        <button class="nav-btn active" data-view="movies">Movies</button>
        <button class="nav-btn" data-view="my-bookings">My Bookings</button>
      </nav>
    </div>
  </header>

  <main>
    <!-- Movies View -->
    <section id="view-movies" class="view active">
      <div class="section-header">
        <h1>Now Showing</h1>
        <p class="subtitle">Click a movie to book tickets</p>
      </div>
      <div id="movies-grid" class="movies-grid">
        <div class="loading-state">Loading movies...</div>
      </div>
    </section>

    <!-- Booking View -->
    <section id="view-booking" class="view">
      <button class="back-btn" id="back-to-movies">← Back to Movies</button>
      <div id="booking-movie-header" class="booking-movie-header"></div>

      <div class="booking-layout">
        <div class="showtimes-panel">
          <h2>Select a Showtime</h2>
          <div id="showtimes-list" class="showtimes-list">
            <div class="loading-state">Loading showtimes...</div>
          </div>
        </div>

        <div class="booking-form-panel">
          <h2>Your Details</h2>
          <form id="booking-form" class="booking-form">
            <div class="form-group">
              <label for="user-name">Your Name</label>
              <input type="text" id="user-name" placeholder="e.g. Alice" required />
            </div>
            <div class="form-group">
              <label>Food &amp; Drinks</label>
              <div class="food-options">
                <label class="food-option">
                  <input type="radio" name="food" value="" checked />
                  <span class="food-card">
                    <span class="food-icon">🚫</span>
                    <span class="food-name">None</span>
                    <span class="food-price">₹0</span>
                  </span>
                </label>
                <label class="food-option">
                  <input type="radio" name="food" value="popcorn" />
                  <span class="food-card">
                    <span class="food-icon">🍿</span>
                    <span class="food-name">Popcorn</span>
                    <span class="food-price">₹100</span>
                  </span>
                </label>
                <label class="food-option">
                  <input type="radio" name="food" value="sandwich" />
                  <span class="food-card">
                    <span class="food-icon">🥪</span>
                    <span class="food-name">Sandwich</span>
                    <span class="food-price">₹100</span>
                  </span>
                </label>
              </div>
            </div>

            <div id="price-preview" class="price-preview hidden">
              <div class="price-row">
                <span>Ticket</span><span id="preview-ticket">₹0</span>
              </div>
              <div class="price-row">
                <span>Food</span><span id="preview-food">₹0</span>
              </div>
              <div class="price-row total">
                <span>Total</span><span id="preview-total">₹0</span>
              </div>
            </div>

            <button type="submit" id="confirm-btn" class="btn-primary" disabled>
              Select a Showtime
            </button>

            <div id="booking-message" class="message hidden"></div>
          </form>
        </div>
      </div>
    </section>

    <!-- My Bookings View -->
    <section id="view-my-bookings" class="view">
      <div class="section-header">
        <h1>My Bookings</h1>
        <p class="subtitle">Enter your name to view and manage your bookings</p>
      </div>
      <div class="lookup-form">
        <input type="text" id="lookup-name" placeholder="Your name" />
        <button class="btn-primary" id="lookup-btn">Find Bookings</button>
      </div>
      <div id="bookings-list" class="bookings-list"></div>
    </section>
  </main>

  <script src="/js/api.js"></script>
  <script src="/js/app.js"></script>
</body>
</html>
```

- [ ] **Step 2: Commit**
```bash
git add static/index.html
git commit -m "feat: build complete index.html with movies, booking, and my-bookings sections"
```

---

### Task 31: Write CSS design system and base styles

**Files:**
- Modify: `static/css/style.css`

- [ ] **Step 1: Write CSS variables and resets**
```css
/* --- Variables ----------------------------------------------------------- */
:root {
  --bg:          #0f0f14;
  --surface:     #1a1a24;
  --surface-alt: #22222f;
  --border:      #2e2e3f;
  --gold:        #d4af37;
  --gold-dim:    #a88a20;
  --text:        #e8e8f0;
  --text-muted:  #888899;
  --green:       #2ecc71;
  --red:         #e74c3c;
  --radius:      10px;
  --transition:  0.2s ease;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: 'Segoe UI', system-ui, sans-serif;
  background: var(--bg);
  color: var(--text);
  min-height: 100vh;
  line-height: 1.6;
}

/* --- Header -------------------------------------------------------------- */
.site-header {
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-inner {
  max-width: 1100px;
  margin: 0 auto;
  padding: 0 1.5rem;
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.logo {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--gold);
  letter-spacing: 0.03em;
}

nav { display: flex; gap: 0.5rem; }

.nav-btn {
  background: none;
  border: 1px solid transparent;
  color: var(--text-muted);
  padding: 0.4rem 1rem;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.9rem;
  transition: var(--transition);
}

.nav-btn:hover { color: var(--text); border-color: var(--border); }
.nav-btn.active { color: var(--gold); border-color: var(--gold); }

/* --- Views --------------------------------------------------------------- */
.view { display: none; max-width: 1100px; margin: 0 auto; padding: 2rem 1.5rem; }
.view.active { display: block; }

.section-header { margin-bottom: 2rem; }
.section-header h1 { font-size: 2rem; font-weight: 700; }
.subtitle { color: var(--text-muted); margin-top: 0.25rem; }

/* --- Movies Grid --------------------------------------------------------- */
.movies-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 1.5rem;
}

.movie-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  overflow: hidden;
  cursor: pointer;
  transition: transform var(--transition), border-color var(--transition);
}

.movie-card:hover {
  transform: translateY(-4px);
  border-color: var(--gold-dim);
}

.movie-poster {
  width: 100%;
  aspect-ratio: 2/3;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 4rem;
  background: var(--surface-alt);
}

.movie-info { padding: 1rem; }
.movie-title { font-weight: 600; font-size: 1rem; margin-bottom: 0.25rem; }
.movie-meta { font-size: 0.8rem; color: var(--text-muted); }
.movie-genre { display: inline-block; margin-top: 0.5rem; padding: 0.2rem 0.6rem; border-radius: 20px; background: var(--surface-alt); color: var(--gold); font-size: 0.75rem; }
```

- [ ] **Step 2: Commit**
```bash
git add static/css/style.css
git commit -m "feat: add CSS variables, reset, header, nav, and movie grid styles"
```

---

### Task 32: Write booking and form styles

**Files:**
- Modify: `static/css/style.css`

- [ ] **Step 1: Append booking-view styles to `style.css`**
```css
/* --- Booking View -------------------------------------------------------- */
.back-btn {
  background: none;
  border: 1px solid var(--border);
  color: var(--text-muted);
  padding: 0.5rem 1rem;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 1.5rem;
  transition: var(--transition);
}
.back-btn:hover { color: var(--text); border-color: var(--text-muted); }

.booking-movie-header { margin-bottom: 2rem; }
.booking-movie-header h2 { font-size: 1.6rem; font-weight: 700; }
.booking-movie-header p { color: var(--text-muted); }

.booking-layout {
  display: grid;
  grid-template-columns: 1fr 360px;
  gap: 2rem;
  align-items: start;
}

@media (max-width: 768px) { .booking-layout { grid-template-columns: 1fr; } }

/* Showtimes */
.showtimes-list { display: flex; flex-direction: column; gap: 0.75rem; }

.showtime-card {
  background: var(--surface);
  border: 2px solid var(--border);
  border-radius: var(--radius);
  padding: 1rem 1.25rem;
  cursor: pointer;
  transition: var(--transition);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.showtime-card:hover { border-color: var(--gold-dim); }
.showtime-card.selected { border-color: var(--gold); background: var(--surface-alt); }
.showtime-card.full { opacity: 0.5; cursor: not-allowed; }

.showtime-time { font-size: 1.1rem; font-weight: 600; }
.showtime-screen { font-size: 0.85rem; color: var(--text-muted); margin-top: 0.2rem; }
.showtime-seats { text-align: right; }
.showtime-seats .count { font-weight: 600; color: var(--green); }
.showtime-seats .count.low { color: var(--gold); }
.showtime-seats .count.full { color: var(--red); }
.showtime-price { color: var(--text-muted); font-size: 0.85rem; margin-top: 0.2rem; }

/* Booking form */
.booking-form-panel {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.5rem;
}
.booking-form-panel h2 { margin-bottom: 1.25rem; font-size: 1.2rem; }

.form-group { margin-bottom: 1.25rem; }
.form-group label { display: block; margin-bottom: 0.5rem; font-size: 0.9rem; color: var(--text-muted); }
.form-group input[type="text"] {
  width: 100%;
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: 6px;
  color: var(--text);
  padding: 0.6rem 0.75rem;
  font-size: 0.95rem;
  outline: none;
  transition: border-color var(--transition);
}
.form-group input[type="text"]:focus { border-color: var(--gold); }

/* Food options */
.food-options { display: flex; gap: 0.75rem; }
.food-option { flex: 1; cursor: pointer; }
.food-option input { display: none; }
.food-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0.75rem 0.5rem;
  border: 2px solid var(--border);
  border-radius: var(--radius);
  transition: var(--transition);
  text-align: center;
}
.food-option input:checked + .food-card { border-color: var(--gold); background: var(--surface-alt); }
.food-icon { font-size: 1.5rem; }
.food-name { font-size: 0.8rem; margin-top: 0.25rem; }
.food-price { font-size: 0.75rem; color: var(--gold); margin-top: 0.1rem; }

/* Price preview */
.price-preview {
  background: var(--surface-alt);
  border-radius: 8px;
  padding: 1rem;
  margin-bottom: 1.25rem;
}
.price-row { display: flex; justify-content: space-between; font-size: 0.9rem; padding: 0.2rem 0; color: var(--text-muted); }
.price-row.total { font-size: 1rem; font-weight: 700; color: var(--text); border-top: 1px solid var(--border); margin-top: 0.5rem; padding-top: 0.5rem; }

/* Buttons */
.btn-primary {
  width: 100%;
  padding: 0.75rem;
  background: var(--gold);
  color: #000;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
  transition: background var(--transition);
}
.btn-primary:hover:not(:disabled) { background: var(--gold-dim); }
.btn-primary:disabled { opacity: 0.4; cursor: not-allowed; }

/* Messages */
.message { padding: 0.75rem; border-radius: 8px; margin-top: 1rem; font-size: 0.9rem; }
.message.success { background: rgba(46,204,113,0.15); color: var(--green); border: 1px solid var(--green); }
.message.error   { background: rgba(231,76,60,0.15);  color: var(--red);   border: 1px solid var(--red); }
.hidden { display: none !important; }
```

- [ ] **Step 2: Commit**
```bash
git add static/css/style.css
git commit -m "feat: add booking view, showtime cards, food selector, and form styles"
```

---

### Task 33: Write My Bookings and utility styles

**Files:**
- Modify: `static/css/style.css`

- [ ] **Step 1: Append remaining styles**
```css
/* --- My Bookings View ---------------------------------------------------- */
.lookup-form {
  display: flex;
  gap: 0.75rem;
  max-width: 480px;
  margin-bottom: 2rem;
}
.lookup-form input {
  flex: 1;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 8px;
  color: var(--text);
  padding: 0.65rem 0.9rem;
  font-size: 0.95rem;
  outline: none;
}
.lookup-form input:focus { border-color: var(--gold); }
.lookup-form .btn-primary { width: auto; padding: 0.65rem 1.5rem; }

.bookings-list { display: flex; flex-direction: column; gap: 1rem; }

.booking-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 1.25rem 1.5rem;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1rem;
}
.booking-card.cancelled { opacity: 0.5; }

.booking-card-info h3 { font-size: 1.05rem; margin-bottom: 0.3rem; }
.booking-card-info .meta { font-size: 0.85rem; color: var(--text-muted); line-height: 1.8; }

.booking-card-right { text-align: right; flex-shrink: 0; }
.booking-price { font-size: 1.1rem; font-weight: 700; color: var(--gold); }
.booking-status { display: inline-block; margin-top: 0.4rem; padding: 0.2rem 0.6rem; border-radius: 20px; font-size: 0.75rem; }
.booking-status.active { background: rgba(46,204,113,0.15); color: var(--green); }
.booking-status.cancelled { background: rgba(231,76,60,0.15); color: var(--red); }
.booking-status.waitlisted { background: rgba(212,175,55,0.15); color: var(--gold); }

.cancel-btn {
  margin-top: 0.75rem;
  background: none;
  border: 1px solid var(--red);
  color: var(--red);
  padding: 0.35rem 0.9rem;
  border-radius: 6px;
  cursor: pointer;
  font-size: 0.8rem;
  transition: var(--transition);
}
.cancel-btn:hover { background: rgba(231,76,60,0.15); }

/* --- Utilities ----------------------------------------------------------- */
.loading-state { color: var(--text-muted); padding: 2rem 0; text-align: center; }
.empty-state { color: var(--text-muted); text-align: center; padding: 3rem 0; font-size: 1rem; }
```

- [ ] **Step 2: Commit**
```bash
git add static/css/style.css
git commit -m "feat: add My Bookings view styles and booking card component"
```

---

### Task 34: Write api.js — fetch wrapper

**Files:**
- Modify: `static/js/api.js`

- [ ] **Step 1: Write `static/js/api.js`**
```javascript
const API_BASE = "/api";

async function apiFetch(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
  return data;
}

const api = {
  getMovies:           ()           => apiFetch("/movies"),
  getMovieShowtimes:   (id)         => apiFetch(`/movies/${id}/showtimes`),
  createUser:          (name)       => apiFetch("/users", { method: "POST", body: JSON.stringify({ name }) }),
  getUser:             (name)       => apiFetch(`/users/${encodeURIComponent(name)}`),
  createBooking:       (body)       => apiFetch("/bookings", { method: "POST", body: JSON.stringify(body) }),
  getBookings:         (name)       => apiFetch(`/bookings?name=${encodeURIComponent(name)}`),
  cancelBooking:       (id, name)   => apiFetch(`/bookings/${id}`, { method: "DELETE", body: JSON.stringify({ user_name: name }) }),
  getScreenTypes:      ()           => apiFetch("/screen-types"),
};
```

- [ ] **Step 2: Commit**
```bash
git add static/js/api.js
git commit -m "feat: add api.js fetch wrapper for all backend endpoints"
```

---

### Task 35: Write app.js — view switching and movies list

**Files:**
- Modify: `static/js/app.js`

- [ ] **Step 1: Write the view-switching and movies rendering logic**
```javascript
// ── State ─────────────────────────────────────────────────────────────────
const state = {
  movies: [],
  selectedMovie: null,
  selectedShowtime: null,
};

// ── View switching ─────────────────────────────────────────────────────────
function showView(viewId) {
  document.querySelectorAll(".view").forEach(v => v.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));

  document.getElementById(`view-${viewId}`).classList.add("active");
  const navBtn = document.querySelector(`.nav-btn[data-view="${viewId}"]`);
  if (navBtn) navBtn.classList.add("active");
}

document.querySelectorAll(".nav-btn").forEach(btn => {
  btn.addEventListener("click", () => showView(btn.dataset.view));
});

// ── Genre emoji map ────────────────────────────────────────────────────────
const GENRE_EMOJI = {
  "Sci-Fi":  "🚀",
  "Action":  "💥",
  "Thriller":"🔍",
  "Drama":   "🎭",
  "Comedy":  "😂",
  "Horror":  "👻",
  "Romance": "❤️",
};

// ── Movies view ────────────────────────────────────────────────────────────
async function loadMovies() {
  const grid = document.getElementById("movies-grid");
  try {
    state.movies = await api.getMovies();
    if (!state.movies.length) {
      grid.innerHTML = '<p class="empty-state">No movies available. Run <code>flask seed</code> to add some.</p>';
      return;
    }
    grid.innerHTML = state.movies.map(movie => `
      <div class="movie-card" data-id="${movie.id}">
        <div class="movie-poster">${GENRE_EMOJI[movie.genre] || "🎬"}</div>
        <div class="movie-info">
          <div class="movie-title">${movie.title}</div>
          <div class="movie-meta">${movie.duration_mins} min</div>
          <div class="movie-genre">${movie.genre || "General"}</div>
        </div>
      </div>
    `).join("");

    grid.querySelectorAll(".movie-card").forEach(card => {
      card.addEventListener("click", () => openBookingView(Number(card.dataset.id)));
    });
  } catch (err) {
    grid.innerHTML = `<p class="empty-state">Failed to load movies: ${err.message}</p>`;
  }
}
```

- [ ] **Step 2: Commit**
```bash
git add static/js/app.js
git commit -m "feat: add view switching and movies grid rendering in app.js"
```

---

### Task 36: Write app.js — booking view and showtime selection

**Files:**
- Modify: `static/js/app.js`

- [ ] **Step 1: Append to `static/js/app.js`**
```javascript
// ── Booking view ──────────────────────────────────────────────────────────
function formatDate(isoString) {
  const d = new Date(isoString);
  return d.toLocaleDateString("en-IN", { weekday: "short", month: "short", day: "numeric" })
    + " · " + d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
}

async function openBookingView(movieId) {
  state.selectedShowtime = null;
  state.selectedMovie = state.movies.find(m => m.id === movieId) || null;

  showView("booking");
  updateConfirmButton();

  const header = document.getElementById("booking-movie-header");
  const movie = state.selectedMovie;
  header.innerHTML = `
    <h2>${movie ? movie.title : ""}</h2>
    <p>${movie ? `${movie.genre} · ${movie.duration_mins} min` : ""}</p>
  `;

  const list = document.getElementById("showtimes-list");
  list.innerHTML = '<div class="loading-state">Loading showtimes...</div>';

  try {
    const data = await api.getMovieShowtimes(movieId);
    if (!data.showtimes || !data.showtimes.length) {
      list.innerHTML = '<p class="empty-state">No upcoming showtimes for this movie.</p>';
      return;
    }
    list.innerHTML = data.showtimes.map(st => {
      const isFull = st.available_seats === 0;
      const isLow = st.available_seats > 0 && st.available_seats <= 5;
      const seatsClass = isFull ? "full" : isLow ? "low" : "";
      const seatsText = isFull ? "Sold Out" : `${st.available_seats} seats`;
      return `
        <div class="showtime-card ${isFull ? "full" : ""}" data-id="${st.id}"
             data-price="${st.screen.discounted_price}" ${isFull ? 'aria-disabled="true"' : ''}>
          <div>
            <div class="showtime-time">${formatDate(st.start_time)}</div>
            <div class="showtime-screen">${st.screen.name} · ₹${st.screen.discounted_price}</div>
          </div>
          <div class="showtime-seats">
            <div class="count ${seatsClass}">${seatsText}</div>
          </div>
        </div>
      `;
    }).join("");

    list.querySelectorAll(".showtime-card:not(.full)").forEach(card => {
      card.addEventListener("click", () => selectShowtime(card));
    });
  } catch (err) {
    list.innerHTML = `<p class="empty-state">Failed to load showtimes: ${err.message}</p>`;
  }
}

function selectShowtime(card) {
  document.querySelectorAll(".showtime-card").forEach(c => c.classList.remove("selected"));
  card.classList.add("selected");
  state.selectedShowtime = {
    id: Number(card.dataset.id),
    price: Number(card.dataset.price),
  };
  updatePricePreview();
  updateConfirmButton();
}

document.getElementById("back-to-movies").addEventListener("click", () => showView("movies"));
```

- [ ] **Step 2: Commit**
```bash
git add static/js/app.js
git commit -m "feat: add booking view — showtime loading and selection logic"
```

---

### Task 37: Write app.js — price preview and confirm booking

**Files:**
- Modify: `static/js/app.js`

- [ ] **Step 1: Append to `static/js/app.js`**
```javascript
// ── Price preview ─────────────────────────────────────────────────────────
const FOOD_PRICES = { popcorn: 100, sandwich: 100 };

function getFoodPrice() {
  const selected = document.querySelector('input[name="food"]:checked');
  return selected ? (FOOD_PRICES[selected.value] || 0) : 0;
}

function updatePricePreview() {
  const preview = document.getElementById("price-preview");
  if (!state.selectedShowtime) { preview.classList.add("hidden"); return; }

  const ticketPrice = state.selectedShowtime.price;
  const foodPrice = getFoodPrice();
  const total = ticketPrice + foodPrice;

  document.getElementById("preview-ticket").textContent = `₹${ticketPrice}`;
  document.getElementById("preview-food").textContent = `₹${foodPrice}`;
  document.getElementById("preview-total").textContent = `₹${total}`;
  preview.classList.remove("hidden");
}

document.querySelectorAll('input[name="food"]').forEach(radio => {
  radio.addEventListener("change", updatePricePreview);
});

function updateConfirmButton() {
  const btn = document.getElementById("confirm-btn");
  if (!state.selectedShowtime) {
    btn.textContent = "Select a Showtime";
    btn.disabled = true;
  } else {
    btn.textContent = "Confirm Booking";
    btn.disabled = false;
  }
}

// ── Submit booking ────────────────────────────────────────────────────────
function showBookingMessage(text, type) {
  const el = document.getElementById("booking-message");
  el.textContent = text;
  el.className = `message ${type}`;
  el.classList.remove("hidden");
}

document.getElementById("booking-form").addEventListener("submit", async e => {
  e.preventDefault();
  const btn = document.getElementById("confirm-btn");
  const name = document.getElementById("user-name").value.trim();
  const food = document.querySelector('input[name="food"]:checked')?.value || null;

  if (!name) { showBookingMessage("Please enter your name.", "error"); return; }
  if (!state.selectedShowtime) { showBookingMessage("Please select a showtime.", "error"); return; }

  btn.disabled = true;
  btn.textContent = "Booking...";

  try {
    // Ensure user exists
    try { await api.createUser(name); } catch (err) { if (!err.message.includes("already exists")) throw err; }

    const result = await api.createBooking({
      user_name: name,
      showtime_id: state.selectedShowtime.id,
      food: food || undefined,
    });

    if (result.booking) {
      showBookingMessage(
        `✓ Booking confirmed! Total: ₹${result.booking.total_price}. Check "My Bookings" to view it.`,
        "success"
      );
    } else {
      showBookingMessage(result.message || "Added to waiting list.", "success");
    }
    state.selectedShowtime = null;
    document.querySelectorAll(".showtime-card").forEach(c => c.classList.remove("selected"));
    updateConfirmButton();
    updatePricePreview();
  } catch (err) {
    showBookingMessage(err.message, "error");
  } finally {
    btn.disabled = false;
    updateConfirmButton();
  }
});
```

- [ ] **Step 2: Commit**
```bash
git add static/js/app.js
git commit -m "feat: add price preview and confirm-booking flow in app.js"
```

---

### Task 38: Write app.js — My Bookings view

**Files:**
- Modify: `static/js/app.js`

- [ ] **Step 1: Append to `static/js/app.js`**
```javascript
// ── My Bookings view ──────────────────────────────────────────────────────
async function loadUserBookings(name) {
  const list = document.getElementById("bookings-list");
  list.innerHTML = '<div class="loading-state">Looking up bookings...</div>';

  try {
    const bookings = await api.getBookings(name);
    if (!bookings.length) {
      list.innerHTML = `<p class="empty-state">No bookings found for "${name}".</p>`;
      return;
    }
    list.innerHTML = bookings.map(b => `
      <div class="booking-card ${b.status}" data-id="${b.id}">
        <div class="booking-card-info">
          <h3>${b.movie || "Unknown Movie"}</h3>
          <div class="meta">
            ${b.screen || ""} · ${b.start_time ? formatDate(b.start_time) : ""}
            ${b.food ? `<br>Food: ${b.food}` : ""}
          </div>
        </div>
        <div class="booking-card-right">
          <div class="booking-price">₹${b.total_price}</div>
          <span class="booking-status ${b.status}">${b.status}</span>
          ${b.status === "active"
            ? `<br><button class="cancel-btn" data-id="${b.id}">Cancel</button>`
            : ""}
        </div>
      </div>
    `).join("");

    list.querySelectorAll(".cancel-btn").forEach(btn => {
      btn.addEventListener("click", () => cancelBooking(Number(btn.dataset.id), name, list));
    });
  } catch (err) {
    list.innerHTML = `<p class="empty-state">${err.message}</p>`;
  }
}

async function cancelBooking(bookingId, name, list) {
  if (!confirm("Cancel this booking?")) return;
  try {
    await api.cancelBooking(bookingId, name);
    loadUserBookings(name);
  } catch (err) {
    alert(`Could not cancel: ${err.message}`);
  }
}

document.getElementById("lookup-btn").addEventListener("click", () => {
  const name = document.getElementById("lookup-name").value.trim();
  if (name) loadUserBookings(name);
});

document.getElementById("lookup-name").addEventListener("keydown", e => {
  if (e.key === "Enter") document.getElementById("lookup-btn").click();
});

// ── Init ──────────────────────────────────────────────────────────────────
loadMovies();
```

- [ ] **Step 2: Commit**
```bash
git add static/js/app.js
git commit -m "feat: add My Bookings view — lookup, booking cards, and cancel action"
```

---

### Task 39: End-to-end smoke test

**Files:** None (verification only)

- [ ] **Step 1: Start the server**
```bash
flask run
```

- [ ] **Step 2: Seed data**
```bash
flask seed
```

- [ ] **Step 3: Run smoke test against the API**
```bash
# Health
curl -s http://127.0.0.1:5000/api/health

# Movies
curl -s http://127.0.0.1:5000/api/movies | python3 -m json.tool | head -30

# Showtimes for movie 1
curl -s http://127.0.0.1:5000/api/movies/1/showtimes | python3 -m json.tool | head -30

# Create user
curl -s -X POST http://127.0.0.1:5000/api/users \
  -H "Content-Type: application/json" \
  -d '{"name":"Alice"}' | python3 -m json.tool

# Book showtime 1
curl -s -X POST http://127.0.0.1:5000/api/bookings \
  -H "Content-Type: application/json" \
  -d '{"user_name":"Alice","showtime_id":1,"food":"popcorn"}' | python3 -m json.tool

# Get Alice's bookings
curl -s http://127.0.0.1:5000/api/bookings?name=Alice | python3 -m json.tool
```

Expected: all responses return `200`/`201` with valid JSON, booking shows correct total price.

- [ ] **Step 4: Open browser**

Navigate to `http://127.0.0.1:5000` and verify:
- Movies grid shows 5 movie cards
- Clicking a card shows showtimes
- Booking form allows name + food selection and shows price breakdown
- Confirm books successfully
- My Bookings tab shows the booking just made

- [ ] **Step 5: Commit** (no code change — skip if nothing changed)

---

### Task 40: Write README.md

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write `README.md`**
```markdown
# CineBook — Movie Booking System

A full-stack teaching project demonstrating the layers of web development:
database models, a REST API, and a browser-based UI. Built with Flask and
vanilla JavaScript — no framework required on the frontend.

## What you'll learn

- **Database layer** — SQLAlchemy models, relationships, and migrations
- **API layer** — Flask blueprints, REST conventions, JSON responses
- **Frontend layer** — Fetch API, DOM manipulation, CSS Grid, event handling
- **Full-stack flow** — how a browser action travels through JS → HTTP → Flask → SQLite and back

## Tech stack

| Layer      | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3, Flask 3, Flask-SQLAlchemy |
| Database   | SQLite (dev) · PostgreSQL (prod)    |
| Migrations | Flask-Migrate (Alembic)             |
| Frontend   | Vanilla HTML5 · CSS3 · ES6 JS      |

## Quick start

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd movie_booking

# 2. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment variables
cp .env.example .env            # SQLite is the default — no extra setup needed

# 5. Start the server
flask run

# 6. Seed sample movies and showtimes
flask seed
```

Open http://localhost:5000 in your browser.

## Project structure

```
movie_booking/
├── app.py          Application factory
├── config.py       Environment-based configuration
├── db.py           SQLAlchemy instance
├── models.py       Database models
├── seed.py         Sample data
├── routes/
│   ├── user.py     User endpoints
│   ├── movies.py   Movie endpoints
│   ├── showtimes.py Showtime endpoints
│   └── booking.py  Booking endpoints
└── static/
    ├── index.html  Single-page frontend
    ├── css/style.css
    └── js/
        ├── api.js  API client
        └── app.js  UI logic
```

## API reference

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Liveness check |
| GET | `/api/movies` | List all movies |
| GET | `/api/movies/<id>/showtimes` | Showtimes for a movie |
| GET | `/api/showtimes` | All upcoming showtimes |
| GET | `/api/screen-types` | Screen types and pricing |
| POST | `/api/users` | Create a user `{name}` |
| GET | `/api/users/<name>` | User profile + bookings |
| POST | `/api/bookings` | Book a ticket `{user_name, showtime_id, food?}` |
| GET | `/api/bookings?name=X` | All bookings for a user |
| DELETE | `/api/bookings/<id>` | Cancel a booking `{user_name}` |

## Using PostgreSQL

Edit `.env`:
```
DATABASE_URL=postgresql://username:password@localhost/movie_booking
FLASK_ENV=production
```

Then run migrations instead of `db.create_all()`:
```bash
flask db init
flask db migrate -m "initial schema"
flask db upgrade
flask seed
```

## Food options

| Item | Price |
|------|-------|
| Popcorn | ₹100 |
| Sandwich | ₹100 |

## Screen types

| Screen | Full Price | Discount | Capacity |
|--------|-----------|----------|----------|
| Gold | ₹400 | 10% → ₹360 | 50 seats |
| IMAX | ₹300 | 5% → ₹285 | 100 seats |
| General | ₹200 | 0% → ₹200 | 150 seats |

## Cancellation policy

Bookings can be cancelled up to 30 minutes before the showtime. When a
booking is cancelled, the first person on the waiting list is automatically
promoted to a confirmed booking.
```

- [ ] **Step 2: Commit**
```bash
git add README.md
git commit -m "docs: add comprehensive README with setup guide, API reference, and project structure"
```

---

### Task 41: Final cleanup and polish

**Files:**
- Modify: `routes/booking.py` (remove dead legacy code)
- Modify: `routes/user.py` (remove unused imports)

- [ ] **Step 1: Remove legacy `add_user` and `add_details` routes from `routes/user.py`**

The old `/add_user` and `/add_details` endpoints are replaced by `/api/users`. Verify `routes/user.py` only contains `create_user` and `get_user`.

- [ ] **Step 2: Remove any leftover `print()` debug statements**
```bash
grep -rn "print(" --include="*.py" routes/
```
Remove any found.

- [ ] **Step 3: Verify the app still starts cleanly**
```bash
flask run &
curl -s http://127.0.0.1:5000/api/health
kill %1
```

- [ ] **Step 4: Commit**
```bash
git add routes/user.py routes/booking.py
git commit -m "chore: remove legacy routes and debug print statements"
```

---

### Task 42: Push to GitHub

**Files:** None

- [ ] **Step 1: Verify remote is configured**
```bash
git remote -v
```

- [ ] **Step 2: Push**
```bash
git push origin main
```

- [ ] **Step 3: Confirm on GitHub that ~50 commits are visible and README renders correctly**
