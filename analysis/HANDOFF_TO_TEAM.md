# Berre GIS handoff for Tuba and Ceren — 2026-12-08

## Private validated deliverables (NOT uploaded publicly)

- Municipal Üsküdar source GeoJSON: 33 polygons (32 Polygon, 1 MultiPolygon), WGS84 EPSG:4326, checked geometry validity and name uniqueness.
- Üsküdar municipal population CSV: all 33 values exactly match GeoJSON values, sum **514,294**; publisher portal labels geometry data as **TÜİK 2025**.
- Calculated population density in **persons/km²** uses official `NUFUS_MIKTARI / YUZOLCUM_km2`, not confusing source `NUFUS_YOGUNLUGU_m2` field.
- Source geometry has **7 overlapping pairs above 1 m²**, including 1,178 m² and 1,209 m² intersections; review before a strict topological import.
- Private original AFAD Excel has 14,036 grid rows. The 33 Üsküdar mahalle interior representative points all share nearest node **(29.05, 41.05) PGA 0.33198151g, DD-2**. Nearest-node distance 0.642–5.646km; this method **cannot rank** the mahalle hazard. Do not present as 33 independently measured official AFAD values.
- Kadıköy: original 21 geometric shapes, missing shapefile `.dbf/.shx/.prj` companions; separate population CSV has six internal discrepancies.

## Proposed schema (coordinate with Tuba before implementation)

- Composite key: `(ilce, mahalle_kimlik_no)`; verify IDs with team before final.
- Attributes: `ilce TEXT`, `mahalle_adi TEXT`, `mahalle_kimlik_no INTEGER`, `nufus_resmi INTEGER`, `alan_km2_kaynak DOUBLE PRECISION`, `kisi_km2_hesaplanan DOUBLE PRECISION`, `geom geometry(MultiPolygon,4326)`.
- Use PostGIS `ST_Multi` when importing because source has Polygon *and* MultiPolygon; otherwise a strict MultiPolygon column can reject source geometries.
- Keep separate source URL, vintage, license, transform version and QA flags. The full municipal geometry and raw AFAD Excel must be handled under applicable publisher terms and are intentionally **not part of this public repo**.

## Ceren's map

**Safe today:** Üsküdar polygons and population-density map. Label density as persons/km².

**NOT safe today:** an official mahalle seismic risk score, individual collapse prediction, neighbourhood seismic ranking inferred from the coarse AFAD Excel grid. A multi-criteria priority score requires valid input variables and justified weights.

## Next official-data dependencies

1. Kadıköy complete municipal shapefile with attribute/CRS companions or verified municipality GeoJSON.
2. Corrected/confirmed Kadıköy 2025 published population figures.
3. Official/adequately sourced building footprints, roads and emergency-service points for both districts.
4. More spatially resolved original AFAD hazard data with permissions and documented measurement/sampling method.

Sources: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi ; https://acikveri.uskudar.bel.tr/dataset/uskudar-da-mahalle-nufuslari ; https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesindeki-mahalle-sinirlari ; https://tdth.afad.gov.tr/
