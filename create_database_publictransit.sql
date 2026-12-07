drop database if exists publictransit;
create database publictransit;

use publictransit;

-- 1. transit_mode table
-- includes 'The RIDE' as its own mode alongside subway, bus, commuter rail, ferry, Bluebikes
create table transit_mode (
    mode_id int auto_increment primary key,
    mode_name varchar(50) not null unique
);

-- 2. neighborhood table
create table neighborhood (
    neighborhood_id int auto_increment primary key,
    name varchar(100) not null unique
);

-- 3. census_tract table
-- a tract spanning two neighborhoods is assigned to the one it overlaps most by area
create table census_tract (
    tract_id varchar(11) primary key,
    neighborhood_id int not null,
    tract_name varchar(50),
    land_area_sq_mi decimal(8, 4),
    constraint fk_tract_neighborhood
        foreign key (neighborhood_id) references neighborhood(neighborhood_id)
);

-- 4. tract_demographic table
create table tract_demographic (
    demographic_id int auto_increment primary key,
    tract_id varchar(11) not null,
    survey_year year not null,
    total_population int,
    median_income decimal(12, 2),
    median_age decimal(5, 2),
    pct_white decimal(5, 2),
    pct_black decimal(5, 2),
    pct_hispanic decimal(5, 2),
    pct_asian decimal(5, 2),
    pct_no_vehicle decimal(5, 2),
    pct_commute_transit decimal(5, 2),
    unique (tract_id, survey_year),
    constraint fk_demo_tract
        foreign key (tract_id) references census_tract(tract_id)
);

-- 5. fare_schedule table
create table fare_schedule (
    fare_id int auto_increment primary key,
    mode_id int not null,
    fare_type varchar(50) not null,
    price decimal(6, 2) not null,
    effective_start date not null,
    effective_end date,
    constraint fk_fare_mode
        foreign key (mode_id) references transit_mode(mode_id)
);

-- 6. route table
-- The RIDE is stored as a single route under the 'The RIDE' mode
create table route (
    route_id int auto_increment primary key,
    mode_id int not null,
    route_name varchar(100) not null,
    constraint fk_route_mode
        foreign key (mode_id) references transit_mode(mode_id)
);

-- 7. route_ridership table (also holds The RIDE's systemwide ridership)
create table route_ridership (
    ridership_id int auto_increment primary key,
    route_id int not null,
    period_start date not null,
    average_weekday_riders int,
    total_riders int,
    constraint fk_ridership_route
        foreign key (route_id) references route(route_id)
);

-- 8. station table
create table station (
    station_id int auto_increment primary key,
    mode_id int not null,
    tract_id varchar(11) not null,
    station_name varchar(150) not null,
    latitude decimal(9, 6),
    longitude decimal(9, 6),
    is_accessible tinyint,
    constraint fk_station_mode
        foreign key (mode_id) references transit_mode(mode_id),
    constraint fk_station_tract
        foreign key (tract_id) references census_tract(tract_id)
);

-- 9. route_station table
create table route_station (
    route_station_id int auto_increment primary key,
    route_id int not null,
    station_id int not null,
    stop_sequence int,
    unique (route_id, station_id),
    constraint fk_rs_route
        foreign key (route_id) references route(route_id),
    constraint fk_rs_station
        foreign key (station_id) references station(station_id)
);

-- 10. bike_usage table
create table bike_usage (
    bike_usage_id int auto_increment primary key,
    station_id int not null,
    period_start date not null,
    trips_started int,
    trips_ended int,
    constraint fk_bike_station
        foreign key (station_id) references station(station_id)
);

-- 11. collision type table 
create table collision_type (
    type_code varchar(10) primary key,
    type_name varchar(50) not null unique
);

-- 12. collision table
create table collision (
    collision_id int auto_increment primary key,
    tract_id varchar(11),
    nearest_station_id int,
    occurred_at datetime not null,
    collision_type varchar(50),
    latitude decimal(9, 6),
    longitude decimal(9, 6),
    constraint fk_collision_tract
        foreign key (tract_id) references census_tract(tract_id),
    constraint fk_collision_station
        foreign key (nearest_station_id) references station(station_id), 
    constraint fk_collision_type
        foreign key (collision_type) references collision_type(type_code)
);
