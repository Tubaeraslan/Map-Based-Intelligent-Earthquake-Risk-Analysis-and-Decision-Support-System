from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Literal, Optional

import psycopg
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from psycopg.rows import dict_row

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_CODE = "ibb_2019_mw7_5_night"
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Mahalle Deprem Öncelik Analizi API",
    description=(
        "Kadıköy ve Üsküdar mahalle sınırlarını, kaynaklı ölçümleri ve "
        "ayrı etiketlenmiş 2019 İBB senaryo verisini sunar."
    ),
    version="0.1.0",
)


class NeighborhoodMetrics(BaseModel):
    area_km2_geometry: float
    people_per_km2_geometry: float
    osm_building_count_unique: int
    osm_buildings_per_km2: float
    hospital_road_proxy_km: Optional[float]
    fire_station_road_proxy_km: Optional[float]
    road_status: str
    building_data_source: str
    geometry_source: str
    afad_hazard_status: str


class Scenario2019(BaseModel):
    code: str
    title: str
    year: int
    magnitude: float
    time_of_day: str
    source_uavt_code: str
    source_neighborhood_name: str
    population_2025_at_source: int
    very_heavy_buildings: int
    heavy_buildings: int
    moderate_buildings: int
    light_buildings: int
    heavy_and_very_heavy_total: int
    night_deaths: int
    severe_injuries: int
    hospital_treatment: int
    light_injuries: int
    gas_pipeline_damage: int
    water_pipeline_damage: int
    sewage_pipeline_damage: int
    temporary_shelter: int
    source_url: str
    source_attribution: str
    source_status: str
    disclaimer: str


class NeighborhoodProperties(BaseModel):
    id: str
    district: str
    municipality_code: str
    name: str
    population_2025: int
    area_km2: float
    population_per_km2: float
    geometry_source: str
    population_source: str
    metrics: Optional[NeighborhoodMetrics]
    scenario_2019: Optional[Scenario2019]


class GeoJSONFeature(BaseModel):
    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: NeighborhoodProperties


class FeatureCollectionMetadata(BaseModel):
    count: int
    district_filter: Optional[str]
    notes: list[str]


class GeoJSONFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[GeoJSONFeature]
    metadata: FeatureCollectionMetadata


NOTES = [
    "OSM building footprints may be incomplete and do not describe structural safety.",
    "Hospital and fire-station values are approximate OSM road-distance proxies, not response times.",
    "The 2019 İBB–KRDAE Mw 7.5 night scenario is a historical model estimate, not observed damage or an AFAD risk score.",
    "A null distance means unavailable in the source analysis; it is not zero.",
]


def _database_config() -> dict[str, Any]:
    env = dotenv_values(ROOT / ".env")
    password = env.get("POSTGRES_PASSWORD")
    if not password:
        raise RuntimeError("POSTGRES_PASSWORD is missing from the project-root .env file")
    return {
        "host": env.get("POSTGRES_HOST", "localhost"),
        "port": int(env.get("POSTGRES_PORT", "5432")),
        "dbname": env.get("POSTGRES_DB", "earthquake_risk"),
        "user": env.get("POSTGRES_USER", "tuba"),
        "password": password,
    }


def _read_features(
    district: Optional[str] = None,
    neighborhood_id: Optional[str] = None,
) -> list[GeoJSONFeature]:
    conditions = []
    params: dict[str, Any] = {"scenario_code": SCENARIO_CODE}
    if district is not None:
        conditions.append("n.district = %(district)s")
        params["district"] = district
    if neighborhood_id is not None:
        conditions.append("n.id = %(neighborhood_id)s")
        params["neighborhood_id"] = neighborhood_id

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    query = f"""
        SELECT
            n.id,
            n.district,
            n.municipality_code,
            n.name,
            n.population_2025,
            n.area_km2,
            n.population_per_km2,
            n.geometry_source,
            n.population_source,
            ST_AsGeoJSON(n.geom) AS geometry,
            m.neighborhood_id AS metrics_neighborhood_id,
            m.area_km2_geometry,
            m.people_per_km2_geometry,
            m.osm_building_count_unique,
            m.osm_buildings_per_km2,
            m.hospital_road_proxy_km,
            m.fire_station_road_proxy_km,
            m.road_status,
            m.building_data_source,
            m.geometry_source AS metrics_geometry_source,
            m.afad_hazard_status,
            s.neighborhood_id AS scenario_neighborhood_id,
            s.scenario_code,
            s.scenario_title,
            s.scenario_year,
            s.magnitude,
            s.time_of_day,
            s.source_uavt_code,
            s.source_neighborhood_name,
            s.population_2025_at_source,
            s.very_heavy_buildings,
            s.heavy_buildings,
            s.moderate_buildings,
            s.light_buildings,
            s.heavy_and_very_heavy_total,
            s.night_deaths,
            s.severe_injuries,
            s.hospital_treatment,
            s.light_injuries,
            s.gas_pipeline_damage,
            s.water_pipeline_damage,
            s.sewage_pipeline_damage,
            s.temporary_shelter,
            s.scenario_source_url,
            s.source_attribution,
            s.source_status
        FROM neighborhoods AS n
        LEFT JOIN neighborhood_metrics AS m
            ON m.neighborhood_id = n.id
        LEFT JOIN scenario_results AS s
            ON s.neighborhood_id = n.id
            AND s.scenario_code = %(scenario_code)s
        {where_clause}
        ORDER BY n.district, n.name
    """

    try:
        with psycopg.connect(**_database_config()) as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, params)
                rows = cursor.fetchall()
    except (psycopg.Error, RuntimeError, ValueError) as exc:
        logger.exception("Database query for neighbourhood data failed")
        raise HTTPException(
            status_code=503,
            detail="Neighbourhood database is unavailable or not configured",
        ) from exc

    features = []
    for row in rows:
        metrics = None
        if row["metrics_neighborhood_id"] is not None:
            metrics = NeighborhoodMetrics(
                area_km2_geometry=row["area_km2_geometry"],
                people_per_km2_geometry=row["people_per_km2_geometry"],
                osm_building_count_unique=row["osm_building_count_unique"],
                osm_buildings_per_km2=row["osm_buildings_per_km2"],
                hospital_road_proxy_km=row["hospital_road_proxy_km"],
                fire_station_road_proxy_km=row["fire_station_road_proxy_km"],
                road_status=row["road_status"],
                building_data_source=row["building_data_source"],
                geometry_source=row["metrics_geometry_source"],
                afad_hazard_status=row["afad_hazard_status"],
            )

        scenario = None
        if row["scenario_neighborhood_id"] is not None:
            scenario = Scenario2019(
                code=row["scenario_code"],
                title=row["scenario_title"],
                year=row["scenario_year"],
                magnitude=float(row["magnitude"]),
                time_of_day=row["time_of_day"],
                source_uavt_code=row["source_uavt_code"],
                source_neighborhood_name=row["source_neighborhood_name"],
                population_2025_at_source=row["population_2025_at_source"],
                very_heavy_buildings=row["very_heavy_buildings"],
                heavy_buildings=row["heavy_buildings"],
                moderate_buildings=row["moderate_buildings"],
                light_buildings=row["light_buildings"],
                heavy_and_very_heavy_total=row["heavy_and_very_heavy_total"],
                night_deaths=row["night_deaths"],
                severe_injuries=row["severe_injuries"],
                hospital_treatment=row["hospital_treatment"],
                light_injuries=row["light_injuries"],
                gas_pipeline_damage=row["gas_pipeline_damage"],
                water_pipeline_damage=row["water_pipeline_damage"],
                sewage_pipeline_damage=row["sewage_pipeline_damage"],
                temporary_shelter=row["temporary_shelter"],
                source_url=row["scenario_source_url"],
                source_attribution=row["source_attribution"],
                source_status=row["source_status"],
                disclaimer=NOTES[2],
            )

        features.append(
            GeoJSONFeature(
                type="Feature",
                geometry=json.loads(row["geometry"]),
                properties=NeighborhoodProperties(
                    id=row["id"],
                    district=row["district"],
                    municipality_code=row["municipality_code"],
                    name=row["name"],
                    population_2025=row["population_2025"],
                    area_km2=row["area_km2"],
                    population_per_km2=row["population_per_km2"],
                    geometry_source=row["geometry_source"],
                    population_source=row["population_source"],
                    metrics=metrics,
                    scenario_2019=scenario,
                ),
            )
        )
    return features


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with psycopg.connect(**_database_config()) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
    except (psycopg.Error, RuntimeError, ValueError) as exc:
        logger.exception("Health check could not reach the database")
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "database": "ok"}


@app.get("/api/v1/neighborhoods", response_model=GeoJSONFeatureCollection)
def list_neighborhoods(
    district: Optional[Literal["Kadıköy", "Üsküdar"]] = Query(default=None),
) -> GeoJSONFeatureCollection:
    features = _read_features(district=district)
    return GeoJSONFeatureCollection(
        type="FeatureCollection",
        features=features,
        metadata=FeatureCollectionMetadata(
            count=len(features),
            district_filter=district,
            notes=NOTES,
        ),
    )


@app.get(
    "/api/v1/neighborhoods/{neighborhood_id}",
    response_model=GeoJSONFeature,
)
def get_neighborhood(neighborhood_id: str) -> GeoJSONFeature:
    features = _read_features(neighborhood_id=neighborhood_id)
    if not features:
        raise HTTPException(status_code=404, detail="Neighborhood not found")
    return features[0]
