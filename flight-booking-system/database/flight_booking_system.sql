CREATE DATABASE IF NOT EXISTS flight_booking_system;
USE flight_booking_system;

CREATE TABLE IF NOT EXISTS users (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(120) NOT NULL,
  email VARCHAR(160) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS admins (
  id INT AUTO_INCREMENT PRIMARY KEY,
  email VARCHAR(160) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS flights (
  id INT AUTO_INCREMENT PRIMARY KEY,
  airline VARCHAR(120) NOT NULL,
  source_city VARCHAR(100) NOT NULL,
  destination_city VARCHAR(100) NOT NULL,
  route VARCHAR(255) NOT NULL,
  departure_time TIME NOT NULL,
  arrival_time TIME NOT NULL,
  duration VARCHAR(50) NOT NULL,
  duration_minutes INT NOT NULL,
  total_stops INT NOT NULL DEFAULT 0,
  price DECIMAL(10, 2) NOT NULL,
  date_of_journey DATE NULL,
  additional_info VARCHAR(255) DEFAULT 'No info',
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT chk_flight_price CHECK (price > 0),
  CONSTRAINT chk_flight_stops CHECK (total_stops >= 0)
);

CREATE TABLE IF NOT EXISTS bookings (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  flight_id INT NOT NULL,
  booking_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  status ENUM('Confirmed', 'Cancelled') DEFAULT 'Confirmed',
  cancelled_at TIMESTAMP NULL,
  CONSTRAINT fk_bookings_user
    FOREIGN KEY (user_id) REFERENCES users(id)
    ON DELETE CASCADE,
  CONSTRAINT fk_bookings_flight
    FOREIGN KEY (flight_id) REFERENCES flights(id)
    ON DELETE CASCADE
);

CREATE INDEX idx_flights_route
ON flights (source_city, destination_city);

CREATE INDEX idx_flights_filters
ON flights (airline, total_stops, price, duration_minutes);

CREATE INDEX idx_bookings_user
ON bookings (user_id, booking_date);

INSERT INTO admins (email, password_hash)
VALUES
  ('admin@gmail.com', 'admin123')
ON DUPLICATE KEY UPDATE email = VALUES(email);

INSERT INTO flights
  (airline, source_city, destination_city, route, departure_time, arrival_time, duration, duration_minutes, total_stops, price, date_of_journey, additional_info)
VALUES
  ('Air India', 'Delhi', 'Mumbai', 'DEL-MUM', '10:30:00', '12:45:00', '2h 15min', 135, 0, 6500.00, '2026-06-10', 'No info'),
  ('IndiGo', 'Delhi', 'Bangalore', 'DEL-BAN', '08:00:00', '10:45:00', '2h 45min', 165, 0, 7200.00, '2026-06-12', 'New aircraft'),
  ('Vistara', 'Mumbai', 'Kolkata', 'MUM-KOL', '14:15:00', '17:05:00', '2h 50min', 170, 0, 8100.00, '2026-06-15', 'Business class available'),
  ('SpiceJet', 'Delhi', 'Bangalore', 'DEL-PUN-BAN', '19:20:00', '23:55:00', '4h 35min', 275, 1, 5400.00, '2026-06-12', '1 Long layover')
ON DUPLICATE KEY UPDATE airline = VALUES(airline);
