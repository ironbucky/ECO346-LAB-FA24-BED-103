# ECO346 Lab Exam, Section A — FA24-BED-103

Chapter 7. Part II of the lab exam: one change to the Assignment 3 code (world) and one
change to the Assignment 4 code (districts), predicted first, then run and explained.

**Registration number:** FA24-BED-103 → `N = 103`

| Derived from N | Value |
|---|---|
| Focus country, `k = ((N−1) mod 217) + 1` | **103 → Cambodia (KHM)** |
| Focus district, `k = ((N−1) mod 126) + 1` | **103 → Gwadar (`dist_code` 406), Balochistan** |
| World change (N odd) | **W1 — an earlier year (2018)** |
| District change (N mod 3 = 1) | **D1 — a stricter threshold, `fies_raw ≥ 5`** |

Language: **Python** (geopandas, mapclassify, matplotlib).

## Contents

```
code/
  w1_world_change.py            W1: 2018 beside 2023, Equal Earth, shared palette and limits
  d1_district_change.py         D1: fies_raw >= 5, five Fisher-Jenks classes beside Assignment 4
  district_shares_a4_d1.csv     per-district shares and classes under both thresholds
figures/
  w1_solar_2018_vs_2023_equal_earth.svg
  w1_solar_change_2018_2023.svg
  d1_fisher_jenks_threshold4_vs_5.svg
  d1_share_scatter.svg
```

Both scripts read the course data from `DVTE/data` and write SVGs to `figures/`.

```
python code/w1_world_change.py
python code/d1_district_change.py
```

---

## Q13 — World change W1: an earlier year (2018)

The 2018 solar share is mapped in Equal Earth directly above the Assignment 3 map of 2023.
Both panels use the same palette (`YlOrRd`, seven classes) and the same colour-scale limits
(breaks at 0, 1, 2, 5, 10, 15, 20, 30 %), so the two can be compared by colour alone.

### Results

| | 2018 | 2023 |
|---|---|---|
| Countries with a value (aggregates removed) | 212 | 210 |
| Map units matched on `ISO_A3` | 169 | 167 |
| Map units matched on **`ISO_A3_EH`** (best key) | **171** | **169** |
| Map units matched on `ADM0_A3` | 169 | 167 |
| Cambodia's solar share | **0.244 %** | 6.029 % |

**Map units with a 2018 value, best key: 171.**
**Cambodia's 2018 value: 0.244 % (0.2 % to one decimal).**

The two map units that have a 2018 value but no 2023 value are **Lesotho** and **Ukraine**.
Both series end in 2022, so they are gray on the 2023 map and coloured on the 2018 one.

### Prediction against result

Predicted: the number of map units with a value would be **smaller** in 2018, and Cambodia's
2018 share would be **lower**. Reason given: solar reporting and generation both expanded over
2018–2023.

Half right. Cambodia's share is lower exactly as expected — 0.244 % against 6.029 %, and the
2018 panel is visibly paler everywhere. But coverage went the other way: 171 map units in 2018
against 169 in 2023. I had assumed data coverage grows with time, so the older year must be
thinner. It thins at the *recent* end instead: Lesotho and Ukraine stop reporting after 2022,
and nothing re-enters. The map's coverage is set by the join and by reporting lag, not by how
much solar exists. **Chapter 7 idea: missing data on a choropleth — gray means "no value", not
zero, and the join decides which units are coloured at all.** (97 words)

---

## Q14 — District change D1: a stricter threshold (`fies_raw ≥ 5`)

Assignment 4 counts a household as food insecure at `fies_raw ≥ 4`. D1 raises the cut-off to
`fies_raw ≥ 5`, recomputes every district share on the same weighted base (households that
answered the full FIES module, weighted by `hhweight`), and classifies with five Fisher–Jenks
classes beside the Assignment 4 map.

Both panels show Gilgit-Baltistan, Azad Jammu and Kashmir and the five Balochistan districts
with no PSLM households in gray, labelled "not surveyed", and ring every district with fewer
than 50 households.

### Results

| | Assignment 4 (`≥ 4`) | D1 (`≥ 5`) |
|---|---|---|
| Fisher–Jenks breaks | 7.49 · 14.80 · 23.03 · 31.97 · 58.78 | **3.91 · 8.71 · 15.49 · 28.64 · 49.86** |
| Class counts | 34 / 44 / 31 / 12 / 5 | 43 / 42 / 25 / 14 / 2 |
| National range | 0.66 – 58.78 % | 0.00 – 49.86 % |
| Highest district | Awaran 58.78 % | **Barkhan 49.86 %** |
| **Gwadar's share** | 2.146 % | **0.000 %** |
| **Gwadar's class** | 1 | **1** |

**New break values: 3.91 8.71 15.49 28.64 49.86.**
**Gwadar's new share: 0.0 %. Gwadar's new class: 1.**

Every district either falls or stays put — 116 fall, 10 are unchanged, none rises. Gwadar had
two food-insecure households at `≥ 4` and none at `≥ 5`, so its share goes to exactly zero.

### Prediction against result

Predicted: every share would **fall**, the breaks would shift **down**, the ranking would stay
similar, and Gwadar would stay in **class 1** near zero.

The direction was right on all three counts: no district rises, every break falls, and Gwadar
stays class 1 at 0.0 %. What I missed is that the cut-off does not simply scale the map down.
It rescores each district by where its households sit in the 4–8 range, so the ranking moves:
Spearman's ρ is 0.72, 29 districts drop a class and 23 gain one. Barkhan is untouched
(49.86 % both ways) and takes the top spot from Awaran (58.78 → 36.31), while Layyah collapses
from 41.04 % to 10.38 %. **Chapter 7 idea: the classification is a choice, not a property of
the data — same households, different cut-off, different map.** (100 words)

---

## Part I numbers reproduced by this code

Everything quoted in Part I of the main form is recomputed by the two scripts above.

**Assignment 3 (world).** 210 countries with a 2023 value once aggregates are removed.
Join matches: `ISO_A3` 167, `ISO_A3_EH` 169, `ADM0_A3` 167 — best key `ISO_A3_EH`.
41 data rows find no map unit. Seven map units get no value, Antarctica excluded: Western
Sahara, French Southern and Antarctic Lands, Lesotho, Ukraine, Northern Cyprus, Somaliland,
Kosovo. `ISO_A3` is `-99` for France, Norway, Kosovo, Northern Cyprus and Somaliland.
Cambodia's 2023 share is 6.029 %; its 2013 share is 0.0 %, a change of +6.029 pp.
Of 169 mapped countries with a change, 148 rose, 20 were unchanged and 1 fell (Slovakia,
−0.004 pp); the largest rise is Palestine, +40.000 pp.

Continent shares of mapped area, Antarctica excluded:

| Continent | Web Mercator | Equal Earth |
|---|---|---|
| Africa | 10.24 % | 22.18 % |
| Asia | 14.37 % | 23.14 % |
| Europe | 31.13 % | 17.08 % |
| North America | 34.62 % | 18.13 % |
| Oceania | 3.27 % | 6.30 % |
| South America | 6.36 % | 13.15 % |

**Assignment 4 (districts).** 126 districts; 126 of 133 map units receive a value.
Seven districts have fewer than 50 households: Sherani 26, Duki 37, Shaheed Sikandar Abad 37,
Lasbela 43, Kohlu 44, Awaran 46, Gwadar 49.
Quantile breaks 6.37 · 9.72 · 14.33 · 21.06 · 58.78 (counts 26/25/25/25/25).
Fisher–Jenks breaks 7.49 · 14.80 · 23.03 · 31.97 · 58.78 (counts 34/44/31/12/5).
Gwadar: 2.146 %, 49 households in the file, 47 with a complete FIES module, class 1 under both
schemes. Province shares: Khyber Pakhtunkhwa 8.96 %, Punjab 12.73 %, Sindh 13.85 %,
Balochistan 20.89 %. Gwadar minus Balochistan = −18.74 pp.

## Data

Course repository: <https://github.com/rafi-amiruddin/DVTE>

- `data/external/owid_energy_solar.csv` — Our World in Data, solar share of electricity
- `data/geo/world_ne110.gpkg` — Natural Earth Admin 0, 1:110m, 177 units
- `data/pslm_hh_subset.csv` — PSLM 2019–20 household subset, 19,556 households
- `data/geo/pak_districts_pslm2019.gpkg` — Pakistan districts matched to PSLM codes, 133 units
- `data/geo/pslm2019_district_codes.csv`, `data/countries.csv` — code lists used for `k`
