"""Subject-wise study planning view."""

from __future__ import annotations

from datetime import date, timedelta

import streamlit as st

import db


def render_study_planner() -> None:
    st.title("📚 Subject-wise Study Planner")
    st.caption("Organize your semester subjects, syllabus topics, target hours, and exam timelines.")

    tab_topics, tab_subjects = st.tabs(["Syllabus & Topics", "Manage Subjects"])

    subjects = db.list_subjects()

    with tab_subjects:
        with st.form("add_subject_form", clear_on_submit=True):
            st.subheader("Add New Subject")
            c1, c2 = st.columns([2, 1])
            subj_name = c1.text_input("Subject Name *", placeholder="e.g., Operating Systems")
            subj_code = c2.text_input("Course Code", placeholder="e.g., CS304")
            c3, c4 = st.columns(2)
            target_hours = c3.number_input("Target Study Hours", min_value=1.0, max_value=200.0, value=20.0, step=1.0)
            exam_date = c4.date_input("Target / Exam Date", value=date.today() + timedelta(days=30))
            submitted = st.form_submit_button("Add Subject", type="primary")
            if submitted:
                try:
                    db.add_subject(subj_name, subj_code, target_hours, exam_date.isoformat())
                    st.success(f"Added subject '{subj_name.strip()}'.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not add subject: {exc}")

        st.subheader("Your Subjects")
        if not subjects:
            st.info("No subjects yet. Add one above.")
        else:
            for subj in subjects:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([3, 2, 1])
                    code_badge = f" (`{subj['code']}`)" if subj["code"] else ""
                    c1.markdown(f"**{subj['name']}**{code_badge}")
                    exam_info = subj["exam_date"] or "No exam date"
                    c2.caption(f"Target: {subj['target_hours']}h · Exam: {exam_info}")
                    if c3.button("Delete", key=f"del_subj_{subj['id']}"):
                        db.delete_subject(subj["id"])
                        st.rerun()

    with tab_topics:
        if not subjects:
            st.warning("Create at least one subject in the **Manage Subjects** tab first.")
            return

        subject_map = {s["id"]: f"{s['name']} ({s['code']})" if s["code"] else s["name"] for s in subjects}

        with st.expander("➕ Add Study Topic", expanded=False):
            with st.form("add_topic_form", clear_on_submit=True):
                sel_subj = st.selectbox(
                    "Subject *",
                    options=list(subject_map.keys()),
                    format_func=lambda sid: subject_map[sid],
                )
                c1, c2, c3 = st.columns([2.5, 1, 1])
                topic_title = c1.text_input("Topic Title *", placeholder="e.g., Dynamic Programming - Knapsack")
                est_hours = c2.number_input("Est. Hours", min_value=0.5, max_value=50.0, value=3.0, step=0.5)
                target_dt = c3.date_input("Target Date", value=date.today() + timedelta(days=7))
                notes = st.text_area("Notes / Resources", placeholder="Links, textbook chapters, key concepts...")
                if st.form_submit_button("Save Topic", type="primary"):
                    try:
                        db.add_topic(sel_subj, topic_title, est_hours, target_dt.isoformat(), notes)
                        st.success(f"Added topic '{topic_title.strip()}'.")
                        st.rerun()
                    except ValueError as exc:
                        st.error(str(exc))

        filter_options = [None] + list(subject_map.keys())
        chosen_subject = st.selectbox(
            "Filter by Subject",
            options=filter_options,
            format_func=lambda sid: "All Subjects" if sid is None else subject_map[sid],
            key="planner_subject_filter",
        )

        topics = db.list_topics(subject_id=chosen_subject)
        if not topics:
            st.info("No study topics found for this filter. Add one above!")
            return

        for topic in topics:
            with st.container(border=True):
                c1, c2, c3, c4 = st.columns([3, 1.5, 1.2, 0.8])
                c1.markdown(f"**{topic['title']}**")
                c1.caption(
                    f"{topic['subject_name']} · Target: {topic['target_date'] or '—'} · "
                    f"Est: {topic['estimated_hours']}h · Logged: {topic['logged_hours']:.1f}h"
                )
                if topic["notes"]:
                    c1.caption(f"📝 {topic['notes']}")

                current_status_idx = db.VALID_TOPIC_STATUSES.index(topic["status"])
                new_status = c2.selectbox(
                    "Status",
                    options=list(db.VALID_TOPIC_STATUSES),
                    index=current_status_idx,
                    key=f"topic_status_{topic['id']}",
                    label_visibility="collapsed",
                )
                if new_status != topic["status"]:
                    db.update_topic(topic["id"], status=new_status)
                    st.rerun()

                logged_val = c3.number_input(
                    "Hours",
                    min_value=0.0,
                    max_value=200.0,
                    value=float(topic["logged_hours"]),
                    step=0.5,
                    key=f"topic_hrs_{topic['id']}",
                    label_visibility="collapsed",
                )
                if abs(logged_val - float(topic["logged_hours"])) > 1e-6:
                    db.update_topic(topic["id"], logged_hours=logged_val)
                    st.rerun()

                if c4.button("🗑️", key=f"del_topic_{topic['id']}", help="Delete topic"):
                    db.delete_topic(topic["id"])
                    st.rerun()
