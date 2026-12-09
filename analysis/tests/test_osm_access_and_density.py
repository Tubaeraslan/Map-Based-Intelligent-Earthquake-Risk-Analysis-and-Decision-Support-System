"""Synthetic unit tests: these coordinates are NOT real Istanbul buildings or roads."""
import sys
from pathlib import Path

import geopandas as gpd
import pytest
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from compute_osm_access_and_density import (
    neighbourhood_buildings, access_distances, load_road_network
)

CRS = "EPSG:5254"
OX, OY = 420000, 4540000

def poly(x, y=0, width=30):
    return Polygon([(OX+x, OY+y), (OX+x+width, OY+y),
                    (OX+x+width, OY+y+width), (OX+x, OY+y+width)])

def network():
    n = gpd.GeoDataFrame(
        {"osmid": [101, 102, 103]},
        geometry=[Point(OX,OY), Point(OX+100,OY), Point(OX+200,OY)],
        crs=CRS
    )
    e = gpd.GeoDataFrame(
        {"u": [101,102], "v": [102,103], "length": [100.,100.]},
        geometry=[LineString([n.geometry.iloc[0],n.geometry.iloc[1]]),
                  LineString([n.geometry.iloc[1],n.geometry.iloc[2]])],
        crs=CRS
    )
    return n, e

def test_unique_building_counts_and_unassigned():
    wards=gpd.GeoDataFrame({"ilce":["X","X"],"mahalle_adi":["A","B"]},
        geometry=[poly(-10),poly(190)],crs=CRS)
    b=gpd.GeoDataFrame(geometry=[poly(-5,width=4),poly(195,width=4),
                                poly(80,width=4)],crs=CRS)
    result,qa=neighbourhood_buildings(wards,b)
    assert result["osm_building_count_unique"].tolist()==[1,1]
    assert qa["unassigned"]==1
    assert qa["counted_unique"]==2

def test_overlap_cannot_double_count():
    wards=gpd.GeoDataFrame({"mahalle_adi":["A","B"]},
        geometry=[poly(0,width=30),poly(20,width=30)],crs=CRS)
    b=gpd.GeoDataFrame(geometry=[poly(23,width=3)],crs=CRS)
    result,qa=neighbourhood_buildings(wards,b)
    assert qa["overlap_ambiguous"]==1
    assert sum(result["osm_building_count_unique"])==0

def test_directed_road_access_reachable_and_unreachable():
    n,e=network()
    neighbourhoods=gpd.GeoDataFrame(
       {"ilce":["X","X"],"mahalle_adi":["A","C"]},
       geometry=[poly(-10),poly(190)],crs=CRS
    )
    hospital=gpd.GeoDataFrame({"name":["Toy facility"]},
                              geometry=[Point(OX+100,OY)],crs=CRS)
    distances,meta=access_distances(neighbourhoods,n,e,hospital,snap_limit_m=150)
    assert meta["usable_facilities"]==1
    assert meta["reachable_neighbourhoods"]==1
    assert distances[0] == pytest.approx(0.107,abs=0.02)
    assert distances[1] is None  # B <- C is forbidden one-way

def test_missing_facilities_are_unknown_not_zero():
    n,e=network()
    wards=gpd.GeoDataFrame(
        {"ilce":["X"],"mahalle_adi":["A"]},
        geometry=[poly(-10)],crs=CRS
    )
    far=gpd.GeoDataFrame(geometry=[Point(OX+10000,OY+10000)],crs=CRS)
    distances,meta=access_distances(wards,n,e,far,snap_limit_m=500)
    assert distances==[None]
    assert meta["usable_facilities"]==0
