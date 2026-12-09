"""Download ACTUAL OSM building, street, hospital & fire-station layers.

Inputs: repository's verified Kadıköy (OSM) and Üsküdar (municipal) polygons.
Outputs go into data/raw/osm (Git-ignored), preserving provenance.
No synthetic features, no official AFAD claim, no travel-time predictions.
Needs a local online Python environment, OSMnx 2.x and GeoPandas.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import geopandas as gpd
import pandas as pd
import osmnx as ox
from shapely import make_valid
from shapely.geometry import Polygon, MultiPolygon, GeometryCollection
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
GEOMETRY = {
    "kadikoy": ROOT / "analysis/datasets/kadikoy_21_mahalle_osm_tuik_2026.geojson",
    "uskudar": ROOT / "analysis/datasets/uskudar_mahalle_bilgi_original.geojson",
}

def save_layer(frame: gpd.GeoDataFrame, path: Path):
    if frame.crs is None:
        raise ValueError(f"Unspecified CRS: {path.name}")
    path.parent.mkdir(parents=True, exist_ok=True)
    if frame.empty:
        path.write_text('{"type":"FeatureCollection","features":[]}', encoding="utf-8")
        return 0
    # Avoid OSMnx's MultiIndex with duplicate integer feature IDs.
    layer = frame.to_crs("EPSG:4326").reset_index()
    layer.columns = [str(x) for x in layer.columns]
    # OSM tags may contain list/dict values incompatible with GeoJSON drivers.
    for col in layer.columns:
        if col != "geometry" and layer[col].dtype == "object":
            layer[col] = layer[col].map(
                lambda v: json.dumps(v, ensure_ascii=False)
                if isinstance(v, (dict, list, tuple)) else v
            )
    layer.to_file(path, driver="GeoJSON", index=False)
    return len(layer)

def ensure_polygon_for_query(geometry):
    """Repair projection-induced topology artifacts in a QUERY polygon only.

    Never edits the source neighbourhood layer or silently repairs it for
    population, area or official boundary analysis.
    """
    candidate = make_valid(geometry)
    if isinstance(candidate, GeometryCollection):
        pieces = [g for g in candidate.geoms if isinstance(g, (Polygon, MultiPolygon))]
        if not pieces:
            raise ValueError("No areal geometry available for OSM query")
        candidate = unary_union(pieces)
    if not isinstance(candidate, (Polygon, MultiPolygon)):
        raise ValueError("OSM query geometry must be a polygon")
    if not candidate.is_valid:
        candidate = candidate.buffer(0)
    if candidate.is_empty or not candidate.is_valid:
        raise ValueError("Unable to form a valid OSM query geometry")
    return candidate


def fetch_one(slug: str, buffer_m=3000, output=ROOT / "data/raw/osm"):
    source = GEOMETRY[slug]
    if not source.is_file():
        raise FileNotFoundError(f"Input boundary unavailable: {source}")
    boundaries = gpd.read_file(source)
    expected = 21 if slug == "kadikoy" else 33
    if boundaries.empty or len(boundaries) != expected or boundaries.crs is None:
        raise ValueError(f"{slug}: expected {expected} named polygons with CRS")
    if not boundaries.geometry.geom_type.isin(["Polygon", "MultiPolygon"]).all():
        raise ValueError("Boundary layer is not polygon geometry")
    if not boundaries.geometry.is_valid.all():
        raise ValueError("Invalid boundary polygons; review manually")
    district = boundaries.to_crs("EPSG:5254").geometry.union_all()
    surrounding = gpd.GeoSeries([district.buffer(buffer_m)], crs="EPSG:5254").to_crs("EPSG:4326").iloc[0]
    district_wgs84 = ensure_polygon_for_query(gpd.GeoSeries([district], crs="EPSG:5254").to_crs("EPSG:4326").iloc[0])
    surrounding = ensure_polygon_for_query(surrounding)
    folder = output / slug
    folder.mkdir(parents=True, exist_ok=True)

    manifest = {
        "district": slug, "boundary_source": str(source.relative_to(ROOT)),
        "boundary_sha256": sha256(source.read_bytes()).hexdigest(),
        "download_started_utc": datetime.now(timezone.utc).isoformat(),
        "source": "OpenStreetMap via OSMnx, Nominatim/Overpass public endpoints",
        "license": "© OpenStreetMap contributors, Open Database License (ODbL) 1.0",
        "crs": "EPSG:4326", "point_buffer_m": buffer_m,
        "warning": "Community-mapped data may be incomplete. Query polygon only may use make_valid on projection artifacts; original boundaries preserved. No building strength / official access time.",
        "counts": {},
    }
    # Failure must terminate, never be confused with zero features.
    buildings = ox.features_from_polygon(district_wgs84, {"building": True})
    buildings = buildings[buildings.geometry.geom_type.isin(["Polygon","MultiPolygon"])].copy()
    manifest["counts"]["buildings"] = save_layer(buildings, folder / "buildings_osm.geojson")

    hospitals = ox.features_from_polygon(surrounding, {"amenity": "hospital", "healthcare": "hospital"})
    hospitals = hospitals[
        hospitals.get("amenity", pd.Series(index=hospitals.index, dtype=str)).eq("hospital")
        | hospitals.get("healthcare", pd.Series(index=hospitals.index, dtype=str)).eq("hospital")
    ].copy()
    manifest["counts"]["hospitals"] = save_layer(hospitals, folder / "hospitals_osm_3km.geojson")

    fire = ox.features_from_polygon(surrounding, {"amenity": "fire_station", "emergency": "fire_station"})
    fire = fire[
        fire.get("amenity", pd.Series(index=fire.index, dtype=str)).eq("fire_station")
        | fire.get("emergency", pd.Series(index=fire.index, dtype=str)).eq("fire_station")
    ].copy()
    manifest["counts"]["fire_stations"] = save_layer(fire, folder / "fire_stations_osm_3km.geojson")

    graph = ox.graph_from_polygon(surrounding, network_type="drive", retain_all=True)
    nodes, edges = ox.graph_to_gdfs(graph)
    manifest["counts"]["road_nodes"] = save_layer(nodes, folder / "road_nodes_drive_osm_3km.geojson")
    manifest["counts"]["road_edges"] = save_layer(edges, folder / "roads_drive_osm_3km.geojson")
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    (folder / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2),encoding="utf-8")
    return manifest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--district",choices=["kadikoy","uskudar","all"],default="all")
    p.add_argument("--buffer-m",type=int,default=3000)
    a=p.parse_args()
    if not (0<=a.buffer_m<=10000):
        raise ValueError("Buffer must be between 0 and 10 km")
    ox.settings.use_cache=True
    ox.settings.timeout=180
    districts=GEOMETRY if a.district=="all" else {a.district:GEOMETRY[a.district]}
    for slug in districts:
        print(f"Downloading {slug} with actual OSM API... ",flush=True)
        print(json.dumps(fetch_one(slug,a.buffer_m),ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
