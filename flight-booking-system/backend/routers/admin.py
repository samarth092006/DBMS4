from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from database import bookings_collection, flights_collection, users_collection
from utils.auth import get_current_admin
from utils.recommendation import flight_to_public


router = APIRouter(prefix="/api/admin", tags=["Admin"])


def refresh_admin_exports() -> None:
    try:
        from export_data import export_bookings, export_users

        export_users()
        export_bookings()
    except Exception as exc:
        print(f"Could not refresh admin JSON exports: {exc}")


@router.get("/analytics")
def analytics(_: dict = Depends(get_current_admin)):
    total_bookings = bookings_collection.count_documents({})
    active_bookings = bookings_collection.count_documents({"status": "Confirmed"})
    total_users = users_collection.count_documents({})
    total_flights = flights_collection.count_documents({})

    most_booked_airline = list(
        bookings_collection.aggregate(
            [
                {"$match": {"status": "Confirmed"}},
                {"$lookup": {"from": "flights", "localField": "flight_id", "foreignField": "_id", "as": "flight"}},
                {"$unwind": "$flight"},
                {"$group": {"_id": "$flight.airline", "bookings": {"$sum": 1}}},
                {"$sort": {"bookings": -1}},
                {"$limit": 5},
            ]
        )
    )

    popular_destinations = list(
        bookings_collection.aggregate(
            [
                {"$match": {"status": "Confirmed"}},
                {"$lookup": {"from": "flights", "localField": "flight_id", "foreignField": "_id", "as": "flight"}},
                {"$unwind": "$flight"},
                {"$group": {"_id": "$flight.destination", "bookings": {"$sum": 1}}},
                {"$sort": {"bookings": -1}},
                {"$limit": 5},
            ]
        )
    )

    avg_price = list(flights_collection.aggregate([{"$group": {"_id": None, "average": {"$avg": "$price"}}}]))
    return {
        "total_bookings": total_bookings,
        "active_bookings": active_bookings,
        "total_users": total_users,
        "total_flights": total_flights,
        "most_booked_airline": most_booked_airline,
        "popular_destinations": popular_destinations,
        "average_ticket_price": round(avg_price[0]["average"], 2) if avg_price else 0,
    }


@router.get("/users")
def users(_: dict = Depends(get_current_admin)):
    records = []
    for user in users_collection.find().sort("created_at", -1):
        public = flight_to_public(user)
        public.pop("password", None)
        records.append(public)
    return {"count": len(records), "users": records}


@router.get("/bookings")
def bookings(_: dict = Depends(get_current_admin)):
    records = []
    for booking in bookings_collection.find({"status": "Confirmed"}).sort("booking_date", -1).limit(500):
        data = flight_to_public(booking)
        data["user_id"] = str(booking["user_id"])
        data["flight_id"] = str(booking["flight_id"])
        user = users_collection.find_one({"_id": ObjectId(data["user_id"])})
        flight = flights_collection.find_one({"_id": ObjectId(data["flight_id"])})
        data["user"] = {"name": user.get("name"), "email": user.get("email")} if user else None
        data["flight"] = flight_to_public(flight) if flight else None
        records.append(data)
    return {"count": len(records), "bookings": records}


@router.delete("/users/{user_id}")
def delete_user(user_id: str, _: dict = Depends(get_current_admin)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid user id")
    user_object_id = ObjectId(user_id)
    result = users_collection.delete_one({"_id": user_object_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    bookings_collection.delete_many({"user_id": user_object_id})
    refresh_admin_exports()
    return {"message": "User account and related bookings deleted"}
