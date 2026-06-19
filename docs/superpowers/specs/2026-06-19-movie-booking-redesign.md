# Movie Booking System – Redesign Spec

## Goal

Modernize an existing Flask movie-booking teaching project: fix all bugs, expand the data model to include Movies and Showtimes, and add a vanilla HTML/CSS/JS frontend served by Flask so students can run everything with a single `flask run`.

## Stack

- **Backend:** Python 3, Flask, Flask-SQLAlchemy, Flask-Migrate, Flask-CORS
- **Database:** SQLite (default local dev), PostgreSQL (via `DATABASE_URL` env var)
- **Frontend:** Vanilla HTML5 + CSS3 + ES6 JS, served as Flask static files — no build step
- **Auth:** None (name-based identity only)

---

## Bugs to Fix First

1. `cancel_ticket()` references `seats_booked[screen]` and `waiting_list[screen]` — undefined variables that crash at runtime
2. `add_details()` sets `user.date` — no such column on the User model
3. `book_ticket()` stores `datetime.now()` as `movie_time` instead of the user's actual requested time
4. `initialize_screen_types()` is called on every booking request instead of once at startup
5. Mixed `datetime.utcnow()` / `datetime.now()` across the codebase — standardise on `datetime.utcnow()`

---

## Data Model

```
User         (id, name[unique], created_at)
Movie        (id, title, description, genre, duration_mins)
ScreenType   (id, name[unique], price, capacity, discount)
Showtime     (id, movie_id→Movie, screen_id→ScreenType, start_time, available_seats)
Booking      (id, user_name, showtime_id→Showtime, food, food_price, total_price, status, booked_at)
WaitingList  (id, user_name, showtime_id→Showtime, requested_at)
```

Key design decisions:
- Booking state (`screen`, `food`, `date`) moves **off** the User record so one user can hold multiple bookings
- `Booking.user_name` is a plain string (no FK) — fits the no-auth model, avoids the two-step user-create-then-book flow
- `Showtime.available_seats` tracks per-showing seat availability (not a global pool)
- `ScreenType.discount` stored on the model so it can evolve without code changes

---

## API Surface

```
GET  /api/health                     liveness probe
GET  /api/movies                     list all movies
GET  /api/movies/<id>                movie detail
GET  /api/movies/<id>/showtimes      showtimes for one movie
GET  /api/showtimes                  all upcoming showtimes
GET  /api/showtimes/<id>             single showtime
GET  /api/screen-types               all screen types + pricing

POST /api/users                      { name } → create user
GET  /api/users/<name>               user + their active bookings

POST /api/bookings                   { user_name, showtime_id, food? } → book
GET  /api/bookings?name=X            all bookings for a name
DELETE /api/bookings/<id>            cancel (allowed if >30 min before start_time)
```

Food options: `"popcorn"` (₹100), `"sandwich"` (₹100), omit for none.
Total price = screen_price × (1 - discount) + food_price.

---

## Frontend

Single `static/index.html` page. JS swaps between three views by toggling `.active` on section elements:

1. **Movies view** (default) — grid of movie cards; clicking a card opens the Booking view for that movie
2. **Booking view** — showtime list for selected movie, food picker, name input, price preview, Confirm button
3. **My Bookings view** — name input, fetch button, list of booking cards with Cancel button

Design: dark cinema theme (`#0f0f14` background, `#d4af37` gold accents), card-based layout, CSS grid for movies, smooth CSS transitions between views. No external CSS frameworks.

---

## Project Structure

```
movie_booking/
├── app.py                    factory: config, blueprints, static serving
├── config.py                 Dev/Prod config classes
├── db.py                     SQLAlchemy instance
├── models.py                 all models in one file
├── seed.py                   seed movies, screen types, showtimes
├── routes/
│   ├── __init__.py
│   ├── user.py
│   ├── movies.py
│   ├── showtimes.py
│   └── booking.py
├── static/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── api.js            fetch wrapper + base URL
│       └── app.js            view logic
├── .env                      DATABASE_URL (gitignored)
├── .env.example
├── requirements.txt
├── .gitignore
└── README.md
```

---

## Seed Data

**Screen types:** Gold (₹400, 10% discount, 50 seats), IMAX (₹300, 5% discount, 100 seats), General (₹200, 0% discount, 150 seats)

**Movies (5):** Interstellar, The Dark Knight, Inception, Parasite, Everything Everywhere All at Once — each with genre and duration.

**Showtimes:** 3 per movie across 3 screen types, spread across the next 7 days at 10:00, 14:00, and 19:00.

---

## Commit Target

~50 commits following this progression:
- Bug fixes (5)
- Config + setup (5)
- Model refactor (8)
- New routes (12)
- Seed data (2)
- Frontend HTML + CSS (8)
- Frontend JS (8)
- README + polish (2)
