"""OSM district-level starter data for Kadıköy and Üsküdar.

Not authoritative mahalle boundaries or an earthquake risk model.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import osmnx as ox

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DISTRICTS = {"kadikoy": "Kadıköy, İstanbul, Türkiye", "uskudar": "Üsküdar, İstanbul, Türkiye"}


def export(gdf, filename):
    if gdf.crs is None:
        raise ValueError(f"{filename}: missing CRS")
    gdf.to_crs(4326).to_file(RAW / filename, driver="GeoJSON")
    return len(gdf)


def collect(slug, name):
    boundary = ox.geocode_to_gdf(name)
    if boundary.empty:
        raise ValueError(f"No polygon for {name}")
    polygon = boundary.to_crs(4326).geometry.union_all()
    counts = {"district": export(boundary, f"{slug}_district.geojson")}
    layers = {
        "buildings": {"building": True},
        "hospitals": {"amenity": "hospital"},
        "fire_stations": {"amenity": "fire_station"},
    }
    for layer, tags in layers.items():
        try:
            features = ox.features_from_polygon(polygon, tags)
        except Exception as exc:
            raise RuntimeError(f"OSM fetch failed for {name}/{layer}: {exc}") from exc
        features = features[features.geometry.geom_type.isin(["Point", "Polygon", "MultiPolygon"])].copy()
        if features.empty:
            (RAW / f"{slug}_{layer}.geojson").write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
            counts[layer] = 0
        else:
            counts[layer] = export(features, f"{slug}_{layer}.geojson")
    graph = ox.graph_from_polygon(polygon, network_type="drive")
    _, roads = ox.graph_to_gdfs(graph)
    counts["roads"] = export(roads, f"{slug}_roads.geojson")
    return counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--district", choices=["all", *DISTRICTS], default="all")
    args = parser.parse_args()
    RAW.mkdir(parents=True, exist_ok=True)
    selected = DISTRICTS.items() if args.district == "all" else [(args.district, DISTRICTS[args.district])]
    manifest = {
        "source": "OpenStreetMap contributors via OSMnx/Nominatim/Overpass",
        "license": "ODbL 1.0",
        "download_date_utc": datetime.now(timezone.utc).isoformat(),
        "crs": "EPSG:4326",
        "limitation": "OSM coverage varies; district boundaries are not verified mahalle boundaries",
        "layers": {},
    }
    for slug, name in selected:
        print(f"Fetching {name}...", flush=True)
        manifest["layers"][slug] = collect(slug, name)
    (RAW / "source_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved data to", RAW)


if __name__ == "__main__":
    main()
