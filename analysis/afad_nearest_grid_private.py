"""PRIVATE quality audit of original AFAD TDTH grid; NOT a mahalle hazard estimate."""
import argparse,csv,json
from pathlib import Path
import geopandas as gpd
from pyproj import Geod

def nearest_grid(boundaries,grid_path,out_path):
    boundaries=gpd.read_file(boundaries).to_crs("EPSG:4326")
    if "mahalle_adi" not in boundaries or boundaries.empty:
        raise ValueError("Provide validated municipal neighbourhood polygons")
    with Path(grid_path).open(encoding="utf8",newline="") as stream:
        reader=csv.DictReader(stream)
        if not {"boylam","enlem","pga_10pct_50y_g"}.issubset(reader.fieldnames or []):
            raise ValueError("Columns must come from ORIGINAL AFAD Excel coordinate grid")
        nodes=[(float(row["boylam"]),float(row["enlem"]),float(row["pga_10pct_50y_g"]))
               for row in reader]
    if not nodes or any(not(0<=r[2]<=10) for r in nodes):
        raise ValueError("Invalid original AFAD values")
    geod=Geod(ellps="WGS84");results=[]
    for entry in boundaries.itertuples():
        centroid=entry.geometry.representative_point()
        nearby=[n for n in nodes if abs(n[0]-centroid.x)<0.25 and abs(n[1]-centroid.y)<0.25]
        if not nearby:raise ValueError(f"No AFAD grid nearby: {entry.mahalle_adi}")
        node=min(nearby,key=lambda n:geod.inv(centroid.x,centroid.y,n[0],n[1])[2])
        distance=geod.inv(centroid.x,centroid.y,node[0],node[1])[2]/1000
        results.append({"mahalle_adi":entry.mahalle_adi,"afad_kaynak_lon":node[0],
                        "afad_kaynak_lat":node[1],"pga_dd2_kaynak_g":node[2],
                        "temsil_nokta_uzaklik_km":round(distance,3),
                        "afad_mahalle_ozel_verisi":"HAYIR"})
    unique=len({(r["afad_kaynak_lon"],r["afad_kaynak_lat"]) for r in results})
    output=Path(out_path);output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    report={"records":len(results),"unique_grid_nodes":unique,
            "max_distance_km":max(r["temsil_nokta_uzaklik_km"] for r in results),
            "source":"AFAD Türkiye Deprem Tehlike Haritası; original 10%-in-50y PGA grid",
            "method":"Nearest original grid node to interior point, geodesic WGS84; NO interpolation",
            "warning":"NOT AFAD-issued mahalle value, NOT building damage/risk, NOT adequate for neighbourhood hazard ranking. Do not publish source/derived AFAD files without permission."}
    output.with_suffix(".method.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--boundaries",type=Path,required=True)
    p.add_argument("--original-grid-csv",type=Path,required=True)
    p.add_argument("--output",type=Path,default=Path("data/processed/afad_nearest_private.csv"))
    a=p.parse_args()
    print(json.dumps(nearest_grid(a.boundaries,a.original_grid_csv,a.output),ensure_ascii=False,indent=2))
