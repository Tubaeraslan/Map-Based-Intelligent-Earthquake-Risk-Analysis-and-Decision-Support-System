# Berre — GIS and official-data analysis

This folder contains data collection, technical validation and analysis scripts for
Kadıköy and Üsküdar. **No fabricated earthquake values or neighbourhood shapes.**

## Setup (macOS)
From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r analysis/requirements.txt
```

## Data types and provenance

- **Official neighbourhood boundaries:** obtain original files from Kadıköy and
  Üsküdar municipality open-data sources; validate with
  `prepare_official_boundaries.py`.
- **Earthquake hazard:** use only original AFAD Türkiye Deprem Tehlike Haritası
  values for a *documented, consistent* ground-motion level (for example DD-2).
  `validate_afad_tdth.py` checks a manually prepared CSV against its source
  record; it does **not** fetch, manufacture, interpolate or verify the numbers
  against AFAD's website automatically.
- **OSM:** `collect_data.py` provides supplementary district-level building,
  road, hospital and fire-station layers. It is *not official AFAD data* and
  is not an authoritative municipal neighbourhood boundary dataset.
- **Population:** use original TÜİK/municipality publications, citing date and
  geographic coverage; no placeholder population figures.

Keep raw and processed files under `data/raw` and `data/processed` (ignored
by Git). Record original source URL, download date, geographic level, license
and CRS alongside each dataset. Never claim a metric exists without a source.

## Municipal neighbourhood boundary validation

```bash
python analysis/prepare_official_boundaries.py \
  --source data/raw/kadikoy_original.geojson \
  --output data/processed/kadikoy_neighbourhoods_verified.geojson \
  --name-column name \
  --district Kadıköy \
  --source-url https://acikveri.kadikoy.bel.tr/
```

Replace the input filename and `--name-column` with those of the *actual*
official download. Technical validation cannot independently guarantee that
the data source includes every mahalle; manually verify polygon counts/names
and compare extents with municipality information in QGIS.

## Supplementary OpenStreetMap data

```bash
python analysis/collect_data.py --district kadikoy
python analysis/collect_data.py --district uskudar
```

Requires live OSM/Nominatim/Overpass access. Results are downloaded only when
the command is actually run; no claim is made that they have been downloaded.

## Density from verified polygons

```bash
python analysis/building_density.py \
  --neighbourhoods data/processed/kadikoy_neighbourhoods_verified.geojson \
  --buildings data/raw/kadikoy_buildings.geojson \
  --name-column mahalle_adi \
  --output data/processed/kadikoy_building_density.csv
```

This is **OSM building footprint density**, not seismic risk or building
resilience. OSM coverage may be incomplete.

## Validate original AFAD hazard table

Create a CSV whose `mahalle_adi,pga_g` values come from the original AFAD
TDTH output, with a documented representative-point selection method and
one consistent official hazard level. Preserve the original export separately.

```bash
python analysis/validate_afad_tdth.py \
  --input data/raw/afad_original_pga.csv \
  --output data/processed/afad_pga_validated.csv \
  --ground-motion-level DD-2 \
  --date-of-afad-export YYYY-MM-DD \
  --source-document path/to/original-afad-export
```

The script checks required columns, duplicate neighbourhood names, numeric
ranges and missing values; it records the input checksum and provenance.
It does **not** establish the authenticity of manually entered PGA values.
AFAD hazard maps are not earthquake event catalogs; PGA values are not
building collapse probabilities or complete earthquake risk estimates.

## Handoff and tests

Before importing into Tuba's PostGIS database, agree on a stable district +
mahalle identifier, source/measurement timestamps, and final columns.

```bash
python -m pytest analysis/tests -q
```

All test fixtures are synthetic and only test the software; they must never
be published as real geographical measurements.


## VERIFIED MUNICIPAL GIS workflow — 2026-12-08

Read [actual data findings](REAL_DATA_RESULTS_2026-12-08.md) first. The newest scripts are:
- build_verified_uskudar.py — joins original Üsküdar municipal GeoJSON and population CSV (strict name/number verification), derives persons/km² and checks polygon overlaps
- afad_nearest_grid_private.py — private descriptive sampling of AFAD's **original** 0.1° PGA grid, with source-node distance and explicit method limitations
- kadikoy_original_data_qa.py — audits the six Kadıköy population inconsistencies and missing shapefile components

Save original inputs to **local** data/raw/ (ignored by Git). AFAD Excel was **not** committed. The original Üsküdar GeoJSON and a derived, attributed 2025 population density CSV are available under `analysis/datasets/`, using the publisher-listed ULASAV open data licence. Input files are: uskudar_mahalle_bilgi.geojson, mahalle_nufus.csv, mahalle-nufuslarnn-cinsiyete-gore-dalm-2025.csv, mahalle_sinir.shp, TDTH_PARAMETRE_VERILERI.xlsx. The AFAD script requires an additional **privately extracted** CSV preserving original Excel coordinates and %10-in-50-years PGA values, with headers: boylam,enlem,pga_10pct_50y_g. Do not enter invented or interpolated values.

Usage from repository root:

    python analysis/build_verified_uskudar.py --geometry data/raw/uskudar_mahalle_bilgi.geojson --population data/raw/mahalle_nufus.csv --out data/processed
    python analysis/afad_nearest_grid_private.py --boundaries data/processed/uskudar_33_mahalle_private.geojson --original-grid-csv data/raw/afad_grid_private.csv --output data/processed/afad_nearest_private.csv
    python analysis/kadikoy_original_data_qa.py --population data/raw/mahalle-nufuslarnn-cinsiyete-gore-dalm-2025.csv --shapefile data/raw/mahalle_sinir.shp --output data/processed/kadikoy_original_qa.json

**Scientific limitation:** All 33 Üsküdar representative locations from this dataset map to the **same nearest** AFAD node (29.05, 41.05, 0.33198151 g). This approach cannot distinguish individual mahalles' seismic hazard. Do not make a hazard neighbourhood ranking, risk score, engineering collapse estimate, or damage forecast from this coarse grid. Original source usage and redistribution permissions must be followed.

## Separate experimental UI index

The backend and Risk Analysis page now expose a separate, exploratory relative area-priority index using the 2019 İBB–KRDAE scenario, population/building density, and OSM access proxies. It does **not** use the AFAD point sample or the coarse AFAD grid described above, and it is not a validated earthquake-risk score. The Selimiye access values remain missing and the neighborhood is unscored. See [`../docs/relative-priority-index.md`](../docs/relative-priority-index.md) for the calculation and sensitivity assumptions. The guarded analysis script above remains unchanged and retains its source-validation requirements.
