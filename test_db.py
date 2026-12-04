"""Unit tests for the SQLite database layer and seed script."""

from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

import db
import seed_data


class TestCampusStudyDB(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmpdir.name) / "test_study.db"
        db.init_db(self.db_path)

    def tearDown(self) -> None:
        self._tmpdir.cleanup()

    def test_subject_and_topic_lifecycle(self) -> None:
        subj_id = db.add_subject("Machine Learning", "AI401", 25.0, "2026-12-30", self.db_path)
        subjects = db.list_subjects(self.db_path)
        self.assertEqual(len(subjects), 1)
        self.assertEqual(subjects[0]["code"], "AI401")

        topic_id = db.add_topic(subj_id, "Gradient Descent", 4.0, "2026-12-10", "NumPy impl", db_path=self.db_path)
        topics = db.list_topics(subject_id=subj_id, db_path=self.db_path)
        self.assertEqual(len(topics), 1)
        self.assertEqual(topics[0]["status"], "Not Started")

        db.update_topic(topic_id, status="Completed", logged_hours=3.5, db_path=self.db_path)
        updated = db.list_topics(subject_id=subj_id, db_path=self.db_path)[0]
        self.assertEqual(updated["status"], "Completed")
        self.assertAlmostEqual(updated["logged_hours"], 3.5)

        # Cascade delete removes topics when subject is deleted
        db.delete_subject(subj_id, self.db_path)
        self.assertEqual(db.list_topics(db_path=self.db_path), [])

    def test_daily_tasks(self) -> None:
        subj_id = db.add_subject("DBMS", "CS302", db_path=self.db_path)
        task_id = db.add_task("Practice SQL Joins", "2026-12-05", "High", subj_id, self.db_path)
        general_id = db.add_task("Organize notes", "2026-12-05", "Low", None, self.db_path)

        pending = db.list_tasks(only_pending=True, db_path=self.db_path)
        self.assertEqual(len(pending), 2)
        self.assertEqual(pending[0]["id"], task_id)  # High priority first

        db.set_task_completed(task_id, True, self.db_path)
        pending_after = db.list_tasks(only_pending=True, db_path=self.db_path)
        self.assertEqual([t["id"] for t in pending_after], [general_id])

    def test_mcq_and_attempts(self) -> None:
        subj_id = db.add_subject("DSA", "CS201", db_path=self.db_path)
        mcq_id = db.add_mcq(
            subj_id,
            "Time complexity of binary search?",
            "O(1)",
            "O(log n)",
            "O(n)",
            "O(n^2)",
            "B",
            "Easy",
            "Halves search space each step.",
            self.db_path,
        )
        self.assertFalse(db.record_mcq_attempt(mcq_id, "C", self.db_path))
        self.assertTrue(db.record_mcq_attempt(mcq_id, "B", self.db_path))

        metrics = db.get_overview_metrics(self.db_path)
        self.assertEqual(metrics["mcq_attempts"], 2)
        self.assertEqual(metrics["mcq_correct"], 1)
        self.assertAlmostEqual(metrics["mcq_accuracy_pct"], 50.0)

    def test_study_logs_and_progress(self) -> None:
        subj_id = db.add_subject("OS", "CS304", target_hours=10.0, db_path=self.db_path)
        topic_id = db.add_topic(subj_id, "Deadlocks", 2.0, db_path=self.db_path)
        db.log_study_session(subj_id, 90, "2026-12-04", topic_id, "Banker's algo", self.db_path)

        progress = db.get_subject_progress(self.db_path)
        self.assertEqual(len(progress), 1)
        self.assertAlmostEqual(progress[0]["logged_hours"], 1.5)

        topics = db.list_topics(subj_id, self.db_path)
        self.assertAlmostEqual(topics[0]["logged_hours"], 1.5)

    def test_seed_idempotency(self) -> None:
        seeded = seed_data.seed_sample_data(self.db_path)
        self.assertTrue(seeded)
        self.assertFalse(seed_data.seed_sample_data(self.db_path, force=False))

        metrics = db.get_overview_metrics(self.db_path)
        self.assertGreaterEqual(metrics["subjects"], 4)
        self.assertGreater(metrics["topics_total"], 0)
        self.assertGreater(metrics["tasks_total"], 0)
        self.assertGreater(metrics["mcq_attempts"], 0)


if __name__ == "__main__":
    unittest.main()
