# Geospatial and climate data sources — evaluation depth

Use this when a task combines coordinates, elevation, and weather/climate values (HVAC load tables, site studies, risk screens, engineering calculators). It is a decision aid for what to trust and how to label it, not a substitute for reading the actual licence or standard.

## 1. Four layers of every data claim

| Layer | Example | What it permits you to say |
|---|---|---|
| Fact | A station recorded 103 m at a point | A number exists; not a reuse right |
| Compiled dataset | 973 district rows, normalised and joined | Selection/arrangement may be protected; licence applies |
| Service | Hosted API, mirror, refresh job | Terms of service govern calls and commercial use |
| Licence | CC BY, ODbL, public domain, proprietary | Determines fee, attribution, share-alike, commercial use |

A fact being public does not make a dataset free to reuse, and paying for an API does not make the underlying fact private. Evaluate the layer you actually consume.

### Licence decision table

| Regime | Commercial use | Attribution | Share-alike | Typical examples |
|---|---|---|---|---|
| Public domain / government works (explicit) | Yes | Not required (good practice) | No | NASA/USGS SRTM |
| Open data with attribution | Yes | Required | No | Copernicus DEM full-free-open tier, CC BY 4.0, ERA5-Land |
| Open data with share-alike | Yes | Required | Yes on derivative database | ODbL (OpenStreetMap) |
| Free but non-commercial | No | Required | Varies | Free tiers of hosted weather APIs |
| Restrictive / state fee-based | Only by permission or fee | As specified | As specified | National mapping agency paid products, archive data sold by meteorological institutes |

**Rule:** name the exact tier, not the brand. A Copernicus or ESA product family can contain both a full-free-open tier and a restrictive tier; the restrictive clause usually excepts datasets already legally available without restriction — verify the clause.

**Rule:** if commercial use is required, prefer a public-domain or attribution-only raster plus your own sampling code over a hosted API with a non-commercial free tier. You then pay nothing and owe only the licence's attribution notice.

## 2. Elevation / DEM data

| Source | Grid | Stated vertical accuracy | Datum | Note |
|---|---|---|---|---|
| Copernicus GLO-30/GLO-90 | ~30 m / ~90 m | ~4 m LE90 absolute | EGM2008 orthometric | DSM (surface, includes buildings/vegetation) |
| SRTM 1 arc-second | ~30 m | ~16 m LE90 design | EGM96 orthometric | Public domain; older, larger gaps |
| SRTM 3 arc-second | ~90 m | similar target | EGM96 (X-band: ellipsoid) | Coarser |

Rules:
- **DSM is not DTM.** Do not present a DEM surface value as a surveyed ground elevation; state which one the product uses.
- **Keep the vertical datum in the schema** (`EGM2008`, `EGM96`, `WGS84 ellipsoid`). Converting between geoid and ellipsoid is not optional when mixing sources; regional offsets can be around a metre or more.
- **Coordinate precision dominates DEM error.** Two decimal degrees is roughly a kilometre; even a few percent slope turns that into metres of elevation error. Store at least 5–6 decimals for a point.
- **Pressure sensitivity:** near sea level, 1 m of elevation error is about 0.12 hPa; a 4 m DEM error is under 0.5 hPa. In psychrometrics the elevation *correction itself* is far larger than the DEM error (roughly tenfold at a few hundred metres and much more at 1000 m). Prioritise applying the real site pressure over shaving DEM error.
- **Do not use DEM as a weather source.** Elevation alone contains no humidity, seasonality, or time; it can only support lapse-rate adjustment of temperatures from another source.

## 3. Climate design values (DH / KT / YT)

These are statistical design conditions, not readings.

- Cooling design dry-bulb is conventionally the annual **0.4 % / 1 % / 2 %** cumulative-frequency value; heating design dry-bulb the **99.6 % / 99 %** value. In an 8760-hour year, 0.4 % is about 35 exceeded hours.
- A defensible value needs **long hourly records** (roughly a decade or more), with a stated reference period and an explicit method. Short records, monthly means, or daily means are not design conditions.
- Wet-bulb is often derived from humidity because hourly wet-bulb is rarely observed; that adds uncertainty and must be disclosed.
- Reanalysis (ERA5-Land and similar) gives continuous hourly series and clean licensing, but grids smooth local extremes. Treat it as a modelled estimate, calibrate against stations, and never label it as station measurement.
- Interpolation methods (nearest station, IDW, kriging, regression on elevation) have no universal winner. Validate with held-out stations, and report error for extremes separately from mean-temperature error.
- If no qualifying historical data are reachable: leave the design-value columns `NULL`, keep the coarse administrative reference in a separate `province_reference` field, and set a low quality class. Do not copy the coarse value into the district value column.

## 4. Quality classes and provenance fields

Use **per-parameter** quality flags, not one row-level flag: elevation can be class A while wet-bulb is class D.

| Class | Meaning |
|---|---|
| A | Long-term, sufficient station record; representativeness verified |
| B | Near/climatically suitable station with limited adjustment |
| C | Reanalysis or equivalent, partly validated against stations |
| D | Coarse administrative reference temporarily transferred; unverified |
| E | No usable data; value is `NULL` |

Minimum provenance fields for a deliverable row: `source`, `method`, `reference_period`, `retrieved_at`, `station_id`, `quality`, `uncertainty_band`, `pre_sizing_only`. Include source URLs in a dataset-level `DATA_SOURCES.md`, not as unverified inline claims.

## 5. Access-audit checklist before generating a dataset

1. List each planned column and its candidate source.
2. Mark the source as: public anonymous access / free account / paid or credentials required / unavailable.
3. For gated sources, stop and ask the user for an export or for approval to proceed with `NULL` and reduced quality — do not invent or substitute.
4. Record the exact licence and tier for every source actually used, plus attribution text.
5. State which columns are measured, which are computed, which are estimates, and which are empty.
6. Cross-check counts: unit/province count, district count, duplicate keys, null counts, value ranges, and CSV/JSON parity.
7. Parse-test coordinates before adopting a source. Some repositories ship a CSV variant with extra dots (`37.545.247`) that cannot be cast to float while their JSON and a competing flat CSV parse cleanly; a build script pinned to the broken variant will not reproduce its own output.
8. Check that a requested per-row candidate count is arithmetically possible from the source inventory before promising it — if rows × candidates exceeds the available stations, the requirement must be relaxed or the surplus rows left `NULL`, not silently deduplicated.
