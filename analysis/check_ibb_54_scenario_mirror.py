"""Check public-mirror İBB scenario rows before backend/Leaflet integration.

No fabricated risk score or AFAD RED output is generated. Uses stdlib only.
"""
from __future__ import annotations
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"analysis/datasets"
CSV=DATA/"ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv"
POP=DATA/"mahalle_population_54_handoff.csv"


def check():
    def load(path):
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    a,b=load(CSV),load(POP)
    if len(a)!=54 or len(b)!=54:
        raise ValueError(f"Incorrect row count: scenario={len(a)}, population={len(b)}")
    provenance={(r["ilce"],r["mahalle_kaynak_kodu"]):r for r in b}
    seen=set()
    numeric = [
        "ibb_senaryo_2019_cok_agir_hasarli_bina",
        "ibb_senaryo_2019_agir_hasarli_bina",
        "ibb_senaryo_2019_orta_hasarli_bina",
        "ibb_senaryo_2019_hafif_hasarli_bina",
        "ibb_senaryo_2019_agir_ve_cok_agir_toplam",
        "ibb_senaryo_2019_can_kaybi_gece",
        "ibb_senaryo_2019_agir_yarali",
        "ibb_senaryo_2019_hastanede_tedavi",
        "ibb_senaryo_2019_gecici_barinma",
    ]
    stats={dist:{"mahalle":0,"veryheavy":0,"heavy":0,"deaths":0} for dist in ("Kadıköy","Üsküdar")}
    for row in a:
        key=(row["ilce"],row["mahalle_kaynak_kodu"])
        if key in seen or key not in provenance:
            raise ValueError(f"Missing/duplicate original UAVT ID: {key}")
        seen.add(key)
        if row["mahalle_adi_2025"]!=provenance[key]["mahalle_adi"]:
            raise ValueError(f"Mismatch on neighbourhood name: {key}")
        if int(row["nufus_2025_ayri_kaynak"])!=int(provenance[key]["nufus_2025"]):
            raise ValueError(f"Mismatch on official population: {key}")
        values={c:int(row[c]) for c in numeric}
        if any(v<0 for v in values.values()):
            raise ValueError(f"Negative model count: {key}")
        if (values["ibb_senaryo_2019_cok_agir_hasarli_bina"]+
                values["ibb_senaryo_2019_agir_hasarli_bina"] !=
                values["ibb_senaryo_2019_agir_ve_cok_agir_toplam"]):
            raise ValueError(f"Wrong aggregate of scenario model values: {key}")
        state=stats[row["ilce"]]
        state["mahalle"]+=1
        state["veryheavy"]+=values["ibb_senaryo_2019_cok_agir_hasarli_bina"]
        state["heavy"]+=values["ibb_senaryo_2019_agir_hasarli_bina"]
        state["deaths"]+=values["ibb_senaryo_2019_can_kaybi_gece"]

    if len(seen)!=54:
        raise ValueError("Missing scenario rows")
    if stats["Kadıköy"]!={"mahalle":21,"veryheavy":208,"heavy":505,"deaths":190}:
        raise ValueError("Kadıköy published dataset totals do not match source mirror")
    if stats["Üsküdar"]!={"mahalle":33,"veryheavy":146,"heavy":493,"deaths":95}:
        raise ValueError("Üsküdar data fails source/official booklet table cross-check")
    return {
        "checked_rows":len(a), "strict_uavt_matches":len(seen),
        "provenance":"İBB Mw7.5 2019 night scenario via attributed 959-row public mirror",
        "scenario_data_not_observed_damage":True,
        "afad_official_risk_score_present":False,
        "districts":stats
    }


if __name__=="__main__":
    print(json.dumps(check(),ensure_ascii=False,indent=2))
