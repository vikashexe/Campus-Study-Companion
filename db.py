"""SQLite database layer for Campus Study Companion."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
import os
import sqlite3
from typing import Any, Iterator

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "campus_study.db"

VALID_TOPIC_STATUSES = ("Not Started", "In Progress", "Completed")
VALID_PRIORITIES = ("High", "Medium", "Low")
VALID_DIFFICULTIES = ("Easy", "Medium", "Hard")
VALID_OPTIONS = ("A", "B", "C", "D")


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _today_iso() -> str:
    return date.today().isoformat()


@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with foreign keys enabled and row dicts."""
    env_path = os.environ.get("CAMPUS_STUDY_DB")
    path = Path(db_path) if db_path is not None else (Path(env_path) if env_path else DEFAULT_DB_PATH)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | str | None = None) -> None:
    """Create all database tables if they do not exist."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                code TEXT NOT NULL DEFAULT '',
                target_hours REAL NOT NULL DEFAULT 10.0,
                exam_date TEXT DEFAULT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS study_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Not Started',
                estimated_hours REAL NOT NULL DEFAULT 2.0,
                logged_hours REAL NOT NULL DEFAULT 0.0,
                target_date TEXT DEFAULT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS daily_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER DEFAULT NULL,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'Medium',
                is_completed INTEGER NOT NULL DEFAULT 0,
                completed_at TEXT DEFAULT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE SET NULL
            );

            CREATE TABLE IF NOT EXISTS mcqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                option_a TEXT NOT NULL,
                option_b TEXT NOT NULL,
                option_c TEXT NOT NULL,
                option_d TEXT NOT NULL,
                correct_option TEXT NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Medium',
                explanation TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS mcq_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mcq_id INTEGER NOT NULL,
                subject_id INTEGER NOT NULL,
                selected_option TEXT NOT NULL,
                is_correct INTEGER NOT NULL,
                attempted_at TEXT NOT NULL,
                FOREIGN KEY (mcq_id) REFERENCES mcqs(id) ON DELETE CASCADE,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS study_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER NOT NULL,
                topic_id INTEGER DEFAULT NULL,
                duration_minutes INTEGER NOT NULL,
                study_date TEXT NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (subject_id) REFERENCES subjects(id) ON DELETE CASCADE,
                FOREIGN KEY (topic_id) REFERENCES study_topics(id) ON DELETE SET NULL
            );
            """
        )


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


# --- Subjects ---

def add_subject(
    name: str,
    code: str = "",
    target_hours: float = 10.0,
    exam_date: str | None = None,
    db_path: Path | str | None = None,
) -> int:
    clean_name = name.strip()
    if not clean_name:
        raise ValueError("Subject name cannot be empty.")
    if target_hours <= 0:
        raise ValueError("Target hours must be greater than zero.")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO subjects (name, code, target_hours, exam_date, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (clean_name, code.strip().upper(), float(target_hours), exam_date or None, _now_iso()),
        )
        return int(cursor.lastrowid)


def list_subjects(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM subjects ORDER BY name ASC").fetchall()
        return _rows_to_dicts(rows)


def delete_subject(subject_id: int, db_path: Path | str | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM subjects WHERE id = ?", (subject_id,))


# --- Study Topics (Subject-wise Planning) ---

def add_topic(
    subject_id: int,
    title: str,
    estimated_hours: float = 2.0,
    target_date: str | None = None,
    notes: str = "",
    status: str = "Not Started",
    db_path: Path | str | None = None,
) -> int:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Topic title cannot be empty.")
    if status not in VALID_TOPIC_STATUSES:
        raise ValueError(f"Invalid status: {status}")
    if estimated_hours <= 0:
        raise ValueError("Estimated hours must be greater than zero.")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_topics
                (subject_id, title, status, estimated_hours, logged_hours, target_date, notes, created_at)
            VALUES (?, ?, ?, ?, 0.0, ?, ?, ?)
            """,
            (
                subject_id,
                clean_title,
                status,
                float(estimated_hours),
                target_date or None,
                notes.strip(),
                _now_iso(),
            ),
        )
        return int(cursor.lastrowid)


def list_topics(
    subject_id: int | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT t.*, s.name AS subject_name, s.code AS subject_code
        FROM study_topics t
        JOIN subjects s ON s.id = t.subject_id
    """
    params: tuple[Any, ...] = ()
    if subject_id is not None:
        query += " WHERE t.subject_id = ?"
        params = (subject_id,)
    query += " ORDER BY CASE t.status WHEN 'In Progress' THEN 0 WHEN 'Not Started' THEN 1 ELSE 2 END, t.target_date IS NULL, t.target_date ASC, t.id ASC"
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return _rows_to_dicts(rows)


def update_topic(
    topic_id: int,
    status: str | None = None,
    logged_hours: float | None = None,
    notes: str | None = None,
    db_path: Path | str | None = None,
) -> None:
    updates: list[str] = []
    params: list[Any] = []
    if status is not None:
        if status not in VALID_TOPIC_STATUSES:
            raise ValueError(f"Invalid status: {status}")
        updates.append("status = ?")
        params.append(status)
    if logged_hours is not None:
        updates.append("logged_hours = ?")
        params.append(max(0.0, float(logged_hours)))
    if notes is not None:
        updates.append("notes = ?")
        params.append(notes.strip())
    if not updates:
        return
    params.append(topic_id)
    with get_connection(db_path) as conn:
        conn.execute(f"UPDATE study_topics SET {', '.join(updates)} WHERE id = ?", params)


def delete_topic(topic_id: int, db_path: Path | str | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM study_topics WHERE id = ?", (topic_id,))


# --- Daily Tasks ---

def add_task(
    title: str,
    due_date: str | None = None,
    priority: str = "Medium",
    subject_id: int | None = None,
    db_path: Path | str | None = None,
) -> int:
    clean_title = title.strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")
    if priority not in VALID_PRIORITIES:
        raise ValueError(f"Invalid priority: {priority}")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO daily_tasks (subject_id, title, due_date, priority, is_completed, completed_at, created_at)
            VALUES (?, ?, ?, ?, 0, NULL, ?)
            """,
            (subject_id, clean_title, due_date or _today_iso(), priority, _now_iso()),
        )
        return int(cursor.lastrowid)


def list_tasks(
    subject_id: int | None = None,
    only_pending: bool = False,
    due_date: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT d.*, COALESCE(s.name, 'General') AS subject_name
        FROM daily_tasks d
        LEFT JOIN subjects s ON s.id = d.subject_id
        WHERE 1 = 1
    """
    params: list[Any] = []
    if subject_id is not None:
        query += " AND d.subject_id = ?"
        params.append(subject_id)
    if only_pending:
        query += " AND d.is_completed = 0"
    if due_date is not None:
        query += " AND d.due_date = ?"
        params.append(due_date)
    query += """
        ORDER BY d.is_completed ASC,
                 d.due_date ASC,
                 CASE d.priority WHEN 'High' THEN 0 WHEN 'Medium' THEN 1 ELSE 2 END,
                 d.id DESC
    """
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return _rows_to_dicts(rows)


def set_task_completed(
    task_id: int,
    completed: bool,
    db_path: Path | str | None = None,
) -> None:
    completed_at = _now_iso() if completed else None
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE daily_tasks SET is_completed = ?, completed_at = ? WHERE id = ?",
            (1 if completed else 0, completed_at, task_id),
        )


def delete_task(task_id: int, db_path: Path | str | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM daily_tasks WHERE id = ?", (task_id,))


# --- MCQs & Attempts ---

def add_mcq(
    subject_id: int,
    question: str,
    option_a: str,
    option_b: str,
    option_c: str,
    option_d: str,
    correct_option: str,
    difficulty: str = "Medium",
    explanation: str = "",
    db_path: Path | str | None = None,
) -> int:
    clean_q = question.strip()
    if not clean_q:
        raise ValueError("Question text cannot be empty.")
    options = [option_a.strip(), option_b.strip(), option_c.strip(), option_d.strip()]
    if any(not opt for opt in options):
        raise ValueError("All four options (A, B, C, D) are required.")
    norm_correct = correct_option.strip().upper()
    if norm_correct not in VALID_OPTIONS:
        raise ValueError("Correct option must be A, B, C, or D.")
    if difficulty not in VALID_DIFFICULTIES:
        raise ValueError(f"Invalid difficulty: {difficulty}")

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO mcqs (
                subject_id, question, option_a, option_b, option_c, option_d,
                correct_option, difficulty, explanation, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                subject_id,
                clean_q,
                options[0],
                options[1],
                options[2],
                options[3],
                norm_correct,
                difficulty,
                explanation.strip(),
                _now_iso(),
            ),
        )
        return int(cursor.lastrowid)


def list_mcqs(
    subject_id: int | None = None,
    difficulty: str | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT m.*, s.name AS subject_name
        FROM mcqs m
        JOIN subjects s ON s.id = m.subject_id
        WHERE 1 = 1
    """
    params: list[Any] = []
    if subject_id is not None:
        query += " AND m.subject_id = ?"
        params.append(subject_id)
    if difficulty is not None and difficulty != "All":
        query += " AND m.difficulty = ?"
        params.append(difficulty)
    query += " ORDER BY m.id ASC"
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return _rows_to_dicts(rows)


def record_mcq_attempt(
    mcq_id: int,
    selected_option: str,
    db_path: Path | str | None = None,
) -> bool:
    norm_selected = selected_option.strip().upper()
    if norm_selected not in VALID_OPTIONS:
        raise ValueError("Selected option must be A, B, C, or D.")
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT subject_id, correct_option FROM mcqs WHERE id = ?",
            (mcq_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"MCQ {mcq_id} not found.")
        is_correct = norm_selected == row["correct_option"]
        conn.execute(
            """
            INSERT INTO mcq_attempts (mcq_id, subject_id, selected_option, is_correct, attempted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (mcq_id, row["subject_id"], norm_selected, 1 if is_correct else 0, _now_iso()),
        )
        return is_correct


def delete_mcq(mcq_id: int, db_path: Path | str | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM mcqs WHERE id = ?", (mcq_id,))


# --- Study Logs & Progress Summaries ---

def log_study_session(
    subject_id: int,
    duration_minutes: int,
    study_date: str | None = None,
    topic_id: int | None = None,
    notes: str = "",
    db_path: Path | str | None = None,
) -> int:
    if duration_minutes <= 0:
        raise ValueError("Duration must be greater than zero minutes.")
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_logs (subject_id, topic_id, duration_minutes, study_date, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                subject_id,
                topic_id,
                int(duration_minutes),
                study_date or _today_iso(),
                notes.strip(),
                _now_iso(),
            ),
        )
        if topic_id is not None:
            conn.execute(
                "UPDATE study_topics SET logged_hours = logged_hours + ? WHERE id = ?",
                (round(duration_minutes / 60.0, 2), topic_id),
            )
        return int(cursor.lastrowid)


def list_study_logs(
    subject_id: int | None = None,
    limit: int = 50,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    query = """
        SELECT l.*, s.name AS subject_name, COALESCE(t.title, '-') AS topic_title
        FROM study_logs l
        JOIN subjects s ON s.id = l.subject_id
        LEFT JOIN study_topics t ON t.id = l.topic_id
    """
    params: list[Any] = []
    if subject_id is not None:
        query += " WHERE l.subject_id = ?"
        params.append(subject_id)
    query += " ORDER BY l.study_date DESC, l.id DESC LIMIT ?"
    params.append(limit)
    with get_connection(db_path) as conn:
        rows = conn.execute(query, params).fetchall()
        return _rows_to_dicts(rows)


def get_overview_metrics(db_path: Path | str | None = None) -> dict[str, Any]:
    """Return aggregate dashboard KPIs across subjects, tasks, MCQs, and study logs."""
    with get_connection(db_path) as conn:
        subj_count = conn.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
        topic_row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed
            FROM study_topics
            """
        ).fetchone()
        task_row = conn.execute(
            """
            SELECT COUNT(*) AS total,
                   SUM(CASE WHEN is_completed = 1 THEN 1 ELSE 0 END) AS completed
            FROM daily_tasks
            """
        ).fetchone()
        mcq_row = conn.execute(
            """
            SELECT COUNT(*) AS attempts,
                   SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) AS correct
            FROM mcq_attempts
            """
        ).fetchone()
        minutes_total = conn.execute(
            "SELECT COALESCE(SUM(duration_minutes), 0) FROM study_logs"
        ).fetchone()[0]

    total_topics = int(topic_row["total"] or 0)
    done_topics = int(topic_row["completed"] or 0)
    total_tasks = int(task_row["total"] or 0)
    done_tasks = int(task_row["completed"] or 0)
    total_attempts = int(mcq_row["attempts"] or 0)
    correct_attempts = int(mcq_row["correct"] or 0)

    return {
        "subjects": int(subj_count),
        "topics_total": total_topics,
        "topics_completed": done_topics,
        "topic_completion_pct": round((done_topics / total_topics) * 100, 1) if total_topics else 0.0,
        "tasks_total": total_tasks,
        "tasks_completed": done_tasks,
        "tasks_pending": total_tasks - done_tasks,
        "mcq_attempts": total_attempts,
        "mcq_correct": correct_attempts,
        "mcq_accuracy_pct": round((correct_attempts / total_attempts) * 100, 1) if total_attempts else 0.0,
        "study_hours": round(float(minutes_total) / 60.0, 1),
    }


def get_subject_progress(db_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Return per-subject breakdown of topics, logged hours, and MCQ accuracy."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT
                s.id,
                s.name,
                s.code,
                s.target_hours,
                s.exam_date,
                COALESCE(t.total_topics, 0) AS total_topics,
                COALESCE(t.completed_topics, 0) AS completed_topics,
                COALESCE(l.total_minutes, 0) AS total_minutes,
                COALESCE(m.total_attempts, 0) AS total_attempts,
                COALESCE(m.correct_attempts, 0) AS correct_attempts
            FROM subjects s
            LEFT JOIN (
                SELECT subject_id,
                       COUNT(*) AS total_topics,
                       SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) AS completed_topics
                FROM study_topics
                GROUP BY subject_id
            ) t ON t.subject_id = s.id
            LEFT JOIN (
                SELECT subject_id, SUM(duration_minutes) AS total_minutes
                FROM study_logs
                GROUP BY subject_id
            ) l ON l.subject_id = s.id
            LEFT JOIN (
                SELECT subject_id,
                       COUNT(*) AS total_attempts,
                       SUM(is_correct) AS correct_attempts
                FROM mcq_attempts
                GROUP BY subject_id
            ) m ON m.subject_id = s.id
            ORDER BY s.name ASC
            """
        ).fetchall()

    results: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        total_topics = item["total_topics"]
        attempts = item["total_attempts"]
        item["logged_hours"] = round(item["total_minutes"] / 60.0, 1)
        item["topic_pct"] = round((item["completed_topics"] / total_topics) * 100, 1) if total_topics else 0.0
        item["mcq_accuracy_pct"] = round((item["correct_attempts"] / attempts) * 100, 1) if attempts else 0.0
        results.append(item)
    return results


def clear_all_data(db_path: Path | str | None = None) -> None:
    """Delete all rows across tables (useful for resetting demo data)."""
    with get_connection(db_path) as conn:
        conn.executescript(
            """
            DELETE FROM mcq_attempts;
            DELETE FROM study_logs;
            DELETE FROM mcqs;
            DELETE FROM daily_tasks;
            DELETE FROM study_topics;
            DELETE FROM subjects;
            """
        )
