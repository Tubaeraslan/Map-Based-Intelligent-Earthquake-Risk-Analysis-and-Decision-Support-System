import sys
from pathlib import Path
import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare_official_boundaries import prepare
from validate_afad_tdth import validate
from building_density import calculate_density


def test_afad_rejects_missing_and_duplicate_values():
    with pytest.raises(ValueError):
        validate(pd.DataFrame({"mahalle_adi": ["A"], "pga_g": [None]}))
    with pytest.raises(ValueError):
        validate(pd.DataFrame({"mahalle_adi": ["A", "A"], "pga_g": [0.2, 0.4]}))


def test_afad_keeps_provided_numeric_values():
    result = validate(pd.DataFrame({"mahalle_adi": ["A"], "pga_g": [0.35]}))
    assert result.iloc[0]["pga_g"] == 0.35


def test_density_uses_metric_area():
    neighbourhoods = gpd.GeoDataFrame(
        {"name": ["A", "B"]},
        geometry=[
            Polygon([(0, 0), (1000, 0), (1000, 1000), (0, 1000)]),
            Polygon([(1000, 0), (2000, 0), (2000, 1000), (1000, 1000)]),
        ],
        crs="EPSG:32635",
    )
    buildings = gpd.GeoDataFrame(
        geometry=[
            Polygon([(100, 100), (110, 100), (110, 110), (100, 110)]),
            Polygon([(1200, 100), (1210, 100), (1210, 110), (1200, 110)]),
        ],
        crs="EPSG:32635",
    )
    result = calculate_density(neighbourhoods, buildings)
    assert result["building_count_osm"].tolist() == [1, 1]
    assert result["buildings_per_km2_osm"].tolist() == pytest.approx([1, 1])


def test_preparation_requires_original_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        prepare(tmp_path / "missing.geojson", tmp_path / "out.geojson",
                "name", "Kadıköy", "https://acikveri.kadikoy.bel.tr/")
