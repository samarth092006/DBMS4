# Flight Booking & Recommendation System

A complete DBMS mini project that works like a small flight booking website. Users can register, log in, search flights, filter and sort results, receive cheapest/fastest/best recommendations, book flights, view booking history, and cancel bookings. Admins can manage flights and view analytics powered by MongoDB aggregation pipelines.

## Tech Stack

- Frontend: HTML, CSS, Vanilla JavaScript
- Backend: Python FastAPI
- Database: MongoDB
- Data import: pandas + pymongo
- Authentication: JWT + bcrypt password hashing

## Folder Structure

```text
flight-booking-system/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── config.py
│   ├── import_data.py
│   ├── requirements.txt
│   ├── routers/
│   ├── models/
│   ├── schemas/
│   └── utils/
├── frontend/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── booking.html
│   ├── admin.html
│   ├── css/style.css
│   └── js/
├── dataset/
│   └── flights.csv
└── README.md
```

## MongoDB Setup

1. Install MongoDB Community Server.
2. Start MongoDB locally.
3. The app uses this default connection:

```bash
mongodb://localhost:27017
```

The backend creates database `flightDB` and collections `users`, `flights`, `bookings`, and `admins`. A default admin is seeded automatically:

```text
Email: admin@gmail.com
Password: admin123
```

## SQL DBMS Schema For Lecture

Classic SQL schema files are also included for DBMS presentation:

```text
database/flight_booking_system.sql
database/sample_queries.sql
```

These files contain `CREATE DATABASE`, `CREATE TABLE`, primary keys, foreign keys, indexes, sample inserts, booking queries, recommendation queries, and admin analytics queries.

## Backend Setup

```bash
cd flight-booking-system/backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Optional environment variables:

```bash
set MONGO_URI=mongodb://localhost:27017
set DATABASE_NAME=flightDB
set JWT_SECRET_KEY=replace-this-with-a-strong-secret
```

## Import CSV Data

The real dataset is stored at `dataset/flights.csv`.

```bash
cd flight-booking-system/backend
python import_data.py
```

The importer cleans missing values, normalizes columns, converts stops and duration, avoids duplicate flight imports through a MongoDB unique index, and prints inserted/skipped counts.

## Export MongoDB Data For Lecture

After users register or bookings are confirmed, export MongoDB records to JSON files visible in VS Code:

```bash
cd flight-booking-system/backend
python export_data.py
```

Files are written to:

```text
database/exports/users.json
database/exports/bookings.json
database/exports/flights_sample.json
```

The real database is still MongoDB. These JSON files are only for showing stored data during a lecture.

## Run API Server

```bash
cd flight-booking-system/backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API documentation:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Run Frontend

Open a second terminal:

```bash
cd flight-booking-system/frontend
python -m http.server 5500
```

Then open:

```text
http://localhost:5500
```

## Main API Routes

Authentication:

- `POST /api/auth/register`
- `POST /api/auth/login`
- `POST /api/auth/admin-login`
- `POST /api/auth/logout`

Flights:

- `GET /api/flights/search`
- `GET /api/flights/all`
- `POST /api/flights/add`
- `PUT /api/flights/update/{id}`
- `DELETE /api/flights/delete/{id}`

Bookings:

- `POST /api/bookings/book`
- `GET /api/bookings/my-bookings/{user_id}`
- `DELETE /api/bookings/cancel/{booking_id}`

Admin:

- `GET /api/admin/analytics`
- `GET /api/admin/users`
- `GET /api/admin/bookings`

## Search Examples

```text
GET /api/flights/search?source=Delhi&destination=Bangalore
GET /api/flights/search?source=Delhi&destination=Bangalore&max_price=9000&sort_by=cheapest
GET /api/flights/search?source=Delhi&destination=Bangalore&stops=0&sort_by=fastest
```

## Features

- Secure user registration and login
- JWT protected booking APIs
- Admin login with protected management APIs
- MongoDB duplicate prevention for users and flights
- Flight search by source and destination
- Airline, stops, price, and duration filters
- Cheapest and fastest sorting
- Recommendations for cheapest, fastest, and best overall flights
- Booking confirmation and booking history
- Booking cancellation with status updates
- Admin flight add, update, delete
- Admin users and bookings views
- Analytics using MongoDB aggregation pipelines

## Notes

- The frontend expects the API at `http://localhost:8000`.
- To change it temporarily in the browser console:

```js
localStorage.setItem("apiBase", "http://localhost:8000");
```
