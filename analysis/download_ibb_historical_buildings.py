"""Download unaltered original İBB MAKS 2016–2017 mahalle building inventory.

This is historical administrative data (under-20-storey building inventory),
NOT a current footprint geometry dataset or validated building safety.
No fabricated rows, and source license must be checked before republication.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import requests

ENDPOINT = "https://data.ibb.gov.tr/api/3/action/package_show"
SLUG = "mahalle-bazli-bina-analiz-verisi"
OUT = Path(__file__).resolve().parents[1] / "data/raw/ibb_historical_buildings"

def download():
    response=requests.get(ENDPOINT,params={"id":SLUG},timeout=45)
    response.raise_for_status()
    dataset=response.json()
    if not dataset.get("success"):
        raise ValueError("İBB CKAN package_show response not successful")
    obj=dataset["result"]
    resources=obj.get("resources",[])
    matching=[
        r for r in resources
        if str(r.get("format","")).upper() in ("CSV","TXT")
    ]
    if not matching:
        raise ValueError("No official CSV/TXT resource: "+str(
            [(r.get("name"),r.get("format")) for r in resources]
        ))
    OUT.mkdir(parents=True,exist_ok=True)
    recorded=[]
    for i,r in enumerate(matching):
        url=r.get("url")
        if not url or not url.startswith("https://"):
            raise ValueError("Missing HTTPS official CKAN resource")
        response=requests.get(url,timeout=90)
        response.raise_for_status()
        raw=response.content
        if not raw or len(raw)>50000000 or b"<html" in raw[:200].lower():
            raise ValueError("Invalid official CSV body")
        filename=f"ibb_2017_mahalle_bina_{i+1}.csv"
        (OUT/filename).write_bytes(raw)
        recorded.append({
            "file": filename, "source_url":url, "bytes":len(raw),
            "sha256":sha256(raw).hexdigest(),
            "resource_name":r.get("name"),"resource_id":r.get("id")
        })
    provenance={
        "publisher":"İstanbul Büyükşehir Belediyesi (İBB) Açık Veri",
        "dataset_slug":SLUG,"api_url":ENDPOINT,
        "version_note":"original 2016-2017 MAKS building stock; historical, NOT current",
        "license_as_published":obj.get("license_title",obj.get("license_id")),
        "retrieved_at_utc":datetime.now(timezone.utc).isoformat(),
        "resources":recorded,
        "limitations":[
            "No modern-day count; do not label 2017 stock as 2026 current",
            "Not a geometry/footprint dataset; not valid for structure-level risk",
            "Some counts omit buildings above 19 storeys, per dataset definition",
        ]
    }
    (OUT/"source_manifest.json").write_text(
        json.dumps(provenance,ensure_ascii=False,indent=2),encoding="utf-8"
    )
    return provenance

if __name__=="__main__":
    print(json.dumps(download(),ensure_ascii=False,indent=2))
