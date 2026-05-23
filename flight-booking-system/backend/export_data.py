import json
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

from bson import ObjectId

from database import bookings_collection, flights_collection, users_collection
from utils.json_exports import export_bookings_snapshot


BASE_DIR = Path(__file__).resolve().parent.parent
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


def write_json(filename: str, data: Any) -> None:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = EXPORT_DIR / filename
    temp_path = path.with_suffix(f"{path.suffix}.tmp")
    temp_path.write_text(json.dumps(serialize(data), indent=2), encoding="utf-8")
    os.replace(temp_path, path)
    print(f"Exported {path}")


def export_users() -> None:
    users = []
    for user in users_collection.find().sort("created_at", -1):
        item = dict(user)
        item["password_note"] = "Password is stored as a bcrypt hash."
        users.append(item)
    write_json("users.json", users)


def export_bookings() -> None:
    path = export_bookings_snapshot(bookings_collection, flights_collection, users_collection)
    print(f"Exported {path}")


def export_flights_sample() -> None:
    flights = list(flights_collection.find().sort([("updated_at", -1), ("_id", -1)]).limit(50))
    write_json("flights_sample.json", flights)


if __name__ == "__main__":
    export_users()
    export_bookings()
    export_flights_sample()
