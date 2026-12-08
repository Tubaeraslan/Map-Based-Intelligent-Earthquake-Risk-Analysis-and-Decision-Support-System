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
