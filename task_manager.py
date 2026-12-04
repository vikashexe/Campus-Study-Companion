"""Daily task management view."""

from __future__ import annotations

from datetime import date

import streamlit as st

import db

PRIORITY_BADGE = {
    "High": "🔴 High",
    "Medium": "🟡 Medium",
    "Low": "🟢 Low",
}


def render_task_manager() -> None:
    st.title("✅ Daily Task Manager")
    st.caption("Plan your daily study action items, prioritize what matters, and check them off.")

    subjects = db.list_subjects()
    subject_map: dict[int | None, str] = {None: "General (No Subject)"}
    for subj in subjects:
        subject_map[subj["id"]] = subj["name"]

    with st.form("add_task_form", clear_on_submit=True):
        st.subheader("Add Daily Task")
        c1, c2 = st.columns([2.5, 1.5])
        title = c1.text_input("Task *", placeholder="e.g., Solve 5 LeetCode medium graph problems")
        subj_id = c2.selectbox(
            "Subject",
            options=list(subject_map.keys()),
            format_func=lambda sid: subject_map[sid],
        )
        c3, c4 = st.columns(2)
        due_dt = c3.date_input("Due Date", value=date.today())
        priority = c4.selectbox("Priority", options=list(db.VALID_PRIORITIES), index=1)

        if st.form_submit_button("Add Task", type="primary"):
            try:
                db.add_task(title, due_dt.isoformat(), priority, subj_id)
                st.success("Task added.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

    st.divider()

    f1, f2 = st.columns(2)
    view_mode = f1.radio(
        "View",
        options=["Today", "Pending Only", "All Tasks"],
        horizontal=True,
    )
    filter_subj = f2.selectbox(
        "Filter by Subject",
        options=[ -1 ] + list(subject_map.keys()),
        format_func=lambda sid: "All Subjects" if sid == -1 else subject_map[sid],
        key="task_subj_filter",
    )

    due_filter = date.today().isoformat() if view_mode == "Today" else None
    only_pending = view_mode == "Pending Only"
    subj_filter = None if filter_subj in (-1, None) else filter_subj

    tasks = db.list_tasks(
        subject_id=subj_filter,
        only_pending=only_pending,
        due_date=due_filter,
    )
    if filter_subj is None:
        tasks = [t for t in tasks if t["subject_id"] is None]

    if not tasks:
        st.info("No tasks match the current filter.")
        return

    for task in tasks:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([3.5, 1.2, 1.2, 0.7])
            checked = bool(task["is_completed"])
            label = f"~~{task['title']}~~" if checked else task["title"]
            new_val = c1.checkbox(label, value=checked, key=f"task_chk_{task['id']}")
            if new_val != checked:
                db.set_task_completed(task["id"], new_val)
                st.rerun()
            c1.caption(f"Subject: {task['subject_name']}")
            c2.markdown(PRIORITY_BADGE.get(task["priority"], task["priority"]))
            c3.caption(f"Due: {task['due_date']}")
            if c4.button("🗑️", key=f"del_task_{task['id']}", help="Delete task"):
                db.delete_task(task["id"])
                st.rerun()
