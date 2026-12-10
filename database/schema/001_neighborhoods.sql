CREATE TABLE IF NOT EXISTS neighborhoods (
    id TEXT PRIMARY KEY,
    district TEXT NOT NULL CHECK (district IN ('Kadıköy', 'Üsküdar')),
    municipality_code TEXT NOT NULL,
    name TEXT NOT NULL,
    population_2025 INTEGER NOT NULL CHECK (population_2025 >= 0),
    area_km2 DOUBLE PRECISION NOT NULL CHECK (area_km2 > 0),
    population_per_km2 DOUBLE PRECISION NOT NULL CHECK (population_per_km2 >= 0),
    geometry_source TEXT NOT NULL,
    population_source TEXT NOT NULL,
    geom geometry(MultiPolygon, 4326) NOT NULL,
    CONSTRAINT neighborhoods_district_code_unique UNIQUE (district, municipality_code),
    CONSTRAINT neighborhoods_id_matches_code CHECK (id = district || ':' || municipality_code)
);

CREATE INDEX IF NOT EXISTS neighborhoods_geom_gix
    ON neighborhoods USING GIST (geom);
