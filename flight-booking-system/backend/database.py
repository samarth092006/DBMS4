import csv
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterable

from bson import ObjectId
from pymongo import ASCENDING, MongoClient
from pymongo.errors import DuplicateKeyError, PyMongoError

from config import settings
from utils.auth import hash_password, verify_password
from utils.recommendation import duration_to_minutes, normalize_stops


class MemoryCursor:
    def __init__(self, rows: Iterable[dict]):
        self.rows = list(rows)

    def sort(self, key: Any, direction: int = 1):
        if isinstance(key, list):
            for field, order in reversed(key):
                reverse = order == -1
                self.rows.sort(key=lambda item: item.get(field) or ObjectId("000000000000000000000000"), reverse=reverse)
            return self
        reverse = direction == -1
        self.rows.sort(key=lambda item: item.get(key) or ObjectId("000000000000000000000000"), reverse=reverse)
        return self

    def skip(self, count: int):
        self.rows = self.rows[count:]
        return self

    def limit(self, count: int):
        self.rows = self.rows[:count]
        return self

    def __iter__(self):
        return iter(self.rows)


class MemoryCollection:
    def __init__(self, name: str):
        self.name = name
        self.rows: list[dict] = []
        self.unique_indexes: list[tuple[str, ...]] = []

    def create_index(self, keys: Any, unique: bool = False, name: str | None = None):
        if not unique:
            return name or str(keys)
        if isinstance(keys, str):
            fields = (keys,)
        else:
            fields = tuple(item[0] if isinstance(item, tuple) else item for item in keys)
        self.unique_indexes.append(fields)
        return name or "_".join(fields)

    def _check_unique(self, document: dict):
        for fields in self.unique_indexes:
            for row in self.rows:
                if all(row.get(field) == document.get(field) for field in fields):
                    raise DuplicateKeyError(f"Duplicate key for {fields}")

    def insert_one(self, document: dict):
        item = dict(document)
        item.setdefault("_id", ObjectId())
        self._check_unique(item)
        self.rows.append(item)
        return SimpleNamespace(inserted_id=item["_id"])

    def find_one(self, query: dict | None = None):
        for row in self.find(query or {}):
            return row
        return None

    def find(self, query: dict | None = None):
        return MemoryCursor(row for row in self.rows if self._matches(row, query or {}))

    def update_one(self, query: dict, update: dict):
        for row in self.rows:
            if self._matches(row, query):
                if "$set" in update:
                    row.update(update["$set"])
                return SimpleNamespace(matched_count=1, modified_count=1)
        return SimpleNamespace(matched_count=0, modified_count=0)

    def delete_one(self, query: dict):
        for index, row in enumerate(self.rows):
            if self._matches(row, query):
                self.rows.pop(index)
                return SimpleNamespace(deleted_count=1)
        return SimpleNamespace(deleted_count=0)

    def delete_many(self, query: dict):
        before = len(self.rows)
        self.rows = [row for row in self.rows if not self._matches(row, query)]
        return SimpleNamespace(deleted_count=before - len(self.rows))

    def count_documents(self, query: dict | None = None):
        return len(list(self.find(query or {})))

    def aggregate(self, pipeline: list[dict]):
        if self.name == "flights" and pipeline == [{"$group": {"_id": None, "average": {"$avg": "$price"}}}]:
            if not self.rows:
                return []
            return [{"_id": None, "average": sum(row.get("price", 0) for row in self.rows) / len(self.rows)}]
        if self.name == "bookings":
            return self._booking_analytics(pipeline)
        return []

    def _booking_analytics(self, pipeline: list[dict]):
        wants_airline = any(stage.get("$group", {}).get("_id") == "$flight.airline" for stage in pipeline)
        wants_destination = any(stage.get("$group", {}).get("_id") == "$flight.destination" for stage in pipeline)
        counts: dict[str, int] = {}
        for booking in self.rows:
            if booking.get("status") != "Confirmed":
                continue
            flight = flights_collection.find_one({"_id": booking.get("flight_id")})
            if not flight:
                continue
            key = flight.get("airline") if wants_airline else flight.get("destination") if wants_destination else None
            if key:
                counts[key] = counts.get(key, 0) + 1
        return [{"_id": key, "bookings": value} for key, value in sorted(counts.items(), key=lambda item: item[1], reverse=True)[:5]]

    def _matches(self, row: dict, query: dict):
        for key, expected in query.items():
            actual = row.get(key)
            if isinstance(expected, dict):
                if "$regex" in expected:
                    flags = re.I if expected.get("$options") == "i" else 0
                    if not re.search(expected["$regex"], str(actual or ""), flags):
                        return False
                if "$lte" in expected and not (actual is not None and actual <= expected["$lte"]):
                    return False
                if "$ne" in expected and actual == expected["$ne"]:
                    return False
            elif actual != expected:
                return False
        return True


class MemoryDatabase:
    def __init__(self):
        self.users = MemoryCollection("users")
        self.flights = MemoryCollection("flights")
        self.bookings = MemoryCollection("bookings")
        self.admins = MemoryCollection("admins")

    def __getitem__(self, name: str):
        return getattr(self, name)


def _connect_to_database():
    client = MongoClient(settings.MONGO_URI, serverSelectionTimeoutMS=2500)
    try:
        client.admin.command("ping")
        return client, client[settings.DATABASE_NAME], "mongodb"
    except PyMongoError as exc:
        if not settings.USE_MEMORY_FALLBACK:
            raise RuntimeError(
                "MongoDB is not running on localhost:27017. "
                "Start MongoDB, then run `python import_data.py` to load dataset/flights.csv into flightDB.flights."
            ) from exc
        memory = MemoryDatabase()
        return None, memory, "memory"


client, db, DATABASE_MODE = _connect_to_database()

users_collection = db["users"]
flights_collection = db["flights"]
bookings_collection = db["bookings"]
admins_collection = db["admins"]


def ensure_database_ready() -> None:
    if DATABASE_MODE == "mongodb" and client is not None:
        client.admin.command("ping")
    users_collection.create_index("email", unique=True)
    admins_collection.create_index("email", unique=True)
    flights_collection.create_index(
        [
            ("airline", ASCENDING),
            ("source", ASCENDING),
            ("destination", ASCENDING),
            ("departure_time", ASCENDING),
            ("arrival_time", ASCENDING),
            ("date_of_journey", ASCENDING),
        ],
        unique=True,
        name="flight_unique_trip_idx",
    )
    bookings_collection.create_index([("user_id", ASCENDING), ("booking_date", ASCENDING)])


def seed_default_admin() -> None:
    existing = admins_collection.find_one({"email": settings.ADMIN_EMAIL.lower()})
    if not existing:
        admins_collection.insert_one(
            {
                "email": settings.ADMIN_EMAIL.lower(),
                "password": hash_password(settings.ADMIN_PASSWORD),
                "role": "admin",
            }
        )
        return

    stored_password = existing.get("password", "")
    if stored_password == settings.ADMIN_PASSWORD or not stored_password.startswith("$2b$"):
        admins_collection.update_one(
            {"_id": existing["_id"]},
            {"$set": {"password": hash_password(settings.ADMIN_PASSWORD), "role": "admin"}},
        )


def seed_memory_flights() -> None:
    if DATABASE_MODE != "memory" or flights_collection.count_documents({}) > 0:
        return
    csv_path = Path(__file__).resolve().parent.parent / "dataset" / "flights.csv"
    if not csv_path.exists():
        return
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            source = (row.get("Source") or row.get("source") or "").strip()
            destination = (row.get("destination") or row.get("Destination") or "").strip()
            duration = (row.get("Duration") or row.get("duration") or "0h 0min").strip()
            price_text = str(row.get("Price") or row.get("price") or "0").replace(",", "").strip()
            try:
                price = int(float(price_text))
            except ValueError:
                continue
            if not source or not destination or price <= 0:
                continue
            try:
                flights_collection.insert_one(
                    {
                        "airline": (row.get("airline") or "Unknown Airline").strip(),
                        "source": source,
                        "destination": destination,
                        "route": (row.get("route") or f"{source} -> {destination}").strip(),
                        "departure_time": (row.get("dep_time") or "00:00").strip(),
                        "arrival_time": (row.get("Arrival_time") or "00:00").strip(),
                        "duration": duration,
                        "duration_minutes": duration_to_minutes(duration),
                        "stops": normalize_stops(row.get("Total_stops")),
                        "price": price,
                        "date_of_journey": (row.get("date_of_journey") or "").strip(),
                        "additional_info": (row.get("Additional_info") or "No info").strip(),
                    }
                )
            except DuplicateKeyError:
                continue


def verify_admin(email: str, password: str) -> bool:
    admin = admins_collection.find_one({"email": email.lower()})
    if not admin:
        return False
    stored = admin.get("password", "")
    if stored == password:
        admins_collection.update_one({"_id": admin["_id"]}, {"$set": {"password": hash_password(password)}})
        return True
    return verify_password(password, stored)


def startup_database() -> None:
    ensure_database_ready()
    seed_default_admin()
    seed_memory_flights()
