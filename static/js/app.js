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
