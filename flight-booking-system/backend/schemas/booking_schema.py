from pydantic import BaseModel, Field


class BookingCreate(BaseModel):
    flight_id: str = Field(..., min_length=24, max_length=24)


class BookingResponse(BaseModel):
    id: str
    user_id: str
    flight_id: str
    booking_date: str
    status: str
    flight: dict | None = None
