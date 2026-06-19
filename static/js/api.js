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
  getMovies:         ()           => apiFetch("/movies"),
  getMovieShowtimes: (id)         => apiFetch(`/movies/${id}/showtimes`),
  createUser:        (name)       => apiFetch("/users", { method: "POST", body: JSON.stringify({ name }) }),
  createBooking:     (body)       => apiFetch("/bookings", { method: "POST", body: JSON.stringify(body) }),
  getBookings:       (name)       => apiFetch(`/bookings?name=${encodeURIComponent(name)}`),
  cancelBooking:     (id, name)   => apiFetch(`/bookings/${id}`, { method: "DELETE", body: JSON.stringify({ user_name: name }) }),
  getScreenTypes:    ()           => apiFetch("/screen-types"),
};
