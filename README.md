# Boston Public Transit Usage

Raw downloads go in `raw/` (not committed). Scripts in `scripts/` turn them into
`clean/`, one CSV per table in `create_database_publictransit.sql`. Run every script from this top folder.

## 1. Download (put each item in the folder shown, unzipped)

| What | Where to get it | Save to |
|---|---|---|
| 2020 census tract shapefile, Massachusetts | Census TIGER/Line Shapefiles, 2020, Census Tracts | `raw/tracts/` |
| Boston neighborhood boundaries (2020 tract-based version) | data.boston.gov | `raw/neighborhoods/` |
| ACS 5-year tables B01003, B19013, B01002, B03002, B08301, B25044 (Census Tract, Suffolk County, MA), one download per year | data.census.gov | `raw/acs/<table>/` |
| MBTA GTFS feed | MBTA developers / GTFS page | `raw/mbta_gtfs/` |
| Monthly Ridership By Mode and Line | mbta-massdot.opendata.arcgis.com | `raw/mbta_ridership/` |
| Bluebikes station list | bluebikes.com/system-data | `raw/bluebikes_stations/` |
| Bluebikes trip history, years we're comparing | bluebikes.com/system-data | `raw/bluebikes/` |
| Vision Zero Crash Records | data.boston.gov | `raw/crashes/` |

## 2. Install

    pip install pandas geopandas matplotlib   # matplotlib only for scripts/viz_*.py

## 3. Run in this order

    python scripts/01_geography.py        # neighborhood, census_tract
    python scripts/02_demographics.py     # tract_demographic
    python scripts/03_stations_routes.py  # transit_mode, route, station, route_station
    python scripts/04_bike_usage.py       # bike_usage
    python scripts/05_route_ridership.py  # route_ridership
    python scripts/06_collisions.py       # collision

Rerun 04 and 06 whenever 03 changes, since station IDs can shift.

## 4. Load into MySQL

Run from this top folder:

    mysql -u root -p < create_database_publictransit.sql
    mysql --local-infile=1 -u root -p < load_data_publictransit.sql

The server must allow local loads once (`SET GLOBAL local_infile = 1;`). In MySQL Workbench,
add `OPT_LOCAL_INFILE=1` under the connection's Advanced > Others, and use full paths to
`clean/` in the load script. The script ends with row counts to check against the CSVs.

Lines marked `# CHECK` hold column names that may differ in your download; a script
stops with the real column names if one is wrong. `clean/fare_schedule.csv` is filled
in by hand from MBTA fare announcements.

## Rules for the group

- Never edit anything in `raw/`; change the script and rerun it.
- Each script has one owner who regenerates its CSVs.
- Read clean files with pandas (`dtype={'tract_id': str}`); don't save them from Excel.

## Cleaning decisions

- Tracts: 2020 boundaries; each assigned to the neighborhood it overlaps most by area.
- Stations: MBTA parent stations, plus standalone non-bus stops (ferry docks have no parent
  station), + Boston Bluebikes docks; stations outside Boston dropped. Bus stops aren't stations.
- Collisions: nearest station within 800 m, otherwise none. A crash just outside every tract
  (bridges, piers, shoreline) goes to the nearest tract within 150 m; farther ones get no tract. Source times are UTC and are
  stored as Boston local time.
- The RIDE: one mode with one route; systemwide monthly ridership only.
- Ridership: the current "Monthly Ridership By Mode and Line" dataset (July 2018 on), not
  the "(archive)" one. It reports Red, Orange, Blue, Mattapan and The RIDE individually;
  Green Line, Silver Line, bus, commuter rail and ferry come only as totals, so they're
  stored on five combined routes ("Green Line (all branches)", "Bus (all local routes)",
  etc.). The real branches and bus/rail routes have stations but no ridership rows.
  The combined routes don't overlap, so summing ridership by mode is safe; the overlapping
  totals (All Bus, Heavy Rail, Light Rail) are dropped. Before July 2022 Mattapan
  ridership is included in Green Line.
- Bluebikes: trips are matched to the current station list by name. An old Boston name
  whose trip coordinates are within 50 m of a current station counts as that station
  renamed (`NAME_FIXES` in script 04); trips at stations outside Boston are dropped.
- Years compared: ACS 5-year 2020 and 2024 (2020 is the first on 2020 tract boundaries);
  Bluebikes 2019 and 2024.

## Fare sources (`clean/fare_schedule.csv`)

- MBTA, 2016 to 2019, and current MBTA prices (no MBTA fare increase since July 1, 2019):
  https://www.mbta.com/fare-proposal-2019/fare-prices ("Until June 30, 2019" / "As of July 1, 2019").
  The "until June 30, 2019" prices date from the July 1, 2016 increase:
  https://www.masstransitmag.com/technology/fare-collection/press-release/12227683/
- Current MBTA prices checked against https://www.mbta.com/fares/commuter-rail-fares/zones and
  https://www.mbta.com/fares/ferry-fares
- Bluebikes: annual $119 to $129 on January 28, 2023 (https://patch.com/massachusetts/brookline/bluebikes-price-increases-take-effect-soon),
  $129 to $133.50 on April 11, 2024 (https://985thesportshub.com/2024/03/14/boston-bluebikes-rate-changes/)
