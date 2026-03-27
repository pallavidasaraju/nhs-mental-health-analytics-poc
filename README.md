# NHS Mental Health Analytics Dashboard
### Oxford Health NHS Foundation Trust — Mental Health Information Analyst POC

A Python-based analytics pipeline and Streamlit dashboard demonstrating NHS mental health service data analysis skills directly aligned with the Oxford Health NHS Foundation Trust **Mental Health Information Analyst (Band 7)** role requirements.

---

## What This POC Demonstrates

| JD Requirement | POC Feature |
|---|---|
| MHSDS-aligned data analysis | Referral data with ICD-10 codes, service types, outcomes |
| IAPT/Talking Therapies outcome monitoring | PHQ-9 & GAD-7 score tracking, recovery rate calculation |
| EIP (Early Intervention in Psychosis) pathway | Waiting time analysis against NHS 2-week target |
| Inpatient bed occupancy reporting | Weekly occupancy trend vs NHS 85% target |
| Data quality checks (NHS-aligned) | 8-check validation suite with PASS/FAIL reporting |
| SQL for data extraction | Pre-built NHS reporting queries + custom SQL explorer |
| Power BI-style dashboards | Plotly/Streamlit interactive KPI dashboard |
| Demand and capacity modelling | Referral volume trends, capacity utilisation analysis |

---

## Pipeline Architecture

```
sample_data.py          — Synthetic data generators (referrals, IAPT, occupancy, quality)
    ↓
SQLite DB (mh_analytics.db)   — Relational schema: referrals, iapt_outcomes, bed_occupancy, data_quality_log
    ↓
app.py (Streamlit)      — Interactive NHS mental health analytics dashboard
```

---

## Data Model

### referrals
| Column | Description |
|---|---|
| patient_id | Unique patient identifier |
| referral_date | Date of referral |
| service_type | IAPT, EIP, CRHT, CMHT, CYPMHS, Inpatient |
| icd10_code | ICD-10 mental health diagnosis code (F20-F90) |
| waiting_days | Days from referral to first contact |
| outcome | Completed, Stepped Up, Withdrew, etc. |
| trust_team | Oxford Health NHS team name |

### iapt_outcomes
| Column | Description |
|---|---|
| patient_id | Linked to referrals |
| phq9_start / phq9_end | PHQ-9 depression scores (0-27) |
| gad7_start / gad7_end | GAD-7 anxiety scores (0-21) |
| recovery_flag | 1 = recovered (PHQ-9 <10 AND GAD-7 <8) |

### bed_occupancy
| Column | Description |
|---|---|
| week_start | Week beginning date |
| ward_name | NHS ward name |
| capacity | Total beds |
| occupied | Beds in use |
| occupancy_rate | occupied / capacity (NHS target ≤ 0.85) |

---

## Running the Dashboard

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Running Tests

```bash
python -m pytest tests/ -v
```

---

## NHS Standards Referenced

- **MHSDS** (Mental Health Services Data Set) — national mental health data submission
- **IAPT/Talking Therapies** — PHQ-9/GAD-7 outcome measurement, 50% recovery target
- **EIP** (Early Intervention in Psychosis) — NHS 2-week access target
- **CRHT** (Crisis Resolution and Home Treatment) — gating and gatekeeping criteria
- **ICD-10** — WHO/NHS diagnostic coding for mental health conditions
- **CQUIN** — Commissioning for Quality and Innovation indicators
- **NHS Bed Occupancy** — 85% target ceiling for inpatient wards

---

## Relevance to Oxford Health NHS Foundation Trust Role

This POC was built specifically to demonstrate the analytical and technical skills required for the **Mental Health Information Analyst** position at Oxford Health NHS Foundation Trust, working across the Mental Health Service Development and Planning Team covering Oxfordshire, BaNES, Swindon and Wiltshire.

The pipeline reflects real-world NHS information analyst workflows: extracting data from mental health clinical systems, validating data quality against MHSDS standards, monitoring performance against NHS access targets, and producing clear analytical narratives for clinical and operational stakeholders.
