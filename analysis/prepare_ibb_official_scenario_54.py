#!/usr/bin/env python3
"""Extract authentic İBB–Kandilli 2019 (published 2020/21) Mw7.5 NIGHT scenario.

SOURCE: https://data.ibb.gov.tr/dataset/deprem-senaryosu-analiz-sonuclari
Official CKAN Datastore JSON dump (not an AFAD point-query / AFAD risk index).

Join by exact district+UAVT neighbourhood code (NOT fuzzy name).
No synthetic measurements, zero filling, risk weights or vulnerability inference.
Fails closed on missing district/code, duplicate rows or mismatched source totals.
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

REPO = Path(__file__).resolve().parents[1]
URL = "https://data.ibb.gov.tr/datastore/dump/9c3ac492-de4b-4245-b418-7ad3df67a193?format=json"
HANDOFF = REPO / "analysis/datasets/mahalle_population_54_handoff.csv"
OUTPUT = REPO / "analysis/datasets/ibb_mw75_gece_54_mahalle_senaryo_hasar_kayip_2019.csv"
METHOD = REPO / "analysis/datasets/ibb_mw75_senaryo_54_mahalle_method.json"

SCENARIO = [
    "cok_agir_hasarli_bina_sayisi", "agir_hasarli_bina_sayisi",
    "orta_hasarli_bina_sayisi", "hafif_hasarli_bina_sayisi",
    "can_kaybi_sayisi", "agir_yarali_sayisi", "hastanede_tedavi_sayisi",
    "hafif_yarali_sayisi", "dogalgaz_boru_hasari", "icme_suyu_boru_hasari",
    "atik_su_boru_hasari", "gecici_barinma"
]
COLUMNS = ["_id", "ilce_adi", "mahalle_adi", "mahalle_koy_uavt", *SCENARIO]


def clean_text(value):
    fixes = {"ý": "ı", "þ": "ş", "ð": "ğ", "Ý": "İ", "Þ": "Ş", "Ð": "Ğ"}
    out = str(value or "")
    for old, new in fixes.items():
        out = out.replace(old, new)
    return out.strip().upper()


def source_records(source_bytes):
    raw = json.loads(source_bytes.decode("utf-8-sig"))
    if not isinstance(raw, dict) or not isinstance(raw.get("records"), list):
        raise ValueError("Original İBB JSON is not CKAN {records: []}")
    items = []
    for r in raw["records"]:
        if isinstance(r, list):
            if len(r) != len(COLUMNS):
                raise ValueError(f"İBB record length changed: {len(r)}")
            r = dict(zip(COLUMNS, r))
        if not isinstance(r, dict):
            raise ValueError("Unexpected source record structure")
        if not set(COLUMNS).issubset(r):
            raise ValueError("İBB record missing required data columns")
        item = {k: r[k] for k in COLUMNS}
        item["ilce_adi"] = clean_text(item["ilce_adi"])
        item["mahalle_adi"] = clean_text(item["mahalle_adi"])
        item["mahalle_koy_uavt"] = int(item["mahalle_koy_uavt"])
        for field in SCENARIO:
            n = item[field]
            if n is None or str(n).strip() == "":
                raise ValueError(f"Missing İBB source value {field}: {item['mahalle_adi']}")
            value = float(n)
            if not value.is_integer() or value < 0:
                raise ValueError(f"Invalid source count {field}={value}")
            item[field] = int(value)
        items.append(item)
    if len(items) != 959:
        raise ValueError(f"Expected original published 959 rows, got {len(items)}")
    return items


def produce(source_bytes):
    original = source_records(source_bytes)
    districts = {
        "Kadıköy": "KADIKÖY",
        "Üsküdar": "ÜSKÜDAR"
    }
    lookup = {}
    for item in original:
        if item["ilce_adi"] not in districts.values():
            continue
        key = (item["ilce_adi"], item["mahalle_koy_uavt"])
        if key in lookup:
            raise ValueError(f"Duplicate scenario key: {key}")
        lookup[key] = item

    with HANDOFF.open(encoding="utf-8-sig", newline="") as f:
        population = list(csv.DictReader(f))
    if len(population) != 54:
        raise ValueError("Expected 54 present-day population records")
    rows=[]
    selected_keys=set()
    for p in population:
        ilce = p["ilce"]
        key = (districts[ilce], int(p["mahalle_kaynak_kodu"]))
        if key not in lookup or key in selected_keys:
            raise ValueError(f"Missing/duplicate exact UAVT code: {key} {p['mahalle_adi']}")
        selected_keys.add(key)
        s = lookup[key]
        # Names are a QA display only; UAVT IDs are authoritative join key.
        row = {
            "ilce": ilce, "mahalle_kodu_uavt": key[1],
            "mahalle_adi_2025": p["mahalle_adi"],
            "mahalle_adi_ibb_2019": s["mahalle_adi"],
            "nufus_2025": int(p["nufus_2025"]),
            "senaryo": "İBB–KRDAE Mw7.5 NIGHT scenario, 2019 study",
        }
        for field in SCENARIO:
            row[field] = s[field]
        row["agir_ve_cok_agir_hasarlı_toplam"] = (
            s["cok_agir_hasarli_bina_sayisi"] + s["agir_hasarli_bina_sayisi"]
        )
        row["orta_ve_ustu_hasarlı_toplam"] = (
            row["agir_ve_cok_agir_hasarlı_toplam"] + s["orta_hasarli_bina_sayisi"]
        )
        row["veri_turu"] = "Tarihsel senaryo modeli; gerçek gözlem değildir"
        row["kurumsal_kaynak"] = URL
        rows.append(row)
    if len(selected_keys) != len(lookup) or len(rows) != 54:
        raise ValueError("Unmatched İBB data for Kadıköy + Üsküdar")
    for district,n in (("Kadıköy",21),("Üsküdar",33)):
        if sum(r["ilce"]==district for r in rows)!=n:
            raise ValueError("Wrong district row count")
    usk= [r for r in rows if r["ilce"]=="Üsküdar"]
    # Crosschecked with 2020 İBB Üsküdar booklet, Table 5-1, p.42.
    if sum(r["cok_agir_hasarli_bina_sayisi"] for r in usk)!=146:
        raise ValueError("Üsküdar booklet discrepancy: very heavy damage")
    if sum(r["agir_hasarli_bina_sayisi"] for r in usk)!=493:
        raise ValueError("Üsküdar booklet discrepancy: heavy damage")

    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8-sig",newline="") as out:
        w=csv.DictWriter(out,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(sorted(rows,key=lambda r:(r["ilce"],r["mahalle_kodu_uavt"])))
    summary={}
    for district in districts:
        group=[r for r in rows if r["ilce"]==district]
        summary[district]={"mahalle":len(group),
            "agir_ve_cok_agir_tahmini":sum(r["agir_ve_cok_agir_hasarlı_toplam"] for r in group),
            "can_kaybi_gece_tahmini":sum(r["can_kaybi_sayisi"] for r in group)}
    meta={
      "status":"İBB official CKAN download; scenario figures are neither current observations nor AFAD-issued risk scores",
      "source_url": URL,
      "source_sh256":hashlib.sha256(source_bytes).hexdigest(),
      "total_source_rows":len(original),
      "matched_by":"(district, original UAVT neighbourhood code), strict one-to-one 54/54",
      "study":"İBB–KRDAE İstanbul İli Olası Deprem Kayıp Tahminleri Güncellenmesi (2019), 2020 booklets",
      "scenario":"Mw7.5 magnitude, nighttime",
      "population_vintage":"2025 municipality/TÜİK from separate source; not recalculated by 2019 model",
      "booklet_uskudar":"https://depremzemin.ibb.istanbul/uploads/prefix-uskudar-666ad6f564edf.pdf#page=42",
      "booklet_kadikoy":"https://depremzemin.ibb.istanbul/uploads/prefix-kadikoy-666ad5d8d1e4c.pdf",
      "afad_note":"Not an AFAD-RED output. Public AFAD-RED neighbourhood scenarios are not available for download from AFAD.",
      "district_summary":summary,
      "caveats":[
          "2019 model's original structural/exposure inventory has aged; cannot call these 2026 damage predictions.",
          "No building-level resilience or collapse probability can be deduced.",
          "A real event differs from 7.5 Mw nighttime scenario; figures have substantial uncertainty.",
          "Ranked damage counts reflect both exposure/size and vulnerability, not a normalized physical hazard rating."
      ],
    }
    METHOD.write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding="utf8")
    return meta

def main():
    req=Request(URL,headers={"User-Agent":"Mozilla/5.0 academic GIS verification"})
    with urlopen(req,timeout=120) as response:
        body=response.read()
    result=produce(body)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
