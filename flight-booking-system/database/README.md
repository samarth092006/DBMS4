# SQL Database Design

This folder is for DBMS lecture/demo use. It shows the same Flight Booking & Recommendation System as a relational SQL database.

## Files

- `flight_booking_system.sql`: creates database, tables, keys, constraints, indexes, admin, and sample flights.
- `sample_queries.sql`: contains registration, login lookup, flight search, booking, cancellation, recommendation, and admin analytics queries.

## Tables

- `users`: stores registered users.
- `admins`: stores admin login accounts.
- `flights`: stores all flight records.
- `bookings`: stores user flight bookings.

## Relationships

```text
users.id      -> bookings.user_id
flights.id    -> bookings.flight_id
```

## Run In MySQL

```sql
SOURCE C:/Users/samar/OneDrive/Desktop/DBMS/flight-booking-system/database/flight_booking_system.sql;
SOURCE C:/Users/samar/OneDrive/Desktop/DBMS/flight-booking-system/database/sample_queries.sql;
```

## Important Note

The current FastAPI backend was originally built for MongoDB as requested. These SQL files are added so you can present the DBMS schema in a classic SQL format during your lecture.
