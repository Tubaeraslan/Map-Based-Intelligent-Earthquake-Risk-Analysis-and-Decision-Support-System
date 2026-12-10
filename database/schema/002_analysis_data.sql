CREATE TABLE IF NOT EXISTS neighborhood_metrics (
    neighborhood_id TEXT PRIMARY KEY
        REFERENCES neighborhoods (id) ON DELETE CASCADE,
    area_km2_geometry DOUBLE PRECISION NOT NULL CHECK (area_km2_geometry > 0),
    people_per_km2_geometry DOUBLE PRECISION NOT NULL
        CHECK (people_per_km2_geometry >= 0),
    osm_building_count_unique INTEGER NOT NULL
        CHECK (osm_building_count_unique >= 0),
    osm_buildings_per_km2 DOUBLE PRECISION NOT NULL
        CHECK (osm_buildings_per_km2 >= 0),
    hospital_road_proxy_km DOUBLE PRECISION
        CHECK (hospital_road_proxy_km IS NULL OR hospital_road_proxy_km >= 0),
    fire_station_road_proxy_km DOUBLE PRECISION
        CHECK (fire_station_road_proxy_km IS NULL OR fire_station_road_proxy_km >= 0),
    road_status TEXT NOT NULL,
    building_data_source TEXT NOT NULL,
    geometry_source TEXT NOT NULL,
    afad_hazard_status TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scenario_results (
    neighborhood_id TEXT NOT NULL
        REFERENCES neighborhoods (id) ON DELETE CASCADE,
    scenario_code TEXT NOT NULL,
    scenario_title TEXT NOT NULL,
    scenario_year SMALLINT NOT NULL,
    magnitude NUMERIC(3, 1) NOT NULL,
    time_of_day TEXT NOT NULL,
    source_uavt_code TEXT NOT NULL,
    source_neighborhood_name TEXT NOT NULL,
    population_2025_at_source INTEGER NOT NULL
        CHECK (population_2025_at_source >= 0),
    very_heavy_buildings INTEGER NOT NULL CHECK (very_heavy_buildings >= 0),
    heavy_buildings INTEGER NOT NULL CHECK (heavy_buildings >= 0),
    moderate_buildings INTEGER NOT NULL CHECK (moderate_buildings >= 0),
    light_buildings INTEGER NOT NULL CHECK (light_buildings >= 0),
    heavy_and_very_heavy_total INTEGER NOT NULL
        CHECK (heavy_and_very_heavy_total >= 0),
    night_deaths INTEGER NOT NULL CHECK (night_deaths >= 0),
    severe_injuries INTEGER NOT NULL CHECK (severe_injuries >= 0),
    hospital_treatment INTEGER NOT NULL CHECK (hospital_treatment >= 0),
    light_injuries INTEGER NOT NULL CHECK (light_injuries >= 0),
    gas_pipeline_damage INTEGER NOT NULL CHECK (gas_pipeline_damage >= 0),
    water_pipeline_damage INTEGER NOT NULL CHECK (water_pipeline_damage >= 0),
    sewage_pipeline_damage INTEGER NOT NULL CHECK (sewage_pipeline_damage >= 0),
    temporary_shelter INTEGER NOT NULL CHECK (temporary_shelter >= 0),
    scenario_source_url TEXT NOT NULL,
    source_attribution TEXT NOT NULL,
    source_status TEXT NOT NULL,
    PRIMARY KEY (neighborhood_id, scenario_code),
    CHECK (heavy_and_very_heavy_total = very_heavy_buildings + heavy_buildings)
);
