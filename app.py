"""
app.py — NHS Mental Health Analytics Dashboard
Oxford Health NHS Foundation Trust — Mental Health Information Analyst POC

Demonstrates:
- IAPT/Talking Therapies outcome monitoring (PHQ-9, GAD-7, recovery rates)
- EIP and CRHT referral pathway analysis
- Inpatient bed occupancy tracking (NHS target: ≤85%)
- Automated data quality checks (MHSDS-aligned)
- SQL explorer with pre-built NHS reporting queries
"""
from __future__ import annotations

import sqlite3

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from sample_data import DB_PATH, setup_demo

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NHS Mental Health Analytics Dashboard — Oxford Health FT",
    page_icon="🏥",
    layout="wide",
)

# ── Load / initialise data ────────────────────────────────────────────────────
@st.cache_data(show_spinner="Loading NHS mental health data...")
def load_data():
    referrals, iapt, occupancy, quality = setup_demo(DB_PATH)
    return referrals, iapt, occupancy, quality


referrals, iapt, occupancy, quality = load_data()


def get_conn() -> sqlite3.Connection:
    return sqlite3.connect(DB_PATH)


# ── Header ───────────────────────────────────────────────────────────────────
st.title("NHS Mental Health Analytics Dashboard — Oxford Health FT")
st.markdown(
    "**Demonstrating:** MHSDS-aligned referral tracking · IAPT outcome monitoring · "
    "Bed occupancy analysis · Data quality checks · SQL explorer  \n"
    "_POC for Oxford Health NHS Foundation Trust — Mental Health Information Analyst role_"
)
st.divider()

# ── KPI Metrics Row ──────────────────────────────────────────────────────────
st.subheader("Key Performance Indicators")
col1, col2, col3, col4 = st.columns(4)

total_referrals = len(referrals)
iapt_recovery_rate = round(iapt["recovery_flag"].mean() * 100, 1) if len(iapt) > 0 else 0
avg_waiting_days = round(referrals["waiting_days"].mean(), 1)
avg_occupancy = round(occupancy["occupancy_rate"].mean() * 100, 1)
nhs_occupancy_target = 85.0

col1.metric("Total Referrals", f"{total_referrals:,}", help="All mental health referrals in period")
col2.metric(
    "IAPT Recovery Rate",
    f"{iapt_recovery_rate}%",
    delta=f"{iapt_recovery_rate - 50:.1f}% vs 50% threshold",
    help="% of IAPT patients achieving recovery (PHQ-9 <10 AND GAD-7 <8 at discharge)",
)
col3.metric("Avg Waiting Days", f"{avg_waiting_days}", help="Mean days from referral to first appointment")
col4.metric(
    "Mean Bed Occupancy",
    f"{avg_occupancy}%",
    delta=f"{avg_occupancy - nhs_occupancy_target:.1f}% vs NHS 85% target",
    delta_color="inverse",
    help="Mean inpatient bed occupancy rate across all wards",
)

st.divider()

# ── Panel 1: Referrals by Service Type ───────────────────────────────────────
st.subheader("Referrals by Mental Health Service Type")
svc_counts = referrals["service_type"].value_counts().reset_index()
svc_counts.columns = ["Service Type", "Referrals"]
fig_svc = px.bar(
    svc_counts,
    x="Referrals",
    y="Service Type",
    orientation="h",
    color="Referrals",
    color_continuous_scale="Blues",
    title="Referral Volume by Service Type",
    labels={"Referrals": "Number of Referrals"},
)
fig_svc.update_layout(showlegend=False, height=350)
st.plotly_chart(fig_svc, use_container_width=True)

st.divider()

# ── Panel 2: IAPT Outcomes — PHQ-9 Score Changes ─────────────────────────────
st.subheader("IAPT / Talking Therapies Outcome Monitoring")

col_a, col_b = st.columns(2)

with col_a:
    # PHQ-9 start vs end scatter
    fig_phq = px.scatter(
        iapt,
        x="phq9_start",
        y="phq9_end",
        color=iapt["recovery_flag"].map({1: "Recovered", 0: "Not Recovered"}),
        title="PHQ-9 Scores: Start vs End (IAPT patients)",
        labels={"phq9_start": "PHQ-9 at Referral", "phq9_end": "PHQ-9 at Discharge"},
        color_discrete_map={"Recovered": "#005EB8", "Not Recovered": "#AEB7BD"},
    )
    fig_phq.add_shape(type="line", x0=0, y0=0, x1=27, y1=27, line=dict(dash="dash", color="grey"))
    fig_phq.add_hline(y=10, line_dash="dot", line_color="red", annotation_text="Recovery threshold PHQ-9=10")
    st.plotly_chart(fig_phq, use_container_width=True)

with col_b:
    # Recovery rate by session count band
    iapt_copy = iapt.copy()
    iapt_copy["session_band"] = pd.cut(iapt_copy["session_count"], bins=[0, 3, 6, 9, 12], labels=["1-3", "4-6", "7-9", "10-12"])
    recovery_by_sessions = iapt_copy.groupby("session_band", observed=True)["recovery_flag"].mean().reset_index()
    recovery_by_sessions.columns = ["Sessions", "Recovery Rate"]
    recovery_by_sessions["Recovery Rate %"] = (recovery_by_sessions["Recovery Rate"] * 100).round(1)

    fig_sess = px.bar(
        recovery_by_sessions,
        x="Sessions",
        y="Recovery Rate %",
        title="IAPT Recovery Rate by Session Count",
        color="Recovery Rate %",
        color_continuous_scale="Blues",
    )
    fig_sess.add_hline(y=50, line_dash="dot", line_color="red", annotation_text="NHS 50% recovery target")
    st.plotly_chart(fig_sess, use_container_width=True)

st.divider()

# ── Panel 3: Weekly Bed Occupancy ─────────────────────────────────────────────
st.subheader("Inpatient Bed Occupancy — Weekly Trend")

ward_options = ["All Wards"] + sorted(occupancy["ward_name"].unique().tolist())
selected_ward = st.selectbox("Select Ward", ward_options, key="ward_select")

if selected_ward == "All Wards":
    occ_filtered = occupancy.groupby("week_start", as_index=False)["occupancy_rate"].mean()
    occ_filtered["ward_name"] = "All Wards (Mean)"
else:
    occ_filtered = occupancy[occupancy["ward_name"] == selected_ward].copy()

occ_filtered["occupancy_pct"] = (occ_filtered["occupancy_rate"] * 100).round(1)

fig_occ = px.line(
    occ_filtered,
    x="week_start",
    y="occupancy_pct",
    title=f"Weekly Bed Occupancy Rate — {selected_ward}",
    labels={"week_start": "Week Starting", "occupancy_pct": "Occupancy (%)"},
    markers=True,
)
fig_occ.add_hline(y=85, line_dash="dash", line_color="red", annotation_text="NHS 85% target ceiling")
fig_occ.update_layout(height=350)
st.plotly_chart(fig_occ, use_container_width=True)

st.divider()

# ── Panel 4: Data Quality Checks ──────────────────────────────────────────────
st.subheader("Data Quality Checks — MHSDS Compliance")

col_q1, col_q2 = st.columns([1, 2])

with col_q1:
    pass_count = (quality["result"] == "PASS").sum()
    fail_count = (quality["result"] == "FAIL").sum()
    fig_pie = go.Figure(
        data=[
            go.Pie(
                labels=["PASS", "FAIL"],
                values=[pass_count, fail_count],
                hole=0.4,
                marker_colors=["#005EB8", "#DA291C"],
            )
        ]
    )
    fig_pie.update_layout(title="Overall Quality Gate Status", height=300)
    st.plotly_chart(fig_pie, use_container_width=True)

with col_q2:
    quality_display = quality.copy()
    quality_display["Status"] = quality_display["result"].map({"PASS": "PASS", "FAIL": "FAIL"})
    st.dataframe(
        quality_display.rename(columns={"check_name": "Check", "result": "Result", "count": "Issues Found"}),
        use_container_width=True,
        hide_index=True,
    )

st.divider()

# ── Panel 5: SQL Explorer ─────────────────────────────────────────────────────
st.subheader("SQL Explorer — NHS Reporting Queries")

PRESET_QUERIES = {
    "IAPT Recovery Rate Summary": """
SELECT
    COUNT(*) AS total_iapt_patients,
    SUM(recovery_flag) AS recovered,
    ROUND(AVG(recovery_flag) * 100, 1) AS recovery_rate_pct,
    ROUND(AVG(phq9_start - phq9_end), 1) AS avg_phq9_improvement
FROM iapt_outcomes;
""".strip(),

    "Referrals by Service Type (with avg wait)": """
SELECT
    service_type,
    COUNT(*) AS referral_count,
    ROUND(AVG(waiting_days), 1) AS avg_waiting_days,
    MIN(waiting_days) AS min_wait,
    MAX(waiting_days) AS max_wait
FROM referrals
GROUP BY service_type
ORDER BY referral_count DESC;
""".strip(),

    "EIP Pathway — Waiting Time Compliance": """
SELECT
    patient_id,
    referral_date,
    waiting_days,
    CASE WHEN waiting_days <= 14 THEN 'Within Target' ELSE 'Breach' END AS eip_target_status,
    outcome
FROM referrals
WHERE service_type = 'Early Intervention in Psychosis (EIP)'
ORDER BY waiting_days DESC;
""".strip(),

    "Bed Occupancy — Ward Summary (latest 4 weeks)": """
SELECT
    ward_name,
    ROUND(AVG(occupancy_rate) * 100, 1) AS avg_occupancy_pct,
    ROUND(MAX(occupancy_rate) * 100, 1) AS peak_occupancy_pct,
    CASE WHEN AVG(occupancy_rate) > 0.85 THEN 'Above NHS Target' ELSE 'Within NHS Target' END AS target_status
FROM bed_occupancy
GROUP BY ward_name
ORDER BY avg_occupancy_pct DESC;
""".strip(),

    "ICD-10 Diagnosis Distribution": """
SELECT
    icd10_code,
    diagnosis_description,
    COUNT(*) AS patient_count,
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM referrals), 1) AS pct_of_total
FROM referrals
GROUP BY icd10_code, diagnosis_description
ORDER BY patient_count DESC;
""".strip(),
}

selected_preset = st.selectbox("Select a preset NHS reporting query:", list(PRESET_QUERIES.keys()))
query_text = st.text_area("SQL Query:", value=PRESET_QUERIES[selected_preset], height=150)

if st.button("Run Query", type="primary"):
    try:
        conn = get_conn()
        result_df = pd.read_sql_query(query_text, conn)
        conn.close()
        st.success(f"Query returned {len(result_df)} rows.")
        st.dataframe(result_df, use_container_width=True)
    except Exception as exc:
        st.error(f"Query error: {exc}")

st.divider()
st.caption(
    "NHS Mental Health Analytics POC · Oxford Health NHS Foundation Trust · "
    "Built to demonstrate MHSDS data analysis, IAPT outcome monitoring, and NHS performance reporting. "
    "All data is synthetic and does not represent real patient information."
)
