"""Builds route_ridership.csv from the MBTA portal's "Monthly Ridership By Mode and Line"
(the current dataset, July 2018 on; not the "(archive)" one, which stops in 2018).
Input: raw/mbta_ridership/*.csv, one row per month x daytype x line, where daytype is
Weekday / Saturday / Sunday / Total.
  total_riders           = ridership_total   on the 'Total' row
  average_weekday_riders = ridership_average on the 'Weekday' row
Run 03_stations_routes.py first.
"""
import pandas as pd
from utils import RAW, CLEAN, find_files, tidy_columns, need, to_num, save

# CHECK these against the file's real column names (the script prints them)
COL_LINE = 'route_or_line'
COL_DATE = 'month_of_service'      # milliseconds since 1970 (UTC) in the portal download
COL_DAYTYPE = 'daytype'
COL_TOTAL = 'ridership_total'
COL_AVERAGE = 'ridership_average'

# dataset line name -> our route_name, for names that don't match automatically.
# Totals the MBTA doesn't break out by route go to the combined routes from script 03.
# Not mapped, because they're sums of other rows and would double count:
#   All Bus = Bus + Silver Line + Private Bus + Trackless Trolley
#   Heavy Rail = Red + Orange + Blue;  Light Rail = Green + Mattapan
# Private Bus and Trackless Trolley stop before 2024 and are dropped.
# Before July 2022 Mattapan has no row of its own and is included in Green Line.
LINE_TO_ROUTE = {
    'Green Line': 'Green Line (all branches)',
    'Silver Line': 'Silver Line (all routes)',
    'Bus': 'Bus (all local routes)',
    'Commuter Rail': 'Commuter Rail (all lines)',
    'Ferry': 'Ferry (all routes)',
}

df = pd.concat([tidy_columns(pd.read_csv(f, dtype=str))
                for f in find_files(RAW / 'mbta_ridership', '*.csv')], ignore_index=True)
print('columns:', list(df.columns))
need(df, [COL_LINE, COL_DATE, COL_DAYTYPE, COL_TOTAL, COL_AVERAGE], 'ridership file')

raw_date = df[COL_DATE]
if raw_date.str.fullmatch(r'\d{11,}').mean() > 0.5:          # epoch milliseconds
    d = pd.to_datetime(raw_date.astype('int64'), unit='ms', utc=True)
else:
    d = pd.to_datetime(raw_date, errors='coerce', utc=True)
# months are stamped at local midnight (04:00/05:00 UTC); convert before taking the month
df['period_start'] = (d.dt.tz_convert('America/New_York').dt.tz_localize(None)
                      .dt.to_period('M').dt.to_timestamp())

day = df[COL_DAYTYPE].str.strip().str.lower()
total = df[day == 'total'].assign(total_riders=lambda x: to_num(x[COL_TOTAL]))
weekday = df[day == 'weekday'].assign(average_weekday_riders=lambda x: to_num(x[COL_AVERAGE]))
keys = [COL_LINE, 'period_start']
df = total[keys + ['total_riders']].merge(
    weekday[keys + ['average_weekday_riders']], on=keys, how='outer')

routes = pd.read_csv(CLEAN / 'route.csv', dtype=str)
routes['key'] = routes['route_name'].str.strip().str.lower()
df['key'] = df[COL_LINE].replace(LINE_TO_ROUTE).str.strip().str.lower()
df = df.merge(routes[['key', 'route_id']], on='key', how='left')

unmatched = df[df['route_id'].isna()][COL_LINE].value_counts()
if len(unmatched):
    print('\nLine names with no matching route (add to LINE_TO_ROUTE or drop if they are mode totals):')
    print(unmatched.to_string())
    print('\nRoute names available:', ', '.join(sorted(routes['route_name'])[:60]), '...')

df = df.dropna(subset=['route_id', 'period_start'])
out = (df.groupby(['route_id', 'period_start'], as_index=False)
         [['average_weekday_riders', 'total_riders']].sum(min_count=1))
for c in ['average_weekday_riders', 'total_riders']:
    out[c] = out[c].round().astype('Int64')
out['period_start'] = out['period_start'].dt.date
out = out.sort_values(['route_id', 'period_start']).reset_index(drop=True)
out['ridership_id'] = out.index + 1
save(out, 'route_ridership', ['ridership_id', 'route_id', 'period_start',
                              'average_weekday_riders', 'total_riders'])
