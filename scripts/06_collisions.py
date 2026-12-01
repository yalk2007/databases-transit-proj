"""Builds collision.csv from Vision Zero Crash Records, with each crash's tract and
nearest station (within MAX_DISTANCE_M; farther crashes get no station).
Input: raw/crashes/*.csv.  Run 01 and 03 first.
"""
import geopandas as gpd
import pandas as pd
from utils import RAW, GEO, find_files, tidy_columns, need, points, save

COL_TIME, COL_TYPE, COL_LAT, COL_LON = 'dispatch_ts', 'mode_type', 'lat', 'long'   # CHECK
MAX_DISTANCE_M = 800          # about a 10-minute walk
STATION_MODES = None          # None = all stations; e.g. [1, 3] for subway + commuter rail only

df = pd.concat([tidy_columns(pd.read_csv(f, dtype=str)) for f in find_files(RAW / 'crashes', '*.csv')],
               ignore_index=True)
need(df, [COL_TIME, COL_TYPE, COL_LAT, COL_LON], 'crash file')
df['occurred_at'] = pd.to_datetime(df[COL_TIME], errors='coerce', utc=True)
# source times are UTC; store Boston local time without an offset (MySQL datetime)
df['occurred_at'] = df['occurred_at'].dt.tz_convert('America/New_York').dt.tz_localize(None)
n = len(df)
df = df.dropna(subset=['occurred_at', COL_LAT, COL_LON]).drop_duplicates()
print(f'{n - len(df)} crashes dropped (missing time/location or duplicate)')
df = df.rename(columns={COL_TYPE: 'collision_type', COL_LAT: 'latitude', COL_LON: 'longitude'})
crashes = points(df).reset_index(drop=True)
crashes['crash_key'] = crashes.index

tracts = gpd.read_file(GEO / 'boston_tracts.geojson').to_crs(crashes.crs)
crashes = gpd.sjoin(crashes, tracts, how='left', predicate='within').drop(columns='index_right')
crashes = crashes.drop_duplicates('crash_key').rename(columns={'GEOID': 'tract_id'})

stations = gpd.read_file(GEO / 'stations.geojson').to_crs(crashes.crs)
if STATION_MODES:
    stations = stations[stations['mode_id'].isin(STATION_MODES)]
crashes = gpd.sjoin_nearest(crashes, stations[['station_id', 'geometry']], how='left',
                            max_distance=MAX_DISTANCE_M, distance_col='distance_m')
crashes = crashes.drop_duplicates('crash_key').rename(columns={'station_id': 'nearest_station_id'})
crashes['nearest_station_id'] = crashes['nearest_station_id'].astype('Int64')
print(f"{crashes['tract_id'].isna().sum()} crashes outside Boston tracts, "
      f"{crashes['nearest_station_id'].isna().sum()} with no station within {MAX_DISTANCE_M} m")

crashes = crashes.sort_values('occurred_at').reset_index(drop=True)
crashes['collision_id'] = crashes.index + 1
save(crashes, 'collision', ['collision_id', 'tract_id', 'nearest_station_id', 'occurred_at',
                            'collision_type', 'latitude', 'longitude'])
