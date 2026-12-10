# Üsküdar mahalle GeoJSON inspection — 2026-12-08

Input: user-supplied `uskudar_mahalle_bilgi.geojson` (approximately 350 KB). This is a **structural inspection**, not independent authentication of the municipality's exact download or data publication year.

- Format: GeoJSON `FeatureCollection`; 33 features.
- Geometries: 32 `Polygon`, 1 `MultiPolygon`; all 33 valid and nonempty by Shapely.
- Approximate coordinate bounds [longitude min, latitude min, longitude max, latitude max]: [29.00382, 40.99262, 29.09166, 41.07805], consistent with Üsküdar's general area. No explicit CRS field; GeoJSON convention uses WGS84 longitude/latitude.
- All 33 names in `MAHALLE_ADI` and identifiers in `MAHALLE_KIMLIKNO` are unique. Fields include `OBJECTID`, `Shape_Length`, `Shape_Area`, `MAHALLE_ADI`, `MAHALLE_KIMLIKNO`, `NUFUS_YOGUNLUGU_m2`, `NUFUS_MIKTARI`, and `YUZOLCUM_km2`.
- Sum of `NUFUS_MIKTARI`: **514294**, consistent with the previously inspected Üsküdar population table sum. This does not authenticate publication date.
- Data year not embedded in this file; must be confirmed from publisher's dataset metadata.
- Important unit caveat: e.g. Ahmediye has population 8180 and area 0.22528011035025333 km², which implies roughly 36,310 persons/km², while `NUFUS_YOGUNLUGU_m2` is 36.31035105. There is a 1000x scale discrepancy versus persons/km². Confirm publisher's definition and **do not relabel density as persons/m² or persons/km² without checking**.
- No original GeoJSON binary committed; source download/license/redistribution conditions must be verified before publishing raw geodata.

Next steps: join reliable 2025 population records only after checking year; use neighbourhood geometry for spatial overlays after authoritative provenance verification and boundary/name review in QGIS; retain original data locally under git-ignored `data/raw`. AFAD nationwide grid must be spatially matched to these polygons with a documented method, not treated as 33 direct neighbourhood measurements.
