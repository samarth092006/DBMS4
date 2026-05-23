from pathlib import Path
from typing import Any

import pandas as pd
from pymongo.errors import DuplicateKeyError

from database import flights_collection, startup_database
from utils.recommendation import duration_to_minutes, normalize_stops


BASE_DIR = Path(__file__).resolve().parent.parent
CSV_PATH = BASE_DIR / "dataset" / "flights.csv"


def clean_text(value: Any, fallback: str = "") -> str:
    if pd.isna(value):
        return fallback
    text = str(value).strip()
    return fallback if text.lower() in {"nan", "none", ""} else text


def clean_price(value: Any) -> int:
    if pd.isna(value):
        return 0
    text = str(value).replace(",", "").replace("₹", "").strip()
    number = pd.to_numeric(text, errors="coerce")
    return int(number) if not pd.isna(number) else 0


def normalize_flight(row: pd.Series) -> dict:
    source = clean_text(row.get("Source") or row.get("source"))
    destination = clean_text(row.get("destination") or row.get("Destination"))
    route = clean_text(row.get("route"), f"{source} -> {destination}")
    duration = clean_text(row.get("Duration") or row.get("duration"), "0h 0min")
    stops = normalize_stops(row.get("Total_stops") or row.get("total_stops") or row.get("stops"))
    return {
        "airline": clean_text(row.get("airline"), "Unknown Airline"),
        "source": source,
        "destination": destination,
        "route": route,
        "departure_time": clean_text(row.get("dep_time") or row.get("departure_time"), "00:00"),
        "arrival_time": clean_text(row.get("Arrival_time") or row.get("arrival_time"), "00:00"),
        "duration": duration,
        "duration_minutes": duration_to_minutes(duration),
        "stops": stops,
        "price": clean_price(row.get("Price") or row.get("price")),
        "date_of_journey": clean_text(row.get("date_of_journey"), ""),
        "additional_info": clean_text(row.get("Additional_info") or row.get("additional_info"), "No info"),
    }


def import_flights() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV file not found at {CSV_PATH}")

    startup_database()
    df = pd.read_csv(CSV_PATH)
    df = df.dropna(how="all").fillna("")

    inserted = 0
    skipped = 0
    for _, row in df.iterrows():
        flight = normalize_flight(row)
        if not flight["source"] or not flight["destination"] or flight["price"] <= 0:
            skipped += 1
            continue
        try:
            flights_collection.insert_one(flight)
            inserted += 1
        except DuplicateKeyError:
            skipped += 1

    print(f"Flight import complete. Inserted: {inserted}. Skipped duplicates/invalid rows: {skipped}.")


if __name__ == "__main__":
    import_flights()
