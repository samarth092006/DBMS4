from datetime import datetime, timezone
from bson import ObjectId


def create_booking_document(user_id: str, flight_id: str) -> dict:
    return {
        "user_id": ObjectId(user_id),
        "flight_id": ObjectId(flight_id),
        "booking_date": datetime.now(timezone.utc),
        "status": "Confirmed",
    }
