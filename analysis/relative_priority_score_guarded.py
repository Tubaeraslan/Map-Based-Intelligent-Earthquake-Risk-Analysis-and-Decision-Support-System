"""Strict *relative area-priority index* (never an official AFAD damage forecast).

Requires ALL genuine observed per-mahalle inputs and a documented, user-approved
weight set. REFUSES to generate a 'risk score' from missing hazard, OSM gaps,
invented data, or district-level AFAD grid nearest-node estimates.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd

# All positive: larger value means larger relative area-priority, not a
# probability of building collapse.
METRICS = [
    "afad_pga_g_coordinate_verified",
    "osm_buildings_per_km2",
    "people_per_km2_geometry",
    "hospital_road_proxy_km",
    "fire_station_road_proxy_km",
]


def validate_weights(config: dict) -> dict:
    if config.get("purpose") != "relative_area_prioritisation_not_risk":
        raise ValueError("Explicit non-risk purpose declaration required")
    if not isinstance(config.get("weight_justification"), str) or len(
        config["weight_justification"].strip()
    ) < 25:
        raise ValueError("Cite a meaningful justification for chosen weights")
    weights = config.get("weights")
    if not isinstance(weights, dict) or set(weights) != set(METRICS):
        raise ValueError(f"Weights must cover exactly: {METRICS}")
    weights = {k: float(v) for k,v in weights.items()}
    if not all(np.isfinite(v) and v > 0 for v in weights.values()):
        raise ValueError("All weights must be positive and finite")
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        raise ValueError("Weights must sum to 1.0")
    return weights


def calculate_verified_index(table: pd.DataFrame, weights: dict):
    required = {"id", "ilce", "mahalle_adi", *METRICS, "afad_provenance"}
    if not required.issubset(table):
        raise ValueError(f"Missing required columns: {sorted(required - set(table))}")
    if table["id"].duplicated().any() or table["id"].isna().any():
        raise ValueError("Missing/duplicate neighbourhood IDs")
    if len(table) != 54 or table["ilce"].value_counts().to_dict() != {
        "Üsküdar": 33, "Kadıköy": 21
    }:
        raise ValueError("Expected all 54 neighbourhoods with both district counts")
    if not table["afad_provenance"].eq("AFAD_TDTH_COORDINATE_QUERY_VERIFIED").all():
        raise ValueError("Original AFAD point-level source verification required")
    result = table.copy()
    for col in METRICS:
        values = pd.to_numeric(result[col], errors="raise")
        if values.isna().any() or not np.isfinite(values).all() or (values<0).any():
            raise ValueError(f"Unknown or invalid {col}: never silently fill values")
        result[col] = values
    if not (result["afad_pga_g_coordinate_verified"] > 0).all():
        raise ValueError("AFAD PGA must be verified as positive")
    result["afad_pga_g_coordinate_verified"] = (
        result["afad_pga_g_coordinate_verified"].astype(float)
    )
    index = pd.Series(0.0, index=result.index)
    for col in METRICS:
        low, high = result[col].min(), result[col].max()
        if high == low:
            norm = pd.Series(0.0, index=result.index)
        else:
            norm = (result[col] - low) / (high - low)
        result["norm_" + col] = norm
        index = index + weights[col] * norm
    result["relative_area_priority_0_100"] = (index * 100).round(2)
    result["relative_rank"] = result["relative_area_priority_0_100"].rank(
        ascending=False, method="min"
    ).astype(int)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--observations",required=True,type=Path)
    p.add_argument("--weights-json",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    config=json.loads(a.weights_json.read_text(encoding="utf-8"))
    w=validate_weights(config)
    observations=pd.read_csv(a.observations,encoding="utf-8-sig")
    result=calculate_verified_index(observations,w)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    result.to_csv(a.out,index=False,encoding="utf-8-sig")
    a.out.with_suffix(".method.json").write_text(
        json.dumps({
           "weights": w, "weight_justification": config["weight_justification"],
           "formula": "100 * sum(weight_i * minmax(x_i, among 54 mahalle))",
           "not_official_risk_or_damage": True,
           "limitations": [
              "Scenario-specific comparative area-priority score, not AFAD's official index",
              "OSM building footprints do not indicate structural vulnerability",
              "Shortest road distance is not response time or guaranteed dispatch",
              "Uniform-value variables contribute zero within this comparison",
              "Always publish sensitivity analysis and missing-data/source QA before using"
           ],
        }, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Validated and scored {len(result)} mahalle; output {a.out}")


if __name__=="__main__":
    main()
