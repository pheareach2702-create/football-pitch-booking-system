const $ = id => document.getElementById(id);
let selectedPitch = null;
let pitches = [];
async function api(url, options = {}) {
  const response = await fetch(url, { credentials: "same-origin", headers: { "Content-Type": "application/json", ...(options.headers || {}) }, ...options });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}
function bookingPayload() {
  return { pitch_id: selectedPitch._id, booking_date: $("booking-date").value, start_time: $("start-time").value, end_time: $("end-time").value };
}
function renderPitches() {
  $("pitch-list").innerHTML = pitches.map(p => `
    <article class="pitch-card"><div class="pitch-visual">⚽</div><div class="pitch-body">
      <h3>${escapeHtml(p.name)}</h3><div class="pitch-meta">${escapeHtml(p.size || "Football pitch")} · ${escapeHtml(p.surface || "Turf")}<br>Open ${p.opening_time || "06:00"} – ${p.closing_time || "23:00"}</div>
      <div class="pitch-bottom"><span class="price">$${Number(p.hourly_rate).toFixed(2)} <small>/ hour</small></span><button class="btn" data-select="${p._id}">Book pitch</button></div>
    </div></article>`).join("");
  document.querySelectorAll("[data-select]").forEach(b => b.addEventListener("click", () => choosePitch(pitches.find(p => p._id === b.dataset.select))));
  $("walkin-pitch").innerHTML = pitches.map(p => `<option value="${p._id}">${escapeHtml(p.name)}</option>`).join("");
}
function escapeHtml(value) { return String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function choosePitch(p) {
  selectedPitch = p;
  $("selected-name").textContent = `Book: ${p.name}`;
  $("booking-panel").hidden = false;
  const today = new Date();
  const localToday = new Date(today.getTime() - today.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  $("booking-date").min = localToday;
  $("booking-date").value = localToday;
  $("start-time").min = p.opening_time || "06:00";
  $("end-time").max = p.closing_time || "23:00";
  loadAvailability();
  $("booking-panel").scrollIntoView({ behavior: "smooth" });
}
async function loadAvailability() {
  if (!selectedPitch) return;
  try {
    const data = await api(`/api/pitches/${selectedPitch._id}/availability?date=${$("booking-date").value}`);
    $("availability").textContent = `${data.bookings.length} active booking(s). Red intervals are occupied; green intervals are available.`;
    const intervals = [];
    for (let hour = Number((data.opening_time || "06:00").slice(0, 2)); hour < Number((data.closing_time || "23:00").slice(0, 2)); hour++) {
      const start = `${String(hour).padStart(2, "0")}:00`, end = `${String(hour + 1).padStart(2, "0")}:00`;
      const busy = data.bookings.some(b => b.start_time < end && b.end_time > start);
      intervals.push(`<span class="slot ${busy ? "busy" : ""}">${start}–${end} ${busy ? "Booked" : "Available"}</span>`);
    }
    $("slot-grid").innerHTML = intervals.join("");
  } catch (e) { $("availability").textContent = e.message; }
}
async function loadMine() {
  try {
    const status = $("status-filter").value;
    const data = await api("/api/bookings/mine" + (status ? "?status=" + encodeURIComponent(status) : ""));
    $("my-bookings-list").innerHTML = data.length ? data.map(b => `<div class="booking-row"><div><b>${escapeHtml(b.pitch_name)}</b><div class="muted">${b.booking_date} · ${b.start_time}–${b.end_time} · $${Number(b.total_price).toFixed(2)}</div></div><div><span class="status ${b.status}">${b.status}</span>${["pending", "confirmed"].includes(b.status) ? ` <button class="btn btn-secondary" data-cancel="${b._id}">Cancel</button>` : ""}</div></div>`).join("") : "<p class='muted'>No bookings found.</p>";
    document.querySelectorAll("[data-cancel]").forEach(b => b.addEventListener("click", () => cancelBooking(b.dataset.cancel)));
  } catch (e) { $("my-bookings-list").innerHTML = `<p class="muted">${escapeHtml(e.message)}. <a href="/login">Sign in</a></p>`; }
}
async function cancelBooking(id) {
  if (!confirm("Cancel this booking?")) return;
  try { await api(`/api/bookings/${id}/cancel`, { method: "POST" }); await loadMine(); await loadAvailability(); }
  catch (e) { alert(e.message); }
}
$("quote").onclick = async () => {
  try { const d = await api("/api/pitches/quote", { method: "POST", body: JSON.stringify(bookingPayload()) }); $("quote-result").textContent = `$${Number(d.total_price).toFixed(2)} USD`; }
  catch (e) { $("quote-result").textContent = e.message; }
};
$("book").onclick = async () => {
  if (!selectedPitch) { alert("Choose a pitch first."); return; }
  try { const d = await api("/api/bookings", { method: "POST", body: JSON.stringify(bookingPayload()) }); alert(`Booking created. Status: ${d.status}`); await loadAvailability(); await loadMine(); }
  catch (e) { alert(e.message); }
};
$("booking-date").onchange = loadAvailability;
$("close-booking").onclick = () => { $("booking-panel").hidden = true; };
$("refresh").onclick = loadMine;
$("status-filter").onchange = loadMine;
$("logout").onclick = async () => { try { await api("/api/auth/logout", { method: "POST" }); location.reload(); } catch (e) { alert(e.message); } };
$("staff-refresh").onclick = loadStaff;
async function loadStaff() {
  try {
    const d = await api("/api/admin/bookings?date=" + $("staff-date").value); $("staff-bookings").innerHTML = d.map(b => `<div class="booking-row"><div><b>${escapeHtml(b.pitch_name)}</b><div class="muted">${b.start_time}–${b.end_time} · ${escapeHtml(b.customer_name)} · ${b.source}</div></div><div><span class="status ${b.status}">${b.status}</span>${b.status === "pending" ? ` <button class="btn btn-secondary" data-confirm="${b._id}">Confirm</button>` : ""}</div></div>`).join("") || "<p class='muted'>No bookings for this date.</p>";
    document.querySelectorAll("[data-confirm]").forEach(b => b.onclick = async () => { try { await api(`/api/admin/bookings/${b.dataset.confirm}/status`, { method: "PATCH", body: JSON.stringify({ status: "confirmed" }) }); loadStaff(); } catch (e) { alert(e.message); } });
  } catch (e) { $("staff-bookings").textContent = e.message; }
}
$("walkin-submit").onclick = async () => {
  try { const payload = { pitch_id: $("walkin-pitch").value, booking_date: $("staff-date").value, start_time: $("walkin-start").value, end_time: $("walkin-end").value, customer_name: $("walkin-name").value }; const d = await api("/api/bookings/walk-in", { method: "POST", body: JSON.stringify(payload) }); alert("Walk-in created: " + d.status); loadStaff(); }
  catch (e) { alert(e.message); }
};
$("summary-refresh").onclick = async () => { try { const d = await api("/api/admin/summary"); $("summary-result").textContent = `${d.booking_count} confirmed/completed bookings · $${Number(d.revenue).toFixed(2)} recorded revenue`; } catch (e) { $("summary-result").textContent = e.message; } };
async function init() {
  pitches = await api("/api/pitches"); renderPitches();
  const me = await api("/api/auth/me");
  if (me.user) { $("user-label").textContent = `Hi, ${me.user.name}`; if (["staff", "admin"].includes(me.user.role)) { $("staff").hidden = false; $("staff-date").value = new Date().toISOString().slice(0, 10); } }
  if (me.user?.role === "admin") $("admin").hidden = false;
  await loadMine();
}
init().catch(e => { $("pitch-list").textContent = "Could not load pitches: " + e.message; });
