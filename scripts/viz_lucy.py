"""Draws the two figures for Lucy's queries (queries_lucy.sql) into figures/:
  access_by_neighborhood.png  query 1: share of residents by access level, per neighborhood
  access_map.png              access level of every tract, with query 5's 10 priority tracts

Computed from clean/ with the same rules as the SQL (so no database connection needed):
  access level   'Rail' = subway or commuter rail station in the tract,
                 'Bluebikes only', or 'No stations'
  population     2024 ACS
  collision rate pedestrian + bike collisions 2015-2025, per 1,000 residents per year
Run from the top folder: python scripts/viz_lucy.py   (needs matplotlib)
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from utils import CLEAN, GEO, ROOT

OUT = ROOT / 'figures'
LEVELS = ['Rail', 'Bluebikes only', 'No stations']
# both figures: three distinct hues (first three categorical slots; validated all-pairs for maps)
MAP_COLORS = {'Rail': '#257de0', 'Bluebikes only': '#00b894', 'No stations': '#f47230'}
HIGHLIGHT = '#191919'
TEXT, TEXT_2, SURFACE = '#191919', '#666666', '#ffffff'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'text.color': TEXT, 'axes.labelcolor': TEXT_2,
                     'xtick.color': TEXT_2, 'ytick.color': TEXT, 'axes.edgecolor': '#d0d0d0'})

read = lambda n: pd.read_csv(CLEAN / f'{n}.csv', dtype={'tract_id': str})
tract, station, hood = read('census_tract'), read('station'), read('neighborhood')
demo, crash = read('tract_demographic'), read('collision')

# ---------- tract_access (same rule as the SQL view) ----------
modes = station.groupby('tract_id')['mode_id'].agg(set)
def level(t):
    m = modes.get(t, set())
    return 'Rail' if m & {1, 3} else 'Bluebikes only' if 5 in m else 'No stations'
tract['access_level'] = tract['tract_id'].map(level)
d24 = demo[demo['survey_year'] == 2024][['tract_id', 'total_population', 'pct_commute_transit']]
tract = tract.merge(d24, on='tract_id', how='left').merge(hood, on='neighborhood_id')

# ---------- query 1 ----------
pop = tract[tract['total_population'] > 0]
q1 = pop.pivot_table(index='name', columns='access_level', values='total_population',
                     aggfunc='sum', fill_value=0)[LEVELS]
residents = q1.sum(axis=1)
q1 = q1.div(residents, axis=0) * 100
small = residents[residents < 1000]          # Harbor Islands: 29 residents
q1 = q1.drop(small.index).sort_values(['Rail', 'Bluebikes only'])

# ---------- query 5 ----------
c = crash[crash['collision_type'].isin(['ped', 'bike'])
          & pd.to_datetime(crash['occurred_at']).dt.year.between(2015, 2025)]
rate = pop.assign(n=pop['tract_id'].map(c['tract_id'].value_counts()).fillna(0))
rate['rate'] = rate['n'] / 11 / rate['total_population'] * 1000
big = rate[rate['total_population'] >= 1000]
q5 = big[(big['access_level'] != 'Rail')
         & (big['pct_commute_transit'] > big['pct_commute_transit'].mean())
         & (big['rate'] > big['rate'].mean())].nlargest(10, 'rate').reset_index(drop=True)
q5['rank'] = q5.index + 1
print('Query 5 priority tracts:\n', q5[['rank', 'tract_id', 'name', 'access_level',
                                        'total_population', 'pct_commute_transit', 'rate']].round(2))

OUT.mkdir(exist_ok=True)

# ---------- figure 1: stacked bars ----------
fig, ax = plt.subplots(figsize=(9, 8.5), facecolor=SURFACE)
left = pd.Series(0.0, index=q1.index)
for lv in LEVELS:
    ax.barh(q1.index, q1[lv], left=left, color=MAP_COLORS[lv], height=0.72,
            edgecolor=SURFACE, linewidth=2, label=lv)
    for name, v in q1[lv].items():               # label only segments wide enough to read
        if v >= 12:
            ax.text(left[name] + v / 2, name, f'{v:.0f}%', ha='center', va='center',
                    fontsize=8.5, color='white' if lv == 'Rail' else TEXT)
    left += q1[lv]
ax.set_xlim(0, 100)
ax.set_xticks(range(0, 101, 25), [f'{x}%' for x in range(0, 101, 25)])
ax.set_xlabel('Share of residents (2024)')
ax.tick_params(axis='y', length=0, labelsize=9.5)
ax.tick_params(axis='x', labelsize=9)
for s in ['top', 'right', 'left']:
    ax.spines[s].set_visible(False)
ax.set_title('Where Boston residents live, by rail access in their census tract',
             loc='left', fontsize=13, fontweight='bold', pad=34)
ax.text(0, 1.035, 'Rail = a subway or commuter rail station inside the tract. '
        'Sorted by share with rail.', transform=ax.transAxes, fontsize=9, color=TEXT_2)
ax.legend(ncol=3, loc='lower left', bbox_to_anchor=(0, 0.995), frameon=False, fontsize=9,
          handlelength=1.2, borderaxespad=0)
fig.text(0.01, 0.01, f'Harbor Islands left out ({int(small.iloc[0])} residents). '
         'Sources: MBTA GTFS, Bluebikes, ACS 2020-2024 5-year estimates.',
         fontsize=7.5, color=TEXT_2)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig(OUT / 'access_by_neighborhood.png', dpi=200)
plt.close(fig)

# ---------- figure 2: map ----------
shapes = gpd.read_file(GEO / 'boston_tracts.geojson').rename(columns={'GEOID': 'tract_id'})
shapes = shapes[['tract_id', 'geometry']].merge(tract[['tract_id', 'access_level', 'name']], on='tract_id')
shapes = shapes[shapes['name'] != 'Harbor Islands']      # left out, as in figure 1
stations = gpd.read_file(GEO / 'stations.geojson').to_crs(shapes.crs)
rail = stations[stations['mode_id'].isin([1, 3])]
prio = shapes.merge(q5[['tract_id', 'rank']], on='tract_id')

fig, ax = plt.subplots(figsize=(9, 9), facecolor=SURFACE)
for lv in LEVELS:
    shapes[shapes['access_level'] == lv].plot(ax=ax, color=MAP_COLORS[lv], edgecolor=SURFACE,
                                              linewidth=0.6)
rail.plot(ax=ax, color=SURFACE, markersize=12, edgecolor=TEXT, linewidth=0.8, zorder=3)
prio.plot(ax=ax, facecolor='none', edgecolor=SURFACE, linewidth=4.2, zorder=4)   # halo
prio.plot(ax=ax, facecolor='none', edgecolor=HIGHLIGHT, linewidth=2.2, zorder=4)
# tracts too small to hold a label get it offset (in points) with a leader line
OFFSETS = {1: (26, -14), 2: (-26, 12)}
for _, r in prio.iterrows():
    p = r.geometry.representative_point()
    off = OFFSETS.get(r['rank'], (0, 0))
    ax.annotate(str(r['rank']), (p.x, p.y), xytext=off, textcoords='offset points',
                ha='center', va='center', fontsize=8, fontweight='bold', color=TEXT, zorder=5,
                bbox=dict(boxstyle='circle,pad=0.18', fc=SURFACE, ec=HIGHLIGHT, lw=1.2),
                arrowprops=dict(arrowstyle='-', color=HIGHLIGHT, lw=1.2) if off != (0, 0) else None)
ax.set_axis_off()
ax.set_title('Rail access by census tract, and 10 priority tracts',
             loc='left', fontsize=13, fontweight='bold')
handles = [Patch(color=MAP_COLORS[lv], label=lv) for lv in LEVELS] + [
    Line2D([], [], marker='o', ls='', color=SURFACE, markeredgecolor=TEXT, markersize=6,
           label='Subway / commuter rail station'),
    Patch(facecolor='none', edgecolor=HIGHLIGHT, linewidth=2, label='Priority tract (rank)')]
ax.legend(handles=handles, loc='lower right', frameon=False, fontsize=9)
fig.text(0.02, 0.025, 'Priority tract: no rail station, at least 1,000 residents, and both an '
         'above-average share of transit commuters\nand an above-average rate of pedestrian and '
         'bike collisions (2015-2025). Ranked by collision rate. Harbor Islands not shown.',
         fontsize=8, color=TEXT_2)
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(OUT / 'access_map.png', dpi=200)
plt.close(fig)
print(f'saved {OUT.relative_to(ROOT)}/access_by_neighborhood.png and access_map.png')
