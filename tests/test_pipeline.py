"""
test_pipeline.py — NHS Mental Health Analytics Pipeline Tests

Tests for sample_data.py functions:
- Data generation correctness
- Schema validation
- Data quality check logic
- SQLite DB schema and population
- SQL join query execution

Aligned with NHS MHSDS data standards and IAPT outcome reporting requirements.
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

# Ensure POC_Project root is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from sample_data import (
    MENTAL_HEALTH_ICD10,
    SERVICE_TYPES,
    generate_bed_occupancy,
    generate_iapt_outcomes,
    generate_mental_health_referrals,
    init_db,
    populate_db,
    run_data_quality_checks,
    setup_demo,
)


# ── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def referrals():
    return generate_mental_health_referrals(n=200)


@pytest.fixture(scope="module")
def iapt_outcomes(referrals):
    return generate_iapt_outcomes(referrals)


@pytest.fixture(scope="module")
def occupancy():
    return generate_bed_occupancy(n_weeks=52)


@pytest.fixture(scope="module")
def quality_checks(referrals):
    return run_data_quality_checks(referrals)


@pytest.fixture(scope="module")
def db_conn(tmp_path_factory, referrals, iapt_outcomes, occupancy, quality_checks):
    db_path = str(tmp_path_factory.mktemp("db") / "test_mh.db")
    conn = init_db(db_path)
    populate_db(conn, referrals, iapt_outcomes, occupancy, quality_checks)
    yield conn
    conn.close()


# ── Tests: referrals ─────────────────────────────────────────────────────────

def test_referrals_count(referrals):
    """generate_mental_health_referrals returns exactly 200 rows."""
    assert len(referrals) == 200


def test_referrals_schema(referrals):
    """Referrals DataFrame contains all required MHSDS-aligned columns."""
    required_columns = {
        "patient_id",
        "referral_date",
        "service_type",
        "diagnosis_code",
        "waiting_days",
        "outcome",
        "discharge_reason",
        "trust_team",
        "icd10_code",
    }
    assert required_columns.issubset(set(referrals.columns)), (
        f"Missing columns: {required_columns - set(referrals.columns)}"
    )


def test_patient_ids_unique(referrals):
    """All patient IDs must be unique (no duplicate referrals)."""
    assert referrals["patient_id"].duplicated().sum() == 0


def test_referrals_valid_service_types(referrals):
    """All service_type values must be from the known NHS service list."""
    invalid = set(referrals["service_type"].unique()) - set(SERVICE_TYPES)
    assert len(invalid) == 0, f"Unknown service types: {invalid}"


def test_referrals_valid_icd10_codes(referrals):
    """All ICD-10 codes must be from the mental health ICD-10 mapping."""
    invalid = set(referrals["icd10_code"].unique()) - set(MENTAL_HEALTH_ICD10.keys())
    assert len(invalid) == 0, f"Invalid ICD-10 codes: {invalid}"


def test_referrals_waiting_days_non_negative(referrals):
    """Waiting days must be >= 0 for all referrals."""
    assert (referrals["waiting_days"] >= 0).all()


# ── Tests: IAPT outcomes ─────────────────────────────────────────────────────

def test_iapt_outcomes_generated(iapt_outcomes):
    """IAPT outcomes DataFrame is non-empty and has rows."""
    assert len(iapt_outcomes) > 0


def test_iapt_outcomes_schema(iapt_outcomes):
    """IAPT outcomes contains all required NHS IAPT reporting columns."""
    required = {"patient_id", "session_count", "phq9_start", "phq9_end",
                "gad7_start", "gad7_end", "recovery_flag"}
    assert required.issubset(set(iapt_outcomes.columns))


def test_iapt_recovery_flag_binary(iapt_outcomes):
    """Recovery flag must be binary (0 or 1) — NHS IAPT standard."""
    assert set(iapt_outcomes["recovery_flag"].unique()).issubset({0, 1})


def test_iapt_phq9_scores_in_range(iapt_outcomes):
    """PHQ-9 scores (0-27) must be within valid NHS IAPT scoring range."""
    assert iapt_outcomes["phq9_start"].between(0, 27).all()
    assert iapt_outcomes["phq9_end"].between(0, 27).all()


def test_iapt_gad7_scores_in_range(iapt_outcomes):
    """GAD-7 scores (0-21) must be within valid NHS IAPT scoring range."""
    assert iapt_outcomes["gad7_start"].between(0, 21).all()
    assert iapt_outcomes["gad7_end"].between(0, 21).all()


# ── Tests: bed occupancy ──────────────────────────────────────────────────────

def test_bed_occupancy_generated(occupancy):
    """Bed occupancy DataFrame is non-empty."""
    assert len(occupancy) > 0


def test_bed_occupancy_schema(occupancy):
    """Bed occupancy has all required columns."""
    required = {"week_start", "ward_name", "capacity", "occupied", "occupancy_rate"}
    assert required.issubset(set(occupancy.columns))


def test_occupancy_rate_bounded(occupancy):
    """Occupancy rate must be between 0 and 1 (0% to 100%)."""
    assert occupancy["occupancy_rate"].between(0.0, 1.0).all(), (
        f"Out-of-range occupancy rates: {occupancy[~occupancy['occupancy_rate'].between(0,1)]}"
    )


def test_bed_occupancy_52_weeks(occupancy):
    """Bed occupancy should cover 52 weeks across all wards."""
    weeks_per_ward = occupancy.groupby("ward_name")["week_start"].nunique()
    assert (weeks_per_ward == 52).all()


# ── Tests: data quality checks ────────────────────────────────────────────────

def test_data_quality_checks(quality_checks):
    """Data quality checks returns a DataFrame with check_name, result, count columns."""
    assert isinstance(quality_checks, pd.DataFrame)
    assert "check_name" in quality_checks.columns
    assert "result" in quality_checks.columns
    assert "count" in quality_checks.columns


def test_data_quality_result_values(quality_checks):
    """Quality check results must only contain PASS or FAIL."""
    assert set(quality_checks["result"].unique()).issubset({"PASS", "FAIL"})


def test_data_quality_at_least_five_checks(quality_checks):
    """At least 5 data quality checks must be run."""
    assert len(quality_checks) >= 5


# ── Tests: SQLite DB schema ───────────────────────────────────────────────────

def test_db_schema(db_conn):
    """Database must contain all 4 required NHS analytics tables."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cursor.fetchall()}
    required_tables = {"referrals", "iapt_outcomes", "bed_occupancy", "data_quality_log"}
    assert required_tables.issubset(tables), f"Missing tables: {required_tables - tables}"


def test_db_referrals_count(db_conn):
    """Referrals table in DB must have 200 rows."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM referrals")
    count = cursor.fetchone()[0]
    assert count == 200


def test_db_iapt_count(db_conn, iapt_outcomes):
    """IAPT outcomes table row count must match generated DataFrame."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM iapt_outcomes")
    count = cursor.fetchone()[0]
    assert count == len(iapt_outcomes)


def test_db_quality_log_populated(db_conn):
    """Data quality log table must contain at least 5 rows."""
    cursor = db_conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM data_quality_log")
    count = cursor.fetchone()[0]
    assert count >= 5


def test_sql_join_query(db_conn):
    """SQL JOIN between referrals and iapt_outcomes must execute and return rows."""
    query = """
        SELECT
            r.patient_id,
            r.service_type,
            r.waiting_days,
            i.phq9_start,
            i.phq9_end,
            i.recovery_flag
        FROM referrals r
        INNER JOIN iapt_outcomes i ON r.patient_id = i.patient_id
        WHERE r.service_type = 'IAPT / Talking Therapies'
        LIMIT 10;
    """
    result = pd.read_sql_query(query, db_conn)
    assert len(result) > 0, "SQL JOIN returned no results"
    assert "patient_id" in result.columns
    assert "recovery_flag" in result.columns
