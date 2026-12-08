-- AquaTrace PostgreSQL + PostGIS Schema (SRS Section 17 & Figure 7)
-- Strictly defines the 13 core tables, keys, constraints, indexes, and
-- yearly partitions for groundwater_observations (PROPOSED).

CREATE EXTENSION IF NOT EXISTS postgis;

-- ============================================================================
-- 1. Provenance Tables (SRS 17.2)
-- ============================================================================

CREATE TABLE IF NOT EXISTS dataset_sources (
    source_id SERIAL PRIMARY KEY,
    publisher TEXT NOT NULL,
    official_source_url TEXT,
    download_url TEXT,
    licence_text TEXT,
    attribution_text TEXT,
    status_label TEXT NOT NULL CHECK (
        status_label IN ('VERIFIED', 'ASSUMED', 'PENDING VERIFICATION', 'NOT AVAILABLE')
    ),
    UNIQUE (publisher)
);

CREATE TABLE IF NOT EXISTS datasets (
    dataset_id SERIAL PRIMARY KEY,
    dataset_code TEXT NOT NULL UNIQUE,
    source_id INTEGER NOT NULL REFERENCES dataset_sources(source_id),
    original_filename TEXT NOT NULL,
    sha256 CHAR(64) NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    row_count BIGINT NOT NULL,
    archive_path TEXT NOT NULL,
    download_date DATE,
    validation_status TEXT NOT NULL CHECK (
        validation_status IN ('VERIFIED', 'PROPOSED', 'ASSUMED', 'PENDING VERIFICATION', 'NOT AVAILABLE')
    ),
    suitability TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_reports (
    report_id BIGSERIAL PRIMARY KEY,
    dataset_id INTEGER NOT NULL REFERENCES datasets(dataset_id),
    generated_at TIMESTAMP NOT NULL,
    metric TEXT NOT NULL,
    scope TEXT NOT NULL,
    value NUMERIC,
    detail JSONB,
    UNIQUE (dataset_id, metric, scope)
);

-- ============================================================================
-- 2. Spatial Reference Tables (SRS 17.1)
-- ============================================================================

CREATE TABLE IF NOT EXISTS districts (
    district_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL UNIQUE,
    lgd_code INTEGER UNIQUE,
    alt_names TEXT[],
    geom geometry(MultiPolygon, 4326),
    valid_from DATE,
    valid_to DATE
);

CREATE INDEX IF NOT EXISTS idx_districts_geom_gist
    ON districts USING GIST (geom);

CREATE TABLE IF NOT EXISTS monitoring_stations (
    station_id BIGSERIAL PRIMARY KEY,
    station_key TEXT NOT NULL UNIQUE,
    network TEXT NOT NULL CHECK (
        network IN ('TN_SWGW_MANUAL', 'TN_SWGW_TELEMETRY', 'CGWB')
    ),
    station_name TEXT,
    district_id INTEGER NOT NULL REFERENCES districts(district_id),
    tehsil TEXT,
    village TEXT,
    geom geometry(Point, 4326),
    well_type TEXT,
    well_use TEXT,
    aquifer_type TEXT,
    major_aquifer TEXT,
    well_depth_m NUMERIC(7, 2)
);

CREATE INDEX IF NOT EXISTS idx_monitoring_stations_geom_gist
    ON monitoring_stations USING GIST (geom);

CREATE INDEX IF NOT EXISTS idx_monitoring_stations_district_id
    ON monitoring_stations (district_id);

CREATE TABLE IF NOT EXISTS rainfall_stations (
    rain_station_id BIGSERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    kind TEXT NOT NULL CHECK (
        kind IN ('GAUGE', 'GRID_CELL', 'DISTRICT_AGGREGATE')
    ),
    district_id INTEGER REFERENCES districts(district_id),
    geom geometry(Point, 4326),
    dataset_id INTEGER NOT NULL REFERENCES datasets(dataset_id)
);

CREATE INDEX IF NOT EXISTS idx_rainfall_stations_geom_gist
    ON rainfall_stations USING GIST (geom);

-- ============================================================================
-- 3. Observation Tables (SRS 17.1 & 17.3)
-- ============================================================================

CREATE TABLE IF NOT EXISTS groundwater_observations (
    obs_id BIGSERIAL NOT NULL,
    station_id BIGINT NOT NULL REFERENCES monitoring_stations(station_id),
    dataset_id INTEGER NOT NULL REFERENCES datasets(dataset_id),
    source_row INTEGER NOT NULL,
    observed_at TIMESTAMP NOT NULL,
    depth_bgl_m NUMERIC(7, 2),
    raw_value TEXT,
    raw_district TEXT,
    quality_flag SMALLINT NOT NULL,
    PRIMARY KEY (obs_id, observed_at),
    UNIQUE (station_id, observed_at, dataset_id, source_row)
) PARTITION BY RANGE (observed_at);

ALTER TABLE groundwater_observations
    ADD COLUMN IF NOT EXISTS raw_district TEXT;

CREATE INDEX IF NOT EXISTS idx_gw_obs_station_time
    ON groundwater_observations (station_id, observed_at);

CREATE INDEX IF NOT EXISTS idx_gw_obs_time_brin
    ON groundwater_observations USING BRIN (observed_at);

-- Yearly partitions covering observed historical span (1970-2027) plus default
DO $$
DECLARE
    yr INTEGER;
    part_name TEXT;
    start_ts TEXT;
    end_ts TEXT;
BEGIN
    FOR yr IN 1970..2027 LOOP
        part_name := format('groundwater_observations_%s', yr);
        start_ts := format('%s-01-01 00:00:00', yr);
        end_ts := format('%s-01-01 00:00:00', yr + 1);
        IF to_regclass(current_schema() || '.' || part_name) IS NULL THEN
            EXECUTE format(
                'CREATE TABLE %I PARTITION OF groundwater_observations FOR VALUES FROM (%L) TO (%L)',
                part_name,
                start_ts,
                end_ts
            );
        END IF;
    END LOOP;
    IF to_regclass(current_schema() || '.groundwater_observations_default') IS NULL THEN
        CREATE TABLE groundwater_observations_default
            PARTITION OF groundwater_observations DEFAULT;
    END IF;
END $$;

CREATE TABLE IF NOT EXISTS rainfall_observations (
    rain_obs_id BIGSERIAL PRIMARY KEY,
    rain_station_id BIGINT NOT NULL REFERENCES rainfall_stations(rain_station_id),
    dataset_id INTEGER NOT NULL REFERENCES datasets(dataset_id),
    observed_on DATE NOT NULL,
    rainfall_mm NUMERIC(7, 1) CHECK (rainfall_mm >= 0),
    product TEXT NOT NULL CHECK (
        product IN ('GAUGE', 'IMD_GRID', 'NASA_POWER', 'IMD_DISTRICT')
    ),
    record_semantics TEXT NOT NULL CHECK (
        record_semantics IN ('FULL_DAILY', 'EVENT_ONLY')
    ),
    UNIQUE (rain_station_id, observed_on, dataset_id)
);

CREATE TABLE IF NOT EXISTS environmental_observations (
    env_obs_id BIGSERIAL PRIMARY KEY,
    variable TEXT NOT NULL,
    spatial_ref_id BIGINT NOT NULL,
    observed_on DATE NOT NULL,
    value NUMERIC,
    unit TEXT NOT NULL,
    dataset_id INTEGER NOT NULL REFERENCES datasets(dataset_id)
);

-- ============================================================================
-- 4. Modelling and Output Tables (SRS 17.2)
-- ============================================================================

CREATE TABLE IF NOT EXISTS model_metadata (
    model_id SERIAL PRIMARY KEY,
    algorithm TEXT NOT NULL CHECK (
        algorithm IN ('BASELINE_PERSISTENCE', 'BASELINE_SEASONAL', 'RANDOM_FOREST', 'XGBOOST')
    ),
    target_definition TEXT NOT NULL,
    feature_list JSONB NOT NULL,
    train_end DATE NOT NULL,
    validation_end DATE NOT NULL,
    test_end DATE NOT NULL,
    hyperparameters JSONB,
    random_seed INTEGER NOT NULL,
    metrics JSONB,
    code_version TEXT NOT NULL,
    CHECK (train_end < validation_end AND validation_end < test_end)
);

CREATE TABLE IF NOT EXISTS prediction_results (
    prediction_id BIGSERIAL PRIMARY KEY,
    model_id INTEGER NOT NULL REFERENCES model_metadata(model_id),
    station_id BIGINT NOT NULL REFERENCES monitoring_stations(station_id),
    target_date DATE NOT NULL,
    predicted_depth_m NUMERIC(7, 2) NOT NULL,
    observed_depth_m NUMERIC(7, 2),
    split TEXT NOT NULL CHECK (
        split IN ('VALIDATION', 'TEST', 'FORECAST')
    )
);

CREATE TABLE IF NOT EXISTS shap_explanations (
    explanation_id BIGSERIAL PRIMARY KEY,
    prediction_id BIGINT REFERENCES prediction_results(prediction_id),
    model_id INTEGER NOT NULL REFERENCES model_metadata(model_id),
    feature_name TEXT NOT NULL,
    shap_value NUMERIC NOT NULL,
    feature_value NUMERIC,
    base_value NUMERIC NOT NULL
);

CREATE TABLE IF NOT EXISTS analytical_reports (
    report_id SERIAL PRIMARY KEY,
    report_type TEXT NOT NULL,
    district_id INTEGER REFERENCES districts(district_id),
    parameters JSONB NOT NULL,
    dataset_ids INTEGER[],
    model_ids INTEGER[],
    file_path TEXT NOT NULL,
    generated_at TIMESTAMP NOT NULL
);
