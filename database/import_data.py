"""Validate and import the committed 54-neighbourhood handoff datasets."""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOUNDARIES = ROOT / "data/processed/mahalle_54_backend_LOCAL.geojson"
METRICS = ROOT / "analysis/datasets/mahalle_54_2026_osm_building_and_access_VERIFIED.csv"
SCENARIOS = ROOT / "analysis/datasets/ibb_mw75_54_mahalle_senaryo_2019_public_mirror_crosschecked.csv"

DISTRICT_ROWS = {"Kadıköy": 21, "Üsküdar": 33}
SCENARIO_CODE = "ibb_2019_mw7_5_night"
SCENARIO_TITLE = "İBB–KRDAE Mw 7,5 gece senaryosu"
SCENARIO_YEAR = 2019
SCENARIO_MAGNITUDE = 7.5
SCENARIO_TIME = "gece"

SCENARIO_FIELDS = {
    "very_heavy_buildings": "ibb_senaryo_2019_cok_agir_hasarli_bina",
    "heavy_buildings": "ibb_senaryo_2019_agir_hasarli_bina",
    "moderate_buildings": "ibb_senaryo_2019_orta_hasarli_bina",
    "light_buildings": "ibb_senaryo_2019_hafif_hasarli_bina",
    "heavy_and_very_heavy_total": "ibb_senaryo_2019_agir_ve_cok_agir_toplam",
    "night_deaths": "ibb_senaryo_2019_can_kaybi_gece",
    "severe_injuries": "ibb_senaryo_2019_agir_yarali",
    "hospital_treatment": "ibb_senaryo_2019_hastanede_tedavi",
    "light_injuries": "ibb_senaryo_2019_hafif_yarali",
    "gas_pipeline_damage": "ibb_senaryo_2019_dogalgaz_boru_hasari",
    "water_pipeline_damage": "ibb_senaryo_2019_icme_suyu_boru_hasari",
    "sewage_pipeline_damage": "ibb_senaryo_2019_atik_su_boru_hasari",
    "temporary_shelter": "ibb_senaryo_2019_gecici_barinma",
}


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Dataset not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _required_text(row: dict, field: str, dataset: str) -> str:
    value = row.get(field)
    if value is None or not str(value).strip():
        raise ValueError(f"{dataset}: missing {field}")
    return str(value).strip()


def _integer(row: dict, field: str, dataset: str) -> int:
    value = _required_text(row, field, dataset)
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{dataset}: invalid integer in {field}: {value!r}") from exc
    if parsed < 0:
        raise ValueError(f"{dataset}: negative value in {field}")
    return parsed


def _number(row: dict, field: str, dataset: str, *, nullable: bool = False):
    value = row.get(field)
    if nullable and (value is None or not str(value).strip()):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{dataset}: invalid number in {field}: {value!r}") from exc
    if not math.isfinite(parsed) or parsed < 0:
        raise ValueError(f"{dataset}: invalid non-negative finite number in {field}")
    return parsed


def load_and_validate_inputs() -> tuple[list[dict], list[dict], list[dict]]:
    if not BOUNDARIES.is_file():
        raise FileNotFoundError(
            f"Generated GeoJSON not found: {BOUNDARIES}. "
            "Run analysis/prepare_backend_mahalle.py first."
        )
    with BOUNDARIES.open(encoding="utf-8") as stream:
        geojson = json.load(stream)
    if geojson.get("type") != "FeatureCollection":
        raise ValueError("Generated boundary file is not a GeoJSON FeatureCollection")

    neighborhoods = []
    seen_ids = set()
    district_counts = {district: 0 for district in DISTRICT_ROWS}
    for feature in geojson.get("features", []):
        properties = feature.get("properties") or {}
        district = _required_text(properties, "ilce", "GeoJSON")
        if district not in DISTRICT_ROWS:
            raise ValueError(f"GeoJSON: unexpected district {district!r}")
        code = _required_text(properties, "mahalle_kodu", "GeoJSON")
        neighborhood_id = _required_text(properties, "id", "GeoJSON")
        if neighborhood_id != f"{district}:{code}" or neighborhood_id in seen_ids:
            raise ValueError(f"GeoJSON: invalid or duplicate neighbourhood ID {neighborhood_id!r}")
        geometry = feature.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in {"Polygon", "MultiPolygon"}:
            raise ValueError(f"GeoJSON: missing or unsupported geometry for {neighborhood_id}")

        neighborhoods.append({
            "id": neighborhood_id,
            "district": district,
            "municipality_code": code,
            "name": _required_text(properties, "mahalle_adi", "GeoJSON"),
            "population_2025": _integer(properties, "nufus_2025", "GeoJSON"),
            "area_km2": _number(properties, "alan_km2_hesap", "GeoJSON"),
            "population_per_km2": _number(properties, "kisi_km2_hesap", "GeoJSON"),
            "geometry_source": _required_text(properties, "geometri_kaynagi", "GeoJSON"),
            "population_source": _required_text(properties, "nufus_kaynagi", "GeoJSON"),
            "geometry": json.dumps(geometry, ensure_ascii=False, separators=(",", ":")),
        })
        seen_ids.add(neighborhood_id)
        district_counts[district] += 1

    if len(neighborhoods) != 54 or district_counts != DISTRICT_ROWS:
        raise ValueError(
            f"GeoJSON: expected 54 rows with district counts {DISTRICT_ROWS}; "
            f"got {len(neighborhoods)} rows and {district_counts}"
        )
    if sum(row["population_2025"] for row in neighborhoods) != 972867:
        raise ValueError("GeoJSON: 2025 population total is not 972867")
    by_id = {row["id"]: row for row in neighborhoods}

    metrics_source = "OSM metrics CSV"
    metrics = _read_csv(METRICS)
    metrics_by_id = {}
    for row in metrics:
        neighborhood_id = _required_text(row, "id", metrics_source)
        if neighborhood_id in metrics_by_id or neighborhood_id not in by_id:
            raise ValueError(f"{metrics_source}: unknown or duplicate ID {neighborhood_id!r}")
        base = by_id[neighborhood_id]
        if row.get("ilce") != base["district"] or int(row["nufus_2025"]) != base["population_2025"]:
            raise ValueError(f"{metrics_source}: district/population mismatch for {neighborhood_id}")
        metrics_by_id[neighborhood_id] = {
            "neighborhood_id": neighborhood_id,
            "area_km2_geometry": _number(row, "area_km2_geometry", metrics_source),
            "people_per_km2_geometry": _number(row, "people_per_km2_geometry", metrics_source),
            "osm_building_count_unique": _integer(row, "osm_building_count_unique", metrics_source),
            "osm_buildings_per_km2": _number(row, "osm_buildings_per_km2", metrics_source),
            "hospital_road_proxy_km": _number(row, "hospital_road_proxy_km", metrics_source, nullable=True),
            "fire_station_road_proxy_km": _number(row, "fire_station_road_proxy_km", metrics_source, nullable=True),
            "road_status": _required_text(row, "road_status", metrics_source),
            "building_data_source": _required_text(row, "building_data_source", metrics_source),
            "geometry_source": _required_text(row, "geometry_source", metrics_source),
            "afad_hazard_status": _required_text(row, "afad_hazard_status", metrics_source),
        }
    if set(metrics_by_id) != seen_ids:
        raise ValueError("OSM metrics CSV does not contain exactly the 54 GeoJSON IDs")

    scenario_source = "IBB scenario CSV"
    scenario_rows = _read_csv(SCENARIOS)
    scenarios = []
    seen_scenario_ids = set()
    district_sums = {
        district: {"very_heavy_buildings": 0, "heavy_buildings": 0, "night_deaths": 0, "rows": 0}
        for district in DISTRICT_ROWS
    }
    for row in scenario_rows:
        district = _required_text(row, "ilce", scenario_source)
        code = _required_text(row, "mahalle_kaynak_kodu", scenario_source)
        neighborhood_id = f"{district}:{code}"
        if district not in DISTRICT_ROWS or neighborhood_id not in by_id or neighborhood_id in seen_scenario_ids:
            raise ValueError(f"{scenario_source}: unknown or duplicate district/code {neighborhood_id!r}")
        if _integer(row, "nufus_2025_ayri_kaynak", scenario_source) != by_id[neighborhood_id]["population_2025"]:
            raise ValueError(f"{scenario_source}: population mismatch for {neighborhood_id}")

        scenario = {
            "neighborhood_id": neighborhood_id,
            "scenario_code": SCENARIO_CODE,
            "scenario_title": SCENARIO_TITLE,
            "scenario_year": SCENARIO_YEAR,
            "magnitude": SCENARIO_MAGNITUDE,
            "time_of_day": SCENARIO_TIME,
            "source_uavt_code": code,
            "source_neighborhood_name": _required_text(row, "mahalle_adi_ibb2019", scenario_source),
            "population_2025_at_source": _integer(row, "nufus_2025_ayri_kaynak", scenario_source),
        }
        for target, source in SCENARIO_FIELDS.items():
            scenario[target] = _integer(row, source, scenario_source)
        scenario["scenario_source_url"] = _required_text(row, "scenario_source_url", scenario_source)
        scenario["source_attribution"] = _required_text(row, "source_attribution", scenario_source)
        scenario["source_status"] = _required_text(row, "source_status", scenario_source)
        if scenario["heavy_and_very_heavy_total"] != (
            scenario["very_heavy_buildings"] + scenario["heavy_buildings"]
        ):
            raise ValueError(f"{scenario_source}: damage aggregate mismatch for {neighborhood_id}")
        scenarios.append(scenario)
        seen_scenario_ids.add(neighborhood_id)
        total = district_sums[district]
        total["rows"] += 1
        total["very_heavy_buildings"] += scenario["very_heavy_buildings"]
        total["heavy_buildings"] += scenario["heavy_buildings"]
        total["night_deaths"] += scenario["night_deaths"]

    if len(scenarios) != 54 or seen_scenario_ids != seen_ids:
        raise ValueError("IBB scenario CSV does not contain exactly the 54 GeoJSON IDs")
    expected_sums = {
        "Kadıköy": {"rows": 21, "very_heavy_buildings": 208, "heavy_buildings": 505, "night_deaths": 190},
        "Üsküdar": {"rows": 33, "very_heavy_buildings": 146, "heavy_buildings": 493, "night_deaths": 95},
    }
    if district_sums != expected_sums:
        raise ValueError(f"IBB scenario totals differ from the checked handoff: {district_sums}")

    return neighborhoods, list(metrics_by_id.values()), scenarios


def _apply_import(neighborhoods: list[dict], metrics: list[dict], scenarios: list[dict]) -> dict:
    from dotenv import dotenv_values
    import psycopg

    env = dotenv_values(ROOT / ".env")
    password = env.get("POSTGRES_PASSWORD")
    if not password or password == "change-this-local-password":
        raise ValueError("Set a private local POSTGRES_PASSWORD in .env before importing")
    connection = {
        "host": env.get("POSTGRES_HOST", "localhost"),
        "port": int(env.get("POSTGRES_PORT", "5432")),
        "dbname": env.get("POSTGRES_DB", "earthquake_risk"),
        "user": env.get("POSTGRES_USER", "tuba"),
        "password": password,
    }
    with psycopg.connect(**connection) as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO neighborhoods (
                    id, district, municipality_code, name, population_2025,
                    area_km2, population_per_km2, geometry_source,
                    population_source, geom
                ) VALUES (
                    %(id)s, %(district)s, %(municipality_code)s, %(name)s,
                    %(population_2025)s, %(area_km2)s, %(population_per_km2)s,
                    %(geometry_source)s, %(population_source)s,
                    ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(%(geometry)s), 4326))
                )
                ON CONFLICT (id) DO UPDATE SET
                    district = EXCLUDED.district,
                    municipality_code = EXCLUDED.municipality_code,
                    name = EXCLUDED.name,
                    population_2025 = EXCLUDED.population_2025,
                    area_km2 = EXCLUDED.area_km2,
                    population_per_km2 = EXCLUDED.population_per_km2,
                    geometry_source = EXCLUDED.geometry_source,
                    population_source = EXCLUDED.population_source,
                    geom = EXCLUDED.geom
                """,
                neighborhoods,
            )
            cur.executemany(
                """
                INSERT INTO neighborhood_metrics (
                    neighborhood_id, area_km2_geometry, people_per_km2_geometry,
                    osm_building_count_unique, osm_buildings_per_km2,
                    hospital_road_proxy_km, fire_station_road_proxy_km,
                    road_status, building_data_source, geometry_source,
                    afad_hazard_status
                ) VALUES (
                    %(neighborhood_id)s, %(area_km2_geometry)s,
                    %(people_per_km2_geometry)s, %(osm_building_count_unique)s,
                    %(osm_buildings_per_km2)s, %(hospital_road_proxy_km)s,
                    %(fire_station_road_proxy_km)s, %(road_status)s,
                    %(building_data_source)s, %(geometry_source)s,
                    %(afad_hazard_status)s
                )
                ON CONFLICT (neighborhood_id) DO UPDATE SET
                    area_km2_geometry = EXCLUDED.area_km2_geometry,
                    people_per_km2_geometry = EXCLUDED.people_per_km2_geometry,
                    osm_building_count_unique = EXCLUDED.osm_building_count_unique,
                    osm_buildings_per_km2 = EXCLUDED.osm_buildings_per_km2,
                    hospital_road_proxy_km = EXCLUDED.hospital_road_proxy_km,
                    fire_station_road_proxy_km = EXCLUDED.fire_station_road_proxy_km,
                    road_status = EXCLUDED.road_status,
                    building_data_source = EXCLUDED.building_data_source,
                    geometry_source = EXCLUDED.geometry_source,
                    afad_hazard_status = EXCLUDED.afad_hazard_status
                """,
                metrics,
            )
            cur.executemany(
                """
                INSERT INTO scenario_results (
                    neighborhood_id, scenario_code, scenario_title, scenario_year,
                    magnitude, time_of_day, source_uavt_code,
                    source_neighborhood_name, population_2025_at_source,
                    very_heavy_buildings, heavy_buildings, moderate_buildings,
                    light_buildings, heavy_and_very_heavy_total, night_deaths,
                    severe_injuries, hospital_treatment, light_injuries,
                    gas_pipeline_damage, water_pipeline_damage,
                    sewage_pipeline_damage, temporary_shelter,
                    scenario_source_url, source_attribution, source_status
                ) VALUES (
                    %(neighborhood_id)s, %(scenario_code)s, %(scenario_title)s,
                    %(scenario_year)s, %(magnitude)s, %(time_of_day)s,
                    %(source_uavt_code)s, %(source_neighborhood_name)s,
                    %(population_2025_at_source)s, %(very_heavy_buildings)s,
                    %(heavy_buildings)s, %(moderate_buildings)s,
                    %(light_buildings)s, %(heavy_and_very_heavy_total)s,
                    %(night_deaths)s, %(severe_injuries)s,
                    %(hospital_treatment)s, %(light_injuries)s,
                    %(gas_pipeline_damage)s, %(water_pipeline_damage)s,
                    %(sewage_pipeline_damage)s, %(temporary_shelter)s,
                    %(scenario_source_url)s, %(source_attribution)s,
                    %(source_status)s
                )
                ON CONFLICT (neighborhood_id, scenario_code) DO UPDATE SET
                    scenario_title = EXCLUDED.scenario_title,
                    scenario_year = EXCLUDED.scenario_year,
                    magnitude = EXCLUDED.magnitude,
                    time_of_day = EXCLUDED.time_of_day,
                    source_uavt_code = EXCLUDED.source_uavt_code,
                    source_neighborhood_name = EXCLUDED.source_neighborhood_name,
                    population_2025_at_source = EXCLUDED.population_2025_at_source,
                    very_heavy_buildings = EXCLUDED.very_heavy_buildings,
                    heavy_buildings = EXCLUDED.heavy_buildings,
                    moderate_buildings = EXCLUDED.moderate_buildings,
                    light_buildings = EXCLUDED.light_buildings,
                    heavy_and_very_heavy_total = EXCLUDED.heavy_and_very_heavy_total,
                    night_deaths = EXCLUDED.night_deaths,
                    severe_injuries = EXCLUDED.severe_injuries,
                    hospital_treatment = EXCLUDED.hospital_treatment,
                    light_injuries = EXCLUDED.light_injuries,
                    gas_pipeline_damage = EXCLUDED.gas_pipeline_damage,
                    water_pipeline_damage = EXCLUDED.water_pipeline_damage,
                    sewage_pipeline_damage = EXCLUDED.sewage_pipeline_damage,
                    temporary_shelter = EXCLUDED.temporary_shelter,
                    scenario_source_url = EXCLUDED.scenario_source_url,
                    source_attribution = EXCLUDED.source_attribution,
                    source_status = EXCLUDED.source_status
                """,
                scenarios,
            )
            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM neighborhoods),
                    (SELECT COUNT(*) FROM neighborhood_metrics),
                    (SELECT COUNT(*) FROM scenario_results),
                    (SELECT COALESCE(SUM(population_2025), 0) FROM neighborhoods)
                """
            )
            counts = cur.fetchone()
    return {
        "neighborhoods": counts[0],
        "metrics": counts[1],
        "scenario_rows": counts[2],
        "population_2025_sum": counts[3],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the validated datasets to the local PostgreSQL database (default is validation only)",
    )
    args = parser.parse_args()
    neighborhoods, metrics, scenarios = load_and_validate_inputs()
    if not args.apply:
        print(json.dumps({
            "mode": "dry-run",
            "neighborhoods_validated": len(neighborhoods),
            "metrics_validated": len(metrics),
            "scenario_rows_validated": len(scenarios),
            "population_2025_sum": sum(row["population_2025"] for row in neighborhoods),
            "next_step": "Run with --apply to import into PostgreSQL.",
        }, ensure_ascii=False, indent=2))
        return
    result = _apply_import(neighborhoods, metrics, scenarios)
    if result != {
        "neighborhoods": 54,
        "metrics": 54,
        "scenario_rows": 54,
        "population_2025_sum": 972867,
    }:
        raise RuntimeError(f"Database totals do not match the validated import: {result}")
    print(json.dumps({"mode": "imported", **result}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
