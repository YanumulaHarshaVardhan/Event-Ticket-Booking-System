-- Automatically create the dedicated test database alongside the dev database
-- when PostgreSQL initializes via Docker Compose.
SELECT 'CREATE DATABASE event_booking_test'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'event_booking_test')\gexec
