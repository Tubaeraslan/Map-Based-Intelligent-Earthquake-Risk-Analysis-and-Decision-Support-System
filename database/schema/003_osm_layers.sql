CREATE TABLE IF NOT EXISTS osm_data_sources (
    source_batch_id TEXT PRIMARY KEY,
    study_district TEXT NOT NULL
        CHECK (study_district IN ('Kadıköy', 'Üsküdar')),
    source_name TEXT NOT NULL,
    source_url TEXT NOT NULL,
    license TEXT NOT NULL,
    captured_on DATE NOT NULL,
    artifact_url TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL
        CHECK (artifact_sha256 ~ '^[0-9a-f]{64}$'),
    extraction_status TEXT NOT NULL
        CHECK (extraction_status IN ('complete', 'partial')),
    manifest JSONB NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(manifest) = 'object')
);

COMMENT ON COLUMN osm_data_sources.study_district IS
    'Study area used for the OSM query; buffered features may lie outside that district.';

INSERT INTO osm_data_sources (
    source_batch_id,
    study_district,
    source_name,
    source_url,
    license,
    captured_on,
    artifact_url,
    artifact_sha256,
    extraction_status,
    manifest
) VALUES
    (
        'osm_uskudar_2026_12_09',
        'Üsküdar',
        'OpenStreetMap via OSMnx',
        'https://www.openstreetmap.org/copyright',
        'ODbL 1.0',
        DATE '2026-12-09',
        'https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293250412',
        'db8cff0c3a3a67e1a89698b0d958cdf98794b6b14e8e504a320dbc0e631f71c7',
        'complete',
        '{"buffer_m":3000,"buildings":26730,"hospitals":91,"fire_stations":12,"road_nodes":18961,"road_edges":46540,"crs":"EPSG:4326"}'::jsonb
    ),
    (
        'osm_kadikoy_features_2026_12_09',
        'Kadıköy',
        'OpenStreetMap via OSMnx',
        'https://www.openstreetmap.org/copyright',
        'ODbL 1.0',
        DATE '2026-12-09',
        'https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48293504628',
        'dbd0d4f242132550a82f616150e6c9d79afe240a09db808ce17823cc048d6416',
        'partial',
        '{"buildings":20120,"hospitals":82,"fire_stations":6,"crs":"EPSG:4326","warning":"The extraction job failed during its road-network request (Overpass 502); these feature files were separately inspected and their geometries are valid."}'::jsonb
    ),
    (
        'osm_kadikoy_roads_2026_12_09',
        'Kadıköy',
        'OpenStreetMap via OSMnx',
        'https://www.openstreetmap.org/copyright',
        'ODbL 1.0',
        DATE '2026-12-09',
        'https://github.com/Tubaeraslan/Map-Based-Intelligent-Earthquake-Risk-Analysis-and-Decision-Support-System/actions/runs/48295095957',
        'c3ffd406d431ef3bd5cdbeab6c874edc7d6243e73e2c2ba7293394ef0f963719',
        'complete',
        '{"buffer_m":2000,"road_nodes":8507,"road_edges":20382,"crs":"EPSG:4326","network_type":"drive","directed":true}'::jsonb
    )
ON CONFLICT (source_batch_id) DO UPDATE SET
    study_district = EXCLUDED.study_district,
    source_name = EXCLUDED.source_name,
    source_url = EXCLUDED.source_url,
    license = EXCLUDED.license,
    captured_on = EXCLUDED.captured_on,
    artifact_url = EXCLUDED.artifact_url,
    artifact_sha256 = EXCLUDED.artifact_sha256,
    extraction_status = EXCLUDED.extraction_status,
    manifest = EXCLUDED.manifest;

CREATE TABLE IF NOT EXISTS osm_buildings (
    source_batch_id TEXT NOT NULL
        REFERENCES osm_data_sources (source_batch_id) ON DELETE CASCADE,
    osm_element TEXT NOT NULL
        CHECK (osm_element IN ('node', 'way', 'relation')),
    osm_id BIGINT NOT NULL CHECK (osm_id > 0),
    attributes JSONB NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(attributes) = 'object'),
    geom geometry(Geometry, 4326) NOT NULL,
    PRIMARY KEY (source_batch_id, osm_element, osm_id),
    CHECK (ST_GeometryType(geom) IN ('ST_Polygon', 'ST_MultiPolygon')),
    CHECK (NOT ST_IsEmpty(geom)),
    CHECK (ST_IsValid(geom))
);

CREATE INDEX IF NOT EXISTS osm_buildings_geom_gix
    ON osm_buildings USING GIST (geom);

CREATE TABLE IF NOT EXISTS osm_facilities (
    source_batch_id TEXT NOT NULL
        REFERENCES osm_data_sources (source_batch_id) ON DELETE CASCADE,
    facility_type TEXT NOT NULL
        CHECK (facility_type IN ('hospital', 'fire_station')),
    osm_element TEXT NOT NULL
        CHECK (osm_element IN ('node', 'way', 'relation')),
    osm_id BIGINT NOT NULL CHECK (osm_id > 0),
    attributes JSONB NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(attributes) = 'object'),
    geom geometry(Geometry, 4326) NOT NULL,
    PRIMARY KEY (source_batch_id, facility_type, osm_element, osm_id),
    CHECK (ST_GeometryType(geom) IN (
        'ST_Point', 'ST_MultiPoint', 'ST_Polygon', 'ST_MultiPolygon'
    )),
    CHECK (NOT ST_IsEmpty(geom)),
    CHECK (ST_IsValid(geom))
);

CREATE INDEX IF NOT EXISTS osm_facilities_geom_gix
    ON osm_facilities USING GIST (geom);

CREATE INDEX IF NOT EXISTS osm_facilities_type_idx
    ON osm_facilities (facility_type, source_batch_id);

CREATE TABLE IF NOT EXISTS osm_road_nodes (
    source_batch_id TEXT NOT NULL
        REFERENCES osm_data_sources (source_batch_id) ON DELETE CASCADE,
    osm_id BIGINT NOT NULL CHECK (osm_id > 0),
    attributes JSONB NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(attributes) = 'object'),
    geom geometry(Point, 4326) NOT NULL,
    PRIMARY KEY (source_batch_id, osm_id),
    CHECK (NOT ST_IsEmpty(geom))
);

CREATE INDEX IF NOT EXISTS osm_road_nodes_geom_gix
    ON osm_road_nodes USING GIST (geom);

CREATE TABLE IF NOT EXISTS osm_road_edges (
    source_batch_id TEXT NOT NULL
        REFERENCES osm_data_sources (source_batch_id) ON DELETE CASCADE,
    u BIGINT NOT NULL CHECK (u > 0),
    v BIGINT NOT NULL CHECK (v > 0),
    edge_key INTEGER NOT NULL CHECK (edge_key >= 0),
    oneway BOOLEAN NOT NULL,
    length_m DOUBLE PRECISION NOT NULL CHECK (length_m > 0),
    attributes JSONB NOT NULL DEFAULT '{}'::jsonb
        CHECK (jsonb_typeof(attributes) = 'object'),
    geom geometry(LineString, 4326) NOT NULL,
    PRIMARY KEY (source_batch_id, u, v, edge_key),
    CHECK (NOT ST_IsEmpty(geom)),
    CHECK (ST_IsValid(geom))
);

CREATE INDEX IF NOT EXISTS osm_road_edges_geom_gix
    ON osm_road_edges USING GIST (geom);
