from pathlib import Path

import pandas as pd
import streamlit as st


BASE_DIR = Path(__file__).resolve().parent.parent

cases = pd.read_csv(BASE_DIR / "data" / "cases.csv")
results = pd.read_csv(BASE_DIR / "outputs" / "diagnosis_results.csv")
review = pd.read_csv(BASE_DIR / "data" / "responsible_ai_log.csv")


st.set_page_config(
    page_title="NetSage AI",
    page_icon="🌐",
    layout="wide",
)

st.title("🌐 NetSage AI")
st.subheader("Applied AI + Network Troubleshooting")


total_cases = len(cases)
edited = len(review)
rejected = len(review[review["human_decision"] == "Rejected"])
accepted = total_cases - edited

agreement = accepted / total_cases * 100


col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Cases", total_cases)
col2.metric("Accepted", accepted)
col3.metric("Edited", edited)
col4.metric("AI-Human Agreement", f"{agreement:.1f}%")


st.divider()

st.subheader("Issue Distribution")

issue_counts = cases["issue_type"].value_counts()
st.bar_chart(issue_counts)


st.subheader("Severity Distribution")

severity_counts = cases["severity"].value_counts()
st.bar_chart(severity_counts)


st.subheader("AI vs Human Review")

review_summary = pd.DataFrame(
    {
        "Status": ["Accepted", "Edited", "Rejected"],
        "Cases": [
            accepted,
            len(review[review["human_decision"] == "Edited"]),
            rejected,
        ],
    }
)

st.bar_chart(
    review_summary.set_index("Status")
)


st.subheader("Responsible AI Corrections")

st.dataframe(
    review[
        [
            "case_id",
            "human_decision",
            "corrected_diagnosis",
            "correction_reason",
        ]
    ],
    use_container_width=True,
)


st.subheader("Diagnosis Results")

st.dataframe(
    results[
        [
            "case_id",
            "issue_type",
            "root_cause",
            "confidence",
            "osi_layer",
        ]
    ],
    use_container_width=True,
)