from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, Optional
from urllib.error import URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

import psycopg
from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from psycopg.rows import dict_row

from .priority_index import calculate_priority_index

ROOT = Path(__file__).resolve().parents[2]
SCENARIO_CODE = "ibb_2019_mw7_5_night"
AFAD_INFO_URL = "https://tdth.afad.gov.tr/api/info"
AFAD_TDTH_URL = "https://tdth.afad.gov.tr/"
AFAD_POINT_DISCLAIMER = (
    "Bu değer yalnızca mahalle içindeki tek temsil noktasına aittir; "
    "mahalle ortalaması, resmi mahalle skoru veya tüm mahalleyi temsil eden "
    "bir sonuç değildir."
)
DEFAULT_CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)
logger = logging.getLogger(__name__)


def _cors_origins() -> list[str]:
    configured = dotenv_values(ROOT / ".env").get("CORS_ORIGINS")
    if configured is None:
        return list(DEFAULT_CORS_ORIGINS)
    if not isinstance(configured, str):
        raise RuntimeError("CORS_ORIGINS must be a comma-separated origin list")

    origins = []
    for value in configured.split(","):
        origin = value.strip().rstrip("/")
        if not origin:
            continue
        try:
            parsed = urlsplit(origin)
            valid_port = parsed.port
        except ValueError as exc:
            raise RuntimeError(f"Invalid CORS origin: {origin!r}") from exc
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path
            or parsed.query
            or parsed.fragment
            or "*" in parsed.netloc
            or (valid_port is not None and not 1 <= valid_port <= 65535)
        ):
            raise RuntimeError(f"Invalid CORS origin: {origin!r}")
        origins.append(origin)

    if not origins:
        raise RuntimeError("CORS_ORIGINS must contain at least one valid origin")
    return list(dict.fromkeys(origins))


app = FastAPI(
    title="Mahalle Deprem Öncelik Analizi API",
    description=(
        "Kadıköy ve Üsküdar mahalle sınırlarını, kaynaklı ölçümleri ve "
        "ayrı etiketlenmiş 2019 İBB senaryo verisini sunar. Deneysel göreceli "
        "öncelik endeksi resmî veya doğrulanmış deprem risk skoru değildir."
    ),
    version="0.1.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept", "Content-Type"],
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


class AfadPointSample(BaseModel):
    neighborhood_id: str
    neighborhood_name: str
    district: str
    latitude: float
    longitude: float
    parameter: str
    value: float
    unit: str
    afad_address_district: Optional[str]
    afad_address_neighborhood: Optional[str]
    queried_at: datetime
    source_url: str
    disclaimer: str


class PriorityIndexWeights(BaseModel):
    scenario_impact: float
    exposure: float
    access_gap: float


class PriorityIndexProfile(BaseModel):
    key: str
    label: str
    weights: PriorityIndexWeights
    rationale: str


class PriorityIndexComponents(BaseModel):
    scenario_impact: Optional[float]
    exposure: Optional[float]
    access_gap: Optional[float]


class PriorityIndexResult(BaseModel):
    neighborhood_id: str
    district: str
    name: str
    components: PriorityIndexComponents
    score_by_profile: dict[str, Optional[float]]
    rank_by_profile: dict[str, Optional[int]]
    rank_min: Optional[int]
    rank_max: Optional[int]
    missing_inputs: list[str]


class PriorityIndexResponse(BaseModel):
    total_count: int
    scored_count: int
    unscored_count: int
    normalization_note: str
    data_vintage_note: str
    disclaimer: str
    profiles: list[PriorityIndexProfile]
    results: list[PriorityIndexResult]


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


class OSMGeoJSONFeature(BaseModel):
    type: Literal["Feature"]
    geometry: dict[str, Any]
    properties: dict[str, Any]


class OSMFeatureCollectionMetadata(BaseModel):
    count: int
    bbox: list[float]
    limit: int
    truncated: bool
    notes: list[str]


class OSMGeoJSONFeatureCollection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[OSMGeoJSONFeature]
    metadata: OSMFeatureCollectionMetadata


NOTES = [
    "OSM building footprints may be incomplete and do not describe structural safety.",
    "Hospital and fire-station values are approximate OSM road-distance proxies, not response times.",
    "The 2019 İBB–KRDAE Mw 7.5 night scenario is a historical model estimate, not observed damage or an AFAD risk score.",
    "A null distance means unavailable in the source analysis; it is not zero.",
]

OSM_NOTES = [
    "© OpenStreetMap contributors; ODbL 1.0.",
    "OSM completeness may vary; building footprints do not describe structural safety.",
    "Road edges are a directed road-network dataset, not traffic, closure, or response-time data.",
    "The bbox selects intersecting features; returned geometries are not clipped to it.",
]

OSM_LAYER_QUERIES = {
    "buildings": """
        WITH bounds AS (
            SELECT ST_MakeEnvelope(%s, %s, %s, %s, 4326) AS geom
        )
        SELECT
            b.source_batch_id,
            b.osm_element,
            b.osm_id,
            b.attributes,
            ST_AsGeoJSON(b.geom) AS geometry
        FROM osm_buildings AS b
        CROSS JOIN bounds
        WHERE b.geom && bounds.geom
            AND ST_Intersects(b.geom, bounds.geom)
        ORDER BY b.source_batch_id, b.osm_element, b.osm_id
        LIMIT %s
    """,
    "facilities": """
        WITH bounds AS (
            SELECT ST_MakeEnvelope(%s, %s, %s, %s, 4326) AS geom
        )
        SELECT
            f.source_batch_id,
            f.facility_type,
            f.osm_element,
            f.osm_id,
            f.attributes,
            ST_AsGeoJSON(f.geom) AS geometry
        FROM osm_facilities AS f
        CROSS JOIN bounds
        WHERE f.facility_type = %s
            AND f.geom && bounds.geom
            AND ST_Intersects(f.geom, bounds.geom)
        ORDER BY f.source_batch_id, f.osm_element, f.osm_id
        LIMIT %s
    """,
    "roads": """
        WITH bounds AS (
            SELECT ST_MakeEnvelope(%s, %s, %s, %s, 4326) AS geom
        )
        SELECT
            e.source_batch_id,
            e.u,
            e.v,
            e.edge_key AS key,
            e.oneway,
            e.length_m,
            e.attributes,
            ST_AsGeoJSON(e.geom) AS geometry
        FROM osm_road_edges AS e
        CROSS JOIN bounds
        WHERE e.geom && bounds.geom
            AND ST_Intersects(e.geom, bounds.geom)
        ORDER BY e.source_batch_id, e.u, e.v, e.edge_key
        LIMIT %s
    """,
}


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


def _read_neighborhood_point(neighborhood_id: str) -> dict[str, Any]:
    query = """
        SELECT
            id,
            district,
            name,
            ST_X(ST_PointOnSurface(geom)) AS longitude,
            ST_Y(ST_PointOnSurface(geom)) AS latitude
        FROM neighborhoods
        WHERE id = %s
    """
    try:
        with psycopg.connect(**_database_config()) as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(query, (neighborhood_id,))
                row = cursor.fetchone()
    except (psycopg.Error, RuntimeError, ValueError) as exc:
        logger.exception("Database query for AFAD point lookup failed")
        raise HTTPException(
            status_code=503,
            detail="Neighbourhood database is unavailable or not configured",
        ) from exc

    if row is None:
        raise HTTPException(status_code=404, detail="Neighborhood not found")
    if row["longitude"] is None or row["latitude"] is None:
        logger.error("Neighbourhood %s has no usable representative point", neighborhood_id)
        raise HTTPException(
            status_code=503,
            detail="Neighbourhood has no usable representative point",
        )
    return row


def _fetch_afad_point_info(longitude: float, latitude: float) -> Any:
    query = urlencode(
        {
            "lon": longitude,
            "lat": latitude,
            "layers": "PGA_475",
            "includeDetails": "false",
        }
    )
    request = Request(f"{AFAD_INFO_URL}?{query}", headers={"Accept": "application/json"})
    with urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def _parse_afad_pga(payload: Any) -> tuple[float, str, Optional[str], Optional[str]]:
    items = payload.get("items") if isinstance(payload, dict) else None
    item = next(
        (
            candidate
            for candidate in items
            if isinstance(candidate, dict) and candidate.get("layer") == "PGA_475"
        ),
        None,
    ) if isinstance(items, list) else None

    value = item.get("value") if item is not None else None
    unit = item.get("unit") if item is not None else None
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not isinstance(unit, str)
        or not unit
    ):
        logger.error("AFAD TDTH returned no valid PGA_475 value")
        raise HTTPException(
            status_code=502,
            detail="AFAD TDTH did not return a valid PGA_475 point value",
        )

    address = payload.get("address")
    address = address if isinstance(address, dict) else {}
    afad_district = address.get("ilce")
    afad_neighborhood = address.get("mahalle")
    return (
        float(value),
        unit,
        afad_district if isinstance(afad_district, str) else None,
        afad_neighborhood if isinstance(afad_neighborhood, str) else None,
    )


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


def _parse_bbox(bbox: str) -> tuple[float, float, float, float]:
    try:
        coordinates = [float(value.strip()) for value in bbox.split(",")]
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail="bbox must contain four comma-separated numbers: west,south,east,north",
        ) from exc

    if len(coordinates) != 4 or not all(math.isfinite(value) for value in coordinates):
        raise HTTPException(
            status_code=422,
            detail="bbox must contain four finite numbers: west,south,east,north",
        )

    west, south, east, north = coordinates
    if (
        not -180 <= west <= 180
        or not -180 <= east <= 180
        or not -90 <= south <= 90
        or not -90 <= north <= 90
        or west >= east
        or south >= north
    ):
        raise HTTPException(
            status_code=422,
            detail="bbox coordinates must be valid EPSG:4326 bounds with west < east and south < north",
        )
    return west, south, east, north


def _read_osm_layer(
    layer: Literal["buildings", "facilities", "roads"],
    bbox: tuple[float, float, float, float],
    limit: int,
    facility_type: Optional[Literal["hospital", "fire_station"]] = None,
) -> tuple[list[OSMGeoJSONFeature], bool]:
    if layer == "facilities":
        if facility_type is None:
            raise ValueError("facility_type is required for the facilities layer")
        params = (*bbox, facility_type, limit + 1)
    else:
        params = (*bbox, limit + 1)

    try:
        with psycopg.connect(**_database_config()) as connection:
            with connection.cursor(row_factory=dict_row) as cursor:
                cursor.execute(OSM_LAYER_QUERIES[layer], params)
                rows = cursor.fetchall()
    except (psycopg.Error, RuntimeError, ValueError) as exc:
        logger.exception("Database query for OSM %s layer failed", layer)
        raise HTTPException(
            status_code=503,
            detail="OSM layer database is unavailable or not configured",
        ) from exc

    truncated = len(rows) > limit
    features = []
    for row in rows[:limit]:
        properties = {
            "source_batch_id": row["source_batch_id"],
            "attributes": row["attributes"],
        }
        if layer == "buildings":
            properties.update(
                osm_element=row["osm_element"],
                osm_id=row["osm_id"],
            )
        elif layer == "facilities":
            properties.update(
                facility_type=row["facility_type"],
                osm_element=row["osm_element"],
                osm_id=row["osm_id"],
            )
        else:
            properties.update(
                u=row["u"],
                v=row["v"],
                key=row["key"],
                oneway=row["oneway"],
                length_m=row["length_m"],
            )

        features.append(
            OSMGeoJSONFeature(
                type="Feature",
                geometry=json.loads(row["geometry"]),
                properties=properties,
            )
        )
    return features, truncated


def _osm_feature_collection(
    layer: Literal["buildings", "facilities", "roads"],
    bbox_value: str,
    limit: int,
    facility_type: Optional[Literal["hospital", "fire_station"]] = None,
) -> OSMGeoJSONFeatureCollection:
    bbox = _parse_bbox(bbox_value)
    features, truncated = _read_osm_layer(layer, bbox, limit, facility_type)
    return OSMGeoJSONFeatureCollection(
        type="FeatureCollection",
        features=features,
        metadata=OSMFeatureCollectionMetadata(
            count=len(features),
            bbox=list(bbox),
            limit=limit,
            truncated=truncated,
            notes=OSM_NOTES,
        ),
    )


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


@app.get("/api/v1/priority-index", response_model=PriorityIndexResponse)
def get_priority_index() -> PriorityIndexResponse:
    features = _read_features()
    observations = []
    for feature in features:
        properties = feature.properties
        metrics = properties.metrics
        scenario = properties.scenario_2019
        observations.append(
            {
                "neighborhood_id": properties.id,
                "district": properties.district,
                "name": properties.name,
                "scenario_impact": (
                    scenario.heavy_and_very_heavy_total if scenario is not None else None
                ),
                "population_density": (
                    metrics.people_per_km2_geometry if metrics is not None else None
                ),
                "building_density": (
                    metrics.osm_buildings_per_km2 if metrics is not None else None
                ),
                "hospital_distance": (
                    metrics.hospital_road_proxy_km if metrics is not None else None
                ),
                "fire_station_distance": (
                    metrics.fire_station_road_proxy_km if metrics is not None else None
                ),
            }
        )

    try:
        result = calculate_priority_index(observations)
    except ValueError as exc:
        logger.exception("Priority index source data could not be calculated")
        raise HTTPException(
            status_code=503,
            detail="Priority index source data is invalid",
        ) from exc
    return PriorityIndexResponse(**result)


@app.get(
    "/api/v1/layers/buildings",
    response_model=OSMGeoJSONFeatureCollection,
)
def list_osm_buildings(
    bbox: str = Query(
        ...,
        description="EPSG:4326 bounds in west,south,east,north order",
    ),
    limit: int = Query(default=1000, ge=1, le=5000),
) -> OSMGeoJSONFeatureCollection:
    return _osm_feature_collection("buildings", bbox, limit)


@app.get(
    "/api/v1/layers/facilities",
    response_model=OSMGeoJSONFeatureCollection,
)
def list_osm_facilities(
    bbox: str = Query(
        ...,
        description="EPSG:4326 bounds in west,south,east,north order",
    ),
    facility_type: Literal["hospital", "fire_station"] = Query(...),
    limit: int = Query(default=1000, ge=1, le=5000),
) -> OSMGeoJSONFeatureCollection:
    return _osm_feature_collection("facilities", bbox, limit, facility_type)


@app.get(
    "/api/v1/layers/roads",
    response_model=OSMGeoJSONFeatureCollection,
)
def list_osm_roads(
    bbox: str = Query(
        ...,
        description="EPSG:4326 bounds in west,south,east,north order",
    ),
    limit: int = Query(default=1000, ge=1, le=5000),
) -> OSMGeoJSONFeatureCollection:
    return _osm_feature_collection("roads", bbox, limit)


@app.get(
    "/api/v1/neighborhoods/{neighborhood_id}",
    response_model=GeoJSONFeature,
)
def get_neighborhood(neighborhood_id: str) -> GeoJSONFeature:
    features = _read_features(neighborhood_id=neighborhood_id)
    if not features:
        raise HTTPException(status_code=404, detail="Neighborhood not found")
    return features[0]


@app.get(
    "/api/v1/neighborhoods/{neighborhood_id}/afad-point",
    response_model=AfadPointSample,
)
def get_neighborhood_afad_point(neighborhood_id: str) -> AfadPointSample:
    point = _read_neighborhood_point(neighborhood_id)
    try:
        payload = _fetch_afad_point_info(point["longitude"], point["latitude"])
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        logger.exception("AFAD TDTH point lookup failed for %s", neighborhood_id)
        raise HTTPException(
            status_code=502,
            detail="AFAD TDTH point service is unavailable or returned invalid data",
        ) from exc

    value, unit, afad_district, afad_neighborhood = _parse_afad_pga(payload)
    return AfadPointSample(
        neighborhood_id=point["id"],
        neighborhood_name=point["name"],
        district=point["district"],
        latitude=float(point["latitude"]),
        longitude=float(point["longitude"]),
        parameter="PGA_475",
        value=value,
        unit=unit,
        afad_address_district=afad_district,
        afad_address_neighborhood=afad_neighborhood,
        queried_at=datetime.now(timezone.utc),
        source_url=AFAD_TDTH_URL,
        disclaimer=AFAD_POINT_DISCLAIMER,
    )
