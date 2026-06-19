# CineBook — Movie Booking System

A full-stack teaching project demonstrating the layers of web development: database models, a REST API, and a browser-based UI. Built with Flask and vanilla JavaScript — no framework, no build step, just `flask run`.

## What you'll learn

| Layer | What you'll see |
|---|---|
| **Database** | SQLAlchemy models, foreign keys, relationships, indexes |
| **API** | Flask blueprints, REST conventions, JSON request/response |
| **Frontend** | Fetch API, DOM manipulation, CSS Grid, event handling |
| **Full-stack flow** | How a browser action travels JS → HTTP → Flask → SQLite and back |

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3, Flask 3, Flask-SQLAlchemy |
| Database | SQLite (dev) · PostgreSQL (prod) |
| Migrations | Flask-Migrate (Alembic) |
| Frontend | Vanilla HTML5 · CSS3 · ES6 JS |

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

Open **http://localhost:5000** in your browser.

## Project structure

```
movie_booking/
├── app.py              Application factory — registers blueprints, serves static files
├── config.py           Dev/Prod config classes driven by FLASK_ENV
├── db.py               SQLAlchemy instance
├── models.py           All database models with relationships
├── seed.py             Sample data (5 movies, 3 screen types, 15 showtimes)
├── routes/
│   ├── user.py         POST /api/users, GET /api/users/<name>
│   ├── movies.py       GET /api/movies, /api/movies/<id>/showtimes
│   ├── showtimes.py    GET /api/showtimes, /api/showtimes/<id>
│   └── booking.py      POST/GET/DELETE /api/bookings, GET /api/screen-types
└── static/
    ├── index.html      Single-page frontend shell
    ├── css/style.css   Dark cinema theme — CSS Grid, custom properties
    └── js/
        ├── api.js      Thin fetch wrapper for every API endpoint
        └── app.js      View rendering, events, and state management
```

## Data model

```
User         (id, name, created_at)
Movie        (id, title, description, genre, duration_mins)
ScreenType   (id, name, price, capacity, discount)
Showtime     (id, movie_id → Movie, screen_id → ScreenType, start_time, available_seats)
Booking      (id, user_name, showtime_id → Showtime, food, food_price, total_price, status, booked_at)
WaitingList  (id, user_name, showtime_id → Showtime, requested_at)
```

## API reference

| Method | Path | Body / Query | Description |
|---|---|---|---|
| `GET` | `/api/health` | — | Liveness check |
| `GET` | `/api/movies` | — | List all movies |
| `GET` | `/api/movies/<id>` | — | Single movie detail |
| `GET` | `/api/movies/<id>/showtimes` | — | Upcoming showtimes for a movie |
| `GET` | `/api/showtimes` | — | All upcoming showtimes |
| `GET` | `/api/showtimes/<id>` | — | Single showtime detail |
| `GET` | `/api/screen-types` | — | Screen types with pricing |
| `POST` | `/api/users` | `{name}` | Create a user |
| `GET` | `/api/users/<name>` | — | User profile + active bookings |
| `POST` | `/api/bookings` | `{user_name, showtime_id, food?}` | Book a ticket |
| `GET` | `/api/bookings` | `?name=X` | All bookings for a user |
| `DELETE` | `/api/bookings/<id>` | `{user_name}` | Cancel a booking |

### Example: book a ticket

```bash
# Create user
curl -X POST http://localhost:5000/api/users \
  -H "Content-Type: application/json" \
  -d '{"name": "Alice"}'

# Book showtime 1 with popcorn
curl -X POST http://localhost:5000/api/bookings \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Alice", "showtime_id": 1, "food": "popcorn"}'

# View Alice's bookings
curl "http://localhost:5000/api/bookings?name=Alice"

# Cancel booking 1
curl -X DELETE http://localhost:5000/api/bookings/1 \
  -H "Content-Type: application/json" \
  -d '{"user_name": "Alice"}'
```

## Screen types and pricing

| Screen | Base price | Discount | Final price | Capacity |
|---|---|---|---|---|
| Gold | ₹400 | 10% | ₹360 | 50 seats |
| IMAX | ₹300 | 5% | ₹285 | 100 seats |
| General | ₹200 | 0% | ₹200 | 150 seats |

## Food options

| Item | Price |
|---|---|
| Popcorn 🍿 | ₹100 |
| Sandwich 🥪 | ₹100 |

**Total price** = discounted ticket price + food price

## Business rules

- **Cancellation window:** Bookings can only be cancelled more than 30 minutes before the showtime
- **Waitlist:** When a showtime is full, new bookings go on a waiting list. When someone cancels, the first person on the list is automatically promoted to a confirmed booking
- **Seat tracking:** `Showtime.available_seats` is decremented on booking and restored on cancellation

## Using PostgreSQL

Edit `.env`:

```
DATABASE_URL=postgresql://username:password@localhost/movie_booking
FLASK_ENV=production
```

Then run migrations instead of relying on `db.create_all()`:

```bash
flask db init
flask db migrate -m "initial schema"
flask db upgrade
flask seed
```

## Environment variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///movie_booking.db` | Database connection string |
| `FLASK_ENV` | `development` | `development` or `production` |
| `SECRET_KEY` | `dev-secret-change-in-prod` | Flask session secret |
