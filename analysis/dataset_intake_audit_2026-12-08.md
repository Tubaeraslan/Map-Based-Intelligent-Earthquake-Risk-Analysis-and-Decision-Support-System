# Dataset intake audit — 2026-12-08

This audit records checks of six files provided by Berre. **The original datasets were not committed**; raw data files remain locally supplied, and publisher licenses and provenance still need confirmation.

## AFAD TDTH_PARAMETRE_VERILERI.xlsx
- Worksheet: `TDTH PARAMETRE DEĞERLERİ`.
- 14,036 numeric coordinate rows (worksheet rows 4–14039).
- Coordinates cover a broad Turkey-scale area, not only Kadıköy and Üsküdar.
- Columns include longitude, latitude, PGA at 50-year exceedance probabilities 2%, 10%, 50%, 68% and further spectral parameters.
- At a 10% / 50-year level, the PGA data is **a geographic grid**, not a table of mahalle-specific hazard. Never simply assign each grid row to a mahalle without a documented spatial sampling/interpolation method.
- Keep original AFAD export and document download date, edition, parameter units, spatial resolution, and license before publication.

## Kadıköy: mahalle-nufuslarnn-cinsiyete-gore-dalm-2025.csv and .xlsx
- 21 neighbourhoods, plus a TOTAL row; documents name year 2025.
- The CSV/XLSX contain internal numeric inconsistencies in six rows:
  - ACIBADEM: 12,860 + 15,282 = 28,142; stated total 28,143.
  - ERENKÖY: 14,692 + 14,692 = 29,384; stated total 33,740.
  - FENERBAHÇE: 9,220 + 11,506 = 20,726; stated total 20,734.
  - FENERYOLU: 10,820 + 14,235 = 25,055; stated total 24,750.
  - MERDİVENKÖY: 13,653 + 13,654 = 27,307; stated total 30,728.
  - ZÜHTÜPAŞA: 3,387 + 4,182 = 7,569; stated total 7,570.
- **Do not silently change these values** or use the totals without checking an original municipality/TÜİK source. CSV and spreadsheet both reproduce the mismatches.

## Üsküdar: mahalle_nufus.csv and .xlsx
- 33 named neighbourhood rows; summed values = 514,294.
- Source publication year is not specified in the file itself; verify before comparing against 2025 Kadıköy records.
- CSV appears encoded in Turkish Windows (CP1254); normalize cautiously without losing Turkish characters.
- This is a population **table**, not a geometry file.

## Kadıköy: mahalle_sinir.shp
- Present: `mahalle_sinir.shp` only.
- **Missing companion `.shx` and `.dbf` files**; cannot reliably read feature IDs/names and link shapes to neighbourhoods.
- Download the full shapefile ZIP including `.shp`, `.shx`, `.dbf`, `.prj` when available, or obtain an original municipal GeoJSON.

## Next steps
1. Obtain complete Kadıköy shapefile components, original Üsküdar municipality GeoJSON, and source URLs/licenses.
2. Verify Kadıköy population inconsistencies with publisher/TÜİK, then retain original and a separately documented corrected dataset if warranted.
3. Verify Üsküdar population year and administrative units.
4. Define AFAD grid sampling rules and reproducible GIS overlay using verified municipal polygons; no fabricated hazard or risk scores.
5. Keep raw files under git-ignored `data/raw`. Commit only source documentation and safe validated derived datasets after checking licenses.
