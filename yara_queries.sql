-- Yara Alkhalifa
-- CS3200 Final Project
-- 5 Queries

use publictransit;

-- 6. How did collisions change year over year for each mode?
-- (2026 left out because it is incomplete)
with yearly as (
    select ct.type_name as collision_mode, year(c.occurred_at) as crash_year, count(*) as collisions
    from collision c
    join collision_type ct on ct.type_code = c.collision_type
    where year(c.occurred_at) <= 2025
    group by ct.type_name, year(c.occurred_at)
)
select collision_mode, crash_year, collisions,
       round(100.0 * (collisions - lag(collisions) over w) / lag(collisions) over w, 1) as pct_change
from yearly
window w as (partition by collision_mode order by crash_year)
order by collision_mode, crash_year;

-- 7. Which neighborhoods had the most pedestrian and bike collisions in 2024,
-- in total and per 1,000 residents?
select n.name as neighborhood,
       sum(c.collision_type = 'ped')  as ped_collisions,
       sum(c.collision_type = 'bike') as bike_collisions,
       count(*) as total,
       round(1000.0 * count(*) / p.residents, 2) as per_1000_residents
from collision c
join census_tract ct on ct.tract_id = c.tract_id
join neighborhood n on n.neighborhood_id = ct.neighborhood_id
join (
    select ct2.neighborhood_id, sum(td.total_population) as residents
    from tract_demographic td
    join census_tract ct2 on ct2.tract_id = td.tract_id
    where td.survey_year = 2024
    group by ct2.neighborhood_id
) p on p.neighborhood_id = n.neighborhood_id
where c.collision_type in ('ped', 'bike') and year(c.occurred_at) = 2024
group by n.neighborhood_id, n.name, p.residents
order by total desc
limit 10;

-- 8. Which 10 Bluebikes stations had the most trips in 2024, and where are they?
select s.station_name, n.name as neighborhood, sum(b.trips_started) as trips_2024
from bike_usage b
join station s on s.station_id = b.station_id
join census_tract ct on ct.tract_id = s.tract_id
join neighborhood n on n.neighborhood_id = ct.neighborhood_id
where year(b.period_start) = 2024
group by s.station_id, s.station_name, n.name
order by trips_2024 desc
limit 10;

-- 9. Do neighborhoods with more rail stations have a higher share of transit commuters?
-- (rail = subway or commuter rail, population-weighted transit share)
select n.name as neighborhood,
       (select count(*)
        from station s
        join census_tract ct2 on ct2.tract_id = s.tract_id
        where ct2.neighborhood_id = n.neighborhood_id
          and s.mode_id in (1, 3)) as rail_stations,
       round(sum(td.pct_commute_transit * td.total_population) / sum(td.total_population), 1) as pct_commute_transit
from neighborhood n
join census_tract ct on ct.neighborhood_id = n.neighborhood_id
join tract_demographic td on td.tract_id = ct.tract_id and td.survey_year = 2024
where td.pct_commute_transit is not null and td.total_population > 0
group by n.neighborhood_id, n.name
order by rail_stations desc;

-- 10. Which stations have the most pedestrian and bike collisions nearby?
-- (each collision is linked to its nearest station of any mode within 800 m)
select s.station_name, m.mode_name, count(*) as ped_bike_collisions
from collision c
join station s on s.station_id = c.nearest_station_id
join transit_mode m on m.mode_id = s.mode_id
where c.collision_type in ('ped', 'bike')
group by s.station_id, s.station_name, m.mode_name
order by ped_bike_collisions desc
limit 10;
