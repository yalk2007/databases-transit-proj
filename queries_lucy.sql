-- Run after create_database_publictransit.sql and load_data_publictransit.sql.
--
-- All five queries share one grouping of tracts, defined once in the tract_access view:
--   'Rail'           a subway (mode 1) or commuter rail (mode 3) station in the tract
--   'Bluebikes only' no rail station, but at least one Bluebikes dock (mode 5)
--   'No stations'    no station of any kind
-- (No tract has only a bus or ferry station, so these three levels cover every tract.)
--
-- Population figures use the 2024 ACS 5-year estimates. Tracts with no residents
-- (Harbor Islands, parks, the airport) are left out of per-resident rates.
--
-- Limitation: access means a station inside the tract's boundary, not walking distance.
-- A tract next to a station counts as having none. For example, North End, Beacon Hill
-- and Chinatown show 0% rail access although stations sit just across their tract lines.

use publictransit;

-- Access level for every tract
create or replace view tract_access as
select ct.tract_id,
       ct.neighborhood_id,
       case
           when sum(s.mode_id in (1, 3)) > 0 then 'Rail'
           when sum(s.mode_id = 5) > 0 then 'Bluebikes only'
           else 'No stations'
       end as access_level
from census_tract ct
left join station s on s.tract_id = ct.tract_id
group by ct.tract_id, ct.neighborhood_id;

-- Pedestrian and bike collisions per 1,000 residents per year, 2015-2025
-- (2026 is left out because the year isn't over). Used by queries 3 and 5.
create or replace view tract_collision_rate as
select ta.tract_id,
       ta.access_level,
       td.total_population,
       count(c.collision_id) as ped_bike_collisions,
       count(c.collision_id) / 11 / td.total_population * 1000 as collisions_per_1000_per_year
from tract_access ta
join tract_demographic td on td.tract_id = ta.tract_id and td.survey_year = 2024
left join collision c on c.tract_id = ta.tract_id
                     and c.collision_type in ('ped', 'bike')
                     and year(c.occurred_at) between 2015 and 2025
where td.total_population > 0
group by ta.tract_id, ta.access_level, td.total_population;


-- 1. What share of each neighborhood's residents live in census tracts with a subway or
--    commuter rail station, only Bluebikes docks, or no transit stations at all?
select n.name as neighborhood,
       sum(td.total_population) as residents,
       round(100 * sum(case when ta.access_level = 'Rail' then td.total_population else 0 end)
             / sum(td.total_population), 1) as pct_rail,
       round(100 * sum(case when ta.access_level = 'Bluebikes only' then td.total_population else 0 end)
             / sum(td.total_population), 1) as pct_bluebikes_only,
       round(100 * sum(case when ta.access_level = 'No stations' then td.total_population else 0 end)
             / sum(td.total_population), 1) as pct_no_stations
from tract_access ta
join neighborhood n on n.neighborhood_id = ta.neighborhood_id
join tract_demographic td on td.tract_id = ta.tract_id and td.survey_year = 2024
where td.total_population > 0
group by n.name
order by pct_rail asc, residents desc;


-- 2. How does the share of workers who commute by public transit compare between tracts
--    with a subway or commuter rail station, tracts with only Bluebikes docks, and tracts
--    with no stations?
-- Weighted by population so a tiny tract doesn't count as much as a large one.
select ta.access_level,
       count(*) as tracts,
       sum(td.total_population) as residents,
       round(sum(td.pct_commute_transit * td.total_population) / sum(td.total_population), 1)
           as pct_commute_transit
from tract_access ta
join tract_demographic td on td.tract_id = ta.tract_id and td.survey_year = 2024
where td.total_population > 0
  and td.pct_commute_transit is not null
group by ta.access_level
order by pct_commute_transit desc;


-- 3. Do tracts with no subway or commuter rail station have a higher rate of pedestrian
--    and bike collisions per 1,000 residents than tracts with a station?
-- The rate for each group is its total collisions over its total residents, so small
-- tracts with few residents (e.g. downtown) don't skew the result.
select case when access_level = 'Rail' then 'Rail station'
            else 'No rail station' end as rail_access,
       count(*) as tracts,
       sum(total_population) as residents,
       sum(ped_bike_collisions) as ped_bike_collisions_2015_2025,
       round(sum(ped_bike_collisions) / 11 / sum(total_population) * 1000, 2)
           as collisions_per_1000_per_year
from tract_collision_rate
group by rail_access
order by collisions_per_1000_per_year desc;


-- 4. Between 2020 and 2024, did the share of workers commuting by public transit change
--    more in tracts with a subway or commuter rail station than in tracts without one?
-- Each tract's change is its 2024 share minus its 2020 share (in percentage points).
select case when ta.access_level = 'Rail' then 'Rail station'
            else 'No rail station' end as rail_access,
       count(*) as tracts,
       round(avg(d20.pct_commute_transit), 1) as avg_pct_transit_2020,
       round(avg(d24.pct_commute_transit), 1) as avg_pct_transit_2024,
       round(avg(d24.pct_commute_transit - d20.pct_commute_transit), 1) as avg_change_pct_points
from tract_access ta
join tract_demographic d20 on d20.tract_id = ta.tract_id and d20.survey_year = 2020
join tract_demographic d24 on d24.tract_id = ta.tract_id and d24.survey_year = 2024
where d20.pct_commute_transit is not null
  and d24.pct_commute_transit is not null
group by rail_access
order by avg_change_pct_points;


-- 5. Which 10 tracts have no subway or commuter rail station but have both an
--    above-average share of transit commuters and an above-average rate of pedestrian
--    and bike collisions?
-- Only tracts with at least 1,000 residents count: in tiny tracts (parks, the
-- Arboretum) a handful of crashes produces an extreme per-resident rate.
-- "Average" is across those same tracts. Ranked by collision rate.
with city_avg as (
    select avg(td.pct_commute_transit) as avg_pct_transit,
           avg(tcr.collisions_per_1000_per_year) as avg_collision_rate
    from tract_collision_rate tcr
    join tract_demographic td on td.tract_id = tcr.tract_id and td.survey_year = 2024
    where tcr.total_population >= 1000
)
select tcr.tract_id,
       ct.tract_name,
       n.name as neighborhood,
       tcr.access_level,
       tcr.total_population,
       td.pct_commute_transit,
       round(tcr.collisions_per_1000_per_year, 2) as collisions_per_1000_per_year
from tract_collision_rate tcr
join census_tract ct on ct.tract_id = tcr.tract_id
join neighborhood n on n.neighborhood_id = ct.neighborhood_id
join tract_demographic td on td.tract_id = tcr.tract_id and td.survey_year = 2024
cross join city_avg
where tcr.access_level <> 'Rail'
  and tcr.total_population >= 1000
  and td.pct_commute_transit > city_avg.avg_pct_transit
  and tcr.collisions_per_1000_per_year > city_avg.avg_collision_rate
order by tcr.collisions_per_1000_per_year desc
limit 10;
