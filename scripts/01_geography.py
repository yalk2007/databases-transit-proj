"""Builds neighborhood.csv and census_tract.csv.
Inputs:  raw/tracts/        2020 TIGER/Line tract shapefile for Massachusetts (unzipped)
         raw/neighborhoods/ Boston neighborhood boundaries (shapefile or GeoJSON)
Rule: each tract goes to the neighborhood it overlaps most by area; tracts with
less than half their area in Boston (Chelsea, Revere, Winthrop, water) are dropped.
"""
import geopandas as gpd
from utils import RAW, GEO, CRS_METERS, find_files, need, save

HOOD_NAME_COL = 'neighborhood'  # CHECK: the neighborhood-name column in the boundary file

tracts = gpd.read_file(find_files(RAW / 'tracts', '*.shp')[0]).to_crs(CRS_METERS)
tracts = tracts[tracts['COUNTYFP'] == '025'].copy()          # Suffolk County
hood_file = (list((RAW / 'neighborhoods').rglob('*.shp')) +
             list((RAW / 'neighborhoods').rglob('*.geojson')))[0]
hoods = gpd.read_file(hood_file).to_crs(CRS_METERS)
need(hoods, [HOOD_NAME_COL], 'neighborhood file')
hoods['name'] = hoods[HOOD_NAME_COL].str.strip()

# neighborhood table
neighborhood = (hoods[['name']].drop_duplicates().sort_values('name')
                .reset_index(drop=True))
neighborhood['neighborhood_id'] = neighborhood.index + 1

# tract -> neighborhood by largest overlap
tracts['tract_area'] = tracts.area
inter = gpd.overlay(tracts[['GEOID', 'geometry']], hoods[['name', 'geometry']],
                    how='intersection')
inter['overlap'] = inter.area
best = inter.sort_values('overlap').drop_duplicates('GEOID', keep='last')
best = best.merge(tracts[['GEOID', 'NAMELSAD', 'ALAND', 'tract_area']], on='GEOID')
best = best[best['overlap'] / best['tract_area'] >= 0.5]
best = best.merge(neighborhood, on='name')

census_tract = best.rename(columns={'GEOID': 'tract_id', 'NAMELSAD': 'tract_name'})
census_tract['land_area_sq_mi'] = (census_tract['ALAND'].astype(float) / 2_589_988.11).round(4)
print(f'{len(tracts)} Suffolk tracts -> {len(census_tract)} Boston tracts')

save(neighborhood, 'neighborhood', ['neighborhood_id', 'name'])
save(census_tract, 'census_tract', ['tract_id', 'neighborhood_id', 'tract_name', 'land_area_sq_mi'])

# boundary file the later scripts use for spatial matching
GEO.mkdir(parents=True, exist_ok=True)
tracts[tracts['GEOID'].isin(census_tract['tract_id'])][['GEOID', 'geometry']] \
    .to_file(GEO / 'boston_tracts.geojson', driver='GeoJSON')
