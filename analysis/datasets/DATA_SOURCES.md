# Dataset source and redistribution register (2026-12-08)

This repository is **public**. The following distinctions apply to original user-provided datasets.

## Publicly committed dataset
- `kadikoy_population_2025_original.csv`: Original **2025 Mahalle Nüfuslarının Cinsiyete Göre Dağılımı** CSV supplied by Berre. Dataset publisher **Kadıköy Belediyesi**, underlying data attributed to **TÜİK**. Dataset: https://acikveri.kadikoy.bel.tr/tr/dataset/mahalle-nufuslarinin-cinsiyete-gore-dagilimi . Publisher site lists **Creative Commons Attribution 4.0 International (CC BY 4.0)**: https://creativecommons.org/licenses/by/4.0/ . Copied without correction. Attribution retained here. Six original rows contain differences between male + female and reported total; see `../dataset_intake_audit_2026-12-08.md`. **Do not use these inconsistent values until verified with the publisher.**

## Original files retained outside Git, not published
- `uskudar_mahalle_bilgi.geojson`: Üsküdar Belediyesi open-data resource: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi/resource/13254b3b-90f9-49ad-868d-33c2cc2ad2b0 . Publisher labels this **Üsküdar Açık Veri Lisansı (ULASAV)**. Full redistribution terms have **not** been verified. This is 33 polygon features with TÜİK-2025 population fields, as described in publisher metadata. Keep local until licensing/public-redistribution obligations are confirmed.
- `mahalle_nufus.csv` and `mahalle_nufus.xlsx`: Üsküdar municipality neighbourhood population source: https://acikveri.uskudar.bel.tr/dataset/uskudar-da-mahalle-nufuslari ; publication terms need confirmation. Supplied file has 33 rows. Municipality GeoJSON metadata explicitly cites **TÜİK-2025**, but original population file should be independently matched to its revision.
- `TDTH_PARAMETRE_VERILERI.xlsx`: **AFAD** TDTH original export obtained by Berre from https://tdth.afad.gov.tr/ ; includes national coordinates and PGA/spectral parameters. AFAD public use terms mention **written permission for reproduction/distribution**, not just source attribution. Do **not** upload original Excel to this public repo without verifying permission. Original file is not a mahalle table.
- `mahalle_sinir.shp`: only one component of Kadıköy municipality shapefile, missing `.shx` and `.dbf`. Original file not complete; do not commit or analyze as validated neighbourhood polygons.
- Excel copies of CSV files: not needed in public repo to avoid duplicating datasets.

## Safe workflow
1. Keep originals under local git-ignored `data/raw` and record source, retrieval date and SHA-256.
2. Validate numbers, administrative boundaries, coordinate reference systems, and dataset publication years before analysis.
3. Commit derived datasets only after source licensing and shareability are verified; document any transformation and its limitations.
4. Use original AFAD values for research only with appropriate attribution and any required permissions. Do not fabricate sample PGA values or claim official risk predictions.

No raw AFAD Excel, Üsküdar GeoJSON or incomplete shapefile was uploaded in this commit.
