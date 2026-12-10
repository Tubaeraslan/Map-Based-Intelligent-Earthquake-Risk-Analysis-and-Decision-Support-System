# Dataset source and redistribution register (2026-12-08)

This repository is **public**. The following distinctions apply to original user-provided datasets.

## Publicly committed datasets
- `kadikoy_population_2025_original.csv`: Original **2025 Mahalle Nüfuslarının Cinsiyete Göre Dağılımı** CSV supplied by Berre. Dataset publisher **Kadıköy Belediyesi**, underlying data attributed to **TÜİK**. Dataset: https://acikveri.kadikoy.bel.tr/tr/dataset/mahalle-nufuslarinin-cinsiyete-gore-dagilimi . Publisher site lists **Creative Commons Attribution 4.0 International (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/ . Copied without correction. Attribution retained here. Six original rows contain differences between male + female and reported total; see `../dataset_intake_audit_2026-12-08.md`. **Do not use these inconsistent values until verified with the publisher.**

- `uskudar_mahalle_bilgi_original.geojson`: Original complete **33-feature Üsküdar Belediyesi** neighbourhood GeoJSON supplied by Berre, now publicly committed **under the publisher-listed Üsküdar Açık Veri Lisansı (ULASAV)** with explicit source attribution. Dataset: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi/resource/13254b3b-90f9-49ad-868d-33c2cc2ad2b0 ; license: https://ulasav.csb.gov.tr/license . ULASAV 1.0 license summary permits redistribution with attribution. Original values unchanged; source boundaries have seven minor polygon overlaps. Population data credited to **TÜİK 2025** by dataset portal. This repository does not claim endorsement by the municipality.
- `uskudar_population_2025_checked.csv`: Derived, **attributed** CSV of 33 municipal IDs, names, population, municipality area and **computed persons/km²**, based on above original Üsküdar GeoJSON. Derived field = population / municipality area (km²); it is not seismic risk or an officially recalculated population density by publisher.

- `data/bootstrap/neighborhoods_54.geojson`: Derived 54-neighbourhood database handoff. Kadıköy boundaries come from Topografya/OSM (ODbL 1.0); Üsküdar boundaries come from the municipality's ULASAV GeoJSON; population sources and transformations are recorded in `analysis/prepare_backend_mahalle.py`. OSM attribution is retained in the API and project documentation. This file is included only as the reproducible backend seed; source limitations still apply.

## Reproducible OSM bootstrap assets
- `data/bootstrap/osm/uskudar/uskudar_osm_full.zip`, `data/bootstrap/osm/kadikoy_features_partial/kadikoy_osm_partial.zip`, and `data/bootstrap/osm/kadikoy_roads/kadikoy_roads.zip`: compact archives of the 2026-12-09 OSM/OSMnx handoff, redistributed under ODbL 1.0 with source manifests and attribution. SHA-256 values match the source artifact records in `database/schema/003_osm_layers.sql`. The Kadıköy features archive is intentionally partial; its road network is in the separate successful road archive.
- `database/setup_local.py` verifies these checksums, extracts the archives into git-ignored `data/raw/`, applies the schemas, and imports the seed datasets. Do not remove the ODbL attribution when redistributing these assets.

## Original files retained outside Git, not published
- `mahalle_nufus.csv` and `mahalle_nufus.xlsx`: Üsküdar municipality neighbourhood population source: https://acikveri.uskudar.bel.tr/dataset/uskudar-da-mahalle-nufuslari ; publication terms need confirmation. Supplied file has 33 rows. Municipality GeoJSON metadata explicitly cites **TÜİK-2025**, but original population file should be independently matched to its revision.
- `TDTH_PARAMETRE_VERILERI.xlsx`: **AFAD** TDTH original export obtained by Berre from https://tdth.afad.gov.tr/ ; includes national coordinates and PGA/spectral parameters. AFAD public use terms mention **written permission for reproduction/distribution**, not just source attribution. Do **not** upload original Excel to this public repo without verifying permission. Original file is not a mahalle table.
- `mahalle_sinir.shp`: only one component of Kadıköy municipality shapefile, missing `.shx` and `.dbf`. Original file not complete; do not commit or analyze as validated neighbourhood polygons.
- Excel copies of CSV files: not needed in public repo to avoid duplicating datasets.

## Safe workflow
1. Keep downloaded/extracted working copies under local git-ignored `data/raw`; only explicitly documented bootstrap assets are committed.
2. Validate numbers, administrative boundaries, coordinate reference systems, and dataset publication years before analysis.
3. Commit derived datasets only after source licensing and shareability are verified; document any transformation and its limitations.
4. Use original AFAD values for research only with appropriate attribution and any required permissions. Do not fabricate sample PGA values or claim official risk predictions.

No original AFAD Excel or incomplete Kadıköy shapefile was uploaded. The original Üsküdar GeoJSON and attributed, derived population CSV were committed under ULASAV, with their source/processing noted above.
