import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

from bson import ObjectId


BASE_DIR = Path(__file__).resolve().parents[2]
EXPORT_DIR = BASE_DIR / "database" / "exports"


def serialize(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: serialize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [serialize(item) for item in value]
    return value


def write_json(filename: str, data: Any) -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORT_DIR / filename
    temp_path = path.with_suffix(f"{path.suffix}.tmp")
    temp_path.write_text(json.dumps(serialize(data), indent=2), encoding="utf-8")
    os.replace(temp_path, path)
    return path


def export_bookings_snapshot(bookings_collection, flights_collection, users_collection) -> Path:
    bookings = []
    for booking in bookings_collection.find().sort("booking_date", -1):
        item = dict(booking)
        user = users_collection.find_one({"_id": booking.get("user_id")})
        flight = flights_collection.find_one({"_id": booking.get("flight_id")})
        if user:
            item["user"] = {
                "id": user["_id"],
                "name": user.get("name"),
                "email": user.get("email"),
            }
        if flight:
            item["flight"] = {
                "id": flight["_id"],
                "airline": flight.get("airline"),
                "source": flight.get("source"),
                "destination": flight.get("destination"),
                "route": flight.get("route"),
                "departure_time": flight.get("departure_time"),
                "arrival_time": flight.get("arrival_time"),
                "duration": flight.get("duration"),
                "stops": flight.get("stops"),
                "price": flight.get("price"),
            }
        bookings.append(item)
    return write_json("bookings.json", bookings)
