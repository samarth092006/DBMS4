function renderSelectedFlight() {
  const container = $("flightDetails");
  if (!container) return;
  const raw = localStorage.getItem("selectedFlight");
  if (!raw) {
    container.innerHTML = "<h1>No flight selected</h1><p class='muted'>Search for a flight before confirming a booking.</p><a class='button-link' href='index.html'>Search flights</a>";
    return;
  }
  const flight = JSON.parse(raw);
  const flightId = flight.id || flight._id;
  container.innerHTML = `
    <h1>Confirm booking</h1>
    <div class="flight-card large">
      <div class="flight-top"><div><strong>${flight.airline}</strong><span>${flight.route}</span></div><div class="price">Rs. ${Number(flight.price).toLocaleString("en-IN")}</div></div>
      <div class="route-row">
        <div><strong>${flight.departure_time}</strong><span>${flight.source}</span></div>
        <div class="route-line"><span>${flight.duration}</span><i></i><small>${flight.stops === 0 ? "Non-stop" : `${flight.stops} stops`}</small></div>
        <div><strong>${flight.arrival_time}</strong><span>${flight.destination}</span></div>
      </div>
    </div>
    <button id="confirmBooking">Confirm booking</button>
  `;
  $("confirmBooking").addEventListener("click", async () => {
    if (!getUser() || !getToken()) {
      showToast("Login required before booking", "error");
      setTimeout(() => (window.location.href = "login.html"), 800);
      return;
    }
    if (!flightId) {
      showToast("This flight is missing its booking id. Search again and choose the flight.", "error");
      return;
    }
    const button = $("confirmBooking");
    button.disabled = true;
    button.textContent = "Confirming...";
    try {
      const data = await apiFetch("/api/bookings/book", {
        method: "POST",
        headers: authHeaders(),
        body: JSON.stringify({ flight_id: flightId }),
      });
      localStorage.removeItem("selectedFlight");
      $("confirmationBox").classList.remove("hidden");
      $("confirmationBox").innerHTML = `<h2>Booking confirmed</h2><p>Confirmation ID: <strong>${data.confirmation.id}</strong></p><p>Status: ${data.confirmation.status}</p><a class="button-link" href="dashboard.html">View bookings</a>`;
      showToast("Booking confirmed", "success");
    } catch (error) {
      if (isAuthError(error.message)) {
        clearUserSession();
        showToast("Session expired. Please login again.", "error");
        setTimeout(() => (window.location.href = "login.html"), 900);
        return;
      }
      showToast(error.message, "error");
      button.disabled = false;
      button.textContent = "Confirm booking";
    }
  });
}

async function loadBookings() {
  const list = $("bookingHistory");
  if (!list) return;
  const user = getUser();
  if (!user) {
    window.location.href = "login.html";
    return;
  }
  $("profileSummary").textContent = `${user.name} • ${user.email}`;
  try {
    const includeCancelled = $("showCancelled").checked;
    const data = await apiFetch(`/api/bookings/my-bookings/${user.id}?include_cancelled=${includeCancelled}`, {
      headers: authHeaders(),
    });
    $("totalBookings").textContent = data.count;
    $("cancelledBookings").textContent = data.bookings.filter((booking) => booking.status === "Cancelled").length;
    list.innerHTML = data.bookings.length ? data.bookings.map((booking) => {
      const flight = booking.flight || {};
      return `
        <article class="history-card">
          <div><strong>${flight.airline || "Flight removed"}</strong><span>${flight.source || ""} to ${flight.destination || ""}</span></div>
          <div><span>${booking.status}</span><small>${new Date(booking.booking_date).toLocaleString()}</small></div>
          ${booking.status !== "Cancelled" ? `<button data-cancel="${booking.id}" class="danger-btn">Cancel</button>` : ""}
        </article>
      `;
    }).join("") : "<p class='empty-state'>No bookings yet.</p>";
    document.querySelectorAll("[data-cancel]").forEach((button) => {
      button.addEventListener("click", async () => {
        try {
          await apiFetch(`/api/bookings/cancel/${button.dataset.cancel}`, { method: "DELETE", headers: authHeaders() });
          showToast("Booking cancelled", "success");
          loadBookings();
        } catch (error) {
          showToast(error.message, "error");
        }
      });
    });
  } catch (error) {
    if (isAuthError(error.message)) {
      clearUserSession();
      window.location.href = "login.html";
      return;
    }
    list.innerHTML = `<p class='empty-state'>${error.message}</p>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  renderSelectedFlight();
  loadBookings();
  const showCancelled = $("showCancelled");
  if (showCancelled) showCancelled.addEventListener("change", loadBookings);
});
