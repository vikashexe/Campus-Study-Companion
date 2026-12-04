"""Interactive MCQ practice and question bank view."""

from __future__ import annotations

import random

import streamlit as st

import db


def _option_text(mcq: dict, letter: str) -> str:
    return f"{letter}. {mcq[f'option_{letter.lower()}']}"


def _reset_quiz_state() -> None:
    st.session_state["quiz_ids"] = []
    st.session_state["quiz_index"] = 0
    st.session_state["quiz_score"] = 0
    st.session_state["quiz_answered"] = False
    st.session_state["quiz_last_result"] = None


def render_mcq_practice() -> None:
    st.title("🧠 MCQ Practice")
    st.caption("Test your understanding subject-by-subject and track accuracy automatically.")

    subjects = db.list_subjects()
    if not subjects:
        st.warning("Please add a subject in **Study Planner** before practicing or adding MCQs.")
        return

    subject_map = {s["id"]: s["name"] for s in subjects}

    tab_quiz, tab_bank = st.tabs(["Practice Quiz", "Question Bank & Add MCQ"])

    with tab_quiz:
        c1, c2, c3 = st.columns([2, 1.5, 1])
        subj_choice = c1.selectbox(
            "Subject",
            options=[None] + list(subject_map.keys()),
            format_func=lambda sid: "All Subjects" if sid is None else subject_map[sid],
            key="quiz_subj_filter",
        )
        diff_choice = c2.selectbox(
            "Difficulty",
            options=["All", *db.VALID_DIFFICULTIES],
            key="quiz_diff_filter",
        )
        shuffle_q = c3.checkbox("Shuffle", value=True, key="quiz_shuffle")

        matching_mcqs = db.list_mcqs(subject_id=subj_choice, difficulty=diff_choice)
        if not matching_mcqs:
            st.info("No MCQs found for this filter. Add some in the **Question Bank & Add MCQ** tab!")
        else:
            if "quiz_ids" not in st.session_state:
                _reset_quiz_state()

            if st.button("Start / Restart Quiz", type="primary"):
                ids = [m["id"] for m in matching_mcqs]
                if shuffle_q:
                    random.shuffle(ids)
                st.session_state["quiz_ids"] = ids
                st.session_state["quiz_index"] = 0
                st.session_state["quiz_score"] = 0
                st.session_state["quiz_answered"] = False
                st.session_state["quiz_last_result"] = None
                st.rerun()

            quiz_ids: list[int] = st.session_state.get("quiz_ids", [])
            if not quiz_ids:
                st.info(f"{len(matching_mcqs)} question(s) available. Click **Start / Restart Quiz** to begin.")
            else:
                mcq_lookup = {m["id"]: m for m in matching_mcqs}
                idx = st.session_state.get("quiz_index", 0)
                total = len(quiz_ids)

                if idx >= total:
                    score = st.session_state.get("quiz_score", 0)
                    pct = round((score / total) * 100, 1) if total else 0.0
                    st.success(f"🎉 Quiz Complete! You scored **{score}/{total}** ({pct}%).")
                    if st.button("Practice Again"):
                        _reset_quiz_state()
                        st.rerun()
                else:
                    current_id = quiz_ids[idx]
                    mcq = mcq_lookup.get(current_id)
                    if mcq is None:
                        _reset_quiz_state()
                        st.rerun()

                    st.progress((idx + 1) / total)
                    st.caption(
                        f"Question {idx + 1} of {total} · {mcq['subject_name']} · "
                        f"Difficulty: **{mcq['difficulty']}** · "
                        f"Session Score: **{st.session_state['quiz_score']}**"
                    )
                    st.subheader(mcq["question"])

                    selected = st.radio(
                        "Choose an option:",
                        options=list(db.VALID_OPTIONS),
                        format_func=lambda opt: _option_text(mcq, opt),
                        key=f"quiz_radio_{idx}_{mcq['id']}",
                        disabled=st.session_state.get("quiz_answered", False),
                    )

                    col_a, col_b = st.columns([1, 4])
                    if not st.session_state.get("quiz_answered", False):
                        if col_a.button("Submit Answer", type="primary"):
                            is_correct = db.record_mcq_attempt(mcq["id"], selected)
                            st.session_state["quiz_answered"] = True
                            if is_correct:
                                st.session_state["quiz_score"] += 1
                            st.session_state["quiz_last_result"] = is_correct
                            st.rerun()
                    else:
                        is_correct = st.session_state.get("quiz_last_result", False)
                        if is_correct:
                            st.success("✅ Correct!")
                        else:
                            correct_opt = mcq["correct_option"]
                            st.error(f"❌ Incorrect. Correct answer: **{_option_text(mcq, correct_opt)}**")
                        if mcq["explanation"]:
                            st.info(f"💡 **Explanation:** {mcq['explanation']}")

                        next_label = "Finish Quiz" if idx + 1 >= total else "Next Question ➡️"
                        if col_a.button(next_label, type="primary"):
                            st.session_state["quiz_index"] += 1
                            st.session_state["quiz_answered"] = False
                            st.session_state["quiz_last_result"] = None
                            st.rerun()

    with tab_bank:
        with st.form("add_mcq_form", clear_on_submit=True):
            st.subheader("Add New MCQ")
            c1, c2 = st.columns([2, 1])
            subj_id = c1.selectbox(
                "Subject *",
                options=list(subject_map.keys()),
                format_func=lambda sid: subject_map[sid],
                key="bank_mcq_subj",
            )
            difficulty = c2.selectbox("Difficulty", options=list(db.VALID_DIFFICULTIES), index=1)
            question = st.text_area("Question *", placeholder="Enter the multiple-choice question...")
            o1, o2 = st.columns(2)
            opt_a = o1.text_input("Option A *")
            opt_b = o2.text_input("Option B *")
            o3, o4 = st.columns(2)
            opt_c = o3.text_input("Option C *")
            opt_d = o4.text_input("Option D *")
            correct = st.selectbox("Correct Option *", options=list(db.VALID_OPTIONS))
            explanation = st.text_input("Explanation (optional)", placeholder="Why is this option correct?")

            if st.form_submit_button("Save MCQ", type="primary"):
                try:
                    db.add_mcq(
                        subj_id,
                        question,
                        opt_a,
                        opt_b,
                        opt_c,
                        opt_d,
                        correct,
                        difficulty,
                        explanation,
                    )
                    st.success("MCQ added to question bank!")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))

        st.subheader("Stored Questions")
        all_mcqs = db.list_mcqs()
        if not all_mcqs:
            st.info("No questions in the bank yet.")
        else:
            for item in all_mcqs:
                with st.expander(f"[{item['subject_name']} · {item['difficulty']}] {item['question']}"):
                    for letter in db.VALID_OPTIONS:
                        prefix = "✅ " if letter == item["correct_option"] else ""
                        st.markdown(f"- {prefix}**{letter}.** {item[f'option_{letter.lower()}']}")
                    if item["explanation"]:
                        st.caption(f"💡 {item['explanation']}")
                    if st.button("Delete Question", key=f"del_mcq_{item['id']}"):
                        db.delete_mcq(item["id"])
                        st.rerun()
