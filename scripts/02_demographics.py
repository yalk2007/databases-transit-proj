"""Builds tract_demographic.csv from ACS 5-year tract tables (data.census.gov).
Input: raw/acs/<TABLE>/...-Data.csv, one file per year, e.g. ACSDT5Y2022.B19013-Data.csv
"""
import re
import pandas as pd
from utils import RAW, CLEAN, find_files, need, to_num, save

TABLES = ['B01003', 'B19013', 'B01002', 'B03002', 'B08301', 'B25044']

merged = None
for code in TABLES:
    rows = []
    for f in find_files(RAW / 'acs', f'*{code}*-Data.csv'):
        year = int(re.search(r'Y(\d{4})', f.name).group(1))
        df = pd.read_csv(f, dtype=str, skiprows=[1])       # row 2 is the label row
        need(df, ['GEO_ID'], f.name)
        df['tract_id'] = df['GEO_ID'].str[-11:]
        df['survey_year'] = year
        keep = ['tract_id', 'survey_year'] + [c for c in df.columns if re.fullmatch(rf'{code}_\d{{3}}E', c)]
        rows.append(df[keep])
    t = pd.concat(rows, ignore_index=True)
    merged = t if merged is None else merged.merge(t, on=['tract_id', 'survey_year'], how='outer')

m = merged
for c in m.columns.drop(['tract_id', 'survey_year']):
    m[c] = to_num(m[c])

def pct(num, den):
    return (num / den.where(den > 0) * 100).round(2)

m['total_population'] = m['B01003_001E']
m['median_income'] = m['B19013_001E']
m['median_age'] = m['B01002_001E']
m['pct_white'] = pct(m['B03002_003E'], m['B03002_001E'])      # non-Hispanic White
m['pct_black'] = pct(m['B03002_004E'], m['B03002_001E'])      # non-Hispanic Black
m['pct_asian'] = pct(m['B03002_006E'], m['B03002_001E'])      # non-Hispanic Asian
m['pct_hispanic'] = pct(m['B03002_012E'], m['B03002_001E'])
m['pct_commute_transit'] = pct(m['B08301_010E'], m['B08301_001E'])
m['pct_no_vehicle'] = pct(m['B25044_003E'] + m['B25044_010E'], m['B25044_001E'])

# keep Boston tracts only; report IDs that don't exist in the 2020 tract list
boston = set(pd.read_csv(CLEAN / 'census_tract.csv', dtype={'tract_id': str})['tract_id'])
suffolk = m[m['tract_id'].str.startswith('25025')]
unmatched = suffolk[~suffolk['tract_id'].isin(boston)]
for yr, n in unmatched.groupby('survey_year').size().items():
    print(f'{yr}: {n} Suffolk tract IDs not in the Boston 2020 list (outside Boston or older tract boundaries)')
m = m[m['tract_id'].isin(boston)].sort_values(['tract_id', 'survey_year']).reset_index(drop=True)
m['demographic_id'] = m.index + 1

save(m, 'tract_demographic', ['demographic_id', 'tract_id', 'survey_year', 'total_population',
     'median_income', 'median_age', 'pct_white', 'pct_black', 'pct_hispanic', 'pct_asian',
     'pct_no_vehicle', 'pct_commute_transit'])
