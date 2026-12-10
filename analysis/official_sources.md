# Verified-source checklist (not yet downloaded)

The project needs original datasets and a reproducible source trail.
Before analyzing each dataset capture: publisher, exact dataset title,
original URL, download date/time, release/version date, geographic scope,
coordinate reference system, license, SHA-256 checksum and known gaps.

## AFAD — Türkiye Deprem Tehlike Haritası (TDTH)
- Official site: https://tdth.afad.gov.tr/
- Record the official ground-motion level (DD-1/DD-2/DD-3/DD-4),
  parameter (PGA in g or other explicitly chosen parameter), coordinate
  selection method, and date of source export.
- Never derive official seismic hazard by counting historic earthquakes
  or confuse the earthquake event feed with the TDTH map.
- Do not assign sample values or fill unavailable values.
- The data-validation script **does not** authenticate CSV numbers against
  the AFAD service; keep the original export for independent verification.

## AFAD — deprem kayıtları
- Official site: https://deprem.afad.gov.tr/
- Event observations are a different dataset from the TDTH seismic hazard.
  Record date range and query method separately if using them.

## Kadıköy municipal boundaries
- Publisher: Kadıköy Belediyesi Açık Veri
- Portal: https://acikveri.kadikoy.bel.tr/
- Verify the *actual* downloaded mahalle geometry, date, coverage and license.
  Do not substitute OSM district boundary geometry for mahalle polygons.

## Üsküdar municipal boundaries
- Publisher: Üsküdar Belediyesi Açık Veri
- Portal: https://acikveri.uskudar.bel.tr/
- Verify polygon download availability, full mahalle coverage, CRS and license.

## Population
- Publisher: TÜİK, ADNKS: https://nip.tuik.gov.tr/Home/Adnks
- Confirm compatible mahalle IDs and publication year, with no invented
  neighbourhood population figures.

## Buildings, roads, services (supplementary non-government dataset)
- OpenStreetMap: https://www.openstreetmap.org/
- ODbL licensed and contributed by OSM users; this is **not an official
  AFAD or municipality data product**.
- Building density from OSM footprints must clearly carry the OSM label.

## Scientific limits
The application produces a *relative area prioritization index*, only after
input metrics and weights are evidenced and validated. It does **not**
predict which buildings will collapse or replace an engineering assessment.
Data missingness and uncertainty must be exposed, never silently imputed.
