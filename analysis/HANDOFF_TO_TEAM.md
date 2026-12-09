# Berre GIS handoff for Tuba and Ceren — 2026-12-08

## Municipal deliverables and private AFAD QA

- Public, attributed Üsküdar GeoJSON at `analysis/datasets/uskudar_mahalle_bilgi_original.geojson`: 33 polygons (32 Polygon, 1 MultiPolygon), WGS84 EPSG:4326, checked geometry validity and name uniqueness.
- Public derived population CSV at `analysis/datasets/uskudar_population_2025_checked.csv`, checked against privately supplied original municipal population CSV: all 33 values exactly match GeoJSON values, sum **514,294**; publisher portal labels geometry data as **TÜİK 2025**.
- Calculated population density in **persons/km²** uses official `NUFUS_MIKTARI / YUZOLCUM_km2`, not confusing source `NUFUS_YOGUNLUGU_m2` field.
- Source geometry has **7 overlapping pairs above 1 m²**, including 1,178 m² and 1,209 m² intersections; review before a strict topological import.
- Private original AFAD Excel has 14,036 grid rows. The 33 Üsküdar mahalle interior representative points all share nearest node **(29.05, 41.05) PGA 0.33198151g, DD-2**. Nearest-node distance 0.642–5.646km; this method **cannot rank** the mahalle hazard. Do not present as 33 independently measured official AFAD values.
- Kadıköy: original 21 geometric shapes, missing shapefile `.dbf/.shx/.prj` companions; separate population CSV has six internal discrepancies.

## Proposed schema (coordinate with Tuba before implementation)

- Composite key: `(ilce, mahalle_kimlik_no)`; verify IDs with team before final.
- Attributes: `ilce TEXT`, `mahalle_adi TEXT`, `mahalle_kimlik_no INTEGER`, `nufus_resmi INTEGER`, `alan_km2_kaynak DOUBLE PRECISION`, `kisi_km2_hesaplanan DOUBLE PRECISION`, `geom geometry(MultiPolygon,4326)`.
- Use PostGIS `ST_Multi` when importing because source has Polygon *and* MultiPolygon; otherwise a strict MultiPolygon column can reject source geometries.
- Keep separate source URL, vintage, license, transform version and QA flags. Municipal Üsküdar geometry and derived population CSV are available publicly with ULASAV source attribution. **The original AFAD Excel and its derived grid values remain private and must not be published without the required permission.**

## Ceren's map

**Safe today:** Üsküdar polygons and population-density map. Label density as persons/km².

**NOT safe today:** an official mahalle seismic risk score, individual collapse prediction, neighbourhood seismic ranking inferred from the coarse AFAD Excel grid. A multi-criteria priority score requires valid input variables and justified weights.

## Next official-data dependencies

1. Kadıköy complete municipal shapefile with attribute/CRS companions or verified municipality GeoJSON.
2. Corrected/confirmed Kadıköy 2025 published population figures.
3. Official/adequately sourced building footprints, roads and emergency-service points for both districts.
4. More spatially resolved original AFAD hazard data with permissions and documented measurement/sampling method.

Sources: https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi ; https://acikveri.uskudar.bel.tr/dataset/uskudar-da-mahalle-nufuslari ; https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesindeki-mahalle-sinirlari ; https://tdth.afad.gov.tr/


## ADDENDUM — verified historical neighbourhood scenario data (2026-12-09)
- New model output: `analysis/datasets/ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv`.
- 54 neighbourhood rows, strictly `(district, UAVT code)` linked to existing 2025 neighbourhood dataset. Model **date is 2019**, Mw 7.5 **nighttime**, source authority İBB–Kandilli (open data publicly mirrored, original direct CKAN endpoint timed out).
- Kadıköy 21 rows: 208 very-heavy + 505 heavy = 713 estimated severely damaged buildings, scenario deaths 190.
- Üsküdar 33 rows: 146 very-heavy + 493 heavy = 639 estimated severely damaged buildings, deaths 95. Cross-checked Üsküdar official report Table 5-1.
- This is **not AFAD-RED data, not actual post-event damage, not a 2026 building safety classification**, and should not be described as a validated 0–100 official earthquake risk score.
- Details: `analysis/datasets/AFAD_VE_IBB_MAHALLE_SENARYO_2026-12-09.md`. Join by original UAVT code; UI layer disclaimer mandatory.
