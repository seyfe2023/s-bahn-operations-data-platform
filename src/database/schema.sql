CREATE TABLE routes (
    route_id VARCHAR(50) PRIMARY KEY,
    route_short_name VARCHAR(20) NOT NULL,
    route_type VARCHAR(10) NOT NULL,
    transport_mode VARCHAR(30) NOT NULL
);

CREATE TABLE trips (
    trip_id VARCHAR(50) PRIMARY KEY,
    route_id VARCHAR(50) NOT NULL,
    service_id VARCHAR(50),
    trip_headsign TEXT,
    direction_id SMALLINT,

    CONSTRAINT fk_trips_routes
        FOREIGN KEY (route_id)
        REFERENCES routes(route_id)
);

CREATE TABLE stops (
    stop_id VARCHAR(100) PRIMARY KEY,
    stop_name TEXT NOT NULL,
    stop_lat NUMERIC(12, 9),
    stop_lon NUMERIC(12, 9),
    location_type SMALLINT,
    parent_station VARCHAR(100),
    platform_code VARCHAR(30),

    CONSTRAINT fk_stops_parent
        FOREIGN KEY (parent_station)
        REFERENCES stops(stop_id)
);

CREATE TABLE stop_times (
    trip_id VARCHAR(50) NOT NULL,
    stop_id VARCHAR(100) NOT NULL,
    stop_sequence INTEGER NOT NULL,
    arrival_time VARCHAR(8) NOT NULL,
    departure_time VARCHAR(8) NOT NULL,
    pickup_type SMALLINT,
    drop_off_type SMALLINT,
    stop_headsign TEXT,

    CONSTRAINT pk_stop_times
        PRIMARY KEY (trip_id, stop_sequence),

    CONSTRAINT fk_stop_times_trips
        FOREIGN KEY (trip_id)
        REFERENCES trips(trip_id),

    CONSTRAINT fk_stop_times_stops
        FOREIGN KEY (stop_id)
        REFERENCES stops(stop_id)
);