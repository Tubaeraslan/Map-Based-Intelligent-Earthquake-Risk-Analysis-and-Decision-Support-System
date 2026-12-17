import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.priority_index import PROFILES, calculate_priority_index


def observation(
    neighborhood_id,
    scenario_impact,
    population_density,
    building_density,
    hospital_distance,
    fire_station_distance,
):
    return {
        "neighborhood_id": neighborhood_id,
        "district": "Test",
        "name": neighborhood_id,
        "scenario_impact": scenario_impact,
        "population_density": population_density,
        "building_density": building_density,
        "hospital_distance": hospital_distance,
        "fire_station_distance": fire_station_distance,
    }


def test_index_returns_comparable_scores_and_weight_sensitivity_ranks():
    rows = [
        observation("impact", 100, 0, 0, 0, 0),
        observation("exposure", 0, 100, 100, 0, 0),
        observation("access", 0, 0, 0, 100, 100),
        observation("balanced", 50, 50, 50, 50, 50),
    ]

    result = calculate_priority_index(rows)
    by_id = {row["neighborhood_id"]: row for row in result["results"]}

    assert result["total_count"] == 4
    assert result["scored_count"] == 4
    assert result["unscored_count"] == 0
    assert len(result["profiles"]) == 4
    assert by_id["impact"]["score_by_profile"]["balanced"] == 33.33
    assert by_id["impact"]["rank_by_profile"]["balanced"] == 2
    assert by_id["impact"]["rank_by_profile"]["scenario_emphasis"] == 1
    assert by_id["impact"]["rank_min"] < by_id["impact"]["rank_max"]
    assert all(
        0 <= score <= 100
        for row in result["results"]
        for score in row["score_by_profile"].values()
        if score is not None
    )
    assert all(
        sum(profile["weights"].values()) == pytest.approx(1)
        for profile in PROFILES
    )


def test_missing_access_data_is_not_imputed_or_ranked():
    rows = [
        observation("complete-a", 1, 100, 20, 1, 2),
        observation("complete-b", 2, 200, 30, 2, 3),
        observation("missing", 3, 300, 40, None, None),
    ]

    result = calculate_priority_index(rows)
    missing = next(row for row in result["results"] if row["neighborhood_id"] == "missing")

    assert result["scored_count"] == 2
    assert result["unscored_count"] == 1
    assert missing["score_by_profile"]["balanced"] is None
    assert missing["rank_by_profile"]["balanced"] is None
    assert missing["missing_inputs"] == ["access_gap"]


@pytest.mark.parametrize(
    "rows",
    [
        [
            observation("duplicate", 1, 1, 1, 1, 1),
            observation("duplicate", 2, 2, 2, 2, 2),
        ],
        [observation("negative", 1, 1, -1, 1, 1)],
        [observation("infinite", 1, 1, 1, float("inf"), 1)],
    ],
)
def test_invalid_source_rows_fail_explicitly(rows):
    with pytest.raises(ValueError):
        calculate_priority_index(rows)
