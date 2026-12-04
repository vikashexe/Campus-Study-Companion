"""Progress tracking and study session analytics view."""

from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

import db


def render_progress_tracker() -> None:
    st.title("📈 Progress Tracker")
    st.caption("Log study sessions and monitor your syllabus completion, hours, and MCQ accuracy.")

    subjects = db.list_subjects()
    if not subjects:
        st.warning("Add subjects in **Study Planner** to start tracking progress.")
        return

    subject_map = {s["id"]: s["name"] for s in subjects}

    with st.expander("⏱️ Log Study Session", expanded=True):
        with st.form("log_session_form", clear_on_submit=True):
            c1, c2, c3 = st.columns([2, 1, 1])
            sel_subj = c1.selectbox(
                "Subject *",
                options=list(subject_map.keys()),
                format_func=lambda sid: subject_map[sid],
                key="log_subj",
            )
            duration_min = c2.number_input("Minutes", min_value=5, max_value=600, value=45, step=5)
            study_dt = c3.date_input("Date", value=date.today())

            topics_for_subj = db.list_topics(subject_id=sel_subj)
            topic_options: dict[int | None, str] = {None: "General / Unassigned"}
            for t in topics_for_subj:
                topic_options[t["id"]] = t["title"]

            sel_topic = st.selectbox(
                "Topic (optional)",
                options=list(topic_options.keys()),
                format_func=lambda tid: topic_options[tid],
            )
            notes = st.text_input("Session Notes", placeholder="What did you cover?")

            if st.form_submit_button("Log Session", type="primary"):
                try:
                    db.log_study_session(sel_subj, int(duration_min), study_dt.isoformat(), sel_topic, notes)
                    st.success(f"Logged {int(duration_min)} minutes for {subject_map[sel_subj]}!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

    st.divider()

    progress = db.get_subject_progress()
    if progress:
        df = pd.DataFrame(progress)
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.subheader("Logged vs Target Hours")
            hours_df = df[["name", "logged_hours", "target_hours"]].set_index("name")
            hours_df.columns = ["Logged Hours", "Target Hours"]
            st.bar_chart(hours_df)

        with chart_col2:
            st.subheader("Syllabus & MCQ Accuracy (%)")
            pct_df = df[["name", "topic_pct", "mcq_accuracy_pct"]].set_index("name")
            pct_df.columns = ["Syllabus %", "MCQ Accuracy %"]
            st.bar_chart(pct_df)

        st.subheader("Subject Breakdown")
        display_df = df[
            [
                "name",
                "code",
                "completed_topics",
                "total_topics",
                "topic_pct",
                "logged_hours",
                "target_hours",
                "total_attempts",
                "mcq_accuracy_pct",
            ]
        ].rename(
            columns={
                "name": "Subject",
                "code": "Code",
                "completed_topics": "Done Topics",
                "total_topics": "Total Topics",
                "topic_pct": "Syllabus %",
                "logged_hours": "Logged (h)",
                "target_hours": "Target (h)",
                "total_attempts": "MCQ Attempts",
                "mcq_accuracy_pct": "MCQ Accuracy %",
            }
        )
        st.dataframe(display_df, width="stretch", hide_index=True)

    st.divider()
    st.subheader("Study Session History")
    logs = db.list_study_logs(limit=25)
    if not logs:
        st.info("No study sessions logged yet.")
    else:
        log_df = pd.DataFrame(logs)[["study_date", "subject_name", "topic_title", "duration_minutes", "notes"]].rename(
            columns={
                "study_date": "Date",
                "subject_name": "Subject",
                "topic_title": "Topic",
                "duration_minutes": "Minutes",
                "notes": "Notes",
            }
        )
        st.dataframe(log_df, width="stretch", hide_index=True)
