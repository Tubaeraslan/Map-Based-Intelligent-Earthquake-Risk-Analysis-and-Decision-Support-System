"""Validate downloaded municipal neighbourhood polygons; do not fabricate shapes."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import geopandas as gpd


def prepare(source: Path, output: Path, name_column: str, district: str, source_url: str):
    if not source.is_file():
        raise FileNotFoundError(f"Original municipal file not found: {source}")
    data = gpd.read_file(source)
    if data.empty or data.crs is None:
        raise ValueError("Original file is empty or has no coordinate reference system")
    if name_column not in data:
        raise ValueError(f"Name column {name_column!r} not found; available: {list(data.columns)}")
    if data.geometry.isna().any() or data.geometry.is_empty.any():
        raise ValueError("Missing or empty neighbourhood geometry")
    if not data.geometry.geom_type.isin(['Polygon', 'MultiPolygon']).all():
        raise ValueError("Source includes non-polygon geometries; not a verified boundary layer")
    if (~data.geometry.is_valid).any():
        raise ValueError("Source has invalid polygons; review manually in QGIS")
    names = data[name_column].astype(str).str.strip()
    if names.eq('').any() or names.duplicated().any():
        raise ValueError("Names are blank or repeated; review municipality IDs manually")
    result = data[[name_column, 'geometry']].rename(columns={name_column: 'mahalle_adi'}).to_crs('EPSG:4326')
    result['ilce'] = district
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_file(output, driver='GeoJSON')
    meta = {
        'producer': f'{district} Belediyesi', 'source_url': source_url,
        'original_file': str(source), 'original_file_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'original_crs': str(data.crs), 'output_crs': 'EPSG:4326',
        'output_feature_count': len(result), 'processed_utc': datetime.now(timezone.utc).isoformat(),
        'warning': 'Geometry validation is technical only; compare district/neighbourhood names and extent with municipality records.'
    }
    output.with_suffix('.source.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--name-column', required=True)
    parser.add_argument('--district', choices=['Kadıköy', 'Üsküdar'], required=True)
    parser.add_argument('--source-url', required=True)
    args = parser.parse_args()
    result = prepare(args.source, args.output, args.name_column, args.district, args.source_url)
    print(f'Validated {len(result)} polygons -> {args.output}; municipality name and extent still need review')

if __name__ == '__main__':
    main()
