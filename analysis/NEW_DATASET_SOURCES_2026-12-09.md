# Remaining GIS dataset sources — 2026-12-09

These are source links verified through the dataset / official source pages. **Link verified != binary downloaded.** Do not describe a downloadable resource as already integrated until its actual bytes and attributes have been inspected.

## 1. Hospitals — Kadıköy Municipality official source, 2025
- Resource page: https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesi-saglik-kurum-ve-kuruluslarina-iliskin-bilgiler
- Direct CSV URL shown by publisher: https://acikveri.kadikoy.bel.tr/dataset/82f31278-0418-4727-a282-d13260903434/resource/6354e0f8-d166-4525-9457-6028c24d1a48/download/kadikoy-ilcesi-saglik-tesisleri.csv
- Download not verified by this execution environment. Publisher page (2025-04-11) confirms columns: `Ilce_Adi`, `Mahalle_Adi`, `Adres`, `Saglik_Tesisi_Adi`, `Ana_Kategori`, `Alt_Kategori`, `Latitude`, `Longitude`.
- Filter hospital-only records; veterinary clinics and polyclinics share the original CSV. Emergency department status requires independent verification.
- Source: Kadıköy Belediyesi, CC BY 4.0, based on an İBB dataset.

## 2. Fire stations — IBB official station listings
- https://itfaiye.ibb.gov.tr/m/tr/istasyonlar.html
- `datasets/ibb_itfaiye_resmi_adresler_kadikoy_uskudar.csv` records four names and addresses explicitly listed for the two districts.
- Source does NOT contain coordinates; geocode and validate road-access entrances before using in routing; do not fabricate lat/lon.
- Nearby stations outside the district may affect true accessibility and must also be considered.

## 3. Buildings
- IBB **historical** neighbourhood building counts: https://data.ibb.gov.tr/dataset/mahalle-bazli-bina-analiz-verisi (reported in research as 2017 vintage). Portal file could not be downloaded/verified here; counts are not building footprints and should not be treated as 2025/2026.
- OpenStreetMap: https://www.openstreetmap.org/ ; community, ODbL; obtain actual building polygons and timestamp the extract using `collect_data.py` or the downloadable research bundle's `osm_veri_indir.py`. Not an official building safety inventory.

## 4. Road network
- OpenStreetMap road geometries from OSMnx `graph_from_polygon(..., network_type="drive")`; ODbL 1.0. Not official roadway closure or emergency-vehicle routing data.
- Official open map research (slope map; not an extract of full routable roads): https://cbsakademi.ibb.istanbul/akademi/yol-egim-haritasi

## 5. Kadıköy administrative boundary issue
- https://acikveri.kadikoy.bel.tr/tr/dataset/kadikoy-ilcesindeki-mahalle-sinirlari
- The portal lists only `mahalle_sinir.shp`; user-supplied binary includes 21 shapes, but not the accompanying `.dbf`, `.shx`, `.prj`. The official municipality must supply those components or an authoritative GeoJSON with named neighbourhoods. DO NOT invent names/CRS in the absence of original metadata.

## 6. Already held
- Üsküdar's 33 neighbourhood polygons and population attributes: `datasets/uskudar_mahalle_bilgi_original.geojson` and `datasets/uskudar_population_2025_checked.csv`.
- AFAD nationwide exported grid: **private to research**, not published here. Its coarse node spacing does not support meaningful neighbourhood-level relative hazard ranking.

## Deliverable boundary
No actual new OSM geometry download or actual official Kadıköy healthcare CSV has been performed in this action because live dataset download was unavailable in the execution environment. A separate ZIP was prepared with a working-when-online OSMnx download script, Overpass Turbo queries, source register, existing verified data, and official fire station address CSV.
