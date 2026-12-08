"""Phase C tests for SQL schema, parameterized station keys, and PostgreSQL+PostGIS ETL (TC-20, NFR-04)."""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, OperationalError

from aquatrace.db.config import create_db_engine, get_database_url
from aquatrace.db.loader import (
    StationKeyConfig,
    load_data_quality_reports,
    load_datasets_and_sources,
    load_groundwater_observations,
    load_monitoring_stations,
    resolve_db_station_key,
    seed_districts,
)
from aquatrace.db.schema import apply_schema, verify_schema_tables

EXPECTED_13_TABLES = {
    "analytical_reports",
    "data_quality_reports",
    "dataset_sources",
    "datasets",
    "districts",
    "environmental_observations",
    "groundwater_observations",
    "model_metadata",
    "monitoring_stations",
    "prediction_results",
    "rainfall_observations",
    "rainfall_stations",
    "shap_explanations",
}


def test_schema_sql_contains_13_core_tables_postgis_and_partitions() -> None:
    """Schema defines PostGIS, 13 core tables (SRS 17 & Fig 7), partitioning, and indexes."""
    ddl = Path("sql/schema.sql").read_text(encoding="utf-8")
    assert "CREATE EXTENSION IF NOT EXISTS postgis;" in ddl
    assert "PARTITION BY RANGE (observed_at)" in ddl
    assert "USING GIST" in ddl
    assert "USING BRIN" in ddl

    created = set(re.findall(r"CREATE TABLE IF NOT EXISTS\s+([a-z_]+)\s*\(", ddl))
    assert created == EXPECTED_13_TABLES


def test_resolve_db_station_key_is_parameterized() -> None:
    """Station key respects StationKeyConfig and isolates networks by default."""
    default_cfg = StationKeyConfig()
    assert (
        resolve_db_station_key("TN_SWGW_MANUAL", "Pollachi|10.6581|77.0086", "ST01", default_cfg)
        == "TN_SWGW_MANUAL|ST01"
    )
    assert (
        resolve_db_station_key("CGWB", "Pollachi|10.6581|77.0086", None, default_cfg)
        == "CGWB|Pollachi|10.6581|77.0086"
    )
    assert (
        resolve_db_station_key("TN_SWGW_MANUAL", "Pollachi|10.6581|77.0086", "ST01", default_cfg)
        != resolve_db_station_key("TN_SWGW_TELEMETRY", "Pollachi|10.6581|77.0086", "ST01", default_cfg)
    )

    composite_cfg = StationKeyConfig(include_network_prefix=False, prefer_source_code=False)
    assert (
        resolve_db_station_key("TN_SWGW_MANUAL", "Pollachi|10.6581|77.0086", "ST01", composite_cfg)
        == "Pollachi|10.6581|77.0086"
    )


def test_get_database_url_reads_env_vars(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Database URL reads environment variables without hardcoded secrets."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("POSTGRES_USER", "u_test")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p_test")
    monkeypatch.setenv("POSTGRES_HOST", "dbhost")
    monkeypatch.setenv("POSTGRES_PORT", "5433")
    monkeypatch.setenv("POSTGRES_DB", "aquatest")

    url = get_database_url(env_path=tmp_path / "missing.env")
    assert url == "postgresql+psycopg://u_test:p_test@dbhost:5433/aquatest"


def _db_available():
    """Return a connected Engine if aquatrace-db is reachable, else None."""
    try:
        engine = create_db_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return engine
    except OperationalError:
        return None


def test_db_schema_tc20_fk_and_nfr04_rollback(tmp_path: Path) -> None:
    """TC-20 & NFR-04: Schema applies, unknown station_id FK is rejected, rollback preserves state."""
    engine = _db_available()
    if engine is None:
        pytest.skip("PostgreSQL container aquatrace-db is not reachable from this environment")

    apply_schema(engine, Path("sql/schema.sql"))
    tables = set(verify_schema_tables(engine))
    assert EXPECTED_13_TABLES.issubset(tables)

    # TC-20: Observation with unknown station_id must be rejected by FK constraint
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO groundwater_observations (
                        station_id, dataset_id, source_row, observed_at,
                        depth_bgl_m, raw_value, quality_flag
                    )
                    VALUES (-999999, -999999, 1, '2020-01-01 00:00:00', 5.0, '5.0', 0)
                    """
                )
            )

    # NFR-04: Failed mid-transaction write rolls back all changes in the transaction
    with engine.connect() as conn:
        before_count = conn.execute(text("SELECT COUNT(*) FROM districts")).scalar_one()

    with pytest.raises(RuntimeError, match="forced failure"):
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO districts (name, lgd_code, alt_names)
                    VALUES ('TestRollbackDistrict', 99999, ARRAY[]::TEXT[])
                    ON CONFLICT (name) DO NOTHING
                    """
                )
            )
            raise RuntimeError("forced failure")

    with engine.connect() as conn:
        after_count = conn.execute(text("SELECT COUNT(*) FROM districts")).scalar_one()
        exists = conn.execute(
            text("SELECT COUNT(*) FROM districts WHERE name = 'TestRollbackDistrict'")
        ).scalar_one()
    assert after_count == before_count
    assert exists == 0


def test_db_etl_fixture_preserves_flags_and_is_idempotent(tmp_path: Path) -> None:
    """Fixture ETL into isolated schema preserves raw_value, flags, NULL sentinels, and is idempotent."""
    engine = _db_available()
    if engine is None:
        pytest.skip("PostgreSQL container aquatrace-db is not reachable from this environment")

    schema_name = "test_aquatrace_etl"
    ddl = Path("sql/schema.sql").read_text(encoding="utf-8")
    # Remove CREATE EXTENSION from isolated-schema execution (postgis is already in public)
    ddl_no_ext = ddl.replace("CREATE EXTENSION IF NOT EXISTS postgis;", "")

    reg_path = tmp_path / "dataset_registry.csv"
    reg_path.write_text(
        "dataset_code,original_filename,sha256,file_size_bytes,row_count,archive_path,publisher,official_source_url,download_url,download_date,licence,validation_status,registered_at\n"
        "G6,g6.csv," + ("a" * 64) + ",100,2,raw/g6.csv,Tamil Nadu SW GW,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,2026-12-08T00:00:00Z\n",
        encoding="utf-8",
    )
    qr_path = tmp_path / "data_quality_reports.csv"
    qr_path.write_text(
        "dataset_code,original_filename,generated_at,metric,scope,value,detail\n"
        'G6,g6.csv,2026-12-08T00:00:00Z,sentinel_999_count,FOUR_DISTRICTS,1,"{""Erode"": 1}"\n',
        encoding="utf-8",
    )

    staged_df = pd.DataFrame(
        [
            {
                "dataset_code": "G6",
                "source_row": 1,
                "network": "TN_SWGW_MANUAL",
                "station_code": None,
                "station_name_raw": "#REF!",
                "station_name_clean": None,
                "station_key": "CORRUPT_NAME|11.3410|77.7172",
                "coord_key_4dp": "11.3410|77.7172",
                "district": "Erode",
                "tehsil": "Erode",
                "village": "V1",
                "latitude": 11.3410,
                "longitude": 77.7172,
                "well_type": None,
                "well_use": None,
                "well_depth_m": float("nan"),
                "aquifer_type": None,
                "major_aquifer": None,
                "observed_at": "2010-01-01T00:00:00",
                "raw_value_m": "999",
                "depth_bgl_m": float("nan"),
                "quality_flag": 257,
            },
            {
                "dataset_code": "G6",
                "source_row": 2,
                "network": "TN_SWGW_MANUAL",
                "station_code": None,
                "station_name_raw": "NoCoordWell",
                "station_name_clean": "NoCoordWell",
                "station_key": "NoCoordWell|MISSING_COORDS",
                "coord_key_4dp": None,
                "district": "Coimbatore",
                "tehsil": "CBE",
                "village": "V2",
                "latitude": float("nan"),
                "longitude": float("nan"),
                "well_type": None,
                "well_use": None,
                "well_depth_m": float("nan"),
                "aquifer_type": None,
                "major_aquifer": None,
                "observed_at": "2010-02-01T00:00:00",
                "raw_value_m": "12.40",
                "depth_bgl_m": 12.40,
                "quality_flag": 512,
            },
        ]
    )

    try:
        with engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {schema_name}"))
            conn.execute(text(f"SET LOCAL search_path TO {schema_name}, public"))
            conn.connection.cursor().execute(ddl_no_ext)

            for _ in range(2):
                d_res = seed_districts(conn)
                _, ds_res, ds_map = load_datasets_and_sources(conn, registry_path=reg_path)
                q_res = load_data_quality_reports(conn, ds_map, quality_csv_path=qr_path)
                st_res, st_map = load_monitoring_stations(conn, staged_df, StationKeyConfig())
                obs_res = load_groundwater_observations(
                    conn, staged_df, st_map, ds_map, StationKeyConfig()
                )

            assert d_res.db_rows_total == 4
            assert ds_res.db_rows_total == 1
            assert q_res.db_rows_total == 1
            assert st_res.db_rows_total == 2
            assert obs_res.db_rows_total == 2

            rows = conn.execute(
                text(
                    """
                    SELECT ms.station_name, ms.geom IS NULL AS no_geom,
                           go.raw_value, go.depth_bgl_m, go.quality_flag, go.source_row,
                           go.raw_district
                    FROM groundwater_observations go
                    JOIN monitoring_stations ms ON ms.station_id = go.station_id
                    ORDER BY go.source_row
                    """
                )
            ).all()
            assert rows[0][0] == "#REF!"
            assert rows[0][1] is False
            assert rows[0][2] == "999"
            assert rows[0][3] is None
            assert rows[0][4] == 257
            assert rows[0][6] == "Erode"

            assert rows[1][0] == "NoCoordWell"
            assert rows[1][1] is True
            assert rows[1][2] == "12.40"
            assert float(rows[1][3]) == pytest.approx(12.40)
            assert rows[1][6] == "Coimbatore"
    finally:
        with engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))


def test_db_preserves_per_observation_raw_district(tmp_path: Path) -> None:
    """Two observations on one station with different raw_district values preserve both labels."""
    engine = _db_available()
    if engine is None:
        pytest.skip("PostgreSQL container aquatrace-db is not reachable from this environment")

    schema_name = "test_aquatrace_raw_district"
    ddl = Path("sql/schema.sql").read_text(encoding="utf-8")
    ddl_no_ext = ddl.replace("CREATE EXTENSION IF NOT EXISTS postgis;", "")

    reg_path = tmp_path / "dataset_registry.csv"
    reg_path.write_text(
        "dataset_code,original_filename,sha256,file_size_bytes,row_count,archive_path,publisher,official_source_url,download_url,download_date,licence,validation_status,registered_at\n"
        "G6,g6.csv," + ("b" * 64) + ",100,2,raw/g6.csv,Tamil Nadu SW GW,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,PENDING VERIFICATION,2026-12-08T00:00:00Z\n",
        encoding="utf-8",
    )
    qr_path = tmp_path / "data_quality_reports.csv"
    qr_path.write_text(
        "dataset_code,original_filename,generated_at,metric,scope,value,detail\n"
        'G6,g6.csv,2026-12-08T00:00:00Z,sentinel_999_count,FOUR_DISTRICTS,0,"{}"\n',
        encoding="utf-8",
    )

    staged_df = pd.DataFrame(
        [
            {
                "dataset_code": "G6",
                "source_row": 1,
                "network": "TN_SWGW_MANUAL",
                "station_code": None,
                "station_name_raw": "SharedStation",
                "station_name_clean": "SharedStation",
                "station_key": "SharedStation|11.0000|77.3000",
                "coord_key_4dp": "11.0000|77.3000",
                "district": "Coimbatore",
                "tehsil": "Palladam",
                "village": "V1",
                "latitude": 11.0000,
                "longitude": 77.3000,
                "well_type": None,
                "well_use": None,
                "well_depth_m": float("nan"),
                "aquifer_type": None,
                "major_aquifer": None,
                "observed_at": "2005-01-01T00:00:00",
                "raw_value_m": "10.50",
                "depth_bgl_m": 10.50,
                "quality_flag": 0,
            },
            {
                "dataset_code": "G6",
                "source_row": 2,
                "network": "TN_SWGW_MANUAL",
                "station_code": None,
                "station_name_raw": "SharedStation",
                "station_name_clean": "SharedStation",
                "station_key": "SharedStation|11.0000|77.3000",
                "coord_key_4dp": "11.0000|77.3000",
                "district": "Tiruppur",
                "tehsil": "Palladam",
                "village": "V1",
                "latitude": 11.0000,
                "longitude": 77.3000,
                "well_type": None,
                "well_use": None,
                "well_depth_m": float("nan"),
                "aquifer_type": None,
                "major_aquifer": None,
                "observed_at": "2015-01-01T00:00:00",
                "raw_value_m": "11.20",
                "depth_bgl_m": 11.20,
                "quality_flag": 0,
            },
        ]
    )

    try:
        with engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {schema_name}"))
            conn.execute(text(f"SET LOCAL search_path TO {schema_name}, public"))
            conn.connection.cursor().execute(ddl_no_ext)

            seed_districts(conn)
            _, _, ds_map = load_datasets_and_sources(conn, registry_path=reg_path)
            load_data_quality_reports(conn, ds_map, quality_csv_path=qr_path)
            st_res, st_map = load_monitoring_stations(conn, staged_df, StationKeyConfig())
            obs_res = load_groundwater_observations(
                conn, staged_df, st_map, ds_map, StationKeyConfig()
            )
            # Re-run to verify idempotency and preservation
            obs_res_2 = load_groundwater_observations(
                conn, staged_df, st_map, ds_map, StationKeyConfig()
            )

            assert st_res.db_rows_total == 1
            assert obs_res.db_rows_total == 2
            assert obs_res_2.db_rows_total == 2

            rows = conn.execute(
                text(
                    """
                    SELECT go.source_row, go.station_id, go.raw_district, d.name AS station_district
                    FROM groundwater_observations go
                    JOIN monitoring_stations ms ON ms.station_id = go.station_id
                    JOIN districts d ON d.district_id = ms.district_id
                    ORDER BY go.source_row
                    """
                )
            ).all()
            assert len(rows) == 2
            assert rows[0][1] == rows[1][1]  # Same monitoring_stations.station_id
            assert rows[0][2] == "Coimbatore"
            assert rows[1][2] == "Tiruppur"
            assert rows[0][3] == "Coimbatore"
            assert rows[1][3] == "Coimbatore"  # station district_id is Coimbatore, not Tiruppur
    finally:
        with engine.begin() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))
