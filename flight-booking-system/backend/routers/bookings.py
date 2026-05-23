from datetime import datetime, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from database import bookings_collection, flights_collection, users_collection
from models.booking_model import create_booking_document
from schemas.booking_schema import BookingCreate
from utils.auth import get_current_user
from utils.json_exports import export_bookings_snapshot
from utils.recommendation import flight_to_public


router = APIRouter(prefix="/api/bookings", tags=["Bookings"])


def refresh_bookings_export() -> None:
    try:
        export_bookings_snapshot(bookings_collection, flights_collection, users_collection)
    except Exception as exc:
        print(f"Could not refresh bookings.json export: {exc}")


def public_booking(booking: dict) -> dict:
    data = flight_to_public(booking)
    data["user_id"] = str(booking["user_id"])
    data["flight_id"] = str(booking["flight_id"])
    flight = flights_collection.find_one({"_id": booking["flight_id"]})
    data["flight"] = flight_to_public(flight) if flight else None
    return data


@router.post("/book")
def book_flight(payload: BookingCreate, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(payload.flight_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid flight id")
    flight = flights_collection.find_one({"_id": ObjectId(payload.flight_id)})
    if not flight:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Flight not found")

    booking = create_booking_document(current_user["sub"], payload.flight_id)
    result = bookings_collection.insert_one(booking)
    saved = bookings_collection.find_one({"_id": result.inserted_id})
    refresh_bookings_export()
    return {"message": "Booking confirmed", "confirmation": public_booking(saved)}


@router.get("/my-bookings/{user_id}")
def my_bookings(user_id: str, current_user: dict = Depends(get_current_user), include_cancelled: bool = True):
    if user_id != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only view your own bookings")
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user id")
    query = {"user_id": ObjectId(user_id)}
    if not include_cancelled:
        query["status"] = {"$ne": "Cancelled"}
    bookings = [public_booking(item) for item in bookings_collection.find(query).sort("booking_date", -1)]
    refresh_bookings_export()
    return {"count": len(bookings), "bookings": bookings}


@router.delete("/cancel/{booking_id}")
def cancel_booking(booking_id: str, current_user: dict = Depends(get_current_user)):
    if not ObjectId.is_valid(booking_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid booking id")
    booking = bookings_collection.find_one({"_id": ObjectId(booking_id)})
    if not booking:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Booking not found")
    if str(booking["user_id"]) != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You can only cancel your own bookings")
    bookings_collection.update_one(
        {"_id": ObjectId(booking_id)},
        {"$set": {"status": "Cancelled", "cancelled_at": datetime.now(timezone.utc)}},
    )
    refresh_bookings_export()
    return {"message": "Booking cancelled", "booking": public_booking(bookings_collection.find_one({"_id": ObjectId(booking_id)}))}
