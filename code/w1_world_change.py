"""
ECO346 Lab Exam, Section A - FA24-BED-103
Part II, Q13, world change W1: an earlier year (2018).

Maps the 2018 solar share in Equal Earth beside the Assignment 3 map of 2023,
using the same palette and the same colour-scale limits on both, and reports
the number of map units with a 2018 value under the best key plus the focus
country's (Cambodia) 2018 value.

Also recomputes the Assignment 3 numbers that Part I asks for, so that every
figure quoted in the form comes from a single run.

Run:  python code/w1_world_change.py
"""

from pathlib import Path

import geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import BoundaryNorm
from matplotlib.lines import Line2D

mpl.use("Agg")

DATA = Path("DVTE/data")
FIG = Path("figures")
FIG.mkdir(parents=True, exist_ok=True)

EQUAL_EARTH = "EPSG:8857"
WEB_MERCATOR = "EPSG:3857"
N = 103                       # last three digits of FA24-BED-103
K_COUNTRY = ((N - 1) % 217) + 1

# ---------------------------------------------------------------- focus country
countries = pd.read_csv(DATA / "countries.csv")
focus = countries.iloc[K_COUNTRY - 1]
FOCUS_ISO, FOCUS_NAME = focus["iso3"], focus["country"]

# ---------------------------------------------------------------- solar data
solar = pd.read_csv(DATA / "external" / "owid_energy_solar.csv")


def year_table(year: int) -> pd.DataFrame:
    """Country-level rows for one year: aggregates dropped, value present."""
    t = solar[solar["year"] == year].copy()
    t = t[t["iso_code"].notna()]                               # drop aggregates
    t = t[~t["iso_code"].astype(str).str.startswith("OWID")]   # drop OWID groups
    t = t[t["solar_share_elec"].notna()]
    return t[["iso_code", "country", "solar_share_elec"]]


t2013, t2018, t2023 = year_table(2013), year_table(2018), year_table(2023)

# ---------------------------------------------------------------- base map
world = gpd.read_file(DATA / "geo" / "world_ne110.gpkg")
land = world[world["CONTINENT"] != "Antarctica"].copy()


def join_count(gdf: gpd.GeoDataFrame, key: str, table: pd.DataFrame) -> int:
    merged = gdf.merge(table, left_on=key, right_on="iso_code", how="left")
    return int(merged["solar_share_elec"].notna().sum())


keys = ["ISO_A3", "ISO_A3_EH", "ADM0_A3"]
counts_2023 = {k: join_count(world, k, t2023) for k in keys}
BEST_KEY = max(counts_2023, key=counts_2023.get)

counts_2018 = {k: join_count(world, k, t2018) for k in keys}

# rows in the data that find no map unit, under the best key
matched_codes = set(world[BEST_KEY]) & set(t2023["iso_code"])
unmatched_rows = t2023[~t2023["iso_code"].isin(world[BEST_KEY])]

# map units with no value (Antarctica excluded)
joined23 = world.merge(
    t2023, left_on=BEST_KEY, right_on="iso_code", how="left"
).rename(columns={"solar_share_elec": "solar_2023"})
no_value = joined23[
    joined23["solar_2023"].isna() & (joined23["CONTINENT"] != "Antarctica")
]["ADMIN"].tolist()

# ---------------------------------------------------------------- area shares
def continent_shares(gdf: gpd.GeoDataFrame, crs: str) -> pd.Series:
    g = gdf.to_crs(crs)
    area = g.geometry.area.groupby(g["CONTINENT"]).sum()
    return 100 * area / area.sum()


# Web Mercator is undefined at the poles: clip to its valid latitude band
clipped = land.clip(gpd.GeoSeries.from_wkt(
    ["POLYGON((-180 -85.051129, 180 -85.051129, 180 85.051129, -180 85.051129, -180 -85.051129))"],
    crs="EPSG:4326",
).iloc[0])

share_merc = continent_shares(clipped, WEB_MERCATOR)
share_ee = continent_shares(land, EQUAL_EARTH)

# ---------------------------------------------------------------- 2013-2023 change
chg = (
    t2023.set_index("iso_code")["solar_share_elec"]
    - t2013.set_index("iso_code")["solar_share_elec"]
).dropna()
chg_map = world.merge(
    chg.rename("change").reset_index(), left_on=BEST_KEY, right_on="iso_code", how="inner"
)
n_change = len(chg_map)
n_up = int((chg_map["change"] > 0).sum())
n_flat = int((chg_map["change"] == 0).sum())
n_down = int((chg_map["change"] < 0).sum())
largest = chg_map.loc[chg_map["change"].idxmax()]
falls = chg_map[chg_map["change"] < 0][["ADMIN", "change"]]

# ---------------------------------------------------------------- W1 maps
joined18 = world.merge(
    t2018, left_on=BEST_KEY, right_on="iso_code", how="left"
).rename(columns={"solar_share_elec": "solar_2018"})

panel = joined23[["ADMIN", BEST_KEY, "CONTINENT", "geometry", "solar_2023"]].copy()
panel["solar_2018"] = joined18["solar_2018"].values
panel = panel[panel["CONTINENT"] != "Antarctica"].to_crs(EQUAL_EARTH)

# one palette, one set of limits, shared by both panels
BREAKS = [0, 1, 2, 5, 10, 15, 20, 30]
CMAP = plt.get_cmap("YlOrRd", len(BREAKS) - 1)
NORM = BoundaryNorm(BREAKS, CMAP.N)
MISSING = {"color": "#9e9e9e", "edgecolor": "white", "linewidth": 0.2}

fig, axes = plt.subplots(2, 1, figsize=(11, 9.5))
fig.subplots_adjust(hspace=0.02)
for ax, col, yr in zip(axes, ["solar_2018", "solar_2023"], [2018, 2023]):
    n_units = int(panel[col].notna().sum())
    panel.plot(ax=ax, column=col, cmap=CMAP, norm=NORM,
               edgecolor="white", linewidth=0.2, missing_kwds=MISSING)
    ax.set_title(f"Solar share of electricity, {yr} (Equal Earth) — "
                 f"{n_units} map units with a value", fontsize=12)
    ax.set_axis_off()
    ax.legend(handles=[Line2D([0], [0], marker="s", color="none",
                              markerfacecolor="#9e9e9e", markersize=10,
                              label="no value (not zero)")],
              loc="lower left", bbox_to_anchor=(0.02, 0.16),
              frameon=False, fontsize=8.5)

# the two units that have a 2018 value but no 2023 value are the whole story
lost = panel[panel["solar_2018"].notna() & panel["solar_2023"].isna()]
for _, row in lost.iterrows():
    pt = row.geometry.representative_point()
    axes[1].annotate(f"{row['ADMIN']}: reporting ends 2022",
                     xy=(pt.x, pt.y), xytext=(pt.x + 2.2e6, pt.y + 1.6e6),
                     fontsize=7.5, color="#333333",
                     arrowprops=dict(arrowstyle="-", color="#333333", linewidth=0.6))

cbar = fig.colorbar(plt.cm.ScalarMappable(norm=NORM, cmap=CMAP),
                    ax=axes, orientation="horizontal",
                    fraction=0.035, pad=0.02, ticks=BREAKS)
cbar.set_label("% of electricity generation (same palette and limits on both maps)")
fig.savefig(FIG / "w1_solar_2018_vs_2023_equal_earth.svg", format="svg", bbox_inches="tight")
plt.close(fig)

# difference panel: how much of the 2023 pattern is new since 2018
panel["gain"] = panel["solar_2023"] - panel["solar_2018"]
fig, ax = plt.subplots(figsize=(11, 5.5))
panel.plot(ax=ax, column="gain", cmap="YlGnBu", legend=True,
           edgecolor="white", linewidth=0.2,
           legend_kwds={"label": "percentage-point change, 2018 to 2023",
                        "orientation": "horizontal", "fraction": 0.04, "pad": 0.02},
           missing_kwds=MISSING)
ax.set_title("Change in solar share, 2018 to 2023 (Equal Earth)", fontsize=12)
ax.set_axis_off()
fig.savefig(FIG / "w1_solar_change_2018_2023.svg", format="svg", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- report
def val(table: pd.DataFrame, iso: str):
    hit = table[table["iso_code"] == iso]["solar_share_elec"]
    return float(hit.iloc[0]) if len(hit) else None


print("=" * 64)
print(f"Focus country k={K_COUNTRY}: {FOCUS_NAME} ({FOCUS_ISO})")
print("=" * 64)
print("\n-- Part I (Assignment 3) --")
print(f"countries with a 2023 value, aggregates removed : {len(t2023)}")
for k in keys:
    print(f"  map units matched on {k:<10}: {counts_2023[k]}")
print(f"best key                                        : {BEST_KEY}")
print(f"data rows finding no map unit (best key)        : {len(unmatched_rows)}")
print(f"map units with no value (excl. Antarctica) [{len(no_value)}]: {'; '.join(sorted(no_value))}")
print(f"ISO_A3 is -99 for: {sorted(world.loc[world.ISO_A3 == '-99', 'ADMIN'])}")
print(f"{FOCUS_NAME} 2023 solar share                      : {val(t2023, FOCUS_ISO)}")
print("\narea shares, Antarctica excluded (%)")
for c in ["Africa", "Europe"]:
    print(f"  {c:<8} Web Mercator {share_merc[c]:6.2f}   Equal Earth {share_ee[c]:6.2f}")
print("\nall continents:")
for c in sorted(share_ee.index):
    print(f"  {c:<22} Mercator {share_merc.get(c, float('nan')):6.2f}   Equal Earth {share_ee[c]:6.2f}")

print("\n-- Part I, change 2013-2023 --")
print(f"mapped countries with a change : {n_change}  (up {n_up}, unchanged {n_flat}, down {n_down})")
print(f"largest increase               : {largest['ADMIN']}  {largest['change']:+.3f} pp")
print(f"falls                          : {falls.to_dict('records')}")
c13, c23 = val(t2013, FOCUS_ISO), val(t2023, FOCUS_ISO)
print(f"{FOCUS_NAME}: 2013 {c13} -> 2023 {c23} = {c23 - c13:+.3f} pp")

print("\n-- Part II, W1 (2018) --")
print(f"countries with a 2018 value, aggregates removed : {len(t2018)}")
for k in keys:
    print(f"  map units matched on {k:<10}: {counts_2018[k]}")
print(f"map units with a 2018 value (best key {BEST_KEY}) : {counts_2018[BEST_KEY]}")
print(f"2023 for comparison                              : {counts_2023[BEST_KEY]}")
print(f"{FOCUS_NAME} 2018 solar share                       : {val(t2018, FOCUS_ISO)}")
print(f"{FOCUS_NAME} 2023 solar share                       : {val(t2023, FOCUS_ISO)}")
print(f"\nfigures written to {FIG}/")
