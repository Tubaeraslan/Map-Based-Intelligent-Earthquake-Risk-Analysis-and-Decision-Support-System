"""Unify 54 authentic municipality/OSM neighborhood polygons for local PostGIS import.

Two source GeoJSON datasets are in analysis/datasets/. The generated working
output under data/processed remains local and ignored by Git. The reviewed,
attributed baseline for backend setup is maintained separately under
data/bootstrap. Population is the original reported 2025 total, never
reconstructed from inconsistent Kadıköy female/male columns. No AFAD risk
value is created.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import pandas as pd
import geopandas as gpd

ROOT=Path(__file__).resolve().parents[1]
KAD=ROOT / "analysis/datasets/kadikoy_21_mahalle_osm_tuik_2026.geojson"
USK=ROOT / "analysis/datasets/uskudar_mahalle_bilgi_original.geojson"
POP=ROOT / "analysis/datasets/mahalle_population_54_handoff.csv"

def produce(output: Path):
    k=gpd.read_file(KAD)
    u=gpd.read_file(USK)
    pop=pd.read_csv(POP,dtype={"mahalle_kaynak_kodu":str},encoding="utf-8-sig")
    if len(k)!=21 or len(u)!=33 or len(pop)!=54:
        raise ValueError("Expected 21 Kadıköy, 33 Üsküdar, and 54 population records")
    for frame in (k,u):
        if frame.crs is None or frame.geometry.isna().any() or frame.geometry.is_empty.any():
            raise ValueError("CRS or polygon geometry missing")
        if not frame.geom_type.isin(["Polygon","MultiPolygon"]).all() or not frame.is_valid.all():
            raise ValueError("Invalid source polygon")

    k_result=gpd.GeoDataFrame({
        "ilce":"Kadıköy",
        "mahalle_kodu":k["k"].astype(str),
        "mahalle_adi":k["a"].astype(str).str.replace(r"\s+Mah\.$","",regex=True),
        "nufus_2025":k["n"].astype(int),
        "geometri_kaynagi":"OpenStreetMap, Topografya v2026.12.0",
        "nufus_kaynagi":"TÜİK 2025; Kadıköy Belediyesi toplam hücreleri",
    },geometry=k.geometry,crs=k.crs)
    u_result=gpd.GeoDataFrame({
        "ilce":"Üsküdar",
        "mahalle_kodu":u["MAHALLE_KIMLIKNO"].astype(str),
        "mahalle_adi":u["MAHALLE_ADI"].astype(str),
        "nufus_2025":u["NUFUS_MIKTARI"].astype(int),
        "geometri_kaynagi":"Üsküdar Belediyesi Açık Veri",
        "nufus_kaynagi":"TÜİK 2025 / Üsküdar Belediyesi",
    },geometry=u.geometry,crs=u.crs)
    all_gdf=gpd.GeoDataFrame(
        pd.concat([k_result.to_crs("EPSG:4326"),u_result.to_crs("EPSG:4326")],ignore_index=True),
        geometry="geometry",crs="EPSG:4326"
    )
    all_gdf["id"]=all_gdf["ilce"]+":"+all_gdf["mahalle_kodu"]
    if all_gdf["id"].duplicated().any():
        raise ValueError("Duplicate scoped IDs")
    all_gdf["alan_km2_hesap"]=all_gdf.to_crs("EPSG:5254").geometry.area/1e6
    if (all_gdf.alan_km2_hesap<=0).any():
        raise ValueError("Zero-area geometries")
    all_gdf["kisi_km2_hesap"]=all_gdf.nufus_2025/all_gdf.alan_km2_hesap
    # Match ID and original reported totals against GitHub handoff CSV.
    expected={(str(r.ilce),str(r.mahalle_kaynak_kodu)):int(r.nufus_2025)
              for r in pop.itertuples(index=False)}
    actual={(str(r.ilce),str(r.mahalle_kodu)):int(r.nufus_2025)
            for r in all_gdf.itertuples(index=False)}
    if expected!=actual:
        raise ValueError("2025 population differs from the 54-row handoff table")
    if all_gdf.nufus_2025.sum()!=972867:
        raise ValueError("Population total mismatch")
    output.mkdir(parents=True,exist_ok=True)
    # Keep generated working files local; the reviewed backend seed is separate.
    all_gdf.to_file(output/"mahalle_54_backend_LOCAL.geojson",driver="GeoJSON",index=False)
    all_gdf.drop(columns="geometry").to_csv(
        output/"mahalle_54_backend_LOCAL.csv",index=False,encoding="utf-8-sig"
    )
    info={
        "rows":int(len(all_gdf)),"kadikoy":21,"uskudar":33,
        "population_2025_sum":int(all_gdf.nufus_2025.sum()),
        "area_method":"EPSG:5254 planar area from source polygons",
        "crs":"EPSG:4326",
        "status":"LOCAL: derived geometry combines OSM ODbL and ULASAV municipality sources",
        "limitations":[
            "No AFAD mahalle-scale hazard score or risk index.",
            "Kadıköy geometry is OpenStreetMap, not official municipality SHP.",
            "Üsküdar municipal original has overlapping polygons that need QA.",
            "OSM buildings and roads are not included in this 54-mahalle file.",
        ]
    }
    (output/"mahalle_54_backend_LOCAL.method.json").write_text(
        json.dumps(info,ensure_ascii=False,indent=2),encoding="utf-8"
    )
    return info

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,default=ROOT/"data/processed")
    a=p.parse_args()
    print(json.dumps(produce(a.out),ensure_ascii=False,indent=2))
