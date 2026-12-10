"""Synthetic fixtures; no actual municipal or AFAD measurements baked into tests."""
import csv
import json
import sys
from pathlib import Path
import geopandas as gpd
import pytest
from shapely.geometry import Polygon

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from build_verified_uskudar import key,prepare
from kadikoy_original_data_qa import audit
from afad_nearest_grid_private import nearest_grid

def test_turkish_names():
    assert key("Ünalan Mah.")==key("Ünalan Mahallesi")
    assert key("Valide-İ Atik Mah.")==key("Valide-i Atik Mah.")

def test_kadikoy_flags_discrepancy(tmp_path):
    p=tmp_path/"population.csv"
    p.write_text("Mahalle;Erkek;Kadin;Toplam\nA;10;11;25\nB;12;14;26\n",encoding="utf-8-sig")
    out=audit(p,tmp_path/"absent.shp",tmp_path/"qa.json")
    assert out["population_neighbourhoods"]==2
    assert out["inconsistent_rows"][0]["difference"]==-4
    assert out["companion_files"][".dbf"] is False

def test_afad_does_not_invent_value(tmp_path):
    g=gpd.GeoDataFrame({"mahalle_adi":["Toy"]},geometry=[Polygon([(29,41),(29.01,41),(29.01,41.01),(29,41.01)])],crs="EPSG:4326")
    path=tmp_path/"toy.geojson";g.to_file(path,driver="GeoJSON")
    grid=tmp_path/"original_grid.csv"
    grid.write_text("boylam,enlem,pga_10pct_50y_g\n29.0,41.0,0.25\n29.1,41.1,0.35\n")
    report=nearest_grid(path,grid,tmp_path/"private.csv")
    assert report["unique_grid_nodes"]==1
    assert "NOT" in report["warning"]
    text=(tmp_path/"private.csv").read_text(encoding="utf-8-sig")
    assert "0.25" in text and "HAYIR" in text
