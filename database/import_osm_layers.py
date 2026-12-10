"""Validate and import the raw OSM GeoJSON handoff into PostGIS."""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data/raw/osm/berre_2026-12-09"

BATCH_USKUDAR = "osm_uskudar_2026_12_09"
BATCH_KADIKOY_FEATURES = "osm_kadikoy_features_2026_12_09"
BATCH_KADIKOY_ROADS = "osm_kadikoy_roads_2026_12_09"

EXPECTED_TOTALS = {
    "buildings": 46850,
    "hospitals": 173,
    "fire_stations": 18,
    "road_nodes": 27468,
    "road_edges": 66922,
}

EXPECTED_SOURCE_STATUS = {
    BATCH_USKUDAR: "complete",
    BATCH_KADIKOY_FEATURES: "partial",
    BATCH_KADIKOY_ROADS: "complete",
}


@dataclass(frozen=True)
class Layer:
    path: Path
    layer_type: str
    source_batch_id: str
    expected_count: int
    facility_type: Optional[str] = None


LAYERS = (
    Layer(DATA_ROOT / "uskudar/buildings_osm.geojson", "buildings", BATCH_USKUDAR, 26730),
    Layer(
        DATA_ROOT / "kadikoy_features_partial/buildings_osm.geojson",
        "buildings",
        BATCH_KADIKOY_FEATURES,
        20120,
    ),
    Layer(
        DATA_ROOT / "uskudar/hospitals_osm_3km.geojson",
        "facilities",
        BATCH_USKUDAR,
        91,
        "hospital",
    ),
    Layer(
        DATA_ROOT / "uskudar/fire_stations_osm_3km.geojson",
        "facilities",
        BATCH_USKUDAR,
        12,
        "fire_station",
    ),
    Layer(
        DATA_ROOT / "kadikoy_features_partial/hospitals_osm_3km.geojson",
        "facilities",
        BATCH_KADIKOY_FEATURES,
        82,
        "hospital",
    ),
    Layer(
        DATA_ROOT / "kadikoy_features_partial/fire_stations_osm_3km.geojson",
        "facilities",
        BATCH_KADIKOY_FEATURES,
        6,
        "fire_station",
    ),
    Layer(
        DATA_ROOT / "uskudar/road_nodes_drive_osm_3km.geojson",
        "road_nodes",
        BATCH_USKUDAR,
        18961,
    ),
    Layer(
        DATA_ROOT / "kadikoy_roads/road_nodes_drive_osm_2km.geojson",
        "road_nodes",
        BATCH_KADIKOY_ROADS,
        8507,
    ),
    Layer(
        DATA_ROOT / "uskudar/roads_drive_osm_3km.geojson",
        "road_edges",
        BATCH_USKUDAR,
        46540,
    ),
    Layer(
        DATA_ROOT / "kadikoy_roads/roads_drive_osm_2km.geojson",
        "road_edges",
        BATCH_KADIKOY_ROADS,
        20382,
    ),
)

INSERT_SQL = {
    "buildings": """
        INSERT INTO osm_buildings (
            source_batch_id, osm_element, osm_id, attributes, geom
        ) VALUES (
            %s, %s, %s, %s::jsonb,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
    """,
    "facilities": """
        INSERT INTO osm_facilities (
            source_batch_id, facility_type, osm_element, osm_id, attributes, geom
        ) VALUES (
            %s, %s, %s, %s, %s::jsonb,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
    """,
    "road_nodes": """
        INSERT INTO osm_road_nodes (
            source_batch_id, osm_id, attributes, geom
        ) VALUES (
            %s, %s, %s::jsonb,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
    """,
    "road_edges": """
        INSERT INTO osm_road_edges (
            source_batch_id, u, v, edge_key, oneway, length_m, attributes, geom
        ) VALUES (
            %s, %s, %s, %s, %s, %s, %s::jsonb,
            ST_SetSRID(ST_GeomFromGeoJSON(%s), 4326)
        )
    """,
}


def _read_feature_collection(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"OSM GeoJSON not found: {path}")
    with path.open(encoding="utf-8") as stream:
        collection = json.load(stream)
    if not isinstance(collection, dict):
        raise ValueError(f"{path}: GeoJSON document must be an object")
    if collection.get("type") != "FeatureCollection":
        raise ValueError(f"{path}: expected a GeoJSON FeatureCollection")
    crs_name = (collection.get("crs") or {}).get("properties", {}).get("name")
    if crs_name not in {
        "urn:ogc:def:crs:OGC:1.3:CRS84",
        "EPSG:4326",
        "urn:ogc:def:crs:EPSG::4326",
    }:
        raise ValueError(f"{path}: expected EPSG:4326/CRS84, got {crs_name!r}")
    features = collection.get("features")
    if not isinstance(features, list):
        raise ValueError(f"{path}: features must be a list")
    return features


def _position(value, path: Path) -> tuple[float, float]:
    if not isinstance(value, list) or len(value) < 2:
        raise ValueError(f"{path}: invalid GeoJSON coordinate position")
    if any(
        isinstance(coordinate, bool)
        or not isinstance(coordinate, (int, float))
        or not math.isfinite(coordinate)
        for coordinate in value
    ):
        raise ValueError(f"{path}: coordinates must be finite numbers")
    longitude, latitude = value[:2]
    if not -180 <= longitude <= 180 or not -90 <= latitude <= 90:
        raise ValueError(f"{path}: coordinates are outside EPSG:4326 bounds")
    return longitude, latitude


def _line(value, path: Path) -> list[tuple[float, float]]:
    if not isinstance(value, list):
        raise ValueError(f"{path}: invalid GeoJSON line coordinates")
    positions = [_position(position, path) for position in value]
    if len(positions) < 2:
        raise ValueError(f"{path}: a line must contain at least two positions")
    return positions


def _polygon(value, path: Path) -> None:
    if not isinstance(value, list) or not value:
        raise ValueError(f"{path}: polygon must contain at least one ring")
    for ring in value:
        positions = _line(ring, path)
        if len(positions) < 4 or positions[0] != positions[-1]:
            raise ValueError(f"{path}: polygon rings must be closed and contain four positions")


def _validate_geometry(geometry, allowed_types: set[str], path: Path) -> str:
    if not isinstance(geometry, dict):
        raise ValueError(f"{path}: feature is missing geometry")
    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")
    if (
        not isinstance(geometry_type, str)
        or geometry_type not in allowed_types
        or not isinstance(coordinates, list)
    ):
        raise ValueError(f"{path}: unsupported geometry type {geometry_type!r}")

    if geometry_type == "Point":
        _position(coordinates, path)
    elif geometry_type == "MultiPoint":
        if not coordinates:
            raise ValueError(f"{path}: empty MultiPoint")
        for point in coordinates:
            _position(point, path)
    elif geometry_type == "LineString":
        _line(coordinates, path)
    elif geometry_type == "Polygon":
        _polygon(coordinates, path)
    elif geometry_type == "MultiPolygon":
        if not coordinates:
            raise ValueError(f"{path}: empty MultiPolygon")
        for polygon in coordinates:
            _polygon(polygon, path)
    return geometry_type


def _required_id(properties: dict, key: str, path: Path, *, minimum: int = 1) -> int:
    value = properties.get(key)
    if (
        isinstance(value, bool)
        or not isinstance(value, int)
        or value < minimum
        or value > 9223372036854775807
    ):
        raise ValueError(f"{path}: invalid {key} value {value!r}")
    return value


def _feature_row(layer: Layer, feature: dict, path: Path) -> tuple[tuple, tuple]:
    if not isinstance(feature, dict) or feature.get("type") != "Feature":
        raise ValueError(f"{path}: invalid GeoJSON feature")
    properties = feature.get("properties")
    if not isinstance(properties, dict):
        raise ValueError(f"{path}: feature properties must be an object")
    geometry = feature.get("geometry")
    attributes = json.dumps(
        properties, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    geometry_json = json.dumps(
        geometry, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )

    if layer.layer_type == "buildings":
        _validate_geometry(geometry, {"Polygon", "MultiPolygon"}, path)
        element = properties.get("element")
        if not isinstance(element, str) or element not in {"node", "way", "relation"}:
            raise ValueError(f"{path}: invalid OSM element {element!r}")
        osm_id = _required_id(properties, "id", path)
        return (layer.source_batch_id, element, osm_id, attributes, geometry_json), (
            element,
            osm_id,
        )

    if layer.layer_type == "facilities":
        _validate_geometry(
            geometry,
            {"Point", "MultiPoint", "Polygon", "MultiPolygon"},
            path,
        )
        element = properties.get("element")
        if not isinstance(element, str) or element not in {"node", "way", "relation"}:
            raise ValueError(f"{path}: invalid OSM element {element!r}")
        osm_id = _required_id(properties, "id", path)
        return (
            layer.source_batch_id,
            layer.facility_type,
            element,
            osm_id,
            attributes,
            geometry_json,
        ), (layer.facility_type, element, osm_id)

    if layer.layer_type == "road_nodes":
        _validate_geometry(geometry, {"Point"}, path)
        osm_id = _required_id(properties, "osmid", path)
        return (layer.source_batch_id, osm_id, attributes, geometry_json), (osm_id,)

    _validate_geometry(geometry, {"LineString"}, path)
    u = _required_id(properties, "u", path)
    v = _required_id(properties, "v", path)
    edge_key = _required_id(properties, "key", path, minimum=0)
    oneway = properties.get("oneway")
    if not isinstance(oneway, bool):
        raise ValueError(f"{path}: edge oneway must be boolean")
    length = properties.get("length")
    if (
        isinstance(length, bool)
        or not isinstance(length, (int, float))
        or not math.isfinite(length)
        or length <= 0
    ):
        raise ValueError(f"{path}: edge length must be a positive finite number")
    return (
        layer.source_batch_id,
        u,
        v,
        edge_key,
        oneway,
        length,
        attributes,
        geometry_json,
    ), (u, v, edge_key)


def _insert_chunk(cursor, layer_type: str, rows: list[tuple]) -> None:
    if cursor is not None and rows:
        cursor.executemany(INSERT_SQL[layer_type], rows)


def _process_layer(
    layer: Layer,
    cursor,
    seen_keys: dict[str, set],
    road_node_ids: dict[str, set[int]],
) -> int:
    features = _read_feature_collection(layer.path)
    seen = seen_keys.setdefault(layer.layer_type + ":" + layer.source_batch_id, set())
    node_ids = road_node_ids.setdefault(layer.source_batch_id, set())
    count = 0
    chunk = []

    for feature in features:
        row, unique_key = _feature_row(layer, feature, layer.path)
        if unique_key in seen:
            raise ValueError(f"{layer.path}: duplicate primary key {unique_key!r}")
        seen.add(unique_key)

        if layer.layer_type == "road_nodes":
            node_ids.add(unique_key[0])
        elif layer.layer_type == "road_edges":
            if unique_key[0] not in node_ids or unique_key[1] not in node_ids:
                raise ValueError(
                    f"{layer.path}: road edge endpoint is missing from its node layer"
                )

        chunk.append(row)
        count += 1
        if len(chunk) >= 500:
            _insert_chunk(cursor, layer.layer_type, chunk)
            chunk = []

    _insert_chunk(cursor, layer.layer_type, chunk)
    if count != layer.expected_count:
        raise ValueError(
            f"{layer.path}: expected {layer.expected_count} features, found {count}"
        )
    return count


def _process_layers(cursor=None) -> dict[str, dict[str, int]]:
    seen_keys: dict[str, set] = {}
    road_node_ids: dict[str, set[int]] = {}
    counts: dict[str, dict[str, int]] = {}

    for layer in LAYERS:
        count = _process_layer(layer, cursor, seen_keys, road_node_ids)
        layer_counts = counts.setdefault(layer.source_batch_id, {})
        if layer.layer_type == "facilities":
            layer_counts[layer.facility_type] = count
        else:
            layer_counts[layer.layer_type] = count

    totals = {
        "buildings": sum(batch.get("buildings", 0) for batch in counts.values()),
        "hospitals": sum(batch.get("hospital", 0) for batch in counts.values()),
        "fire_stations": sum(batch.get("fire_station", 0) for batch in counts.values()),
        "road_nodes": sum(batch.get("road_nodes", 0) for batch in counts.values()),
        "road_edges": sum(batch.get("road_edges", 0) for batch in counts.values()),
    }
    if totals != EXPECTED_TOTALS:
        raise ValueError(f"OSM totals differ from the verified handoff: {totals}")
    return counts


def _database_connection():
    from dotenv import dotenv_values

    env = dotenv_values(ROOT / ".env")
    password = env.get("POSTGRES_PASSWORD")
    if not password or password == "change-this-local-password":
        raise ValueError("Set a private local POSTGRES_PASSWORD in .env before importing")
    return {
        "host": env.get("POSTGRES_HOST", "localhost"),
        "port": int(env.get("POSTGRES_PORT", "5432")),
        "dbname": env.get("POSTGRES_DB", "earthquake_risk"),
        "user": env.get("POSTGRES_USER", "tuba"),
        "password": password,
    }


def _database_counts(cursor) -> dict[str, int]:
    cursor.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM neighborhoods),
            (SELECT COUNT(*) FROM neighborhood_metrics),
            (SELECT COUNT(*) FROM scenario_results)
        """
    )
    neighborhoods, metrics, scenarios = cursor.fetchone()
    return {
        "neighborhoods": neighborhoods,
        "metrics": metrics,
        "scenario_results": scenarios,
    }


def _check_source_batches(cursor) -> None:
    cursor.execute(
        """
        SELECT source_batch_id, extraction_status
        FROM osm_data_sources
        WHERE source_batch_id = ANY(%s)
        """,
        (list(EXPECTED_SOURCE_STATUS),),
    )
    statuses = dict(cursor.fetchall())
    if statuses != EXPECTED_SOURCE_STATUS:
        raise ValueError(
            "OSM source registry is missing or has unexpected extraction statuses; "
            "apply database/schema/003_osm_layers.sql first"
        )


def apply_import() -> tuple[dict[str, dict[str, int]], dict[str, int]]:
    import psycopg

    connection_settings = _database_connection()
    with psycopg.connect(**connection_settings) as connection:
        with connection.cursor() as cursor:
            _check_source_batches(cursor)
            original_counts = _database_counts(cursor)
            source_ids = list(EXPECTED_SOURCE_STATUS)
            for table in ("osm_buildings", "osm_facilities", "osm_road_nodes", "osm_road_edges"):
                cursor.execute(
                    f"DELETE FROM {table} WHERE source_batch_id = ANY(%s)",
                    (source_ids,),
                )
            counts = _process_layers(cursor)
            final_counts = _database_counts(cursor)
            if final_counts != original_counts:
                raise RuntimeError(
                    "OSM import unexpectedly changed neighborhood/scenario tables: "
                    f"before={original_counts}, after={final_counts}"
                )

            cursor.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM osm_buildings
                     WHERE source_batch_id = ANY(%s)),
                    (SELECT COUNT(*) FROM osm_facilities
                     WHERE facility_type = 'hospital' AND source_batch_id = ANY(%s)),
                    (SELECT COUNT(*) FROM osm_facilities
                     WHERE facility_type = 'fire_station' AND source_batch_id = ANY(%s)),
                    (SELECT COUNT(*) FROM osm_road_nodes
                     WHERE source_batch_id = ANY(%s)),
                    (SELECT COUNT(*) FROM osm_road_edges
                     WHERE source_batch_id = ANY(%s))
                """,
                (source_ids, source_ids, source_ids, source_ids, source_ids),
            )
            actual_totals = dict(
                zip(EXPECTED_TOTALS, cursor.fetchone())
            )
            if actual_totals != EXPECTED_TOTALS:
                raise RuntimeError(
                    f"Database OSM totals do not match the validated import: {actual_totals}"
                )
    return counts, final_counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Replace these OSM source batches in PostgreSQL (default is validation only)",
    )
    args = parser.parse_args()

    if not args.apply:
        counts = _process_layers()
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "source_batch_counts": counts,
                    "totals": EXPECTED_TOTALS,
                    "database_changed": False,
                    "note": (
                        "PostGIS geometry validity constraints are checked during --apply."
                    ),
                    "next_step": "Run with --apply to import into PostgreSQL.",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    counts, unchanged_tables = apply_import()
    print(
        json.dumps(
            {
                "mode": "imported",
                "source_batch_counts": counts,
                "totals": EXPECTED_TOTALS,
                "unchanged_neighborhood_tables": unchanged_tables,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
