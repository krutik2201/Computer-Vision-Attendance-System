-- Data Warehouse Schema
CREATE SCHEMA IF NOT EXISTS warehouse;

-- Dimension: Users
CREATE TABLE IF NOT EXISTS warehouse.dim_users (
    user_id UUID PRIMARY KEY,
    full_name VARCHAR(200),
    email VARCHAR(255),
    role VARCHAR(50),
    department VARCHAR(150),
    is_active BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Dimension: Cameras
CREATE TABLE IF NOT EXISTS warehouse.dim_cameras (
    camera_id UUID PRIMARY KEY,
    name VARCHAR(150),
    location VARCHAR(255),
    status VARCHAR(30),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Dimension: Time
CREATE TABLE IF NOT EXISTS warehouse.dim_time (
    date_id DATE PRIMARY KEY,
    year INT,
    month INT,
    day INT,
    day_of_week INT,
    is_weekend BOOLEAN
);

-- Fact: Attendance
CREATE TABLE IF NOT EXISTS warehouse.fact_attendance (
    attendance_id UUID PRIMARY KEY,
    user_id UUID REFERENCES warehouse.dim_users(user_id),
    date DATE REFERENCES warehouse.dim_time(date_id),
    check_in_time TIMESTAMP WITH TIME ZONE,
    check_out_time TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20),
    duration_minutes INT,
    is_late BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Fact: Recognition Events (Aggregated or raw for ML feedback)
CREATE TABLE IF NOT EXISTS warehouse.fact_recognition_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES warehouse.dim_users(user_id),
    camera_id UUID REFERENCES warehouse.dim_cameras(camera_id),
    timestamp TIMESTAMP WITH TIME ZONE,
    result VARCHAR(30),
    confidence FLOAT,
    processing_time_ms INT
);

-- Indexes for performance
CREATE INDEX idx_fact_attendance_user_date ON warehouse.fact_attendance(user_id, date);
CREATE INDEX idx_fact_rec_events_user_time ON warehouse.fact_recognition_events(user_id, timestamp);
CREATE INDEX idx_fact_rec_events_camera ON warehouse.fact_recognition_events(camera_id);
