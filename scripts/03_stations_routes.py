"""Builds transit_mode.csv, route.csv, station.csv, route_station.csv, and
station_lookup.csv (maps each source's own station IDs/names to our station_id).
Inputs: raw/mbta_gtfs/        unzipped MBTA GTFS feed (stops.txt, routes.txt, trips.txt, stop_times.txt)
        raw/bluebikes_stations/ Bluebikes station list CSV
Stations outside Boston's tracts are dropped (station.tract_id is required).
MBTA bus stops are not stations here, so bus routes have no route_station rows.
"""
import geopandas as gpd
import pandas as pd
from utils import RAW, GEO, find_files, tidy_columns, need, points, save

MODES = {1: 'Subway', 2: 'Bus', 3: 'Commuter Rail', 4: 'Ferry', 5: 'Bluebikes', 6: 'The RIDE'}
ROUTE_TYPE_TO_MODE = {'0': 1, '1': 1, '2': 3, '3': 2, '4': 4}   # GTFS route_type -> mode_id
MODE_PRIORITY = [1, 3, 4, 2]          # a station serving several modes gets the first one listed

transit_mode = pd.DataFrame({'mode_id': list(MODES), 'mode_name': list(MODES.values())})

# ---------- routes ----------
g = RAW / 'mbta_gtfs'
routes = pd.read_csv(g / 'routes.txt', dtype=str)
routes = routes[routes['route_type'].isin(list(ROUTE_TYPE_TO_MODE))].copy()
routes['mode_id'] = routes['route_type'].map(ROUTE_TYPE_TO_MODE)
# buses go by number ('1', 'SL4'); other modes by full name, so Green Line
# branches are 'Green Line B' rather than just 'B'
short = routes['route_short_name'].fillna('').str.strip()
use_short = (routes['mode_id'] == 2) & (short != '')
routes['route_name'] = short.where(use_short, routes['route_long_name'])
routes = routes.reset_index(drop=True)
routes['route_id_new'] = routes.index + 1
# extra routes with no GTFS equivalent, added at the end so GTFS route IDs stay stable.
# The combined routes hold ridership the MBTA only reports as a total (see script 05);
# they don't overlap each other, so summing route_ridership by mode doesn't double count.
EXTRA = [('THE_RIDE', 6, 'The RIDE'),
         ('COMBINED_GREEN', 1, 'Green Line (all branches)'),
         ('COMBINED_SILVER', 2, 'Silver Line (all routes)'),
         ('COMBINED_BUS', 2, 'Bus (all local routes)'),
         ('COMBINED_CR', 3, 'Commuter Rail (all lines)'),
         ('COMBINED_FERRY', 4, 'Ferry (all routes)')]
extra = pd.DataFrame(EXTRA, columns=['route_id', 'mode_id', 'route_name'])
extra['route_id_new'] = range(len(routes) + 1, len(routes) + 1 + len(extra))
routes = pd.concat([routes, extra], ignore_index=True)

# ---------- MBTA stations (parent stations) ----------
stops = pd.read_csv(g / 'stops.txt', dtype=str)
stops['parent'] = stops['parent_station'].fillna(stops['stop_id'])

trips = pd.read_csv(g / 'trips.txt', dtype=str, usecols=['trip_id', 'route_id'])
st = pd.read_csv(g / 'stop_times.txt', dtype=str, usecols=['trip_id', 'stop_id', 'stop_sequence'])
st['stop_sequence'] = st['stop_sequence'].astype(int)
st = st.merge(trips, on='trip_id').merge(stops[['stop_id', 'parent']], on='stop_id')
st = st.merge(routes[['route_id', 'mode_id', 'route_id_new']], on='route_id')

modes_per_station = st.groupby('parent')['mode_id'].agg(set)
# stations = GTFS parent stations, plus standalone stops (no parent) served by a non-bus
# mode; ferry docks are standalone stops. Plain bus stops are still left out.
non_bus = modes_per_station[modes_per_station.map(lambda m: bool(m - {2}))].index
standalone = (stops['location_type'].fillna('0').isin(['0', ''])
              & stops['parent_station'].isna() & stops['stop_id'].isin(non_bus))
parents = stops[(stops['location_type'] == '1') | standalone].copy()
parents['mode_id'] = parents['stop_id'].map(
    lambda p: next((m for m in MODE_PRIORITY if m in modes_per_station.get(p, set())), None))
parents = parents.dropna(subset=['mode_id'])
mbta = pd.DataFrame({
    'source': 'mbta', 'source_id': parents['stop_id'], 'station_name': parents['stop_name'],
    'mode_id': parents['mode_id'].astype(int),
    'latitude': parents['stop_lat'], 'longitude': parents['stop_lon'],
    'is_accessible': parents['wheelchair_boarding'].map({'1': 1, '2': 0})})

# ---------- Bluebikes stations ----------
f = find_files(RAW / 'bluebikes_stations', '*.csv')[0]
lines = f.read_text(encoding='utf-8-sig').splitlines()
header = next(i for i, l in enumerate(lines) if 'name' in l.lower() and 'lat' in l.lower())
bb = tidy_columns(pd.read_csv(f, dtype=str, skiprows=header))
bb = bb.rename(columns={'lat': 'latitude', 'long': 'longitude', 'lng': 'longitude'})
need(bb, ['name', 'latitude', 'longitude', 'municipality'], 'Bluebikes station list')
bb = bb[bb['municipality'].str.strip().str.lower() == 'boston']
blue = pd.DataFrame({
    # station list has no stable number column since 2023, so the name is the source ID
    'source': 'bluebikes', 'source_id': bb['name'].str.strip(), 'station_name': bb['name'].str.strip(),
    'mode_id': 5, 'latitude': bb['latitude'], 'longitude': bb['longitude'], 'is_accessible': None})

# ---------- assign tracts and IDs ----------
allst = points(pd.concat([mbta, blue], ignore_index=True))
tracts = gpd.read_file(GEO / 'boston_tracts.geojson').to_crs(allst.crs)
before = len(allst)
allst = gpd.sjoin(allst, tracts, predicate='within').drop(columns='index_right')
print(f'{before - len(allst)} stations outside Boston tracts dropped')
allst = allst.drop_duplicates(['source', 'source_id']).reset_index(drop=True)
allst['station_id'] = allst.index + 1
allst = allst.rename(columns={'GEOID': 'tract_id'})
allst['is_accessible'] = pd.to_numeric(allst['is_accessible'], errors='coerce').astype('Int64')

# ---------- route_station: stops on each route's longest trip ----------
longest = st.groupby('trip_id').size().rename('n').reset_index().merge(
    st[['trip_id', 'route_id_new']].drop_duplicates(), on='trip_id')
longest = longest.sort_values('n').drop_duplicates('route_id_new', keep='last')
rs = st[st['trip_id'].isin(longest['trip_id'])].sort_values('stop_sequence')
rs = rs.merge(allst[allst['source'] == 'mbta'][['source_id', 'station_id']],
              left_on='parent', right_on='source_id')
rs = rs.drop_duplicates(['route_id_new', 'station_id']).copy()
rs['stop_sequence'] = rs.groupby('route_id_new').cumcount() + 1
rs = rs.drop(columns='route_id').rename(columns={'route_id_new': 'route_id'}).reset_index(drop=True)
rs['route_station_id'] = rs.index + 1

save(transit_mode, 'transit_mode', ['mode_id', 'mode_name'])
save(routes.rename(columns={'route_id': 'gtfs_route_id', 'route_id_new': 'route_id'}),
     'route', ['route_id', 'mode_id', 'route_name'])
save(allst, 'station', ['station_id', 'mode_id', 'tract_id', 'station_name', 'latitude',
                        'longitude', 'is_accessible'])
save(rs, 'route_station', ['route_station_id', 'route_id', 'station_id', 'stop_sequence'])
save(allst, 'station_lookup', ['station_id', 'source', 'source_id', 'station_name'])
GEO.mkdir(parents=True, exist_ok=True)
allst[['station_id', 'mode_id', 'geometry']].to_file(GEO / 'stations.geojson', driver='GeoJSON')
