drop database if exists publictransit;
create database if not exists publictransit;

use publictransit;

drop table if exists maintenance_event;
drop table if exists route_station;
drop table if exists route_ridership;
drop table if exists route;
drop table if exists bike_usage;
drop table if exists collision;
drop table if exists station;
drop table if exists fare_evasion;
drop table if exists fare_schedule;
drop table if exists transit_mode;
drop table if exists tract_demographic;
drop table if exists census_tract;
drop table if exists ride_usage;
drop table if exists neighborhood;

-- 1. transit_mode table
create table transit_mode (
    mode_id int auto_increment primary key,
    mode_name varchar(50) not null
);

-- 2. neighborhood table
create table neighborhood (
    neighborhood_id int auto_increment primary key,
    name varchar(100) not null
);

-- 3. census_tract table
create table census_tract (
    tract_id varchar(11) primary key,
    neighborhood_id int not null,
    tract_name varchar(50),
    land_area_sq_mi decimal(8, 4),
    foreign key (neighborhood_id) references neighborhood(neighborhood_id)
);

-- 4. route table
create table route (
    route_id int auto_increment primary key,
    mode_id int not null,
    route_name varchar(100) not null,
    foreign key (mode_id) references transit_mode(mode_id)
);

-- 5. route_ridership table
create table route_ridership (
    ridership_id int auto_increment primary key,
    route_id int not null,
    period_start date not null,
    average_weekday_riders int,
    total_riders int,
    foreign key (route_id) references route(route_id)
);

-- 6. station table
create table station (
    station_id int auto_increment primary key,
    mode_id int not null,
    tract_id varchar(11) not null,
    station_name varchar(150) not null,
    latitude decimal(9, 6),
    longitude decimal(9, 6),
    is_accessible tinyint,
    foreign key (mode_id) references transit_mode(mode_id),
    foreign key (tract_id) references census_tract(tract_id)
);

-- 7. route_station table
create table route_station (
    route_station_id int auto_increment primary key,
    route_id int not null,
    station_id int not null,
    stop_sequence int,
    foreign key (route_id) references route(route_id),
    foreign key (station_id) references station(station_id)
);

-- 8. maintenance_event table
create table maintenance_event (
    maintenance_id int auto_increment primary key,
    station_id int,
    route_id int,
    start_date date not null,
    end_date date,
    event_type varchar(100),
    description text,
    foreign key (station_id) references station(station_id),
    foreign key (route_id) references route(route_id)
);

-- 9. collision table
create table collision (
    collision_id int auto_increment primary key,
    tract_id varchar(11),
    nearest_station_id int,
    occurred_at datetime,
    collision_type varchar(50),
    latitude decimal(9, 6),
    longitude decimal(9, 6),
    foreign key (tract_id) references census_tract(tract_id),
    foreign key (nearest_station_id) references station(station_id)
);

-- 10. bike_usage table
create table bike_usage (
    bike_usage_id int auto_increment primary key,
    station_id int not null,
    period_start date not null,
    trips_started int,
    trips_ended int,
    foreign key (station_id) references station(station_id)
);

-- 11. tract_demographic table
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
    foreign key (tract_id) references census_tract(tract_id)
);

-- 12. ride_usage table
create table ride_usage (
    ride_usage_id int auto_increment primary key,
    neighborhood_id int not null,
    period_start date not null,
    trip_count int,
    foreign key (neighborhood_id) references neighborhood(neighborhood_id)
);

-- 13. fare_schedule table
create table fare_schedule (
    fare_id int auto_increment primary key,
    mode_id int not null,
    fare_type varchar(50),
    price decimal(6, 2),
    effective_start date,
    effective_end date,
    foreign key (mode_id) references transit_mode(mode_id)
);

-- 14. fare_evasion table
create table fare_evasion (
    evasion_id int auto_increment primary key,
    mode_id int not null,
    station_id int,
    period_start date not null,
    evasion_count int,
    evasion_rate_pct decimal(5, 2),
    foreign key (mode_id) references transit_mode(mode_id),
    foreign key (station_id) references station(station_id)
);