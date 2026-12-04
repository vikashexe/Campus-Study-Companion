"""Streamlit AppTest smoke and flow tests for Campus Study Companion."""

from __future__ import annotations

import os
from pathlib import Path
import tempfile
import unittest

from streamlit.testing.v1 import AppTest


class TestCampusStudyUI(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "ui_test.db"
        self._prev_env = os.environ.get("CAMPUS_STUDY_DB")
        os.environ["CAMPUS_STUDY_DB"] = str(self.db_path)

    def tearDown(self) -> None:
        if self._prev_env is None:
            os.environ.pop("CAMPUS_STUDY_DB", None)
        else:
            os.environ["CAMPUS_STUDY_DB"] = self._prev_env
        self._tmpdir.cleanup()

    def test_all_pages_render_without_exceptions(self) -> None:
        app_path = str(Path(__file__).resolve().parent.parent / "app.py")
        at = AppTest.from_file(app_path, default_timeout=30)
        at.run()
        self.assertFalse(at.exception, msg=f"Dashboard error: {at.exception}")
        self.assertTrue(any("Campus Study Companion" in t.value for t in at.title))

        for page_label in (
            "📚 Study Planner",
            "✅ Daily Tasks",
            "🧠 MCQ Practice",
            "📈 Progress Tracker",
        ):
            at.sidebar.radio[0].set_value(page_label).run()
            self.assertFalse(at.exception, msg=f"Error on {page_label}: {at.exception}")

    def test_mcq_quiz_flow(self) -> None:
        app_path = str(Path(__file__).resolve().parent.parent / "app.py")
        at = AppTest.from_file(app_path, default_timeout=30)
        at.run()
        at.sidebar.radio[0].set_value("🧠 MCQ Practice").run()
        self.assertFalse(at.exception)

        start_btn = [b for b in at.button if b.label == "Start / Restart Quiz"][0]
        start_btn.click().run()
        self.assertFalse(at.exception)

        submit_btn = [b for b in at.button if b.label == "Submit Answer"][0]
        submit_btn.click().run()
        self.assertFalse(at.exception)
        self.assertTrue(
            any("Next Question" in b.label or "Finish Quiz" in b.label for b in at.button)
        )


if __name__ == "__main__":
    unittest.main()
