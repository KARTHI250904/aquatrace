"""Idempotent PostgreSQL + PostGIS ETL loader for AquaTrace (Phase C).

Loads ``dataset_sources``, ``datasets``, ``data_quality_reports``, ``districts``,
``monitoring_stations``, and ``groundwater_observations`` from validated/staged
artifacts without touching ``raw/`` and without deleting flagged rows.
All SQL uses bound parameters; rainfall joins are excluded (SRS Section 13.6).
"""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from sqlalchemy import Connection, Engine, text

from aquatrace.db.config import create_db_engine
from aquatrace.db.schema import apply_schema

FOUR_DISTRICTS: tuple[tuple[str, int, list[str]], ...] = (
    ("Coimbatore", 569, []),
    ("Erode", 573, []),
    ("Nilgiris", 587, ["Nilgiri", "The Nilgiris"]),
    ("Tiruppur", 634, []),
)


@dataclass(frozen=True)
class StationKeyConfig:
    """Parameterized station identity configuration (PROPOSED, not hard-coded).

    Attributes:
        include_network_prefix: Prefix ``station_key`` with ``network`` so
            CGWB, SWGW manual, and SWGW telemetry stations never merge across networks.
        prefer_source_code: Use published ``station_code`` when non-empty
            (e.g. G1/G2) rather than composite ``station_key``.
        dataset_priority: Dataset precedence when reconciling station metadata
            for shared keys within the same network.
    """

    include_network_prefix: bool = True
    prefer_source_code: bool = True
    dataset_priority: tuple[str, ...] = ("G1", "G2", "G3", "G4", "G6", "G5")


@dataclass(frozen=True)
class LoadStepResult:
    """Row-count check record for one ETL load step."""

    table_name: str
    input_rows: int
    db_rows_total: int


def resolve_db_station_key(
    network: str,
    staged_station_key: str,
    station_code: object,
    config: StationKeyConfig,
) -> str:
    """Derive a deterministic ``monitoring_stations.station_key`` from config.

    Args:
        network: Monitoring network identifier.
        staged_station_key: Composite key from Phase B2 staging.
        station_code: Optional published station code (present in G1/G2).
        config: ``StationKeyConfig`` controlling key rules.

    Returns:
        Unique station key string.
    """
    code_str = "" if station_code is None or pd.isna(station_code) else str(station_code).strip()
    base = code_str if (config.prefer_source_code and code_str) else str(staged_station_key).strip()
    if config.include_network_prefix:
        return f"{network}|{base}"
    return base


def _null_if_pending_date(val: str | None) -> str | None:
    if not val or val.strip().upper() == "PENDING VERIFICATION":
        return None
    return val.strip()


def _null_if_pending_url(val: str | None) -> str | None:
    if not val or val.strip().upper() == "PENDING VERIFICATION":
        return None
    return val.strip()


def seed_districts(conn: Connection) -> LoadStepResult:
    """Idempotently load the four target districts into ``districts``."""
    stmt = text(
        """
        INSERT INTO districts (name, lgd_code, alt_names)
        VALUES (:name, :lgd_code, :alt_names)
        ON CONFLICT (name) DO UPDATE
        SET lgd_code = EXCLUDED.lgd_code,
            alt_names = EXCLUDED.alt_names
        """
    )
    for name, lgd_code, alt_names in FOUR_DISTRICTS:
        conn.execute(stmt, {"name": name, "lgd_code": lgd_code, "alt_names": alt_names})

    total = conn.execute(text("SELECT COUNT(*) FROM districts")).scalar_one()
    return LoadStepResult("districts", len(FOUR_DISTRICTS), int(total))


def load_datasets_and_sources(
    conn: Connection,
    registry_path: Path = Path("data/dataset_registry.csv"),
) -> tuple[LoadStepResult, LoadStepResult, dict[str, int]]:
    """Idempotently load ``dataset_sources`` and ``datasets`` from registry CSV."""
    with registry_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    src_stmt = text(
        """
        INSERT INTO dataset_sources (
            publisher, official_source_url, download_url, licence_text, status_label
        )
        VALUES (:publisher, :official_source_url, :download_url, :licence_text, :status_label)
        ON CONFLICT (publisher) DO UPDATE
        SET official_source_url = COALESCE(EXCLUDED.official_source_url, dataset_sources.official_source_url),
            download_url = COALESCE(EXCLUDED.download_url, dataset_sources.download_url),
            licence_text = COALESCE(EXCLUDED.licence_text, dataset_sources.licence_text)
        RETURNING source_id
        """
    )

    ds_stmt = text(
        """
        INSERT INTO datasets (
            dataset_code, source_id, original_filename, sha256,
            file_size_bytes, row_count, archive_path, download_date, validation_status
        )
        VALUES (
            :dataset_code, :source_id, :original_filename, :sha256,
            :file_size_bytes, :row_count, :archive_path, :download_date, :validation_status
        )
        ON CONFLICT (dataset_code) DO UPDATE
        SET source_id = EXCLUDED.source_id,
            original_filename = EXCLUDED.original_filename,
            sha256 = EXCLUDED.sha256,
            file_size_bytes = EXCLUDED.file_size_bytes,
            row_count = EXCLUDED.row_count,
            archive_path = EXCLUDED.archive_path,
            download_date = EXCLUDED.download_date,
            validation_status = EXCLUDED.validation_status
        RETURNING dataset_id
        """
    )

    dataset_id_map: dict[str, int] = {}
    publishers: set[str] = set()
    for row in rows:
        publisher = row["publisher"].strip()
        if row["dataset_code"].strip() == "R3" and publisher == "PENDING VERIFICATION":
            publisher = "IMD (PENDING VERIFICATION)"
        publishers.add(publisher)

        official_url = _null_if_pending_url(row.get("official_source_url"))
        dl_url = _null_if_pending_url(row.get("download_url"))
        licence = _null_if_pending_url(row.get("licence"))
        status_label = "VERIFIED" if (official_url and dl_url and licence) else "PENDING VERIFICATION"

        source_id = conn.execute(
            src_stmt,
            {
                "publisher": publisher,
                "official_source_url": official_url,
                "download_url": dl_url,
                "licence_text": licence,
                "status_label": status_label,
            },
        ).scalar_one()

        dataset_id = conn.execute(
            ds_stmt,
            {
                "dataset_code": row["dataset_code"].strip(),
                "source_id": int(source_id),
                "original_filename": row["original_filename"].strip(),
                "sha256": row["sha256"].strip(),
                "file_size_bytes": int(row["file_size_bytes"]),
                "row_count": int(row["row_count"]),
                "archive_path": row["archive_path"].strip(),
                "download_date": _null_if_pending_date(row.get("download_date")),
                "validation_status": row["validation_status"].strip(),
            },
        ).scalar_one()
        dataset_id_map[row["dataset_code"].strip()] = int(dataset_id)

    src_total = conn.execute(text("SELECT COUNT(*) FROM dataset_sources")).scalar_one()
    ds_total = conn.execute(text("SELECT COUNT(*) FROM datasets")).scalar_one()
    return (
        LoadStepResult("dataset_sources", len(publishers), int(src_total)),
        LoadStepResult("datasets", len(rows), int(ds_total)),
        dataset_id_map,
    )


def load_data_quality_reports(
    conn: Connection,
    dataset_id_map: dict[str, int],
    quality_csv_path: Path = Path("data/validation/data_quality_reports.csv"),
) -> LoadStepResult:
    """Idempotently load ``data_quality_reports`` from Phase B CSV output."""
    with quality_csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    stmt = text(
        """
        INSERT INTO data_quality_reports (
            dataset_id, generated_at, metric, scope, value, detail
        )
        VALUES (
            :dataset_id, :generated_at, :metric, :scope, :value, CAST(:detail AS JSONB)
        )
        ON CONFLICT (dataset_id, metric, scope) DO UPDATE
        SET generated_at = EXCLUDED.generated_at,
            value = EXCLUDED.value,
            detail = EXCLUDED.detail
        """
    )

    params = []
    for row in rows:
        code = row["dataset_code"].strip()
        if code not in dataset_id_map:
            raise KeyError(f"Unknown dataset_code in quality report: {code}")
        raw_val = row.get("value", "").strip()
        raw_detail = row.get("detail", "").strip()
        params.append(
            {
                "dataset_id": dataset_id_map[code],
                "generated_at": row["generated_at"].strip(),
                "metric": row["metric"].strip(),
                "scope": row["scope"].strip(),
                "value": float(raw_val) if raw_val else None,
                "detail": raw_detail if raw_detail else None,
            }
        )

    if params:
        conn.execute(stmt, params)

    total = conn.execute(text("SELECT COUNT(*) FROM data_quality_reports")).scalar_one()
    return LoadStepResult("data_quality_reports", len(rows), int(total))


def load_monitoring_stations(
    conn: Connection,
    staged_df: pd.DataFrame,
    key_config: StationKeyConfig | None = None,
) -> tuple[LoadStepResult, dict[str, int]]:
    """Derive unique station rows using ``key_config`` and upsert ``monitoring_stations``."""
    cfg = key_config or StationKeyConfig()
    district_rows = conn.execute(text("SELECT name, district_id FROM districts")).all()
    district_map = {str(name): int(did) for name, did in district_rows}

    work = staged_df.copy()
    work["db_station_key"] = [
        resolve_db_station_key(net, skey, scode, cfg)
        for net, skey, scode in zip(
            work["network"],
            work["station_key"],
            work["station_code"],
            strict=True,
        )
    ]

    priority_rank = {code: idx for idx, code in enumerate(cfg.dataset_priority)}
    work["_prio"] = work["dataset_code"].map(lambda c: priority_rank.get(c, 999))
    work = work.sort_values(["_prio", "source_row"], kind="mergesort")
    unique_stations = work.drop_duplicates(subset=["db_station_key"], keep="first")

    stmt = text(
        """
        INSERT INTO monitoring_stations (
            station_key, network, station_name, district_id,
            tehsil, village, geom, well_type, well_use,
            aquifer_type, major_aquifer, well_depth_m
        )
        VALUES (
            :station_key, :network, :station_name, :district_id,
            :tehsil, :village,
            CASE
                WHEN CAST(:lon AS DOUBLE PRECISION) IS NOT NULL
                 AND CAST(:lat AS DOUBLE PRECISION) IS NOT NULL
                THEN ST_SetSRID(
                    ST_MakePoint(
                        CAST(:lon AS DOUBLE PRECISION),
                        CAST(:lat AS DOUBLE PRECISION)
                    ),
                    4326
                )
                ELSE NULL
            END,
            :well_type, :well_use, :aquifer_type, :major_aquifer, :well_depth_m
        )
        ON CONFLICT (station_key) DO UPDATE
        SET network = EXCLUDED.network,
            station_name = COALESCE(EXCLUDED.station_name, monitoring_stations.station_name),
            district_id = EXCLUDED.district_id,
            tehsil = COALESCE(EXCLUDED.tehsil, monitoring_stations.tehsil),
            village = COALESCE(EXCLUDED.village, monitoring_stations.village),
            geom = COALESCE(EXCLUDED.geom, monitoring_stations.geom),
            well_type = COALESCE(EXCLUDED.well_type, monitoring_stations.well_type),
            well_use = COALESCE(EXCLUDED.well_use, monitoring_stations.well_use),
            aquifer_type = COALESCE(EXCLUDED.aquifer_type, monitoring_stations.aquifer_type),
            major_aquifer = COALESCE(EXCLUDED.major_aquifer, monitoring_stations.major_aquifer),
            well_depth_m = COALESCE(EXCLUDED.well_depth_m, monitoring_stations.well_depth_m)
        """
    )

    def _clean_opt(val: object) -> str | None:
        if val is None or pd.isna(val):
            return None
        s = str(val).strip()
        return s if s else None

    params = []
    for row in unique_stations.itertuples(index=False):
        dist_id = district_map[str(row.district)]
        lat_val = None if pd.isna(row.latitude) else float(row.latitude)
        lon_val = None if pd.isna(row.longitude) else float(row.longitude)
        wd_val = None if pd.isna(row.well_depth_m) else float(row.well_depth_m)
        params.append(
            {
                "station_key": str(row.db_station_key),
                "network": str(row.network),
                "station_name": _clean_opt(row.station_name_raw),
                "district_id": dist_id,
                "tehsil": _clean_opt(row.tehsil),
                "village": _clean_opt(row.village),
                "lat": lat_val,
                "lon": lon_val,
                "well_type": _clean_opt(row.well_type),
                "well_use": _clean_opt(row.well_use),
                "aquifer_type": _clean_opt(row.aquifer_type),
                "major_aquifer": _clean_opt(row.major_aquifer),
                "well_depth_m": wd_val,
            }
        )

    if params:
        conn.execute(stmt, params)

    station_rows = conn.execute(
        text("SELECT station_key, station_id FROM monitoring_stations")
    ).all()
    station_id_map = {str(sk): int(sid) for sk, sid in station_rows}
    return (
        LoadStepResult("monitoring_stations", len(unique_stations), len(station_id_map)),
        station_id_map,
    )


def load_groundwater_observations(
    conn: Connection,
    staged_df: pd.DataFrame,
    station_id_map: dict[str, int],
    dataset_id_map: dict[str, int],
    key_config: StationKeyConfig | None = None,
) -> LoadStepResult:
    """Idempotently bulk-load all staged groundwater rows into ``groundwater_observations``.

    Uses a transaction-scoped ``TEMP TABLE`` + PostgreSQL ``COPY`` followed by
    ``INSERT ... ON CONFLICT (station_id, observed_at, dataset_id, source_row) DO UPDATE``
    (updating ``raw_district`` only when changed) so all 417,053 rows load quickly,
    transactionally, idempotently, and without deletions.
    """
    cfg = key_config or StationKeyConfig()
    db_keys = [
        resolve_db_station_key(net, skey, scode, cfg)
        for net, skey, scode in zip(
            staged_df["network"],
            staged_df["station_key"],
            staged_df["station_code"],
            strict=True,
        )
    ]
    station_ids = [station_id_map[k] for k in db_keys]
    dataset_ids = [dataset_id_map[str(c)] for c in staged_df["dataset_code"]]

    load_frame = pd.DataFrame(
        {
            "station_id": station_ids,
            "dataset_id": dataset_ids,
            "source_row": staged_df["source_row"].astype("int64"),
            "observed_at": staged_df["observed_at"].astype(str),
            "depth_bgl_m": staged_df["depth_bgl_m"],
            "raw_value": staged_df["raw_value_m"].where(staged_df["raw_value_m"].notna(), None),
            "raw_district": staged_df["district"].where(staged_df["district"].notna(), None),
            "quality_flag": staged_df["quality_flag"].astype("int64"),
        }
    )

    buf = io.StringIO()
    load_frame.to_csv(buf, index=False, header=False, na_rep="\\N")
    buf.seek(0)

    raw_conn = conn.connection
    with raw_conn.cursor() as cur:
        cur.execute("DROP TABLE IF EXISTS pg_temp._tmp_gw_obs")
        cur.execute(
            """
            CREATE TEMP TABLE _tmp_gw_obs (
                station_id BIGINT NOT NULL,
                dataset_id INTEGER NOT NULL,
                source_row INTEGER NOT NULL,
                observed_at TIMESTAMP NOT NULL,
                depth_bgl_m NUMERIC(7, 2),
                raw_value TEXT,
                raw_district TEXT,
                quality_flag SMALLINT NOT NULL
            ) ON COMMIT DROP
            """
        )
        with cur.copy(
            "COPY _tmp_gw_obs (station_id, dataset_id, source_row, observed_at, depth_bgl_m, raw_value, raw_district, quality_flag) "
            "FROM STDIN WITH (FORMAT csv, NULL '\\N')"
        ) as copy:
            copy.write(buf.getvalue())

        cur.execute(
            """
            INSERT INTO groundwater_observations (
                station_id, dataset_id, source_row, observed_at,
                depth_bgl_m, raw_value, raw_district, quality_flag
            )
            SELECT
                station_id, dataset_id, source_row, observed_at,
                depth_bgl_m, raw_value, raw_district, quality_flag
            FROM _tmp_gw_obs
            ON CONFLICT (station_id, observed_at, dataset_id, source_row) DO UPDATE
            SET raw_district = EXCLUDED.raw_district
            WHERE groundwater_observations.raw_district IS DISTINCT FROM EXCLUDED.raw_district
            """
        )

    total = conn.execute(text("SELECT COUNT(*) FROM groundwater_observations")).scalar_one()
    return LoadStepResult("groundwater_observations", len(load_frame), int(total))


def run_phase_c_etl(
    engine: Engine | None = None,
    schema_path: Path = Path("sql/schema.sql"),
    registry_path: Path = Path("data/dataset_registry.csv"),
    quality_csv_path: Path = Path("data/validation/data_quality_reports.csv"),
    staged_csv_path: Path = Path("data/staging/groundwater_4districts.csv"),
    key_config: StationKeyConfig | None = None,
) -> list[LoadStepResult]:
    """Apply schema and run full transactional Phase C ETL into PostgreSQL+PostGIS."""
    db_engine = engine or create_db_engine()
    apply_schema(db_engine, schema_path=schema_path)

    staged_df = pd.read_csv(
        staged_csv_path,
        dtype={
            "station_code": str,
            "station_name_raw": str,
            "station_name_clean": str,
            "district": str,
            "raw_value_m": str,
            "tehsil": str,
            "village": str,
            "well_type": str,
            "well_use": str,
            "aquifer_type": str,
            "major_aquifer": str,
        },
        low_memory=False,
    )

    with db_engine.begin() as conn:
        dist_res = seed_districts(conn)
        src_res, ds_res, dataset_id_map = load_datasets_and_sources(conn, registry_path=registry_path)
        qr_res = load_data_quality_reports(conn, dataset_id_map, quality_csv_path=quality_csv_path)
        st_res, station_id_map = load_monitoring_stations(conn, staged_df, key_config=key_config)
        obs_res = load_groundwater_observations(
            conn,
            staged_df,
            station_id_map=station_id_map,
            dataset_id_map=dataset_id_map,
            key_config=key_config,
        )

    return [dist_res, src_res, ds_res, qr_res, st_res, obs_res]


def main() -> int:
    """CLI entry point to execute Phase C schema creation and ETL load."""
    results = run_phase_c_etl()
    print("Phase C ETL completed successfully:")
    for step in results:
        print(
            f"  {step.table_name}: input={step.input_rows:,}, "
            f"db_total={step.db_rows_total:,}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
