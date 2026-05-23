from typing import Optional
from pydantic import BaseModel, Field


class FlightBase(BaseModel):
    airline: str = Field(..., min_length=2, max_length=80)
    source: str = Field(..., min_length=2, max_length=80)
    destination: str = Field(..., min_length=2, max_length=80)
    route: Optional[str] = Field(default=None, max_length=200)
    departure_time: str = Field(..., min_length=3, max_length=20)
    arrival_time: str = Field(..., min_length=3, max_length=20)
    duration: str = Field(..., min_length=2, max_length=40)
    stops: int = Field(0, ge=0, le=10)
    price: int = Field(..., ge=1)
    date_of_journey: Optional[str] = ""
    additional_info: Optional[str] = "No info"


class FlightCreate(FlightBase):
    pass


class FlightUpdate(BaseModel):
    airline: Optional[str] = Field(default=None, min_length=2, max_length=80)
    source: Optional[str] = Field(default=None, min_length=2, max_length=80)
    destination: Optional[str] = Field(default=None, min_length=2, max_length=80)
    route: Optional[str] = Field(default=None, max_length=200)
    departure_time: Optional[str] = Field(default=None, min_length=3, max_length=20)
    arrival_time: Optional[str] = Field(default=None, min_length=3, max_length=20)
    duration: Optional[str] = Field(default=None, min_length=2, max_length=40)
    stops: Optional[int] = Field(default=None, ge=0, le=10)
    price: Optional[int] = Field(default=None, ge=1)
    date_of_journey: Optional[str] = None
    additional_info: Optional[str] = None
