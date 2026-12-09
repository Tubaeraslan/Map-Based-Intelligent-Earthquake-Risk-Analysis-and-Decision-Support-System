"""Fetch and filter Kadıköy municipality's ORIGINAL healthcare facility CSV.

Only "hastane"/hospital categories are kept; veterinarians excluded. The source
does not verify emergency department operation or vehicle access. Preserve
original raw CSV and a source manifest locally under data/raw/ (Git-ignored).
"""
from __future__ import annotations
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import requests
import pandas as pd
import geopandas as gpd

URL = ("https://acikveri.kadikoy.bel.tr/dataset/"
       "82f31278-0418-4727-a282-d13260903434/resource/"
       "6354e0f8-d166-4525-9457-6028c24d1a48/download/"
       "kadikoy-ilcesi-saglik-tesisleri.csv")
ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / "data/raw/offical_kadikoy_health"


def download():
    response = requests.get(URL, timeout=90, headers={
        "User-Agent": "University GIS research with source attribution (Berre)"
    })
    response.raise_for_status()
    raw = response.content
    if len(raw) < 50 or b"<html" in raw[:200].lower():
        raise ValueError("Official resource returned empty or HTML error, not CSV")
    TARGET.mkdir(parents=True,exist_ok=True)
    (TARGET / "kadikoy_official_original.csv").write_bytes(raw)
    text = None
    for encoding in ("utf-8-sig", "cp1254"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        raise ValueError("Unable to decode official CSV")
    import io
    frame = pd.read_csv(io.StringIO(text),sep=None,engine="python",dtype=str)
    frame.columns = frame.columns.astype(str).str.strip()
    needed = {"Ilce_Adi", "Mahalle_Adi", "Adres", "Saglik_Tesisi_Adi",
              "Ana_Kategori", "Alt_Kategori", "Latitude", "Longitude"}
    # Publisher uses dotted/dotless İlçe first char: resolve only verified names.
    rename = {}
    for name in frame:
        folded = name.lower().replace("ı","i").replace("i̇","i")
        if folded == "ilce_adi":
            rename[name] = "Ilce_Adi"
    frame = frame.rename(columns=rename)
    if not needed.issubset(frame):
        raise ValueError(f"Unknown original schema: {list(frame)}")
    district = frame.Ilce_Adi.fillna("").str.casefold().str.contains("kad",regex=False)
    categories = (
        frame.Ana_Kategori.fillna("")+" "+frame.Alt_Kategori.fillna("")
    ).str.casefold()
    hospital = categories.str.contains("hastane|hospital",regex=True)
    exclude = categories.str.contains("veteriner|hayvan|veterinary",regex=True)
    selected = frame.loc[district & hospital & ~exclude].copy()
    selected["latitude_numeric"] = pd.to_numeric(
        selected.Latitude.str.replace(",","."),errors="coerce")
    selected["longitude_numeric"] = pd.to_numeric(
        selected.Longitude.str.replace(",","."),errors="coerce")
    ok = (selected.latitude_numeric.between(40.8,41.3) &
          selected.longitude_numeric.between(28.8,29.4))
    dropped = int((~ok).sum())
    selected = selected.loc[ok].copy()
    if selected.empty:
        raise ValueError("No georeferenced hospitals found in official CSV")
    selected = selected.drop_duplicates(
        subset=["Saglik_Tesisi_Adi","latitude_numeric","longitude_numeric"]
    )
    geo = gpd.GeoDataFrame(
        selected, geometry=gpd.points_from_xy(
            selected.longitude_numeric,selected.latitude_numeric
        ),crs="EPSG:4326"
    )
    geo.to_file(TARGET / "kadikoy_official_hospitals.geojson",driver="GeoJSON")
    info = {
        "publisher":"Kadıköy Belediyesi; original İBB source",
        "source_url":URL,
        "license":"CC BY 4.0 (attribution required)",
        "download_utc":datetime.now(timezone.utc).isoformat(),
        "source_sha256":sha256(raw).hexdigest(),
        "input_records":len(frame),
        "hospital_records_with_coordinates":len(geo),
        "excluded_bad_coordinate_rows":dropped,
        "classification_rule":"hospital category, no veterinarians",
        "warning":"Contains facilities not necessarily open today or providing emergency care; validate entrances, services and status before access modelling.",
    }
    (TARGET / "manifest.json").write_text(
        json.dumps(info,ensure_ascii=False,indent=2),encoding="utf-8"
    )
    return info


if __name__=="__main__":
    print(json.dumps(download(),ensure_ascii=False,indent=2))
