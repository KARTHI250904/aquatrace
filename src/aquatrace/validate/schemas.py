"""Dataset schemas, mandatory column rules, and unit declarations (FR-06, FR-08)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

PENDING_VERIFICATION = "PENDING VERIFICATION"

G1_G2_COLUMNS: tuple[str, ...] = (
    "Station Code",
    "Station Name",
    "Agency",
    "State",
    "District",
    "Tehsil",
    "Village",
    "Latitude",
    "Longitude",
    "Well Type",
    "Well Use",
    "Well Depth",
    "Aquifer Type",
    "Major Aquifer",
    "Data Acquisition Time",
    "Ground Water Level",
)

G3_G6_COLUMNS: tuple[str, ...] = (
    "SlNo",
    "Station",
    "Agency",
    "State LGD Code",
    "State",
    "District LGD Code",
    "District",
    "Tehsil",
    "Block",
    "Village",
    "River",
    "Basin",
    "Tributary",
    "Subtributary",
    "SubSubtributary",
    "Local River",
    "Latitude",
    "Longitude",
    "RL_MSL",
    "Data Acquisition Time",
    "Groundwater Level Quarterly Manual (meter)",
)

R1_R2_COLUMNS: tuple[str, ...] = (
    "SlNo",
    "Station",
    "Agency",
    "State LGD Code",
    "State",
    "District LGD Code",
    "District",
    "Tehsil",
    "Block",
    "Village",
    "River",
    "Basin",
    "Tributary",
    "Subtributary",
    "SubSubtributary",
    "Local River",
    "Latitude",
    "Longitude",
    "Data Acquisition Time",
    "Manual Daily Rainfall (mm)",
)

R3_COLUMNS: tuple[str, ...] = (
    "State",
    "District",
    "Date",
    "Daily Actual",
    "Daily Normal",
    "Daily Departure Per",
    "Daily Category",
    "Week Date",
    "Weekly \nActual",
    "Weekly Normal",
    "Weekly Departure Per",
    "Weekly Category",
    "Cumulative Date",
    "Cumulative Actual",
    "Cumulative Normal",
    "Cumulative Departue Per",
    "Cumulative \nCategory",
    "Monthly Date",
    "Monthly Acutual",
    "Monthly Normal",
    "Monthly \nDeparture Per",
    "Monthly Category",
)


@dataclass(frozen=True)
class DatasetSpec:
    """Validation specification for one raw CSV dataset.

    Attributes:
        dataset_code: SRS code (``G1``..``G6``, ``R1``..``R3``).
        original_filename: Expected filename inside ``raw/``.
        category: Dataset category label.
        expected_columns: Complete expected header tuple from the inspected schema.
        mandatory_columns: Columns required for processing/validation (FR-06).
        date_column: Column holding observation date/timestamp strings.
        explicit_date_formats: Explicit ``strptime`` formats tried without guessing (FR-07).
        value_column: Target measurement column (depth in m or rainfall in mm).
        declared_unit: Unit stated in column header or ``PENDING VERIFICATION`` (FR-08).
        unit_status: ``VERIFIED`` when declared in header, else ``PENDING VERIFICATION``.
        station_column: Column holding station name/label, or ``None`` for district files.
        station_code_column: Column holding station code if present.
        lat_column: Latitude column name or ``None``.
        lon_column: Longitude column name or ``None``.
        well_depth_column: Well depth column name or ``None``.
        is_groundwater: True for groundwater datasets, False for rainfall datasets.
    """

    dataset_code: str
    original_filename: str
    category: str
    expected_columns: tuple[str, ...]
    mandatory_columns: tuple[str, ...]
    date_column: str
    explicit_date_formats: tuple[str, ...]
    value_column: str
    declared_unit: str
    unit_status: str
    station_column: str | None
    station_code_column: str | None
    lat_column: str | None
    lon_column: str | None
    well_depth_column: str | None
    is_groundwater: bool


@dataclass(frozen=True)
class ColumnCheckResult:
    """Outcome of mandatory and expected column validation (FR-06, TC-03).

    Attributes:
        passed: True if all mandatory columns are present.
        missing_mandatory: Mandatory column names absent from the CSV header.
        missing_expected: Expected non-mandatory column names absent from header.
        unexpected_columns: Columns present in header but not in ``expected_columns``.
    """

    passed: bool
    missing_mandatory: tuple[str, ...]
    missing_expected: tuple[str, ...]
    unexpected_columns: tuple[str, ...]


DATASET_SPECS: dict[str, DatasetSpec] = {
    "ground_water_level_man_tamilnadu_sf_1970_2026.csv": DatasetSpec(
        dataset_code="G1",
        original_filename="ground_water_level_man_tamilnadu_sf_1970_2026.csv",
        category="Groundwater, manual",
        expected_columns=G1_G2_COLUMNS,
        mandatory_columns=(
            "Station Code",
            "Station Name",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Ground Water Level",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M"),
        value_column="Ground Water Level",
        declared_unit=PENDING_VERIFICATION,
        unit_status=PENDING_VERIFICATION,
        station_column="Station Name",
        station_code_column="Station Code",
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column="Well Depth",
        is_groundwater=True,
    ),
    "ground_water_level_tel_tamilnadu_sf_1992_2026.csv": DatasetSpec(
        dataset_code="G2",
        original_filename="ground_water_level_tel_tamilnadu_sf_1992_2026.csv",
        category="Groundwater, telemetry",
        expected_columns=G1_G2_COLUMNS,
        mandatory_columns=(
            "Station Code",
            "Station Name",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Ground Water Level",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M:%S", "%d-%m-%Y %H:%M"),
        value_column="Ground Water Level",
        declared_unit=PENDING_VERIFICATION,
        unit_status=PENDING_VERIFICATION,
        station_column="Station Name",
        station_code_column="Station Code",
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column="Well Depth",
        is_groundwater=True,
    ),
    "gwl_manual_quarterly_cgwb_tn_1991_2020.csv": DatasetSpec(
        dataset_code="G3",
        original_filename="gwl_manual_quarterly_cgwb_tn_1991_2020.csv",
        category="Groundwater, manual",
        expected_columns=G3_G6_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Groundwater Level Quarterly Manual (meter)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Groundwater Level Quarterly Manual (meter)",
        declared_unit="metre (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=True,
    ),
    "gwl_manual_quarterly_cgwb_tn_2021_2025.csv": DatasetSpec(
        dataset_code="G4",
        original_filename="gwl_manual_quarterly_cgwb_tn_2021_2025.csv",
        category="Groundwater, manual",
        expected_columns=G3_G6_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Groundwater Level Quarterly Manual (meter)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Groundwater Level Quarterly Manual (meter)",
        declared_unit="metre (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=True,
    ),
    "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv": DatasetSpec(
        dataset_code="G5",
        original_filename="gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1950_1990.csv",
        category="Groundwater, manual",
        expected_columns=G3_G6_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Groundwater Level Quarterly Manual (meter)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Groundwater Level Quarterly Manual (meter)",
        declared_unit="metre (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=True,
    ),
    "gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv": DatasetSpec(
        dataset_code="G6",
        original_filename="gwl_manual_quarterly_tamil-nadu-sw-gw_tn_1991_2020.csv",
        category="Groundwater, manual",
        expected_columns=G3_G6_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Groundwater Level Quarterly Manual (meter)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Groundwater Level Quarterly Manual (meter)",
        declared_unit="metre (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=True,
    ),
    "rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv": DatasetSpec(
        dataset_code="R1",
        original_filename="rainfall_manual_daily_tamil-nadu-sw-gw_tn_1961_1990.csv",
        category="Rainfall, station daily",
        expected_columns=R1_R2_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Manual Daily Rainfall (mm)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Manual Daily Rainfall (mm)",
        declared_unit="mm (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=False,
    ),
    "rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv": DatasetSpec(
        dataset_code="R2",
        original_filename="rainfall_manual_daily_tamil-nadu-sw-gw_tn_1991_2020.csv",
        category="Rainfall, station daily",
        expected_columns=R1_R2_COLUMNS,
        mandatory_columns=(
            "Station",
            "State",
            "District",
            "Latitude",
            "Longitude",
            "Data Acquisition Time",
            "Manual Daily Rainfall (mm)",
        ),
        date_column="Data Acquisition Time",
        explicit_date_formats=("%d-%m-%Y %H:%M", "%d-%m-%Y %H:%M:%S"),
        value_column="Manual Daily Rainfall (mm)",
        declared_unit="mm (header)",
        unit_status="VERIFIED",
        station_column="Station",
        station_code_column=None,
        lat_column="Latitude",
        lon_column="Longitude",
        well_depth_column=None,
        is_groundwater=False,
    ),
    "rainfall_districtwise_daily_imd.csv": DatasetSpec(
        dataset_code="R3",
        original_filename="rainfall_districtwise_daily_imd.csv",
        category="Rainfall, district daily",
        expected_columns=R3_COLUMNS,
        mandatory_columns=(
            "State",
            "District",
            "Date",
            "Daily Actual",
        ),
        date_column="Date",
        explicit_date_formats=("%Y-%m-%d", "%d-%m-%Y"),
        value_column="Daily Actual",
        declared_unit=PENDING_VERIFICATION,
        unit_status=PENDING_VERIFICATION,
        station_column=None,
        station_code_column=None,
        lat_column=None,
        lon_column=None,
        well_depth_column=None,
        is_groundwater=False,
    ),
}


def check_mandatory_columns(
    columns: Sequence[str],
    spec: DatasetSpec,
) -> ColumnCheckResult:
    """Verify that all mandatory columns in ``spec`` appear in ``columns``.

    Args:
        columns: Column names observed in the CSV header.
        spec: Dataset schema specification.

    Returns:
        ``ColumnCheckResult`` listing any missing mandatory/expected or extra columns.
    """
    observed = set(columns)
    missing_mandatory = tuple(c for c in spec.mandatory_columns if c not in observed)
    missing_expected = tuple(
        c
        for c in spec.expected_columns
        if c not in observed and c not in missing_mandatory
    )
    expected_set = set(spec.expected_columns)
    unexpected = tuple(c for c in columns if c not in expected_set)
    return ColumnCheckResult(
        passed=(len(missing_mandatory) == 0),
        missing_mandatory=missing_mandatory,
        missing_expected=missing_expected,
        unexpected_columns=unexpected,
    )
