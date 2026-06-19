// ── State ──────────────────────────────────────────────────────────────────
const state = {
  movies: [],
  selectedMovie: null,
  selectedShowtime: null,
};

// ── View Switching ─────────────────────────────────────────────────────────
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

// ── Genre Emoji ────────────────────────────────────────────────────────────
const GENRE_EMOJI = {
  "Sci-Fi": "🚀", "Action": "💥", "Thriller": "🔍",
  "Drama": "🎭", "Comedy": "😂", "Horror": "👻", "Romance": "❤️",
};

// ── Date Formatting ────────────────────────────────────────────────────────
function formatDate(isoString) {
  const d = new Date(isoString + "Z");
  return d.toLocaleDateString("en-IN", { weekday: "short", month: "short", day: "numeric" })
    + " · " + d.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
}

// ── Movies View ────────────────────────────────────────────────────────────
async function loadMovies() {
  const grid = document.getElementById("movies-grid");
  try {
    state.movies = await api.getMovies();
    if (!state.movies.length) {
      grid.innerHTML = '<p class="empty-state">No movies yet. Run <code>flask seed</code> to add some.</p>';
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

// ── Booking View ───────────────────────────────────────────────────────────
async function openBookingView(movieId) {
  state.selectedShowtime = null;
  state.selectedMovie = state.movies.find(m => m.id === movieId) || null;
  document.getElementById("booking-message").classList.add("hidden");
  updateConfirmButton();
  showView("booking");

  const movie = state.selectedMovie;
  document.getElementById("booking-movie-header").innerHTML = movie
    ? `<h2>${movie.title}</h2><p>${movie.genre} · ${movie.duration_mins} min</p>`
    : "";

  const list = document.getElementById("showtimes-list");
  list.innerHTML = '<div class="loading-state">Loading showtimes…</div>';

  try {
    const data = await api.getMovieShowtimes(movieId);
    if (!data.showtimes || !data.showtimes.length) {
      list.innerHTML = '<p class="empty-state">No upcoming showtimes for this movie.</p>';
      return;
    }
    list.innerHTML = data.showtimes.map(st => {
      const isFull = st.available_seats === 0;
      const isLow  = st.available_seats > 0 && st.available_seats <= 5;
      const seatsClass = isFull ? "full" : isLow ? "low" : "";
      const seatsText  = isFull ? "Sold Out" : `${st.available_seats} seats left`;
      return `
        <div class="showtime-card ${isFull ? "full" : ""}"
             data-id="${st.id}" data-price="${st.screen.discounted_price}"
             ${isFull ? 'aria-disabled="true"' : ""}>
          <div>
            <div class="showtime-time">${formatDate(st.start_time)}</div>
            <div class="showtime-screen">${st.screen.name} · ₹${st.screen.discounted_price}</div>
          </div>
          <div class="showtime-seats">
            <div class="count ${seatsClass}">${seatsText}</div>
          </div>
        </div>`;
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
  state.selectedShowtime = { id: Number(card.dataset.id), price: Number(card.dataset.price) };
  updatePricePreview();
  updateConfirmButton();
}

document.getElementById("back-to-movies").addEventListener("click", () => showView("movies"));

// ── Price Preview ──────────────────────────────────────────────────────────
const FOOD_PRICES = { popcorn: 100, sandwich: 100 };

function getFoodPrice() {
  const sel = document.querySelector('input[name="food"]:checked');
  return sel ? (FOOD_PRICES[sel.value] || 0) : 0;
}

function updatePricePreview() {
  const preview = document.getElementById("price-preview");
  if (!state.selectedShowtime) { preview.classList.add("hidden"); return; }
  const ticket = state.selectedShowtime.price;
  const food   = getFoodPrice();
  document.getElementById("preview-ticket").textContent = `₹${ticket}`;
  document.getElementById("preview-food").textContent   = `₹${food}`;
  document.getElementById("preview-total").textContent  = `₹${ticket + food}`;
  preview.classList.remove("hidden");
}

document.querySelectorAll('input[name="food"]').forEach(r =>
  r.addEventListener("change", updatePricePreview)
);

function updateConfirmButton() {
  const btn = document.getElementById("confirm-btn");
  btn.disabled  = !state.selectedShowtime;
  btn.textContent = state.selectedShowtime ? "Confirm Booking" : "Select a Showtime";
}

// ── Submit Booking ─────────────────────────────────────────────────────────
function showBookingMessage(text, type) {
  const el = document.getElementById("booking-message");
  el.textContent = text;
  el.className = `message ${type}`;
  el.classList.remove("hidden");
}

document.getElementById("booking-form").addEventListener("submit", async e => {
  e.preventDefault();
  const btn  = document.getElementById("confirm-btn");
  const name = document.getElementById("user-name").value.trim();
  const food = document.querySelector('input[name="food"]:checked')?.value || null;

  if (!name) { showBookingMessage("Please enter your name.", "error"); return; }
  if (!state.selectedShowtime) { showBookingMessage("Please select a showtime.", "error"); return; }

  btn.disabled = true;
  btn.textContent = "Booking…";

  try {
    try { await api.createUser(name); } catch (err) {
      if (!err.message.includes("already exists")) throw err;
    }

    const result = await api.createBooking({
      user_name:   name,
      showtime_id: state.selectedShowtime.id,
      food:        food || undefined,
    });

    if (result.booking) {
      showBookingMessage(
        `✓ Confirmed! Total: ₹${result.booking.total_price}. Check "My Bookings" to manage it.`,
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
    updateConfirmButton();
  }
});

// ── My Bookings View ───────────────────────────────────────────────────────
async function loadUserBookings(name) {
  const list = document.getElementById("bookings-list");
  list.innerHTML = '<div class="loading-state">Looking up bookings…</div>';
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
      btn.addEventListener("click", () => handleCancel(Number(btn.dataset.id), name));
    });
  } catch (err) {
    list.innerHTML = `<p class="empty-state">${err.message}</p>`;
  }
}

async function handleCancel(bookingId, name) {
  if (!confirm("Are you sure you want to cancel this booking?")) return;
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

// ── Init ───────────────────────────────────────────────────────────────────
loadMovies();
