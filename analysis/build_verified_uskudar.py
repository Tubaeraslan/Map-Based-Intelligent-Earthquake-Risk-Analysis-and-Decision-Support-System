"""Strict Üsküdar municipal GeoJSON + population join; NO imputation or risk model."""
import argparse, csv, json, re, unicodedata
from pathlib import Path
import geopandas as gpd

def key(s):
    s=unicodedata.normalize("NFC",str(s)).strip().casefold()
    s=re.sub(r"\bmah(?:allesi)?\.?(?=\W|$)","",s)
    return "".join(x for x in s if x.isalnum()).replace("ı","i")

def prepare(geojson, population_csv, output_folder):
    geo=gpd.read_file(geojson)
    columns={"MAHALLE_ADI","MAHALLE_KIMLIKNO","NUFUS_MIKTARI","YUZOLCUM_km2"}
    if geo.crs is None or geo.empty or not columns.issubset(geo.columns):
        raise ValueError("Missing CRS / required municipal columns")
    if (~geo.is_valid).any() or geo.geometry.is_empty.any():
        raise ValueError("Invalid municipal polygons")
    if not geo.geom_type.isin(["Polygon","MultiPolygon"]).all():
        raise ValueError("Geometry must contain polygons")
    if geo.MAHALLE_KIMLIKNO.duplicated().any():
        raise ValueError("Duplicate municipality ID")
    with Path(population_csv).open(encoding="cp1254", newline="") as stream:
        records={}
        for row in csv.DictReader(stream,delimiter=";"):
            if not (row.get("Mahalle Adı") or "").strip():continue
            k=key(row["Mahalle Adı"])
            if k in records:raise ValueError("Duplicate population neighbourhood")
            records[k]=int(row["Nüfus Miktarı"])
    names=[key(name) for name in geo.MAHALLE_ADI]
    if len(names)!=len(set(names)) or set(names)!=set(records):
        raise ValueError("Unmatched/duplicate neighbourhood names")
    for name,n,k in zip(geo.MAHALLE_ADI,geo.NUFUS_MIKTARI,names):
        if int(n)!=records[k]:
            raise ValueError(f"Population conflicts in {name}; source not changed")
    result=geo[["MAHALLE_ADI","MAHALLE_KIMLIKNO","NUFUS_MIKTARI","YUZOLCUM_km2","geometry"]].rename(
        columns={"MAHALLE_ADI":"mahalle_adi","MAHALLE_KIMLIKNO":"mahalle_kimlik_no",
                 "NUFUS_MIKTARI":"nufus_resmi","YUZOLCUM_km2":"alan_km2_kaynak"}).copy()
    result["ilce"]="Üsküdar"
    result["kisi_km2_hesaplanan"]=result.nufus_resmi/result.alan_km2_kaynak
    area=result.to_crs("EPSG:5254").area/1e6
    if ((area-result.alan_km2_kaynak).abs()/result.alan_km2_kaynak>0.02).any():
        raise ValueError("Polygon area/CRS inconsistency")
    result=result.to_crs("EPSG:4326")
    folder=Path(output_folder);folder.mkdir(parents=True,exist_ok=True)
    result.to_file(folder/"uskudar_33_mahalle_private.geojson",driver="GeoJSON")
    result.drop(columns="geometry").sort_values("mahalle_adi").to_csv(
        folder/"uskudar_population_2025_checked_private.csv",index=False,encoding="utf-8-sig")
    overlaps=[]
    projected=geo.to_crs("EPSG:5254")
    for i in range(len(projected)):
        for j in range(i+1,len(projected)):
            intersect_area=projected.geometry.iloc[i].intersection(projected.geometry.iloc[j]).area
            if intersect_area>1:
                overlaps.append({"a":str(geo.MAHALLE_ADI.iloc[i]),
                                 "b":str(geo.MAHALLE_ADI.iloc[j]),
                                 "overlap_m2":round(intersect_area,2)})
    report={"feature_count":len(result),"population_sum":int(result.nufus_resmi.sum()),
            "boundary_overlaps_over_1m2":overlaps,
            "population_year":"2025 per municipal portal metadata, not embedded in file",
            "source":"Üsküdar Belediyesi / TÜİK ADNKS",
            "source_url":"https://acikveri.uskudar.bel.tr/dataset/uskudar-mahalle-bilgi-hairtasi",
            "warning":"Derived density is persons/km2, NOT earthquake hazard/risk; verify publisher licensing before public distribution."}
    (folder/"uskudar_qa_private.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--geometry",type=Path,required=True)
    p.add_argument("--population",type=Path,required=True)
    p.add_argument("--out",type=Path,default=Path("data/processed"))
    a=p.parse_args()
    print(json.dumps(prepare(a.geometry,a.population,a.out),ensure_ascii=False,indent=2))
