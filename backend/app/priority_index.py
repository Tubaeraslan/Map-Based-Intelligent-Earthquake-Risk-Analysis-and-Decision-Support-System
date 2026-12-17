"""Exploratory relative area-priority index and weight-sensitivity profiles."""
from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any


PROFILES = (
    {
        "key": "balanced",
        "label": "Dengeli başlangıç",
        "weights": {
            "scenario_impact": 1 / 3,
            "exposure": 1 / 3,
            "access_gap": 1 / 3,
        },
        "rationale": (
            "Yerel olarak doğrulanmış uzman ağırlıkları bulunmadığı için üç boyuta "
            "eşit ağırlık veren, kalibre edilmemiş başlangıç varsayımı."
        ),
    },
    {
        "key": "scenario_emphasis",
        "label": "2019 senaryo etkisi ağırlıklı",
        "weights": {
            "scenario_impact": 0.50,
            "exposure": 0.25,
            "access_gap": 0.25,
        },
        "rationale": "2019 model senaryosu boyutunun ağırlığını artırır; alternatif varsayımdır.",
    },
    {
        "key": "exposure_emphasis",
        "label": "Maruziyet ağırlıklı",
        "weights": {
            "scenario_impact": 0.25,
            "exposure": 0.50,
            "access_gap": 0.25,
        },
        "rationale": "Nüfus ve OSM bina yoğunluğu boyutlarının ağırlığını artırır.",
    },
    {
        "key": "access_emphasis",
        "label": "Erişim açığı ağırlıklı",
        "weights": {
            "scenario_impact": 0.25,
            "exposure": 0.25,
            "access_gap": 0.50,
        },
        "rationale": "Hastane ve itfaiye yol mesafesi proxy boyutunun ağırlığını artırır.",
    },
)

NORMALIZATION_NOTE = (
    "Göstergeler 0–1 aralığında min-max normalize edilir. Maruziyet, normalize "
    "nüfus ve OSM bina yoğunluklarının; erişim açığı, normalize hastane ve itfaiye "
    "yol mesafelerinin ortalamasıdır. Sıralama yalnızca tüm boyutları olan "
    "mahalleler arasında yapılır; eksikler doldurulmaz. Normalizasyon referansı "
    "Kadıköy ve Üsküdar'ın tamamıdır; ilçe filtresi puanları ve sıraları değiştirmez."
)
DATA_VINTAGE_NOTE = (
    "Senaryo etkisi 2019 İBB–KRDAE gece modelinden; nüfus yoğunluğu 2025 verisinden; "
    "bina ve erişim göstergeleri 2026 OSM verisinden gelir. Farklı veri yılları "
    "birlikte kullanıldığından bu sonuç güncel deprem tahmini değildir."
)
DISCLAIMER = (
    "Bu, keşif amaçlı göreceli alan öncelik endeksidir; resmî AFAD tehlike/risk "
    "skoru, bina güvenliği veya hasar olasılığı değildir. Eşit ağırlık başlangıç "
    "varsayımı ve alternatif ağırlık profilleri uzmanlarca doğrulanmamıştır. "
    "AFAD'ın tek nokta PGA sorgusu endekse dahil edilmez."
)


def _read_number(row: Mapping[str, Any], key: str) -> float | None:
    value = row.get(key)
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError(f"{key} must be a non-negative finite number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} must be a non-negative finite number") from exc
    if not math.isfinite(number) or number < 0:
        raise ValueError(f"{key} must be a non-negative finite number")
    return number


def _normalize(
    rows: Sequence[dict[str, Any]],
    key: str,
) -> dict[str, float]:
    available = [
        (row["neighborhood_id"], row[key])
        for row in rows
        if row[key] is not None
    ]
    if not available:
        return {}
    values = [value for _, value in available]
    minimum = min(values)
    maximum = max(values)
    if maximum == minimum:
        return {neighborhood_id: 0.0 for neighborhood_id, _ in available}
    return {
        neighborhood_id: (value - minimum) / (maximum - minimum)
        for neighborhood_id, value in available
    }


def _rank(scores: Mapping[str, float]) -> dict[str, int]:
    ordered = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    ranks: dict[str, int] = {}
    previous_score: float | None = None
    previous_rank = 0
    for position, (neighborhood_id, score) in enumerate(ordered, start=1):
        if previous_score is None or score != previous_score:
            previous_rank = position
        ranks[neighborhood_id] = previous_rank
        previous_score = score
    return ranks


def calculate_priority_index(
    observations: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for observation in observations:
        neighborhood_id = str(observation.get("neighborhood_id", "")).strip()
        if not neighborhood_id or neighborhood_id in seen_ids:
            raise ValueError("Neighbourhood IDs must be present and unique")
        seen_ids.add(neighborhood_id)
        rows.append(
            {
                "neighborhood_id": neighborhood_id,
                "district": str(observation.get("district", "")),
                "name": str(observation.get("name", "")),
                "scenario_impact": _read_number(observation, "scenario_impact"),
                "population_density": _read_number(observation, "population_density"),
                "building_density": _read_number(observation, "building_density"),
                "hospital_distance": _read_number(observation, "hospital_distance"),
                "fire_station_distance": _read_number(observation, "fire_station_distance"),
            }
        )

    normalized = {
        "scenario_impact": _normalize(rows, "scenario_impact"),
        "population_density": _normalize(rows, "population_density"),
        "building_density": _normalize(rows, "building_density"),
        "hospital_distance": _normalize(rows, "hospital_distance"),
        "fire_station_distance": _normalize(rows, "fire_station_distance"),
    }
    components: dict[str, dict[str, float | None]] = {}
    for row in rows:
        neighborhood_id = row["neighborhood_id"]
        population = normalized["population_density"].get(neighborhood_id)
        building = normalized["building_density"].get(neighborhood_id)
        hospital = normalized["hospital_distance"].get(neighborhood_id)
        fire_station = normalized["fire_station_distance"].get(neighborhood_id)
        components[neighborhood_id] = {
            "scenario_impact": normalized["scenario_impact"].get(neighborhood_id),
            "exposure": (
                (population + building) / 2
                if population is not None and building is not None
                else None
            ),
            "access_gap": (
                (hospital + fire_station) / 2
                if hospital is not None and fire_station is not None
                else None
            ),
        }

    raw_scores: dict[str, dict[str, float]] = {
        profile["key"]: {} for profile in PROFILES
    }
    missing_by_id: dict[str, list[str]] = {}
    for row in rows:
        neighborhood_id = row["neighborhood_id"]
        missing: list[str] = []
        if components[neighborhood_id]["scenario_impact"] is None:
            missing.append("scenario_impact")
        if components[neighborhood_id]["exposure"] is None:
            missing.append("exposure")
        if components[neighborhood_id]["access_gap"] is None:
            missing.append("access_gap")
        missing_by_id[neighborhood_id] = missing
        if missing:
            continue

        for profile in PROFILES:
            weights = profile["weights"]
            score = sum(
                weights[dimension] * components[neighborhood_id][dimension]
                for dimension in ("scenario_impact", "exposure", "access_gap")
            )
            raw_scores[profile["key"]][neighborhood_id] = score

    ranks_by_profile = {
        profile_key: _rank(scores)
        for profile_key, scores in raw_scores.items()
    }
    results = []
    for row in rows:
        neighborhood_id = row["neighborhood_id"]
        rank_values = [
            ranks[neighborhood_id]
            for ranks in ranks_by_profile.values()
            if neighborhood_id in ranks
        ]
        results.append(
            {
                "neighborhood_id": neighborhood_id,
                "district": row["district"],
                "name": row["name"],
                "components": {
                    key: round(value, 4) if value is not None else None
                    for key, value in components[neighborhood_id].items()
                },
                "score_by_profile": {
                    profile["key"]: (
                        round(raw_scores[profile["key"]][neighborhood_id] * 100, 2)
                        if neighborhood_id in raw_scores[profile["key"]]
                        else None
                    )
                    for profile in PROFILES
                },
                "rank_by_profile": {
                    profile["key"]: ranks_by_profile[profile["key"]].get(neighborhood_id)
                    for profile in PROFILES
                },
                "rank_min": min(rank_values) if rank_values else None,
                "rank_max": max(rank_values) if rank_values else None,
                "missing_inputs": missing_by_id[neighborhood_id],
            }
        )

    scored_count = sum(not missing for missing in missing_by_id.values())
    return {
        "total_count": len(rows),
        "scored_count": scored_count,
        "unscored_count": len(rows) - scored_count,
        "normalization_note": NORMALIZATION_NOTE,
        "data_vintage_note": DATA_VINTAGE_NOTE,
        "disclaimer": DISCLAIMER,
        "profiles": list(PROFILES),
        "results": results,
    }
