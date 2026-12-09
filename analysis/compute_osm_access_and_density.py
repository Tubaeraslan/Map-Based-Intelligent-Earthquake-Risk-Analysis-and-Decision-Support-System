"""Reproducible OSM footprint density + drive-network access proxy.

Uses actual OSM road NODES and EDGES exported by download_osm_by_actual_boundaries.py.
No travel TIME, ambulance response time, official risk probability, or AFAD values.
Neighbourhood representative point and POI representative point snap to nearest
drivable network nodes. OSM and municipality coverage may be incomplete.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import geopandas as gpd
import networkx as nx
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

METRIC_CRS = "EPSG:5254"


def neighbourhood_buildings(areas: gpd.GeoDataFrame, buildings: gpd.GeoDataFrame):
    """Count buildings with unambiguous representative points ONLY."""
    if areas.crs is None or buildings.crs is None:
        raise ValueError("Missing coordinate reference system")
    a = areas.to_crs(METRIC_CRS).copy().reset_index(drop=True)
    b = buildings.to_crs(METRIC_CRS).copy().reset_index(drop=True)
    b = b[
        b.geometry.geom_type.isin(["Polygon", "MultiPolygon"])
        & b.geometry.notna()
        & ~b.geometry.is_empty
    ].copy()
    a["ward_row"] = range(len(a))
    if (a.geometry.area <= 0).any():
        raise ValueError("Zero-area neighbourhood geometry")
    a["area_km2_geometry"] = a.geometry.area / 1_000_000
    if b.empty:
        a["osm_building_count_unique"] = 0
        a["osm_buildings_per_km2"] = 0.0
        return a, {"source_footprints": 0, "unassigned": 0, "overlap_ambiguous": 0}
    b["footprint_row"] = range(len(b))
    pts = b.set_geometry(b.geometry.representative_point())
    matches = gpd.sjoin(
        pts[["footprint_row", "geometry"]],
        a[["ward_row", "geometry"]],
        predicate="within", how="left"
    )
    grouping = matches.groupby("footprint_row", sort=False)
    memberships = grouping["ward_row"].agg(
        lambda s: list(set(int(x) for x in s.dropna()))
    )
    ambiguous = int(sum(len(s) > 1 for s in memberships))
    unmatched = int(sum(len(s) == 0 for s in memberships))
    accepted = [ids[0] for ids in memberships if len(ids) == 1]
    counts = pd.Series(accepted).value_counts()
    a["osm_building_count_unique"] = [int(counts.get(i, 0)) for i in a.ward_row]
    a["osm_buildings_per_km2"] = (
        a.osm_building_count_unique / a.area_km2_geometry
    )
    return a, {"source_footprints": len(b), "unassigned": unmatched,
               "overlap_ambiguous": ambiguous,
               "counted_unique": len(accepted)}


def load_road_network(nodes, edges):
    """Directed graph; never invent reverse links on one-way streets."""
    if nodes.crs is None or edges.crs is None or nodes.empty or edges.empty:
        raise ValueError("Road nodes/edges missing CRS or empty")
    if "osmid" not in nodes or not {"u", "v", "length"}.issubset(edges):
        raise ValueError("OSMnx export must contain osmid, u, v, length")
    n = nodes.to_crs(METRIC_CRS)
    g = nx.DiGraph()
    keys = []
    coordinates = []
    for row in n.itertuples():
        if row.geometry is None or row.geometry.geom_type != "Point":
            continue
        key = str(row.osmid)
        if key in g:
            raise ValueError("Duplicate road node ID")
        g.add_node(key)
        keys.append(key)
        coordinates.append((row.geometry.x, row.geometry.y))
    if not keys:
        raise ValueError("No road point geometries")
    for row in edges.itertuples():
        u, v = str(row.u), str(row.v)
        if u not in g or v not in g:
            continue
        distance = float(row.length)
        if not np.isfinite(distance) or distance <= 0:
            raise ValueError("Invalid OSM edge length")
        if not g.has_edge(u, v) or distance < g[u][v]["weight"]:
            g.add_edge(u, v, weight=distance)
    if not g.number_of_edges():
        raise ValueError("No usable directed road edges")
    return g, cKDTree(np.array(coordinates)), keys


def access_distances(areas, nodes, edges, facilities, snap_limit_m=1000.0):
    """Nearest hospital or station network-proxy, using reverse multi-source Dijkstra.

    Facility/area snap distances are included, but actual access gates/entrances,
    traffic, travel times, bridges/closures and vehicle dispatch are NOT modeled.
    """
    g, tree, node_ids = load_road_network(nodes, edges)
    if facilities.crs is None:
        raise ValueError("Facility CRS missing")
    f = facilities.to_crs(METRIC_CRS)
    point_list = f.geometry.representative_point()
    reverse = g.reverse(copy=True)
    source = "__FACILITIES__"
    reverse.add_node(source)
    valid_facilities = 0
    for point in point_list:
        if point is None or point.is_empty:
            continue
        distance, nearest = tree.query((point.x, point.y))
        if np.isfinite(distance) and distance <= snap_limit_m:
            target_node = node_ids[int(nearest)]
            if not reverse.has_edge(source, target_node) or distance < reverse[source][target_node]["weight"]:
                reverse.add_edge(source, target_node, weight=float(distance))
            valid_facilities += 1
    if valid_facilities == 0:
        return [None for _ in range(len(areas))], {
            "usable_facilities": 0, "source_features": len(f),
            "reachable_neighbourhoods": 0
        }
    dist = nx.single_source_dijkstra_path_length(reverse, source, weight="weight")
    out = []
    for point in areas.to_crs(METRIC_CRS).geometry.representative_point():
        snap, nearest = tree.query((point.x, point.y))
        key = node_ids[int(nearest)]
        if snap > snap_limit_m or key not in dist:
            out.append(None)
        else:
            out.append(round((snap + dist[key]) / 1000.0, 3))
    return out, {
        "source_features": len(f),
        "usable_facilities": valid_facilities,
        "reachable_neighbourhoods": sum(x is not None for x in out),
        "snap_limit_m": snap_limit_m,
    }


def compute(boundaries, buildings, road_nodes, road_edges, hospitals, stations, out):
    read = gpd.read_file
    a = read(boundaries)
    if "mahalle_adi" not in a or "ilce" not in a:
        raise ValueError("Expected mahalle_adi and ilce in boundary layer")
    if a.crs is None or a.empty:
        raise ValueError("Empty boundary or CRS missing")
    if not a.is_valid.all():
        raise ValueError("Invalid boundary geometry, do not auto-repair")
    enriched, counts = neighbourhood_buildings(a, read(buildings))
    h, h_info = access_distances(enriched, read(road_nodes), read(road_edges), read(hospitals))
    s, s_info = access_distances(enriched, read(road_nodes), read(road_edges), read(stations))
    enriched["hospital_road_proxy_km"] = h
    enriched["fire_station_road_proxy_km"] = s
    if "nufus_2025" in enriched:
        enriched["people_per_km2_geometry"] = (
            pd.to_numeric(enriched["nufus_2025"]) / enriched.area_km2_geometry
        )
    columns = ["ilce", "mahalle_adi", "area_km2_geometry",
               "osm_building_count_unique", "osm_buildings_per_km2",
               "hospital_road_proxy_km", "fire_station_road_proxy_km"]
    if "id" in enriched:
        columns.insert(0, "id")
    if "nufus_2025" in enriched:
        columns.extend(["nufus_2025", "people_per_km2_geometry"])
    target = Path(out)
    target.parent.mkdir(parents=True, exist_ok=True)
    enriched[columns].to_csv(target, index=False, encoding="utf-8-sig")
    metadata = {
        "data_provenance": "OpenStreetMap road/POI/building features; municipal/OSM neighbourhood sources",
        "method": "unique OSM footprint centroid assignment, road graph shortest-distance proxy from neighbourhood interior point",
        "counts": counts, "hospitals": h_info, "stations": s_info,
        "limitations": [
            "Not a validated inventory of all buildings, hospitals or fire stations",
            "No travel time or real vehicle response time; only drivable road-distance proxy",
            "No building vulnerability, AFAD mahalle hazard or risk score",
            "Unassigned or ambiguous building footprints excluded rather than duplicated",
            "If facility data, network or snapping is unavailable, distances are null, NOT zero",
        ]
    }
    target.with_suffix(".method.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return metadata


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for option in ["boundaries", "buildings", "road-nodes", "road-edges",
                   "hospitals", "stations", "out"]:
        p.add_argument("--" + option, required=True, type=Path)
    args = vars(p.parse_args())
    print(json.dumps(compute(
        args["boundaries"], args["buildings"], args["road_nodes"],
        args["road_edges"], args["hospitals"], args["stations"], args["out"]
    ), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
