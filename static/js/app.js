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
