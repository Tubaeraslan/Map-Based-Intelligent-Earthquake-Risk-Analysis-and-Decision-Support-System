import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import app

client = TestClient(app)


def feature(neighborhood_id="Üsküdar:123"):
    return {
        "type": "Feature",
        "geometry": {
            "type": "MultiPolygon",
            "coordinates": [],
        },
        "properties": {
            "id": neighborhood_id,
            "district": "Üsküdar",
            "municipality_code": "123",
            "name": "Test Mahallesi",
            "population_2025": 1000,
            "area_km2": 1.0,
            "population_per_km2": 1000.0,
            "geometry_source": "test fixture",
            "population_source": "test fixture",
            "metrics": None,
            "scenario_2019": None,
        },
    }


def test_list_returns_geojson_and_disclaimers():
    with patch("app.main._read_features", return_value=[feature()]) as read:
        response = client.get("/api/v1/neighborhoods?district=%C3%9Csk%C3%BCdar")

    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "FeatureCollection"
    assert body["metadata"]["count"] == 1
    assert any("not response times" in note for note in body["metadata"]["notes"])
    read.assert_called_once_with(district="Üsküdar")


def test_priority_index_endpoint_returns_method_and_weight_profiles():
    rows = [
        SimpleNamespace(
            properties=SimpleNamespace(
                id="Kadıköy:1",
                district="Kadıköy",
                name="Complete",
                metrics=SimpleNamespace(
                    people_per_km2_geometry=1000,
                    osm_buildings_per_km2=20,
                    hospital_road_proxy_km=1,
                    fire_station_road_proxy_km=2,
                ),
                scenario_2019=SimpleNamespace(heavy_and_very_heavy_total=10),
            )
        ),
        SimpleNamespace(
            properties=SimpleNamespace(
                id="Üsküdar:2",
                district="Üsküdar",
                name="Missing access",
                metrics=SimpleNamespace(
                    people_per_km2_geometry=2000,
                    osm_buildings_per_km2=30,
                    hospital_road_proxy_km=None,
                    fire_station_road_proxy_km=None,
                ),
                scenario_2019=SimpleNamespace(heavy_and_very_heavy_total=20),
            )
        ),
    ]
    with patch("app.main._read_features", return_value=rows) as read:
        response = client.get("/api/v1/priority-index")

    assert response.status_code == 200
    body = response.json()
    assert body["total_count"] == 2
    assert body["scored_count"] == 1
    assert body["unscored_count"] == 1
    assert len(body["profiles"]) == 4
    assert "resmî AFAD" in body["disclaimer"]
    read.assert_called_once_with()
    unscored = next(row for row in body["results"] if row["name"] == "Missing access")
    assert unscored["score_by_profile"]["balanced"] is None
    assert unscored["missing_inputs"] == ["access_gap"]


def test_detail_returns_404_for_unknown_neighborhood():
    with patch("app.main._read_features", return_value=[]):
        response = client.get("/api/v1/neighborhoods/Üsküdar%3A999")

    assert response.status_code == 404


def test_afad_point_endpoint_returns_a_labeled_representative_point_sample():
    point = {
        "id": "Üsküdar:123",
        "district": "Üsküdar",
        "name": "Test Mahallesi",
        "longitude": 29.0,
        "latitude": 41.0,
    }
    afad_response = {
        "items": [{"layer": "PGA_475", "value": 0.388, "unit": "g"}],
        "address": {"ilce": "Üsküdar", "mahalle": "Test Mahallesi"},
    }
    with patch("app.main._read_neighborhood_point", return_value=point):
        with patch("app.main._fetch_afad_point_info", return_value=afad_response) as fetch:
            response = client.get("/api/v1/neighborhoods/Üsküdar%3A123/afad-point")

    assert response.status_code == 200
    body = response.json()
    assert body["parameter"] == "PGA_475"
    assert body["value"] == 0.388
    assert body["unit"] == "g"
    assert body["latitude"] == 41.0
    assert body["longitude"] == 29.0
    assert body["afad_address_neighborhood"] == "Test Mahallesi"
    assert "tek temsil noktasına" in body["disclaimer"]
    fetch.assert_called_once_with(29.0, 41.0)


def test_afad_point_endpoint_reports_upstream_failure():
    point = {
        "id": "Üsküdar:123",
        "district": "Üsküdar",
        "name": "Test Mahallesi",
        "longitude": 29.0,
        "latitude": 41.0,
    }
    with patch("app.main._read_neighborhood_point", return_value=point):
        with patch(
            "app.main._fetch_afad_point_info",
            side_effect=OSError("service down"),
        ):
            response = client.get("/api/v1/neighborhoods/Üsküdar%3A123/afad-point")

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "AFAD TDTH point service is unavailable or returned invalid data"
    )


def test_list_rejects_unknown_district():
    response = client.get("/api/v1/neighborhoods?district=Istanbul")

    assert response.status_code == 422


def osm_feature():
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [29.05, 41.02]},
        "properties": {
            "source_batch_id": "osm_uskudar_2026_12_09",
            "facility_type": "hospital",
            "osm_element": "node",
            "osm_id": 123,
            "attributes": {"amenity": "hospital", "name": "Test Hospital"},
        },
    }


def test_osm_layer_returns_geojson_and_truncation_metadata():
    with patch(
        "app.main._read_osm_layer",
        return_value=([osm_feature()], True),
    ) as read:
        response = client.get(
            "/api/v1/layers/facilities"
            "?bbox=29.0,40.9,29.1,41.1&facility_type=hospital&limit=1"
        )

    assert response.status_code == 200
    body = response.json()
    assert body["type"] == "FeatureCollection"
    assert body["features"][0]["properties"]["attributes"]["amenity"] == "hospital"
    assert body["metadata"]["count"] == 1
    assert body["metadata"]["bbox"] == [29.0, 40.9, 29.1, 41.1]
    assert body["metadata"]["limit"] == 1
    assert body["metadata"]["truncated"] is True
    assert any("ODbL" in note for note in body["metadata"]["notes"])
    read.assert_called_once_with(
        "facilities",
        (29.0, 40.9, 29.1, 41.1),
        1,
        "hospital",
    )


def test_osm_layer_rejects_invalid_bbox_before_database_query():
    with patch("app.main._read_osm_layer") as read:
        response = client.get("/api/v1/layers/buildings?bbox=29,41,28,42")

    assert response.status_code == 422
    read.assert_not_called()


def test_osm_layer_enforces_hard_limit():
    with patch("app.main._read_osm_layer") as read:
        response = client.get(
            "/api/v1/layers/roads?bbox=29,40,30,42&limit=5001"
        )

    assert response.status_code == 422
    read.assert_not_called()


def test_osm_facilities_rejects_unknown_type():
    response = client.get(
        "/api/v1/layers/facilities"
        "?bbox=29,40,30,42&facility_type=clinic"
    )

    assert response.status_code == 422


def test_cors_preflight_allows_local_frontend_origin():
    response = client.options(
        "/api/v1/layers/buildings",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "GET" in response.headers["access-control-allow-methods"]
    assert response.headers.get("access-control-allow-credentials") != "true"


def test_cors_preflight_rejects_unconfigured_origin():
    response = client.options(
        "/api/v1/layers/buildings",
        headers={
            "Origin": "https://unapproved.example",
            "Access-Control-Request-Method": "GET",
        },
    )

    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers
