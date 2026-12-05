-- Lainey Tsai
-- CS3200 Final Project
-- 5 Queries

use publictransit;

-- 1. What hours of the day do collisions happen the most for each 
-- mode of transportation and how do they compare to each other?
select time, collision_type, collision_count
from (
	select 
		date_format(occurred_at, '%l %p') as time, 
		hour(occurred_at) as hour,
		collision_type, 
		count(*) as collision_count
	from collision
	group by hour, time, collision_type
) as result
order by collision_type, hour;


-- 2. Does the number of stations in a census 
-- tract depend on its population and land area? 
-- Excludes tracts with 0 population
select 
	td.tract_id, 
	td.total_population, 
    cs.land_area_sq_mi, 
    count(s.station_id) as station_count
from census_tract cs
	join tract_demographic td on cs.tract_id = td.tract_id
    left join station s on s.tract_id = cs.tract_id
where td.survey_year = 2024 and total_population != 0
group by 
	td.tract_id, 
    td.total_population,
    cs.land_area_sq_mi
order by station_count desc;


-- 3. How does the average Bluebike usage per station compare
-- between summer (June-August) and winter (December-February)?
-- Using trips_started, December, January, and February of the same calendar year
select 
	year(period_start) as year,
    if(month(period_start) in (6, 7, 8), 'summer', 'winter') as season,
    count(*) as row_count,
    round(avg(trips_started), 1) as avg_trips_started
from bike_usage
where year(period_start) in (2019, 2024)
	and month(period_start) in (6, 7, 8, 12, 1, 2)
group by year, season
order by year, season;
	

-- 4. What percentage of median monthly income does
-- a monthly LinkPass cost in each neighborhood?
select 
	n.name as neighborhood,
	round(avg(td.median_income), 2) as avg_median_income,
    round(
		(select price
		from fare_schedule
		where fare_type like 'Monthly LinkPass%' and effective_end is null)
	/ (avg(td.median_income) / 12) * 100, 2) as percentage_of_monthly_income
from tract_demographic td
	join census_tract cs on td.tract_id = cs.tract_id
	join neighborhood n on cs.neighborhood_id = n.neighborhood_id
where td.survey_year = 2024
group by n.neighborhood_id, n.name
having avg_median_income is not null
order by percentage_of_monthly_income desc;


-- 5. Do majority-white tracts have more stations on average 
-- than tracts where residents are mostly people of color?
select
	if(td.pct_white > 50, 'majority white', 'majority people of color') as racial_group,
    count(distinct cs.tract_id) as tract_count,
    count(s.station_id) as total_stations,
    round(count(s.station_id) / count(distinct cs.tract_id), 2) as avg_stations_per_tract
from census_tract cs
	join tract_demographic td on cs.tract_id = td.tract_id
	left join station s on cs.tract_id = s.tract_id
where td.survey_year = 2024 and td.total_population > 0
group by racial_group;

