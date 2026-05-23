function adminHeaders() {
  return authHeaders(true);
}

function showAdminDashboard(show) {
  $("adminLoginPanel").classList.toggle("hidden", show);
  $("adminDashboard").classList.toggle("hidden", !show);
  $("adminLogout").classList.toggle("hidden", !show);
}

async function loadAnalytics() {
  const data = await apiFetch("/api/admin/analytics", { headers: adminHeaders() });
  $("analyticsCards").innerHTML = `
    <div><strong>${data.total_bookings}</strong><span>Total bookings</span></div>
    <div><strong>${data.active_bookings}</strong><span>Confirmed</span></div>
    <div><strong>${data.total_users}</strong><span>Users</span></div>
    <div><strong>${data.total_flights}</strong><span>Flights</span></div>
    <div><strong>Rs. ${Number(data.average_ticket_price).toLocaleString("en-IN")}</strong><span>Average ticket</span></div>
  `;
  const airlineRows = data.most_booked_airline.map((item) => `<div class="bar-row"><span>${item._id}</span><i style="width:${Math.max(8, item.bookings * 18)}px"></i><b>${item.bookings}</b></div>`).join("");
  const destinationRows = data.popular_destinations.map((item) => `<div class="bar-row"><span>${item._id}</span><i style="width:${Math.max(8, item.bookings * 18)}px"></i><b>${item.bookings}</b></div>`).join("");
  const emptyAnalytics = "<p class='muted'>No confirmed bookings yet. Book a flight as a user to populate this chart.</p>";
  $("charts").innerHTML = `<div class="chart-box"><h2>Most booked airlines</h2>${airlineRows || emptyAnalytics}</div><div class="chart-box"><h2>Popular destinations</h2>${destinationRows || emptyAnalytics}</div>`;
}

async function loadAdminFlights() {
  $("adminFlights").innerHTML = "<p class='muted'>Loading flights...</p>";
  const data = await apiFetch("/api/flights/all?limit=50", { headers: adminHeaders() });
  $("adminFlights").innerHTML = data.flights.length ? data.flights.map((flight) => `
    <article>
      <div><strong>${flight.airline}</strong><span>${flight.source} to ${flight.destination} - Rs. ${Number(flight.price).toLocaleString("en-IN")}</span></div>
      <div class="button-row"><button data-edit='${JSON.stringify(flight).replaceAll("'", "&apos;")}' class="secondary-btn">Edit</button><button data-delete="${flight.id}" class="danger-btn">Delete</button></div>
    </article>
  `).join("") : "<p class='empty-state'>No flights found.</p>";
  document.querySelectorAll("[data-edit]").forEach((button) => button.addEventListener("click", () => fillFlightForm(JSON.parse(button.getAttribute("data-edit").replaceAll("&apos;", "'")))));
  document.querySelectorAll("[data-delete]").forEach((button) => button.addEventListener("click", async () => {
    if (!confirm("Delete this flight?")) return;
    await apiFetch(`/api/flights/delete/${button.dataset.delete}`, { method: "DELETE", headers: adminHeaders() });
    showToast("Flight deleted", "success");
    loadAdminFlights();
  }));
}

async function loadAdminUsersAndBookings() {
  const users = await apiFetch("/api/admin/users", { headers: adminHeaders() });
  $("adminUsers").innerHTML = users.users.map((user) => `
    <article>
      <div><strong>${user.name}</strong><span>${user.email}</span></div>
      <button data-delete-user="${user.id}" class="danger-btn">Delete</button>
    </article>
  `).join("") || "<p class='muted'>No users.</p>";
  document.querySelectorAll("[data-delete-user]").forEach((button) => {
    button.addEventListener("click", async () => {
      if (!confirm("Delete this user account and all related bookings?")) return;
      try {
        await apiFetch(`/api/admin/users/${button.dataset.deleteUser}`, { method: "DELETE", headers: adminHeaders() });
        showToast("User deleted", "success");
        refreshAdmin();
      } catch (error) {
        showToast(error.message, "error");
      }
    });
  });
  const bookings = await apiFetch("/api/admin/bookings", { headers: adminHeaders() });
  $("adminBookings").innerHTML = bookings.bookings.map((booking) => `<article><strong>${booking.user?.email || "Unknown user"}</strong><span>${booking.flight?.airline || "Flight removed"} - ${booking.status}</span></article>`).join("") || "<p class='muted'>No confirmed bookings.</p>";
}

function fillFlightForm(flight) {
  $("flightId").value = flight.id;
  $("fAirline").value = flight.airline;
  $("fSource").value = flight.source;
  $("fDestination").value = flight.destination;
  $("fRoute").value = flight.route || "";
  $("fDeparture").value = flight.departure_time;
  $("fArrival").value = flight.arrival_time;
  $("fDuration").value = flight.duration;
  $("fStops").value = flight.stops;
  $("fPrice").value = flight.price;
  $("fDate").value = flight.date_of_journey || "";
  $("fInfo").value = flight.additional_info || "No info";
}

function flightPayload() {
  const source = $("fSource").value.trim();
  const destination = $("fDestination").value.trim();
  const route = $("fRoute").value.trim() || `${source}-${destination}`;
  return {
    airline: $("fAirline").value.trim(),
    source,
    destination,
    route,
    departure_time: $("fDeparture").value.trim(),
    arrival_time: $("fArrival").value.trim(),
    duration: $("fDuration").value.trim(),
    stops: Number($("fStops").value),
    price: Number($("fPrice").value),
    date_of_journey: $("fDate").value || new Date().toISOString().slice(0, 10),
    additional_info: $("fInfo").value.trim() || "No info",
  };
}

function validateFlightForm() {
  const required = [
    ["fAirline", "Airline"],
    ["fSource", "Source"],
    ["fDestination", "Destination"],
    ["fDeparture", "Departure"],
    ["fArrival", "Arrival"],
    ["fDuration", "Duration"],
    ["fPrice", "Price"],
  ];
  const missing = required.filter(([id]) => !$(id).value.trim()).map(([, label]) => label);
  if (missing.length) {
    showToast(`Fill required fields: ${missing.join(", ")}`, "error");
    return false;
  }
  if (Number($("fPrice").value) <= 0) {
    showToast("Price must be greater than 0", "error");
    return false;
  }
  return true;
}

async function refreshAdmin() {
  const tasks = [
    loadAnalytics().catch((error) => {
      $("analyticsCards").innerHTML = `<p class="empty-state">${error.message}</p>`;
      $("charts").innerHTML = "";
      throw error;
    }),
    loadAdminFlights().catch((error) => {
      $("adminFlights").innerHTML = `<p class="empty-state">${error.message}</p>`;
      throw error;
    }),
    loadAdminUsersAndBookings().catch((error) => {
      $("adminUsers").innerHTML = `<p class="empty-state">${error.message}</p>`;
      $("adminBookings").innerHTML = `<p class="empty-state">${error.message}</p>`;
      throw error;
    }),
  ];
  const results = await Promise.allSettled(tasks);
  const firstFailure = results.find((result) => result.status === "rejected");
  if (firstFailure) {
    const message = firstFailure.reason?.message || "Admin data could not be loaded";
    showToast(message, "error");
    if (message.toLowerCase().includes("token") || message.toLowerCase().includes("admin access") || message.toLowerCase().includes("not reachable")) {
      localStorage.removeItem("adminToken");
      showAdminDashboard(false);
    }
  }
}

document.addEventListener("DOMContentLoaded", () => {
  if (getAdminToken()) {
    showAdminDashboard(true);
    refreshAdmin();
  }
  $("adminLoginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const data = await apiFetch("/api/auth/admin-login", {
        method: "POST",
        body: JSON.stringify({ email: $("adminEmail").value, password: $("adminPassword").value }),
      });
      localStorage.setItem("adminToken", data.access_token);
      showAdminDashboard(true);
      showToast("Admin login successful", "success");
      refreshAdmin();
    } catch (error) {
      showToast(error.message, "error");
    }
  });
  $("adminLogout").addEventListener("click", () => {
    localStorage.removeItem("adminToken");
    showAdminDashboard(false);
  });
  $("refreshAdmin").addEventListener("click", refreshAdmin);
  $("clearFlightForm").addEventListener("click", () => $("flightForm").reset());
  $("flightForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!validateFlightForm()) return;
    const id = $("flightId").value;
    const path = id ? `/api/flights/update/${id}` : "/api/flights/add";
    const method = id ? "PUT" : "POST";
    try {
      await apiFetch(path, { method, headers: adminHeaders(), body: JSON.stringify(flightPayload()) });
      $("flightForm").reset();
      $("flightId").value = "";
      showToast("Flight saved", "success");
      refreshAdmin();
    } catch (error) {
      showToast(error.message, "error");
    }
  });
});
