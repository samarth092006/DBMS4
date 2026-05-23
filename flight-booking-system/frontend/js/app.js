function money(value) {
  return `Rs. ${Number(value || 0).toLocaleString("en-IN")}`;
}

function stopLabel(stops) {
  return stops === 0 ? "Non-stop" : `${stops} stop${stops > 1 ? "s" : ""}`;
}

function flightCard(flight, badge = "") {
  return `
    <article class="flight-row">
      ${badge ? `<span class="badge">${badge}</span>` : ""}
      <div class="airline-cell">
        <span class="airline-mark">${flight.airline.slice(0, 1).toUpperCase()}</span>
        <div><strong>${flight.airline}</strong><small>${flight.route || "Direct route"}</small></div>
      </div>
      <div class="time-cell"><strong>${flight.departure_time}</strong><span>${flight.source}</span></div>
      <div class="route-line"><span>${flight.duration}</span><i></i><small>${stopLabel(flight.stops)}</small></div>
      <div class="time-cell"><strong>${flight.arrival_time}</strong><span>${flight.destination}</span></div>
      <div class="price-cell"><strong>${money(flight.price)}</strong><span>per person</span></div>
      <div class="flight-actions">
        <button data-book='${JSON.stringify(flight).replaceAll("'", "&apos;")}'>Book</button>
      </div>
    </article>`;
}

function recommendationCard(title, subtitle, value, tone = "blue") {
  return `
    <article class="recommend-card ${tone}">
      <div class="recommend-icon"></div>
      <div>
        <strong>${title}</strong>
        <span>${subtitle}</span>
      </div>
      <b>${value}</b>
      <i></i>
    </article>
  `;
}

function bindBookButtons() {
  document.querySelectorAll("[data-book]").forEach((button) => {
    button.addEventListener("click", () => {
      if (!getUser()) {
        showToast("Login required before booking", "error");
        setTimeout(() => (window.location.href = "login.html"), 800);
        return;
      }
      localStorage.setItem("selectedFlight", button.getAttribute("data-book").replaceAll("&apos;", "'"));
      window.location.href = "booking.html";
    });
  });
}

function queryValue(id) {
  const element = $(id);
  return element && element.value.trim() ? element.value.trim() : "";
}

function normalizeCityInput(value) {
  const aliases = {
    banglore: "Bangalore",
    bengaluru: "Bangalore",
    bombay: "Mumbai",
    "new delhi": "Delhi",
  };
  const cleaned = value.trim().replace(/\s+/g, " ");
  return aliases[cleaned.toLowerCase()] || cleaned;
}

async function searchFlights(event) {
  if (event) event.preventDefault();
  const params = new URLSearchParams();
  const source = normalizeCityInput(queryValue("source"));
  const destination = normalizeCityInput(queryValue("destination"));
  $("source").value = source;
  $("destination").value = destination;
  if (source) params.set("source", source);
  if (destination) params.set("destination", destination);
  ["airline", "stops"].forEach((id) => {
    const value = queryValue(id);
    if (value) params.set(id, value);
  });
  if (queryValue("maxPrice")) params.set("max_price", queryValue("maxPrice"));
  if (queryValue("maxDuration")) params.set("max_duration", queryValue("maxDuration"));
  if (queryValue("sortBy")) params.set("sort_by", queryValue("sortBy"));
  const hasExtraFilters = Boolean(queryValue("airline") || queryValue("stops") || queryValue("maxPrice") || queryValue("maxDuration"));

  const results = $("flightResults");
  const recommendations = $("recommendations");
  results.innerHTML = "<p class='muted'>Searching flights...</p>";
  recommendations.innerHTML = "";

  try {
    let data = await apiFetch(`/api/flights/search?${params.toString()}`);
    let relaxed = false;
    if (data.count === 0 && hasExtraFilters && source && destination) {
      const relaxedParams = new URLSearchParams({ source, destination });
      if (queryValue("sortBy")) relaxedParams.set("sort_by", queryValue("sortBy"));
      data = await apiFetch(`/api/flights/search?${relaxedParams.toString()}`);
      relaxed = data.count > 0;
    }
    $("resultCount").textContent = relaxed ? `${data.count} route flights found` : `${data.count} flights found`;
    const rec = data.recommendations || {};
    recommendations.innerHTML = [
      rec.cheapest && recommendationCard("Best Price", "Lowest fare from", money(rec.cheapest.price), "green"),
      rec.fastest && recommendationCard("Quickest", "Fastest flight", rec.fastest.duration, "blue"),
      rec.best_overall && recommendationCard("Best Value", "Best value for money", money(rec.best_overall.price), "purple"),
      rec.best_overall && recommendationCard("Non-stop", "Direct flights", data.flights.filter((flight) => flight.stops === 0).length || "0", "orange"),
    ].filter(Boolean).join("") || "<p class='muted'>No recommendations yet.</p>";
    const notice = relaxed ? "<p class='empty-state'>No flights matched all filters, so showing available flights for this route. Use Clear filters for the full list.</p>" : "";
    results.innerHTML = data.flights.length ? notice + data.flights.map((flight) => flightCard(flight)).join("") : "<p class='empty-state'>No matching flights found. Check the city spelling or clear filters like airline, stops, and max duration.</p>";
    bindBookButtons();
  } catch (error) {
    results.innerHTML = `<p class='empty-state'>${error.message}</p>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const form = $("searchForm");
  if (form) form.addEventListener("submit", searchFlights);
  const clearFilters = $("clearFilters");
  if (clearFilters) {
    clearFilters.addEventListener("click", () => {
      ["airline", "stops", "maxPrice", "maxDuration", "sortBy"].forEach((id) => {
        const element = $(id);
        if (element) element.value = "";
      });
      showToast("Filters cleared", "success");
      if (queryValue("source") && queryValue("destination")) searchFlights();
    });
  }
  const params = new URLSearchParams(window.location.search);
  if (params.get("source")) $("source").value = params.get("source");
  if (params.get("destination")) $("destination").value = params.get("destination");
});
