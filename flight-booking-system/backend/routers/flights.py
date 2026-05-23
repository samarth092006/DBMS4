from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.errors import DuplicateKeyError

from database import flights_collection
from models.flight_model import create_flight_document
from schemas.flight_schema import FlightCreate, FlightUpdate
from utils.auth import get_current_admin
from utils.recommendation import build_recommendations, duration_to_minutes, flight_to_public


router = APIRouter(prefix="/api/flights", tags=["Flights"])

CITY_ALIASES = {
    "banglore": "Bangalore",
    "bengaluru": "Bangalore",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "delhi": "Delhi",
    "new delhi": "Delhi",
}


def normalize_city(value: str) -> str:
    cleaned = " ".join(value.strip().split())
    return CITY_ALIASES.get(cleaned.lower(), cleaned)


def refresh_flights_export() -> None:
    try:
        from export_data import export_flights_sample

        export_flights_sample()
    except Exception as exc:
        print(f"Could not refresh flights_sample.json export: {exc}")


def build_search_query(
    source: Optional[str],
    destination: Optional[str],
    airline: Optional[str],
    stops: Optional[int],
    max_price: Optional[int],
    max_duration: Optional[int],
) -> dict:
    query: dict = {}
    if source:
        query["source"] = {"$regex": f"^{normalize_city(source)}$", "$options": "i"}
    if destination:
        query["destination"] = {"$regex": f"^{normalize_city(destination)}$", "$options": "i"}
    if airline:
        query["airline"] = {"$regex": airline.strip(), "$options": "i"}
    if stops is not None:
        query["stops"] = stops
    if max_price is not None:
        query["price"] = {"$lte": max_price}
    if max_duration is not None:
        query["duration_minutes"] = {"$lte": max_duration}
    return query


def sort_flights(flights: list[dict], sort_by: Optional[str]) -> list[dict]:
    if sort_by == "cheapest":
        return sorted(flights, key=lambda item: int(item.get("price", 0)))
    if sort_by == "fastest":
        return sorted(flights, key=lambda item: duration_to_minutes(item.get("duration", "")))
    return flights


@router.get("/search")
def search_flights(
    source: Optional[str] = Query(default=None),
    destination: Optional[str] = Query(default=None),
    airline: Optional[str] = Query(default=None),
    stops: Optional[int] = Query(default=None, ge=0),
    max_price: Optional[int] = Query(default=None, ge=1),
    max_duration: Optional[int] = Query(default=None, ge=1, description="Maximum duration in minutes"),
    sort_by: Optional[str] = Query(default=None, pattern="^(cheapest|fastest)?$"),
):
    query = build_search_query(source, destination, airline, stops, max_price, max_duration)
    flights = list(flights_collection.find(query).limit(300))
    flights = sort_flights(flights, sort_by)
    public_flights = [flight_to_public(item) for item in flights]
    return {
        "count": len(public_flights),
        "flights": public_flights,
        "recommendations": build_recommendations(flights),
    }


@router.get("/all")
def all_flights(limit: int = Query(default=100, ge=1, le=1000), skip: int = Query(default=0, ge=0)):
    flights = [
        flight_to_public(item)
        for item in flights_collection.find().sort([("updated_at", -1), ("created_at", -1), ("_id", -1)]).skip(skip).limit(limit)
    ]
    return {"count": len(flights), "flights": flights}


@router.post("/add")
def add_flight(payload: FlightCreate, _: dict = Depends(get_current_admin)):
    document = create_flight_document(payload.dict())
    document["duration_minutes"] = duration_to_minutes(document["duration"])
    try:
        result = flights_collection.insert_one(document)
    except DuplicateKeyError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Flight already exists") from exc
    refresh_flights_export()
    return {"message": "Flight added", "flight": flight_to_public(flights_collection.find_one({"_id": result.inserted_id}))}


@router.put("/update/{flight_id}")
def update_flight(flight_id: str, payload: FlightUpdate, _: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(flight_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid flight id")
    updates = {key: value for key, value in payload.dict().items() if value is not None}
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No updates provided")
    if "duration" in updates:
        updates["duration_minutes"] = duration_to_minutes(updates["duration"])
    updates["updated_at"] = datetime.now(timezone.utc)
    result = flights_collection.update_one({"_id": ObjectId(flight_id)}, {"$set": updates})
    if result.matched_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flight not found")
    refresh_flights_export()
    return {"message": "Flight updated", "flight": flight_to_public(flights_collection.find_one({"_id": ObjectId(flight_id)}))}


@router.delete("/delete/{flight_id}")
def delete_flight(flight_id: str, _: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(flight_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid flight id")
    result = flights_collection.delete_one({"_id": ObjectId(flight_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flight not found")
    refresh_flights_export()
    return {"message": "Flight deleted"}
