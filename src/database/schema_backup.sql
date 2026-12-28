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