"""Read-only raw CSV archiving and SHA-256 dataset registry builder.

Implements FR-01/FR-02/FR-03/FR-04/FR-05 (chunked streaming, SHA-256 hashing,
metadata registration without modifying raw files) and supports TC-01 / TC-02.
"""

from __future__ import annotations

import csv
import hashlib
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

PENDING_LABEL = "PENDING VERIFICATION"
CHUNK_SIZE_BYTES = 1024 * 1024  # 1 MiB streaming buffer

KNOWN_DATASETS: dict[str, tuple[str, str]] = {
    "ground_water_level_man_tamilnadu_sf_1970_2026.csv": ("G1", "Tamil Nadu SW GW"),
    "ground_water_level_tel_tamilnadu_sf_1992_2026.csv": ("G2", "Tamil Nadu SW GW"),
    "gwl_manual_quarterly_cgwb_tn_1991_2020.csv": ("G3", "CGWB"),
    "gwl_manual_quarterly_cgwb_tn_2021_2025.csv": ("G4", "CGWB"),
    "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv": ("G5", "Tamil Nadu SW GW"),
    "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv": ("G6", "Tamil Nadu SW GW"),
    "rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv": ("R1", "Tamil Nadu SW GW"),
    "rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv": ("R2", "Tamil Nadu SW GW"),
    "rainfall_districtwise_daily_imd.csv": ("R3", PENDING_LABEL),
}

REGISTRY_COLUMNS = [
    "dataset_code",
    "original_filename",
    "sha256",
    "file_size_bytes",
    "row_count",
    "archive_path",
    "publisher",
    "official_source_url",
    "download_url",
    "download_date",
    "licence",
    "validation_status",
    "registered_at",
]


@dataclass(frozen=True)
class DatasetRecord:
    """Provenance record for one archived raw CSV file.

    Attributes:
        dataset_code: Short SRS identifier (e.g. ``G1``..``G6``, ``R1``..``R3``) or stem.
        original_filename: Exact filename inside the raw archive directory.
        sha256: Lowercase hex SHA-256 digest of the raw file bytes.
        file_size_bytes: File size in bytes.
        row_count: Number of CSV data rows (header row excluded).
        archive_path: Relative or resolved path string to the archived file.
        publisher: Agency/publisher name or ``PENDING VERIFICATION``.
        official_source_url: Official portal page URL (manual entry, FR-04).
        download_url: Direct download URL (manual entry, FR-04).
        download_date: ISO date ``YYYY-MM-DD`` of download (manual entry, FR-04).
        licence: Publisher licence/attribution terms (manual entry, FR-04).
        validation_status: SRS Section 13 validation status label.
        registered_at: ISO 8601 UTC timestamp when registered.
    """

    dataset_code: str
    original_filename: str
    sha256: str
    file_size_bytes: int
    row_count: int
    archive_path: str
    publisher: str
    official_source_url: str
    download_url: str
    download_date: str
    licence: str
    validation_status: str
    registered_at: str


def compute_sha256(file_path: Path, chunk_size: int = CHUNK_SIZE_BYTES) -> str:
    """Compute SHA-256 hex digest of a file using streaming reads.

    Args:
        file_path: Path to an existing readable file.
        chunk_size: Read buffer size in bytes (default 1 MiB).

    Returns:
        64-character lowercase hexadecimal SHA-256 digest.
    """
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def count_csv_data_rows(file_path: Path) -> int:
    """Count data rows in a CSV file excluding the header row.

    Uses ``csv.reader`` so quoted fields containing embedded newlines (such as
    multi-line headers in ``R3``) are counted accurately in constant memory.

    Args:
        file_path: Path to a CSV file.

    Returns:
        Integer count of non-header CSV records (>= 0).
    """
    with file_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        reader = csv.reader(handle)
        try:
            next(reader)
        except StopIteration:
            return 0
        return sum(1 for _ in reader)


def list_raw_csvs(raw_dir: Path) -> list[Path]:
    """List only top-level ``*.csv`` files inside ``raw_dir`` sorted by name.

    Args:
        raw_dir: Path to the read-only raw archive directory.

    Returns:
        Sorted list of ``Path`` objects for regular ``.csv`` files.
    """
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw archive directory does not exist: {raw_dir}")
    return sorted(
        path
        for path in raw_dir.iterdir()
        if path.is_file() and path.suffix.lower() == ".csv"
    )


def _load_existing_registry(registry_path: Path) -> dict[str, dict[str, str]]:
    """Load existing registry rows keyed by ``original_filename`` if present."""
    if not registry_path.exists():
        return {}
    with registry_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return {
            row["original_filename"]: row
            for row in reader
            if row.get("original_filename")
        }


def _preserve_manual_field(
    existing_row: dict[str, str] | None,
    field: str,
    default: str = PENDING_LABEL,
) -> str:
    """Keep user-entered metadata when re-registering an unchanged file."""
    if existing_row is None:
        return default
    value = (existing_row.get(field) or "").strip()
    return value if value else default


def build_dataset_record(
    csv_path: Path,
    existing_row: dict[str, str] | None = None,
    timestamp_utc: str | None = None,
) -> DatasetRecord:
    """Build a provenance ``DatasetRecord`` for a single raw CSV file.

    Args:
        csv_path: Path to a CSV file inside ``raw/``.
        existing_row: Optional previously registered row for preserving manual metadata.
        timestamp_utc: Optional ISO 8601 UTC timestamp string.

    Returns:
        Populated ``DatasetRecord`` instance with SHA-256, byte size, and row count.
    """
    filename = csv_path.name
    default_code, default_publisher = KNOWN_DATASETS.get(
        filename, (csv_path.stem, PENDING_LABEL)
    )
    sha256_hex = compute_sha256(csv_path)
    size_bytes = csv_path.stat().st_size
    row_count = count_csv_data_rows(csv_path)

    same_file = existing_row is not None and existing_row.get("sha256") == sha256_hex
    prior = existing_row if same_file else None

    reg_time = timestamp_utc or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return DatasetRecord(
        dataset_code=_preserve_manual_field(prior, "dataset_code", default_code),
        original_filename=filename,
        sha256=sha256_hex,
        file_size_bytes=size_bytes,
        row_count=row_count,
        archive_path=f"raw/{filename}",
        publisher=_preserve_manual_field(prior, "publisher", default_publisher),
        official_source_url=_preserve_manual_field(prior, "official_source_url"),
        download_url=_preserve_manual_field(prior, "download_url"),
        download_date=_preserve_manual_field(prior, "download_date"),
        licence=_preserve_manual_field(prior, "licence"),
        validation_status=_preserve_manual_field(prior, "validation_status"),
        registered_at=reg_time,
    )


def register_raw_archive(
    raw_dir: Path = Path("raw"),
    registry_path: Path = Path("data/dataset_registry.csv"),
    reject_existing: bool = False,
) -> list[DatasetRecord]:
    """Scan ``raw/*.csv`` read-only and write provenance records to ``registry_path``.

    Only top-level ``*.csv`` files inside ``raw_dir`` are read. Files in
    ``raw_dir`` are never modified. Manual FR-04 fields in an existing registry
    are preserved when the SHA-256 hash matches.

    Args:
        raw_dir: Directory containing read-only original CSV files.
        registry_path: Output CSV path (default ``data/dataset_registry.csv``).
        reject_existing: If True, raise ``ValueError`` when a file with the same
            SHA-256 is already present in ``registry_path`` (supports TC-02).

    Returns:
        List of ``DatasetRecord`` entries written to ``registry_path``.
    """
    csv_files = list_raw_csvs(raw_dir)
    existing = _load_existing_registry(registry_path)

    if reject_existing:
        existing_hashes = {row.get("sha256") for row in existing.values()}
        for csv_path in csv_files:
            file_hash = compute_sha256(csv_path)
            if file_hash in existing_hashes:
                raise ValueError(
                    f"Duplicate archive import rejected for {csv_path.name} "
                    f"(sha256={file_hash})"
                )

    records = [
        build_dataset_record(csv_path, existing_row=existing.get(csv_path.name))
        for csv_path in csv_files
    ]

    registry_path.parent.mkdir(parents=True, exist_ok=True)
    with registry_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REGISTRY_COLUMNS)
        writer.writeheader()
        for record in records:
            writer.writerow(asdict(record))

    return records


def main() -> int:
    """CLI entry point to register all CSV files in ``raw/``."""
    records = register_raw_archive()
    print(f"Registered {len(records)} raw CSV file(s) -> data/dataset_registry.csv")
    for rec in records:
        print(
            f"  [{rec.dataset_code}] {rec.original_filename}: "
            f"{rec.row_count:,} rows, {rec.file_size_bytes:,} bytes, "
            f"sha256={rec.sha256[:12]}..."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
