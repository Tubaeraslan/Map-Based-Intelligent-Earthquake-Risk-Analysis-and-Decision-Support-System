"""Match four official İBB fire station addresses to existing OSM station POIs.

Nominatim coordinates are independent, approximate OSM positions, NEVER
official İBB coordinates or verified fire-truck entrances. Do not use
unmatched/ambiguous coordinates for emergency road-access analysis.
Respects Nominatim's <=1 request/second limit.
"""
import csv
import json
import time
from pathlib import Path
from datetime import datetime, timezone
import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "analysis/datasets/ibb_itfaiye_resmi_adresler_kadikoy_uskudar.csv"
OUT = ROOT / "data/raw/ibb_fire_stations_geocode"
OSM_URL = "https://nominatim.openstreetmap.org/search"

def run():
    rows=list(csv.DictReader(SOURCE.open(encoding="utf-8-sig",newline="")))
    if len(rows)!=4:
        raise ValueError("Expected the four originally sourced İBB station records")
    OUT.mkdir(parents=True,exist_ok=True)
    results=[]
    for row in rows:
        q=f'{row["istasyon_adi"]}, {row["ilce"]}, İstanbul, Türkiye'
        response=requests.get(OSM_URL,params={
            "q":q,"format":"jsonv2","limit":5,"addressdetails":1
        },headers={"User-Agent":"BerreGIS-Research/1.0 (github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System)"},timeout=40)
        response.raise_for_status()
        candidates=response.json()
        matches=[c for c in candidates if c.get("type") == "fire_station"]
        accepted=matches[0] if len(matches)==1 else None
        results.append({
           "istasyon_adi":row["istasyon_adi"], "ilce":row["ilce"],
           "adres_ibb":row["adres"], "ibb_source_url":row["kaynak_url"],
           "osm_lat":accepted.get("lat") if accepted else "",
           "osm_lon":accepted.get("lon") if accepted else "",
           "osm_type":accepted.get("type") if accepted else "",
           "osm_id":accepted.get("osm_id") if accepted else "",
           "osm_display_name":accepted.get("display_name") if accepted else "",
           "quality":"OSM_POI_MATCH_NEEDS_SITE_VERIFICATION" if accepted else "UNMATCHED",
           "candidate_count":len(candidates),
           "match_count":len(matches)
        })
        time.sleep(1.3)
    output=OUT / "ibb_fire_station_osm_candidates.csv"
    with output.open("w",encoding="utf-8-sig",newline="") as fd:
        w=csv.DictWriter(fd,fieldnames=list(results[0]))
        w.writeheader();w.writerows(results)
    meta={
       "official_addresses":"İBB İstanbul İtfaiyesi station list",
       "secondary_coordinate_source":"OpenStreetMap/Nominatim",
       "source_url":"https://itfaiye.ibb.gov.tr/m/tr/istasyonlar.html",
       "query_date_utc":datetime.now(timezone.utc).isoformat(),
       "n_records":len(results),
       "n_osm_matched":sum(r["quality"].startswith("OSM") for r in results),
       "warning":"Coordinates from OSM POIs, NOT official İBB; site visit/entrance verification mandatory; do not assert official emergency travel time."
    }
    (OUT/"manifest.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf-8")
    return meta

if __name__=="__main__":
    print(json.dumps(run(),ensure_ascii=False,indent=2))
