"""
sample_data.py — NHS Mental Health Analytics Pipeline
Generates synthetic data for mental health service analysis.
Demonstrates MHSDS-aligned data structures for Oxford Health NHS FT.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

DB_PATH = "mh_analytics.db"

# ── ICD-10 codes relevant to NHS mental health services ──────────────────────
MENTAL_HEALTH_ICD10 = {
    "F20": "Schizophrenia",
    "F31": "Bipolar affective disorder",
    "F32": "Depressive episode",
    "F33": "Recurrent depressive disorder",
    "F40": "Phobic anxiety disorders",
    "F41": "Other anxiety disorders",
    "F42": "Obsessive-compulsive disorder",
    "F43": "Reaction to severe stress / PTSD",
    "F60": "Specific personality disorders",
    "F90": "ADHD",
}

SERVICE_TYPES = [
    "IAPT / Talking Therapies",
    "Early Intervention in Psychosis (EIP)",
    "Crisis Resolution and Home Treatment (CRHT)",
    "Community Mental Health Team (CMHT)",
    "Children and Young People (CYPMHS)",
    "Inpatient / Acute",
]

WARD_NAMES = [
    "Fulbrook Ward",
    "Chaseside Ward",
    "Wenric Ward",
    "Linfoot Ward",
    "Cotswold House",
]

TRUST_TEAMS = [
    "Oxfordshire Adult CMHT North",
    "Oxfordshire Adult CMHT South",
    "BaNES Mental Health",
    "Swindon IAPT",
    "Wiltshire Crisis Team",
    "Oxfordshire EIP",
    "CYPMHS Oxfordshire",
]

OUTCOMES = ["Completed", "Stepped Up", "Stepped Down", "Did Not Attend", "Withdrew"]
DISCHARGE_REASONS = ["Recovery", "Mutual Agreement", "Referral On", "Lost to Follow-up", "N/A"]


def generate_mental_health_referrals(n: int = 200, seed: int = 42) -> pd.DataFrame:
    """
    Generate a synthetic mental health referrals DataFrame.

    Columns mirror NHS MHSDS referral data: patient_id, referral_date,
    service_type, diagnosis_code, waiting_days, outcome, discharge_reason,
    trust_team, icd10_code.
    """
    rng = np.random.default_rng(seed)

    patient_ids = [f"P{str(i).zfill(5)}" for i in range(1, n + 1)]
    referral_dates = pd.date_range("2024-04-01", periods=n, freq="1D")[
        rng.integers(0, n, size=n)
    ]

    service_types = rng.choice(SERVICE_TYPES, size=n, p=[0.35, 0.15, 0.15, 0.20, 0.10, 0.05])
    icd10_codes = list(MENTAL_HEALTH_ICD10.keys())
    icd10_selected = rng.choice(icd10_codes, size=n)

    # Waiting times: IAPT target ≤18 weeks, EIP target ≤2 weeks
    waiting_days = np.where(
        service_types == "Early Intervention in Psychosis (EIP)",
        rng.integers(1, 22, size=n),
        np.where(
            service_types == "IAPT / Talking Therapies",
            rng.integers(5, 130, size=n),
            rng.integers(7, 90, size=n),
        ),
    )

    outcomes = rng.choice(OUTCOMES, size=n, p=[0.55, 0.10, 0.15, 0.12, 0.08])
    discharge_reasons = rng.choice(DISCHARGE_REASONS, size=n)
    trust_teams = rng.choice(TRUST_TEAMS, size=n)

    return pd.DataFrame(
        {
            "patient_id": patient_ids,
            "referral_date": pd.to_datetime(referral_dates),
            "service_type": service_types,
            "diagnosis_code": icd10_selected,
            "diagnosis_description": [MENTAL_HEALTH_ICD10[c] for c in icd10_selected],
            "waiting_days": waiting_days.astype(int),
            "outcome": outcomes,
            "discharge_reason": discharge_reasons,
            "trust_team": trust_teams,
            "icd10_code": icd10_selected,
        }
    )


def generate_iapt_outcomes(referrals: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    """
    Generate IAPT/Talking Therapies outcome data (PHQ-9 & GAD-7 scores).

    Produces PHQ-9 and GAD-7 start/end scores and recovery flags per patient,
    aligned with NHS IAPT outcome reporting requirements.
    """
    rng = np.random.default_rng(seed)

    iapt_mask = referrals["service_type"] == "IAPT / Talking Therapies"
    iapt_patients = referrals.loc[iapt_mask, "patient_id"].values

    n = len(iapt_patients)
    session_count = rng.integers(2, 12, size=n)

    # PHQ-9: 0-27, GAD-7: 0-21
    phq9_start = rng.integers(10, 27, size=n)
    phq9_end = np.clip(phq9_start - rng.integers(0, 15, size=n), 0, 27)
    gad7_start = rng.integers(8, 21, size=n)
    gad7_end = np.clip(gad7_start - rng.integers(0, 12, size=n), 0, 21)

    # IAPT recovery: PHQ-9 < 10 AND GAD-7 < 8 at end
    recovery_flag = ((phq9_end < 10) & (gad7_end < 8)).astype(int)

    return pd.DataFrame(
        {
            "patient_id": iapt_patients,
            "session_count": session_count,
            "phq9_start": phq9_start,
            "phq9_end": phq9_end,
            "gad7_start": gad7_start,
            "gad7_end": gad7_end,
            "recovery_flag": recovery_flag,
        }
    )


def generate_bed_occupancy(n_weeks: int = 52, seed: int = 42) -> pd.DataFrame:
    """
    Generate weekly inpatient bed occupancy data across NHS mental health wards.

    Columns: week_start, ward_name, capacity, occupied, occupancy_rate.
    NHS target: bed occupancy <= 85%.
    """
    rng = np.random.default_rng(seed)

    rows = []
    week_starts = pd.date_range("2024-04-01", periods=n_weeks, freq="W-MON")

    for ward in WARD_NAMES:
        capacity = rng.integers(18, 30)
        for ws in week_starts:
            occupied = int(np.clip(rng.integers(int(capacity * 0.6), int(capacity * 1.05)), 0, capacity))
            occupancy_rate = round(occupied / capacity, 4)
            rows.append(
                {
                    "week_start": ws,
                    "ward_name": ward,
                    "capacity": int(capacity),
                    "occupied": occupied,
                    "occupancy_rate": occupancy_rate,
                }
            )

    return pd.DataFrame(rows)


def run_data_quality_checks(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run NHS-aligned data quality checks on the referrals DataFrame.

    Returns a summary DataFrame with check_name, result (PASS/FAIL), count.
    """
    checks = []

    # 1. Completeness: no null patient_ids
    null_ids = df["patient_id"].isnull().sum()
    checks.append({"check_name": "patient_id_completeness", "result": "PASS" if null_ids == 0 else "FAIL", "count": int(null_ids)})

    # 2. Patient ID uniqueness
    dup_ids = df["patient_id"].duplicated().sum()
    checks.append({"check_name": "patient_id_uniqueness", "result": "PASS" if dup_ids == 0 else "FAIL", "count": int(dup_ids)})

    # 3. Valid ICD-10 codes
    invalid_codes = (~df["icd10_code"].isin(MENTAL_HEALTH_ICD10.keys())).sum()
    checks.append({"check_name": "valid_icd10_codes", "result": "PASS" if invalid_codes == 0 else "FAIL", "count": int(invalid_codes)})

    # 4. Waiting days non-negative
    neg_wait = (df["waiting_days"] < 0).sum()
    checks.append({"check_name": "waiting_days_non_negative", "result": "PASS" if neg_wait == 0 else "FAIL", "count": int(neg_wait)})

    # 5. Valid service types
    valid_services = set(SERVICE_TYPES)
    invalid_svc = (~df["service_type"].isin(valid_services)).sum()
    checks.append({"check_name": "valid_service_types", "result": "PASS" if invalid_svc == 0 else "FAIL", "count": int(invalid_svc)})

    # 6. Referral date completeness
    null_dates = df["referral_date"].isnull().sum()
    checks.append({"check_name": "referral_date_completeness", "result": "PASS" if null_dates == 0 else "FAIL", "count": int(null_dates)})

    # 7. EIP waiting within 22 days (NHS target)
    eip = df[df["service_type"] == "Early Intervention in Psychosis (EIP)"]
    eip_breach = (eip["waiting_days"] > 14).sum()
    checks.append({"check_name": "eip_14day_target_breaches", "result": "PASS" if eip_breach == 0 else "FAIL", "count": int(eip_breach)})

    # 8. Valid outcome values
    invalid_outcomes = (~df["outcome"].isin(OUTCOMES)).sum()
    checks.append({"check_name": "valid_outcomes", "result": "PASS" if invalid_outcomes == 0 else "FAIL", "count": int(invalid_outcomes)})

    return pd.DataFrame(checks)


def init_db(db_path: str = DB_PATH) -> sqlite3.Connection:
    """
    Initialise SQLite database with NHS mental health analytics schema.

    Creates tables: referrals, iapt_outcomes, bed_occupancy, data_quality_log.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS referrals (
            patient_id          TEXT PRIMARY KEY,
            referral_date       TEXT,
            service_type        TEXT,
            diagnosis_code      TEXT,
            diagnosis_description TEXT,
            waiting_days        INTEGER,
            outcome             TEXT,
            discharge_reason    TEXT,
            trust_team          TEXT,
            icd10_code          TEXT
        );

        CREATE TABLE IF NOT EXISTS iapt_outcomes (
            patient_id      TEXT PRIMARY KEY,
            session_count   INTEGER,
            phq9_start      INTEGER,
            phq9_end        INTEGER,
            gad7_start      INTEGER,
            gad7_end        INTEGER,
            recovery_flag   INTEGER
        );

        CREATE TABLE IF NOT EXISTS bed_occupancy (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            week_start      TEXT,
            ward_name       TEXT,
            capacity        INTEGER,
            occupied        INTEGER,
            occupancy_rate  REAL
        );

        CREATE TABLE IF NOT EXISTS data_quality_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            check_name  TEXT,
            result      TEXT,
            count       INTEGER
        );
        """
    )
    conn.commit()
    return conn


def populate_db(
    conn: sqlite3.Connection,
    referrals: pd.DataFrame,
    iapt_outcomes: pd.DataFrame,
    occupancy: pd.DataFrame,
    quality: pd.DataFrame,
) -> None:
    """Insert all DataFrames into the SQLite database."""
    referrals_db = referrals.copy()
    referrals_db["referral_date"] = referrals_db["referral_date"].astype(str)

    referrals_db.to_sql("referrals", conn, if_exists="replace", index=False)
    iapt_outcomes.to_sql("iapt_outcomes", conn, if_exists="replace", index=False)

    occupancy_db = occupancy.copy()
    occupancy_db["week_start"] = occupancy_db["week_start"].astype(str)
    occupancy_db.to_sql("bed_occupancy", conn, if_exists="replace", index=False)

    quality.to_sql("data_quality_log", conn, if_exists="replace", index=False)
    conn.commit()


def setup_demo(db_path: str = DB_PATH) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Full pipeline setup: generate data, init DB, populate and return DataFrames.

    Returns: (referrals, iapt_outcomes, occupancy, quality_checks)
    """
    referrals = generate_mental_health_referrals(n=200)
    iapt_outcomes = generate_iapt_outcomes(referrals)
    occupancy = generate_bed_occupancy(n_weeks=52)
    quality = run_data_quality_checks(referrals)

    conn = init_db(db_path)
    populate_db(conn, referrals, iapt_outcomes, occupancy, quality)
    conn.close()

    return referrals, iapt_outcomes, occupancy, quality


if __name__ == "__main__":
    referrals, iapt, occ, quality = setup_demo()
    print(f"Referrals generated: {len(referrals)}")
    print(f"IAPT patients:       {len(iapt)}")
    print(f"Bed occupancy rows:  {len(occ)}")
    print(f"Quality checks run:  {len(quality)}")
    print("\nData quality summary:")
    print(quality.to_string(index=False))
