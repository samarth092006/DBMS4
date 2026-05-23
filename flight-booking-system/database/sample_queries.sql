USE flight_booking_system;

-- Register user
INSERT INTO users (name, email, password_hash)
VALUES ('Samarth', 'samarth@gmail.com', 'bcrypt_hashed_password');

-- User login check
SELECT id, name, email, password_hash
FROM users
WHERE email = 'samarth@gmail.com';

-- Search flights from Delhi to Bangalore
SELECT *
FROM flights
WHERE source_city = 'Delhi'
  AND destination_city = 'Bangalore';

-- Search with filters
SELECT *
FROM flights
WHERE source_city = 'Delhi'
  AND destination_city = 'Bangalore'
  AND airline = 'IndiGo'
  AND total_stops = 0
  AND price <= 10000
  AND duration_minutes <= 180
ORDER BY price ASC;

-- Cheapest flight recommendation
SELECT *
FROM flights
WHERE source_city = 'Delhi'
  AND destination_city = 'Bangalore'
ORDER BY price ASC
LIMIT 1;

-- Fastest flight recommendation
SELECT *
FROM flights
WHERE source_city = 'Delhi'
  AND destination_city = 'Bangalore'
ORDER BY duration_minutes ASC
LIMIT 1;

-- Best overall recommendation
SELECT *,
  ((price * 0.45) + (duration_minutes * 0.40) + (total_stops * 100 * 0.15)) AS recommendation_score
FROM flights
WHERE source_city = 'Delhi'
  AND destination_city = 'Bangalore'
ORDER BY recommendation_score ASC
LIMIT 1;

-- Book a flight
INSERT INTO bookings (user_id, flight_id, status)
VALUES (1, 2, 'Confirmed');

-- User booking history
SELECT
  b.id AS booking_id,
  b.status,
  b.booking_date,
  f.airline,
  f.source_city,
  f.destination_city,
  f.departure_time,
  f.arrival_time,
  f.price
FROM bookings b
JOIN flights f ON b.flight_id = f.id
WHERE b.user_id = 1
ORDER BY b.booking_date DESC;

-- Cancel booking
UPDATE bookings
SET status = 'Cancelled',
    cancelled_at = CURRENT_TIMESTAMP
WHERE id = 1;

-- Admin adds flight
INSERT INTO flights
  (airline, source_city, destination_city, route, departure_time, arrival_time, duration, duration_minutes, total_stops, price, date_of_journey, additional_info)
VALUES
  ('Akasa Air', 'Pune', 'Delhi', 'PUN-DEL', '09:15:00', '11:30:00', '2h 15min', 135, 0, 5900.00, '2026-07-01', 'Limited seats');

-- Admin updates flight
UPDATE flights
SET price = 6200.00,
    updated_at = CURRENT_TIMESTAMP
WHERE id = 5;

-- Admin deletes flight
DELETE FROM flights
WHERE id = 5;

-- Admin analytics: most booked airline
SELECT
  f.airline,
  COUNT(*) AS total_bookings
FROM bookings b
JOIN flights f ON b.flight_id = f.id
WHERE b.status = 'Confirmed'
GROUP BY f.airline
ORDER BY total_bookings DESC;

-- Admin analytics: popular destination
SELECT
  f.destination_city,
  COUNT(*) AS total_bookings
FROM bookings b
JOIN flights f ON b.flight_id = f.id
WHERE b.status = 'Confirmed'
GROUP BY f.destination_city
ORDER BY total_bookings DESC;

-- Admin analytics: average ticket price
SELECT AVG(price) AS average_ticket_price
FROM flights;

-- Admin analytics: total bookings
SELECT COUNT(*) AS total_bookings
FROM bookings;
