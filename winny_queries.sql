USE publictransit;
-- 16. -- 
select n.name, sum(case when year(b.period_start) = 2019 then b.trips_started else 0 end) as trips_2019, 
			sum(case when year(b.period_start) = 2024 then b.trips_started else 0 end) as trips_2024,
			sum(case when year(b.period_start) = 2024 then b.trips_started else 0 end) -
            sum(case when year(b.period_start) = 2019 then b.trips_started else 0 end) as growth
from bike_usage b 
join station s on b.station_id = s.station_id
join census_tract ct on s.tract_id = ct.tract_id
join neighborhood n on ct.neighborhood_id = n.neighborhood_id
group by n.name 
order by trips_2024 desc; 
-- downtown had most of the trips in 2014, as well all the neighborhoods grew -- 
-- 17 -- 
select n.name, count(*) as inacessible_stations
from station s 
join census_tract ct on s.tract_id = ct.tract_id
join neighborhood n on ct.neighborhood_id = n.neighborhood_id
where s.mode_id = 1 and s.is_accessible = 0 
group by n.name
order by inacessible_stations desc ;
-- brightion (6), mission hill(4)  had the most subway stations not acessible 
-- 18 -- 
select n.name, td.tract_id, total_population, pct_no_vehicle
from tract_demographic td 
join census_tract ct on td.tract_id = ct.tract_id 
join neighborhood n on ct.neighborhood_id = n.neighborhood_id
where survey_year = 2024 and total_population >= 1000 and pct_no_vehicle >= 40 
						 and td.tract_id not in (select tract_id 
												from station 
												where mode_id in  (1,2,3,4))
order by pct_no_vehicle desc
; 
-- 46 tracts, most are dense central areas -- 
-- 19 -- 
select m.mode_name, 
			avg(case when rr.period_start < '2019-07-01' then rr.average_weekday_riders end) as avg_before,
            avg(case when rr.period_start >= '2019-07-01' then rr.average_weekday_riders end) as avg_after,
			round (100 * (avg(case when rr.period_start < '2019-07-01' then rr.average_weekday_riders end)
            - avg(case when rr.period_start >= '2019-07-01' then rr.average_weekday_riders end))
			/ avg(case when rr.period_start < '2019-07-01' then rr.average_weekday_riders end), 1) as pct_change
from route_ridership rr
join route r on rr.route_id = r.route_id
join transit_mode m on r.mode_id = m.mode_id
where r.mode_id in (1, 2) and rr.period_start between '2018-07-01' and '2020-02-01'
group by m.mode_name
; 
-- no drops, its the same as bus (+1.5%)-- 
-- 20 -- 
select case when td.median_income < (select avg (median_income) 
										from tract_demographic 
                                        where survey_year = 2024) 
		then 'lower income' else 'high income' end as income_group,
        count(*) as crashes, count(distinct c.tract_id) as tracts,
        round(count(*) / count(distinct c.tract_id), 1) as crashes_per_tract
from collision c
join  tract_demographic td on c.tract_id = td.tract_id
where c.collision_type in ('ped', 'bike') and td.survey_year = 2024 and td.median_income is not null 
group by income_group
; 
-- lower income tract are 64 v. 47 per tract 
