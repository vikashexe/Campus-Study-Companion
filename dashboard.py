"""Dashboard overview page."""

from __future__ import annotations

from datetime import date

import streamlit as st

import db


def render_dashboard() -> None:
    st.title("🎓 Campus Study Companion")
    st.caption("Stay organized across subjects, daily tasks, MCQ practice, and study progress.")

    metrics = db.get_overview_metrics()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Subjects", metrics["subjects"])
    col2.metric(
        "Syllabus Progress",
        f"{metrics['topic_completion_pct']}%",
        f"{metrics['topics_completed']}/{metrics['topics_total']} topics",
    )
    col3.metric(
        "Tasks Completed",
        f"{metrics['tasks_completed']}/{metrics['tasks_total']}",
        f"{metrics['tasks_pending']} pending",
    )
    col4.metric(
        "MCQ Accuracy",
        f"{metrics['mcq_accuracy_pct']}%",
        f"{metrics['mcq_attempts']} attempts · {metrics['study_hours']}h logged",
    )

    st.divider()

    left, right = st.columns([1.15, 1])

    with left:
        st.subheader("📌 Today's Priority Tasks")
        today_str = date.today().isoformat()
        today_tasks = db.list_tasks(due_date=today_str)
        if not today_tasks:
            st.info("No tasks scheduled for today. Head to **Daily Tasks** to add one.")
        else:
            for task in today_tasks:
                checked = bool(task["is_completed"])
                label = f"[{task['priority']}] {task['title']} ({task['subject_name']})"
                new_val = st.checkbox(
                    label,
                    value=checked,
                    key=f"dash_task_{task['id']}",
                )
                if new_val != checked:
                    db.set_task_completed(task["id"], new_val)
                    st.rerun()

    with right:
        st.subheader("📚 Subject Snapshot")
        progress = db.get_subject_progress()
        if not progress:
            st.info("Add your first subject in **Study Planner**.")
        else:
            for item in progress:
                header = f"**{item['name']}**"
                if item["code"]:
                    header += f" `{item['code']}`"
                st.markdown(header)
                st.progress(min(int(item["topic_pct"]), 100))
                st.caption(
                    f"Topics: {item['completed_topics']}/{item['total_topics']} ({item['topic_pct']}%) · "
                    f"Hours: {item['logged_hours']}/{item['target_hours']}h · "
                    f"MCQ Accuracy: {item['mcq_accuracy_pct']}%"
                )

    st.divider()
    st.subheader("🕒 Recent Study Sessions")
    logs = db.list_study_logs(limit=5)
    if not logs:
        st.caption("No study sessions logged yet. Log one in **Progress Tracker**.")
    else:
        for log in logs:
            note_part = f" — {log['notes']}" if log["notes"] else ""
            st.markdown(
                f"- **{log['study_date']}** | **{log['subject_name']}** ({log['topic_title']}): "
                f"`{log['duration_minutes']} min`{note_part}"
            )
