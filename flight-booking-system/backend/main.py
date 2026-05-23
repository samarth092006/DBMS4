from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from config import settings
from database import startup_database
from routers import admin, auth, bookings, flights


app = FastAPI(
    title=settings.APP_NAME,
    description="REST API for a flight search, booking, admin analytics, and recommendation system.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(flights.router)
app.include_router(bookings.router)
app.include_router(admin.router)


@app.on_event("startup")
def on_startup() -> None:
    startup_database()


@app.exception_handler(PyMongoError)
def mongo_exception_handler(_, exc: PyMongoError):
    return JSONResponse(status_code=503, content={"detail": f"Database error: {str(exc)}"})


@app.get("/")
def health_check():
    return {"message": "Flight Booking & Recommendation System API is running", "docs": "/docs", "redoc": "/redoc"}
