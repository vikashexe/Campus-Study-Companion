"""Main entry point for Campus Study Companion."""

from __future__ import annotations

import streamlit as st

import db
import seed_data
from views.dashboard import render_dashboard
from views.mcq_practice import render_mcq_practice
from views.progress_tracker import render_progress_tracker
from views.study_planner import render_study_planner
from views.task_manager import render_task_manager

st.set_page_config(
    page_title="Campus Study Companion",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize database and populate starter data on very first launch.
if "db_bootstrapped" not in st.session_state:
    db.init_db()
    seed_data.seed_sample_data(force=False)
    st.session_state["db_bootstrapped"] = True

PAGES = {
    "🏠 Dashboard": render_dashboard,
    "📚 Study Planner": render_study_planner,
    "✅ Daily Tasks": render_task_manager,
    "🧠 MCQ Practice": render_mcq_practice,
    "📈 Progress Tracker": render_progress_tracker,
}

with st.sidebar:
    st.title("🎓 Study Companion")
    st.caption("Python · Streamlit · SQLite")
    selected_page = st.radio("Navigate", options=list(PAGES.keys()), label_visibility="collapsed")

    st.divider()
    with st.expander("⚙️ Data Management"):
        if st.button("Load / Reset Demo Data", use_container_width=True):
            seed_data.seed_sample_data(force=True)
            st.success("Demo data restored.")
            st.rerun()
        if st.button("Clear All Data", use_container_width=True):
            db.clear_all_data()
            st.warning("All data cleared.")
            st.rerun()

PAGES[selected_page]()
