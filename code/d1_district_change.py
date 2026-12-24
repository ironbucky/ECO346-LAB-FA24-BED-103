"""
ECO346 Lab Exam, Section A - FA24-BED-103
Part II, Q14, district change D1: a stricter threshold (fies_raw >= 5).

Recomputes the district shares of food-insecure households with the stricter
cut-off, maps them with five Fisher-Jenks classes beside the Assignment 4
Fisher-Jenks map (fies_raw >= 4), and reports the new break values together
with the focus district's new share and class.

Both maps show Gilgit-Baltistan, Azad Jammu and Kashmir and the five
Balochistan districts with no PSLM households in gray, labelled "not
surveyed", and mark every district with fewer than 50 households, as in
Assignment 4.

Also recomputes the Assignment 4 numbers that Part I asks for.

Run:  python code/d1_district_change.py
"""

from pathlib import Path

import geopandas as gpd
import mapclassify
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

mpl.use("Agg")

DATA = Path("DVTE/data")
FIG = Path("figures")
FIG.mkdir(parents=True, exist_ok=True)

EQUAL_EARTH = "EPSG:8857"
N = 103                        # last three digits of FA24-BED-103
K_DISTRICT = ((N - 1) % 126) + 1
BASE_THRESHOLD = 4             # Assignment 4
D1_THRESHOLD = 5               # the change
K_CLASSES = 5
SMALL_SAMPLE = 50

PROV_NAME = {1: "Khyber Pakhtunkhwa", 2: "Punjab", 3: "Sindh", 4: "Balochistan"}

# ---------------------------------------------------------------- data
hh = pd.read_csv(DATA / "pslm_hh_subset.csv")
codes = pd.read_csv(DATA / "geo" / "pslm2019_district_codes.csv")
districts = gpd.read_file(DATA / "geo" / "pak_districts_pslm2019.gpkg")

focus = codes.iloc[K_DISTRICT - 1]
FOCUS_CODE = int(focus["dist_code"])
FOCUS_NAME = str(focus["pslm_name"]).title()
FOCUS_HH = int(focus["n_households"])

# Assignment 4 denominator: households that answered the full FIES module
answered = hh[hh["fies_raw"].notna()].copy()


def district_share(df: pd.DataFrame, threshold: int, weighted: bool = True) -> pd.Series:
    """Weighted % of households with fies_raw >= threshold, by district."""
    d = df.assign(fi=(df["fies_raw"] >= threshold).astype(float))
    w = "hhweight" if weighted else None

    def agg(g):
        return 100 * np.average(g["fi"], weights=g["hhweight"] if w else None)

    return d.groupby("dist_code")[["fi", "hhweight"]].apply(agg).rename("share")


share_a4 = district_share(answered, BASE_THRESHOLD)
share_d1 = district_share(answered, D1_THRESHOLD)

counts = answered.groupby("dist_code").size().rename("n_answered")
file_counts = hh.groupby("dist_code").size().rename("n_in_file")

table = (
    codes.set_index("dist_code")
    .join(share_a4).join(share_d1.rename("share_d1"))
    .join(counts).join(file_counts)
    .rename(columns={"share": "share_a4"})
)
table["small"] = table["n_households"] < SMALL_SAMPLE

# ---------------------------------------------------------------- classification
cls_a4 = mapclassify.FisherJenks(table["share_a4"].values, k=K_CLASSES)
cls_d1 = mapclassify.FisherJenks(table["share_d1"].values, k=K_CLASSES)
quant_a4 = mapclassify.Quantiles(table["share_a4"].values, k=K_CLASSES)

table["class_a4"] = cls_a4.yb + 1
table["class_d1"] = cls_d1.yb + 1
table["class_quantile_a4"] = quant_a4.yb + 1

# ---------------------------------------------------------------- province shares
answered = answered.assign(prov=answered["dist_code"] // 100)
prov_share = {}
for p, name in PROV_NAME.items():
    sub = answered[answered["prov"] == p]
    fi = (sub["fies_raw"] >= BASE_THRESHOLD).astype(float)
    prov_share[name] = 100 * np.average(fi, weights=sub["hhweight"])

# Islamabad (212) sits inside the Punjab code block; report Punjab both ways
pj = answered[(answered["prov"] == 2) & (answered["dist_code"] != 212)]
prov_share["Punjab (excl. Islamabad)"] = 100 * np.average(
    (pj["fies_raw"] >= BASE_THRESHOLD).astype(float), weights=pj["hhweight"]
)

FOCUS_PROV = PROV_NAME[FOCUS_CODE // 100]

# ---------------------------------------------------------------- map helper
GRAY = "#cccccc"
CMAP = ListedColormap(plt.get_cmap("YlOrBr")(np.linspace(0.12, 0.95, K_CLASSES)))

geo = districts.to_crs(EQUAL_EARTH).merge(
    table.reset_index(), on="dist_code", how="left"
)
surveyed = geo[geo["in_pslm"] == 1]
unsurveyed = geo[(geo["in_pslm"] == 0) | (geo["share_a4"].isna())]


def draw(ax, column, classifier, title):
    bins = [classifier.yb.min()] + list(classifier.bins)
    edges = [float(surveyed[column].min())] + list(classifier.bins)
    norm = BoundaryNorm(edges, K_CLASSES)

    unsurveyed.plot(ax=ax, color=GRAY, edgecolor="white", linewidth=0.3)
    surveyed.plot(ax=ax, column=column, cmap=CMAP, norm=norm,
                  edgecolor="white", linewidth=0.3)

    small = surveyed[surveyed["small"]]
    pts = small.representative_point()
    ax.scatter(pts.x, pts.y, s=22, facecolor="none", edgecolor="black",
               linewidth=0.9, zorder=5)

    f = surveyed[surveyed["dist_code"] == FOCUS_CODE].representative_point()
    ax.scatter(f.x, f.y, s=70, marker="*", color="#1b6ca8",
               edgecolor="white", linewidth=0.5, zorder=6)

    ax.set_title(title, fontsize=11)
    ax.set_axis_off()

    labels = []
    lo = float(surveyed[column].min())
    for i, hi in enumerate(classifier.bins):
        labels.append(f"{lo:.2f} – {hi:.2f}")
        lo = hi
    handles = [Patch(facecolor=CMAP(i), edgecolor="white", label=labels[i])
               for i in range(K_CLASSES)]
    handles += [
        Patch(facecolor=GRAY, edgecolor="white", label="not surveyed"),
        plt.Line2D([0], [0], marker="o", linestyle="none", markerfacecolor="none",
                   markeredgecolor="black", markersize=7,
                   label=f"fewer than {SMALL_SAMPLE} households"),
        plt.Line2D([0], [0], marker="*", linestyle="none", color="#1b6ca8",
                   markersize=11, label=f"focus district: {FOCUS_NAME}"),
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.02, 0.98),
              fontsize=7.5, frameon=False,
              title="% of households", title_fontsize=8)


fig, axes = plt.subplots(1, 2, figsize=(15, 7))
draw(axes[0], "share_a4", cls_a4,
     "Assignment 4: food insecure at fies_raw ≥ 4\n(five Fisher–Jenks classes)")
draw(axes[1], "share_d1", cls_d1,
     "D1: stricter threshold, fies_raw ≥ 5\n(five Fisher–Jenks classes)")
fig.suptitle("Share of food-insecure households, Pakistan districts, PSLM 2019–20",
             fontsize=13)
fig.savefig(FIG / "d1_fisher_jenks_threshold4_vs_5.svg", format="svg", bbox_inches="tight")
plt.close(fig)

# scatter: how the stricter cut-off moves districts
fig, ax = plt.subplots(figsize=(6.5, 6.5))
ax.scatter(table["share_a4"], table["share_d1"], s=18, alpha=0.65,
           color="#b8540a", edgecolor="none")
lim = max(table["share_a4"].max(), table["share_d1"].max()) * 1.05
ax.plot([0, lim], [0, lim], color="#888888", linewidth=0.8, linestyle="--")
f = table.loc[FOCUS_CODE]
ax.scatter([f["share_a4"]], [f["share_d1"]], s=90, marker="*", color="#1b6ca8", zorder=5)
ax.annotate(FOCUS_NAME, (f["share_a4"], f["share_d1"]),
            textcoords="offset points", xytext=(8, 4), fontsize=9, color="#1b6ca8")
ax.set_xlabel("share at fies_raw ≥ 4 (Assignment 4), %")
ax.set_ylabel("share at fies_raw ≥ 5 (D1), %")
ax.set_title("Every district falls under the stricter cut-off", fontsize=11)
ax.set_xlim(0, lim); ax.set_ylim(0, lim)
fig.savefig(FIG / "d1_share_scatter.svg", format="svg", bbox_inches="tight")
plt.close(fig)

# ---------------------------------------------------------------- report
print("=" * 70)
print(f"Focus district k={K_DISTRICT}: {FOCUS_NAME} (dist_code {FOCUS_CODE}), {FOCUS_PROV}")
print("=" * 70)

print("\n-- Part I (Assignment 4) --")
print(f"districts                                  : {len(table)}")
print(f"map units receiving a value                : {int(geo['share_a4'].notna().sum())} of {len(geo)}")
print(f"districts with fewer than 50 households    : {int(table['small'].sum())}")
print("   " + "; ".join(
    f"{r.pslm_name.title()} {int(r.n_households)}"
    for r in table[table["small"]].sort_values("n_households").itertuples()))
print(f"quantile breaks (A4)    : {' '.join(f'{b:.2f}' for b in quant_a4.bins)}")
print(f"   counts               : {list(quant_a4.counts)}")
print(f"Fisher-Jenks breaks (A4): {' '.join(f'{b:.2f}' for b in cls_a4.bins)}")
print(f"   counts               : {list(cls_a4.counts)}")
print(f"minimum share           : {table['share_a4'].min():.3f}")

print(f"\n{FOCUS_NAME}:")
print(f"   share (A4, fies_raw>=4)  : {f['share_a4']:.3f}")
print(f"   households in file       : {FOCUS_HH}   answered full FIES: {int(f['n_answered'])}")
print(f"   quantile class           : {int(f['class_quantile_a4'])}")
print(f"   Fisher-Jenks class       : {int(f['class_a4'])}")

print("\nprovince shares (fies_raw >= 4):")
for k_, v in prov_share.items():
    print(f"   {k_:<26} {v:6.3f}")
print(f"   {FOCUS_NAME} minus {FOCUS_PROV}: "
      f"{f['share_a4'] - prov_share[FOCUS_PROV]:+.3f} pp")

print("\n-- Part II, D1 (fies_raw >= 5) --")
print(f"new Fisher-Jenks breaks : {' '.join(f'{b:.2f}' for b in cls_d1.bins)}")
print(f"   counts               : {list(cls_d1.counts)}")
print(f"national range          : {table['share_d1'].min():.3f} to {table['share_d1'].max():.3f}")
print(f"   highest district     : {table.loc[table['share_d1'].idxmax(), 'pslm_name'].title()}")
print(f"   A4 highest district  : {table.loc[table['share_a4'].idxmax(), 'pslm_name'].title()} "
      f"({table['share_a4'].max():.3f} -> {table.loc[table['share_a4'].idxmax(), 'share_d1']:.3f})")
print(f"\n{FOCUS_NAME} new share  : {f['share_d1']:.3f}  (was {f['share_a4']:.3f})")
print(f"{FOCUS_NAME} new class  : {int(f['class_d1'])}  (was {int(f['class_a4'])})")
print(f"districts at exactly 0 under D1 : {int((table['share_d1'] == 0).sum())}")
print(f"districts whose class falls     : {int((table['class_d1'] < table['class_a4']).sum())}")
print(f"districts whose class rises     : {int((table['class_d1'] > table['class_a4']).sum())}")
print(f"rank correlation A4 vs D1 (Spearman): "
      f"{table['share_a4'].corr(table['share_d1'], method='spearman'):.4f}")

table.to_csv("code/district_shares_a4_d1.csv")
print(f"\nfigures written to {FIG}/ ; table written to code/district_shares_a4_d1.csv")
