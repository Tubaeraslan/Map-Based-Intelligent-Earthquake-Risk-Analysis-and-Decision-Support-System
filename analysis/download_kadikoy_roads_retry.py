"""Retries actual Kadıköy OSM drive-graph extraction only, not entire OSM dataset.

Use failover endpoints; do not substitute straight-line routes when roads cannot
be downloaded. Saves under data/raw/osm/kadikoy (Git ignored).
"""
from pathlib import Path
from datetime import datetime,timezone
import json
import time
import geopandas as gpd
import osmnx as ox

from download_osm_by_actual_boundaries import (
    GEOMETRY, ROOT, ensure_polygon_for_query, save_layer
)

OUTPUT=ROOT/"data/raw/osm/kadikoy"
SERVERS=[
    "https://overpass.private.coffee/api",
    "https://overpass.kumi.systems/api",
    "https://overpass-api.de/api",
]

def run():
    gdf=gpd.read_file(GEOMETRY["kadikoy"]).to_crs("EPSG:5254")
    if len(gdf)!=21 or not gdf.geometry.is_valid.all():
        raise ValueError("Unexpected Kadikoy source geometry")
    poly=gdf.geometry.union_all().buffer(2000)  # 2 km beyond district for routing
    bounds=ensure_polygon_for_query(
       gpd.GeoSeries([poly],crs="EPSG:5254").to_crs("EPSG:4326").iloc[0]
    )
    attempts=[]
    OUTPUT.mkdir(parents=True,exist_ok=True)
    for server in SERVERS:
        try:
            ox.settings.overpass_url=server
            ox.settings.timeout=100
            ox.settings.use_cache=True
            graph=ox.graph_from_polygon(bounds,network_type="drive",retain_all=True)
            nodes,edges=ox.graph_to_gdfs(graph)
            n=save_layer(nodes,OUTPUT/"road_nodes_drive_osm_2km.geojson")
            e=save_layer(edges,OUTPUT/"roads_drive_osm_2km.geojson")
            if not n or not e:
                raise ValueError("Empty road network")
            report={
               "status":"success","nodes":n,"edges":e,
               "source":"© OpenStreetMap contributors, ODbL 1.0, via OSMnx",
               "server_used":server,
               "download_utc":datetime.now(timezone.utc).isoformat(),
               "coverage":"Kadıköy 21 OSM mahalle geometries + 2km buffer",
               "method":"OSMnx drive graph with observed one-way links",
               "limitations":"Not official road closure, emergency access or traffic-time model",
               "errors_on_other_servers":attempts,
            }
            (OUTPUT/"roads_only_manifest.json").write_text(
                json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
            return report
        except Exception as exc:
            attempts.append({"server":server,"error":str(exc)[:400]})
            print(f"{server} failed: {str(exc)[:250]}",flush=True)
            time.sleep(3)
    raise RuntimeError("All OSM road-graph servers failed: "+json.dumps(attempts))

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
