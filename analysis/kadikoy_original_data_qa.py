"""Audit the Kadıköy 2025 population file and check missing shapefile components."""
import argparse,csv,json
from pathlib import Path

def audit(csv_path, shp_path, output):
    with Path(csv_path).open(encoding="utf-8-sig",newline="") as stream:
        rows=list(csv.DictReader(stream,delimiter=";"))
    required={"Mahalle","Erkek","Kadin","Toplam"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Unexpected original CSV columns")
    diffs=[];n=0
    summed={"Erkek":0,"Kadin":0,"Toplam":0}
    declared=next((r for r in rows if r["Mahalle"].strip().upper()=="TOPLAM"),None)
    for r in rows:
        if r["Mahalle"].strip().upper()=="TOPLAM":continue
        n+=1
        male,female,total=(int(r[k]) for k in ("Erkek","Kadin","Toplam"))
        for name,value in [("Erkek",male),("Kadin",female),("Toplam",total)]:
            summed[name]+=value
        if male+female!=total:
            diffs.append({"mahalle":r["Mahalle"],"male_plus_female":male+female,
                          "source_total":total,"difference":male+female-total})
    shp=Path(shp_path)
    companion={suffix:shp.with_suffix(suffix).is_file() for suffix in (".shx",".dbf",".prj")}
    shape_count=None
    if shp.is_file():
        import shapefile
        shape_count=len(shapefile.Reader(shp=str(shp)).shapes())
    totals={k:int(declared[k]) for k in summed} if declared else None
    report={"population_neighbourhoods":n,"inconsistent_rows":diffs,
            "sum_of_neighbourhood_rows":summed,"declared_total_row":totals,
            "sum_minus_declared":({k:summed[k]-totals[k] for k in summed} if totals else None),
            "shapefile_geometry_count":shape_count,"companion_files":companion,
            "warning":"Do not invent corrected population figures, neighbourhood labels, or CRS. Source 21 shapes alone cannot be safely linked with names."}
    target=Path(output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--population",type=Path,required=True)
    p.add_argument("--shapefile",type=Path,required=True)
    p.add_argument("--output",type=Path,default=Path("data/processed/kadikoy_original_qa.json"))
    a=p.parse_args()
    print(json.dumps(audit(a.population,a.shapefile,a.output),ensure_ascii=False,indent=2))
