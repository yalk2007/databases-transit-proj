-- Loads clean/*.csv into the publictransit database.
-- Run create_database_publictransit.sql first, then this file, from the repo's top folder:
--     mysql --local-infile=1 -u root -p < load_data_publictransit.sql
-- The server must allow it once: SET GLOBAL local_infile = 1;
-- MySQL Workbench: add OPT_LOCAL_INFILE=1 under the connection's Advanced > Others, and
-- replace 'clean/' below with the full path to the clean folder.
-- Tables load parents before children so every foreign key already exists.
-- Empty CSV fields become NULL (without NULLIF, MySQL would store 0 or reject the row).

use publictransit;

load data local infile 'clean/transit_mode.csv'
into table transit_mode
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@mode_id, @mode_name)
set mode_id = nullif(@mode_id, ''),
    mode_name = nullif(@mode_name, '');

load data local infile 'clean/neighborhood.csv'
into table neighborhood
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@neighborhood_id, @name)
set neighborhood_id = nullif(@neighborhood_id, ''),
    name = nullif(@name, '');

load data local infile 'clean/census_tract.csv'
into table census_tract
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@tract_id, @neighborhood_id, @tract_name, @land_area_sq_mi)
set tract_id = nullif(@tract_id, ''),
    neighborhood_id = nullif(@neighborhood_id, ''),
    tract_name = nullif(@tract_name, ''),
    land_area_sq_mi = nullif(@land_area_sq_mi, '');

load data local infile 'clean/tract_demographic.csv'
into table tract_demographic
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@demographic_id, @tract_id, @survey_year, @total_population, @median_income, @median_age, @pct_white, @pct_black, @pct_hispanic, @pct_asian, @pct_no_vehicle, @pct_commute_transit)
set demographic_id = nullif(@demographic_id, ''),
    tract_id = nullif(@tract_id, ''),
    survey_year = nullif(@survey_year, ''),
    total_population = nullif(@total_population, ''),
    median_income = nullif(@median_income, ''),
    median_age = nullif(@median_age, ''),
    pct_white = nullif(@pct_white, ''),
    pct_black = nullif(@pct_black, ''),
    pct_hispanic = nullif(@pct_hispanic, ''),
    pct_asian = nullif(@pct_asian, ''),
    pct_no_vehicle = nullif(@pct_no_vehicle, ''),
    pct_commute_transit = nullif(@pct_commute_transit, '');

load data local infile 'clean/fare_schedule.csv'
into table fare_schedule
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@fare_id, @mode_id, @fare_type, @price, @effective_start, @effective_end)
set fare_id = nullif(@fare_id, ''),
    mode_id = nullif(@mode_id, ''),
    fare_type = nullif(@fare_type, ''),
    price = nullif(@price, ''),
    effective_start = nullif(@effective_start, ''),
    effective_end = nullif(@effective_end, '');

load data local infile 'clean/route.csv'
into table route
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@route_id, @mode_id, @route_name)
set route_id = nullif(@route_id, ''),
    mode_id = nullif(@mode_id, ''),
    route_name = nullif(@route_name, '');

load data local infile 'clean/route_ridership.csv'
into table route_ridership
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@ridership_id, @route_id, @period_start, @average_weekday_riders, @total_riders)
set ridership_id = nullif(@ridership_id, ''),
    route_id = nullif(@route_id, ''),
    period_start = nullif(@period_start, ''),
    average_weekday_riders = nullif(@average_weekday_riders, ''),
    total_riders = nullif(@total_riders, '');

load data local infile 'clean/station.csv'
into table station
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@station_id, @mode_id, @tract_id, @station_name, @latitude, @longitude, @is_accessible)
set station_id = nullif(@station_id, ''),
    mode_id = nullif(@mode_id, ''),
    tract_id = nullif(@tract_id, ''),
    station_name = nullif(@station_name, ''),
    latitude = round(nullif(@latitude, ''), 6),
    longitude = round(nullif(@longitude, ''), 6),
    is_accessible = nullif(@is_accessible, '');

load data local infile 'clean/route_station.csv'
into table route_station
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@route_station_id, @route_id, @station_id, @stop_sequence)
set route_station_id = nullif(@route_station_id, ''),
    route_id = nullif(@route_id, ''),
    station_id = nullif(@station_id, ''),
    stop_sequence = nullif(@stop_sequence, '');

load data local infile 'clean/bike_usage.csv'
into table bike_usage
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@bike_usage_id, @station_id, @period_start, @trips_started, @trips_ended)
set bike_usage_id = nullif(@bike_usage_id, ''),
    station_id = nullif(@station_id, ''),
    period_start = nullif(@period_start, ''),
    trips_started = nullif(@trips_started, ''),
    trips_ended = nullif(@trips_ended, '');

load data local infile 'clean/collision_type.csv'
into table collision_type
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@type_code, @type_name)
set type_code = nullif(@type_code, ''),
    type_name = nullif(@type_name, '');

load data local infile 'clean/collision.csv'
into table collision
fields terminated by ',' optionally enclosed by '"'
lines terminated by '\n'
ignore 1 lines
(@collision_id, @tract_id, @nearest_station_id, @occurred_at, @collision_type, @latitude, @longitude)
set collision_id = nullif(@collision_id, ''),
    tract_id = nullif(@tract_id, ''),
    nearest_station_id = nullif(@nearest_station_id, ''),
    occurred_at = nullif(@occurred_at, ''),
    collision_type = nullif(@collision_type, ''),
    latitude = round(nullif(@latitude, ''), 6),
    longitude = round(nullif(@longitude, ''), 6);

-- row counts; compare with the CSV line counts minus the header
select 'transit_mode' as table_name, count(*) as row_count from transit_mode
union all
select 'neighborhood' as table_name, count(*) as row_count from neighborhood
union all
select 'census_tract' as table_name, count(*) as row_count from census_tract
union all
select 'tract_demographic' as table_name, count(*) as row_count from tract_demographic
union all
select 'fare_schedule' as table_name, count(*) as row_count from fare_schedule
union all
select 'route' as table_name, count(*) as row_count from route
union all
select 'route_ridership' as table_name, count(*) as row_count from route_ridership
union all
select 'station' as table_name, count(*) as row_count from station
union all
select 'route_station' as table_name, count(*) as row_count from route_station
union all
select 'bike_usage' as table_name, count(*) as row_count from bike_usage
union all
select 'collision' as table_name, count(*) as row_count from collision
union all
select 'collision_type' as table_name, count(*) as row_count from collision_type;

-- spot check: crashes per neighborhood with the nearest station's mode
select n.name as neighborhood, m.mode_name as nearest_station_mode, count(*) as collisions
from collision c
join census_tract ct on ct.tract_id = c.tract_id
join neighborhood n on n.neighborhood_id = ct.neighborhood_id
join station s on s.station_id = c.nearest_station_id
join transit_mode m on m.mode_id = s.mode_id
group by n.name, m.mode_name
order by collisions desc
limit 10;

