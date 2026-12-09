import sys
from pathlib import Path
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


def test_detail_returns_404_for_unknown_neighborhood():
    with patch("app.main._read_features", return_value=[]):
        response = client.get("/api/v1/neighborhoods/Üsküdar%3A999")

    assert response.status_code == 404


def test_list_rejects_unknown_district():
    response = client.get("/api/v1/neighborhoods?district=Istanbul")

    assert response.status_code == 422
