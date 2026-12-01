"""Shared helpers. Run every script from the top repo folder, e.g.
    python scripts/01_geography.py
"""
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'raw'
CLEAN = ROOT / 'clean'
GEO = CLEAN / 'geo'
CRS_METERS = 26986          # Massachusetts State Plane, units = meters


def find_files(folder, pattern):
    files = sorted(Path(folder).rglob(pattern))
    if not files:
        sys.exit(f'No files matching {pattern} in {folder}. Check the README download list.')
    return files


def tidy_columns(df):
    """lowercase, trim, spaces -> underscores, so 'Start Station ID' == 'start_station_id'."""
    df.columns = (df.columns.str.strip().str.lower()
                  .str.replace(r'[\s/]+', '_', regex=True))
    return df


def need(df, cols, label):
    """Stop with a clear message if expected columns are missing."""
    missing = [c for c in cols if c not in df.columns]
    if missing:
        sys.exit(f'{label}: missing columns {missing}.\nColumns found: {list(df.columns)}\n'
                 'Update the column names at the top of this script.')


def to_num(s):
    """'250,000+' -> 250000, '-' or '' -> NaN."""
    return pd.to_numeric(s.astype(str).str.replace(r'[^0-9.]', '', regex=True), errors='coerce')


def save(df, table, cols):
    CLEAN.mkdir(exist_ok=True)
    out = CLEAN / f'{table}.csv'
    df[cols].to_csv(out, index=False)
    print(f'saved {out.relative_to(ROOT)}  ({len(df):,} rows)')


def points(df, lat='latitude', lon='longitude'):
    import geopandas as gpd
    df = df.dropna(subset=[lat, lon]).copy()
    df[lat], df[lon] = pd.to_numeric(df[lat]), pd.to_numeric(df[lon])
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df[lon], df[lat]),
                            crs=4326).to_crs(CRS_METERS)
