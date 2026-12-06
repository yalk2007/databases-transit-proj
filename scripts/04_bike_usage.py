"""Builds bike_usage.csv: Bluebikes trips started/ended per station per month.
Input: raw/bluebikes/  trip history CSVs (unzipped), any mix of old and new column formats.
Matches trips to our stations by station name, because Bluebikes' station IDs changed format.
Run 03_stations_routes.py first.
"""
import pandas as pd
from utils import RAW, CLEAN, find_files, tidy_columns, save

# old station name -> current station name. Generated from the trip files' own
# coordinates: an unmatched Boston name whose location is within 50 m of a current
# station is treated as that station renamed. Farther ones are closed/moved docks.
NAME_FIXES = {
    '700 Commonwealth Ave.': 'Commonwealth Ave at Granby St',   # 28 m
    'Allston Green District - Griggs St at Commonwealth Ave': 'Royce Rd at Commonwealth Ave',   # 0 m
    'American Legion Hwy at Canterbury St': 'American Legion Hwy at Cummins Hwy',   # 0 m
    'Andrew T Stop - Dorchester Ave at Dexter St': 'Andrew T Stop - Dorchester Ave (east)',   # 26 m
    'B.U. Central - 725 Comm. Ave.': 'B.U. Central T Stop - 725 Commonwealth Ave',   # 0 m
    'Bartlett St at John Elliot Sq': 'Bartlett St at John Eliot Sq',   # 0 m
    'Big Papi Station': 'Lansdowne T Stop',   # 0 m
    # seasonal dock: winter spot is 13 m from the renamed station, which has no trips of
    # its own in 2019 or 2024; summer spot is ~230 m west, at Arlington St
    'Boylston St at Arlington St': 'Boylston St at Charles St',   # 13 m
    'Boston Public Market': 'Boston Public Market - Surface Rd at Sudbury St',   # 10 m
    'Centre St. at Allandale St.': 'Centre St at Allandale St',   # 0 m
    'Charles St S at Stuart': 'Charles St S at Stuart St',   # 0 m
    'Chestnut Hill Ave. at Ledgemere Road': 'Chestnut Hill Ave at Ledgemere Rd',   # 0 m
    'Columbus Ave at Massachusetts Ave': 'Massachusetts Ave at Columbus Ave',   # 29 m
    'Commonwealth Ave at Griggs St': 'Royce Rd at Commonwealth Ave',   # 0 m
    'Congress St at North St': 'Congress St at Boston City Hall',   # 0 m
    'Cummins at American Legion': 'American Legion Hwy at Cummins Hwy',   # 0 m
    'Damrell St at Old Colony Ave': 'Damrell St at Old Colony',   # 0 m
    'Damrell st at Old Colony Ave': 'Damrell St at Old Colony',   # 0 m
    'Dudley Square - Bolling Building': 'Nubian Square - Bolling Building',   # 0 m
    'Dudley Square - Dudley St at Warren St': 'Nubian Square - Bolling Building',   # 0 m
    'Faneuil St at Arlington St': 'Faneuil St at Bothwell Rd',   # 15 m
    'Franklin Park - Seaver St at Humbolt Ave': 'Franklin Park - Seaver St at Humboldt Ave',   # 0 m
    'Hyde Square - Barbara St at Centre St': 'Hyde Square - Centre St at Perkins St',   # 0 m
    'Mass Ave T Station': 'Mass Ave T Stop',   # 0 m
    'Mobile Temporary Station': 'Christian Science Plaza - Massachusetts Ave at Westland Ave',   # 37 m
    'Park Plaza at Charles St': 'Park Plaza at Charles St S.',   # 0 m
    'Post Office Square - Pearl St at Milk St': 'Pearl St at Milk St',   # 8 m
    'Prudential Center - Belvedere St': 'Prudential Center - 101 Huntington Ave',   # 0 m
    'S Huntington Ave at Heath St': 'S Huntington at Heath St',   # 13 m
    'Shawmut Ave. at Herald St.': 'Shawmut Ave at Herald St',   # 0 m
    'Staniford at Merrimac': 'Staniford St at Merrimac St',   # 0 m
    'TD Garden - West End Park': 'Nashua Street at Red Auerbach Way [Extension]',   # 26 m
    'Tremont St at Hamilton Place': 'Tremont St at Hamilton Pl',   # 10 m
    'Tremont St. at Court St.': 'Tremont St at Court St',   # 27 m
    "Upham's Corner": 'Uphams Corner',   # 0 m
    "Upham's Corner T Stop - Magnolia St at Dudley St": 'Uphams Corner T Stop - Magnolia St at Dudley St',   # 0 m
    'Washington St at Fuller St': 'Fairmount St at Washington St',   # 0 m
    'West End Park': 'Nashua Street at Red Auerbach Way [Extension]',   # 26 m
}
WANT = {'starttime', 'started_at', 'start_station_name', 'end_station_name'}

def norm(c):
    return c.strip().lower().replace(' ', '_')

counts = []
for f in find_files(RAW / 'bluebikes', '*.csv'):
    df = tidy_columns(pd.read_csv(f, dtype=str, usecols=lambda c: norm(c) in WANT))
    df = df.rename(columns={'starttime': 'started_at'})
    df['period_start'] = pd.to_datetime(df['started_at'], errors='coerce').dt.to_period('M').dt.to_timestamp()
    bad = df['period_start'].isna().sum()
    df = df.dropna(subset=['period_start'])
    s = df.groupby(['start_station_name', 'period_start']).size().rename('trips_started')
    e = df.groupby(['end_station_name', 'period_start']).size().rename('trips_ended')
    s.index.names = e.index.names = ['name', 'period_start']
    counts.append(pd.concat([s, e], axis=1).fillna(0))
    print(f'{f.name}: {len(df):,} trips' + (f', {bad} bad dates dropped' if bad else ''))

usage = pd.concat(counts).groupby(level=[0, 1]).sum().reset_index()
usage['key'] = usage['name'].replace(NAME_FIXES).str.strip().str.lower()

lookup = pd.read_csv(CLEAN / 'station_lookup.csv', dtype=str)
lookup = lookup[lookup['source'] == 'bluebikes']
lookup['key'] = lookup['station_name'].str.strip().str.lower()
usage = usage.merge(lookup[['key', 'station_id']], on='key', how='left')

unmatched = usage[usage['station_id'].isna()].groupby('name')['trips_started'].sum()
print(f'\n{len(unmatched)} station names unmatched ({unmatched.sum():,.0f} trips). '
      'Stations outside Boston are expected here; renamed Boston stations go in NAME_FIXES:')
print(unmatched.sort_values(ascending=False).head(20).to_string())

usage = usage.dropna(subset=['station_id'])
usage = usage.groupby(['station_id', 'period_start'], as_index=False)[['trips_started', 'trips_ended']].sum()
usage[['trips_started', 'trips_ended']] = usage[['trips_started', 'trips_ended']].astype(int)
usage['period_start'] = usage['period_start'].dt.date
usage = usage.sort_values(['station_id', 'period_start']).reset_index(drop=True)
usage['bike_usage_id'] = usage.index + 1
save(usage, 'bike_usage', ['bike_usage_id', 'station_id', 'period_start', 'trips_started', 'trips_ended'])
