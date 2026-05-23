import re
from typing import Any, Dict, List, Optional


def duration_to_minutes(duration: str) -> int:
    if not duration:
        return 10**9
    text = str(duration).lower().replace("mins", "min").replace("minutes", "min")
    hours = re.search(r"(\d+)\s*h", text)
    minutes = re.search(r"(\d+)\s*m", text)
    total = 0
    if hours:
        total += int(hours.group(1)) * 60
    if minutes:
        total += int(minutes.group(1))
    if total == 0:
        number = re.search(r"\d+", text)
        return int(number.group()) if number else 10**9
    return total


def normalize_stops(value: Any) -> int:
    text = str(value).strip().lower()
    if text in {"", "nan", "none"}:
        return 0
    if "non" in text or "zero" in text:
        return 0
    match = re.search(r"\d+", text)
    return int(match.group()) if match else 0


def flight_to_public(flight: Dict[str, Any]) -> Dict[str, Any]:
    data = dict(flight)
    if "_id" in data:
        data["id"] = str(data.pop("_id"))
    for key in ["created_at", "updated_at", "booking_date", "cancelled_at"]:
        if key in data and data[key] is not None:
            data[key] = data[key].isoformat() if hasattr(data[key], "isoformat") else str(data[key])
    return data


def build_recommendations(flights: List[Dict[str, Any]]) -> Dict[str, Optional[Dict[str, Any]]]:
    if not flights:
        return {"cheapest": None, "fastest": None, "best_overall": None}

    cheapest = min(flights, key=lambda item: int(item.get("price", 0)))
    fastest = min(flights, key=lambda item: duration_to_minutes(item.get("duration", "")))

    max_price = max(int(item.get("price", 0)) for item in flights) or 1
    max_duration = max(duration_to_minutes(item.get("duration", "")) for item in flights) or 1
    max_stops = max(int(item.get("stops", 0)) for item in flights) or 1

    def score(item: Dict[str, Any]) -> float:
        price_score = int(item.get("price", 0)) / max_price
        duration_score = duration_to_minutes(item.get("duration", "")) / max_duration
        stops_score = int(item.get("stops", 0)) / max_stops
        return (price_score * 0.45) + (duration_score * 0.4) + (stops_score * 0.15)

    best = min(flights, key=score)
    return {
        "cheapest": flight_to_public(cheapest),
        "fastest": flight_to_public(fastest),
        "best_overall": flight_to_public(best),
    }
