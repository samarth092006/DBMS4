from datetime import datetime, timezone


def create_flight_document(data: dict) -> dict:
    now = datetime.now(timezone.utc)
    return {
        "airline": data["airline"].strip(),
        "source": data["source"].strip(),
        "destination": data["destination"].strip(),
        "route": data.get("route") or f"{data['source']} -> {data['destination']}",
        "departure_time": data["departure_time"].strip(),
        "arrival_time": data["arrival_time"].strip(),
        "duration": data["duration"].strip(),
        "stops": int(data.get("stops", 0)),
        "price": int(data["price"]),
        "date_of_journey": data.get("date_of_journey", ""),
        "additional_info": data.get("additional_info", "No info"),
        "created_at": now,
        "updated_at": now,
    }
