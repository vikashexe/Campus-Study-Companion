"""Starter seed data for Campus Study Companion."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import db


def seed_sample_data(db_path: Path | str | None = None, force: bool = False) -> bool:
    """Populate sample subjects, topics, tasks, MCQs, and logs.

    Returns True if data was seeded, False if subjects already existed (unless force=True).
    """
    db.init_db(db_path)
    if not force and db.list_subjects(db_path):
        return False
    if force:
        db.clear_all_data(db_path)

    today = date.today()
    iso = lambda offset: (today + timedelta(days=offset)).isoformat()

    # 1. Subjects
    dsa_id = db.add_subject("Data Structures & Algorithms", "CS201", 25.0, iso(21), db_path)
    dbms_id = db.add_subject("Database Management Systems", "CS302", 18.0, iso(25), db_path)
    ml_id = db.add_subject("Machine Learning Foundations", "AI401", 30.0, iso(28), db_path)
    os_id = db.add_subject("Operating Systems", "CS304", 16.0, iso(32), db_path)

    # 2. Study Topics
    t_arrays = db.add_topic(dsa_id, "Arrays, Sliding Window & Two Pointers", 4.0, iso(2), "Practice 10 LeetCode problems.", "Completed", db_path)
    t_trees = db.add_topic(dsa_id, "Binary Trees & BST Traversals", 5.0, iso(5), "Focus on recursion & BFS.", "In Progress", db_path)
    db.add_topic(dsa_id, "Dynamic Programming Basics", 6.0, iso(10), "Knapsack and LCS patterns.", "Not Started", db_path)

    t_norm = db.add_topic(dbms_id, "Normalization (1NF to BCNF)", 3.0, iso(3), "Revise functional dependencies.", "Completed", db_path)
    db.add_topic(dbms_id, "SQL Joins, Indexes & Query Plans", 4.0, iso(6), "Compare B-Tree vs Hash index.", "In Progress", db_path)

    t_linreg = db.add_topic(ml_id, "Linear Regression & Gradient Descent", 5.0, iso(4), "Derive cost function & implement in NumPy.", "Completed", db_path)
    t_eval = db.add_topic(ml_id, "Bias-Variance Tradeoff & Cross Validation", 4.0, iso(7), "Plot learning curves.", "In Progress", db_path)
    db.add_topic(ml_id, "Decision Trees & Random Forests", 5.0, iso(12), "Understand Gini vs Entropy.", "Not Started", db_path)

    db.add_topic(os_id, "CPU Scheduling & Deadlocks", 4.0, iso(8), "Banker's algorithm walkthrough.", "Not Started", db_path)

    # 3. Daily Tasks
    db.add_task("Solve 3 Binary Tree recursion problems", iso(0), "High", dsa_id, db_path)
    db.add_task("Implement Gradient Descent from scratch in Python", iso(0), "High", ml_id, db_path)
    db.add_task("Write SQL practice queries for INNER & LEFT JOIN", iso(0), "Medium", dbms_id, db_path)
    db.add_task("Review OS process states diagram", iso(1), "Low", os_id, db_path)
    done_task = db.add_task("Revise 1NF, 2NF, 3NF definitions", iso(-1), "Medium", dbms_id, db_path)
    db.set_task_completed(done_task, True, db_path)

    # 4. MCQs
    mcq_rows = [
        (
            dsa_id,
            "What is the worst-case time complexity of searching an element in a balanced Binary Search Tree (e.g., AVL tree) with n nodes?",
            "O(1)",
            "O(log n)",
            "O(n)",
            "O(n log n)",
            "B",
            "Easy",
            "A balanced BST keeps height O(log n), so search takes O(log n) time.",
        ),
        (
            dsa_id,
            "Which data structure is used internally by Breadth-First Search (BFS) on a graph?",
            "Stack",
            "Queue",
            "Priority Queue",
            "Hash Table",
            "B",
            "Easy",
            "BFS explores nodes level by level using a FIFO Queue.",
        ),
        (
            dbms_id,
            "Which normal form eliminates transitive dependencies of non-prime attributes on a candidate key?",
            "1NF",
            "2NF",
            "3NF",
            "UNF",
            "C",
            "Medium",
            "Third Normal Form (3NF) removes transitive functional dependencies.",
        ),
        (
            dbms_id,
            "In SQLite, which clause filters grouped rows after aggregation?",
            "WHERE",
            "HAVING",
            "ORDER BY",
            "DISTINCT",
            "B",
            "Easy",
            "WHERE filters individual rows before grouping; HAVING filters groups after GROUP BY.",
        ),
        (
            ml_id,
            "What happens to model variance and bias when you increase k in k-Nearest Neighbors (k-NN)?",
            "Bias increases, variance decreases",
            "Bias decreases, variance increases",
            "Both bias and variance increase",
            "Both bias and variance decrease",
            "A",
            "Medium",
            "Larger k smooths decision boundaries, increasing bias and reducing variance.",
        ),
        (
            ml_id,
            "Which metric is most informative on a heavily imbalanced binary classification dataset?",
            "Accuracy",
            "Precision-Recall AUC (PR-AUC)",
            "Mean Squared Error",
            "R-squared",
            "B",
            "Hard",
            "Accuracy can look misleadingly high on imbalanced classes; PR-AUC focuses on the minority positive class.",
        ),
        (
            os_id,
            "Which condition is NOT one of Coffman's four necessary conditions for deadlock?",
            "Mutual Exclusion",
            "Hold and Wait",
            "Preemption",
            "Circular Wait",
            "C",
            "Medium",
            "The four conditions are Mutual Exclusion, Hold and Wait, No Preemption, and Circular Wait.",
        ),
    ]
    mcq_ids = [db.add_mcq(*row, db_path=db_path) for row in mcq_rows]

    # Sample attempts so Progress Tracking shows meaningful charts immediately
    db.record_mcq_attempt(mcq_ids[0], "B", db_path)
    db.record_mcq_attempt(mcq_ids[1], "B", db_path)
    db.record_mcq_attempt(mcq_ids[2], "C", db_path)
    db.record_mcq_attempt(mcq_ids[4], "B", db_path)  # one incorrect attempt
    db.record_mcq_attempt(mcq_ids[4], "A", db_path)

    # 5. Study Logs
    db.log_study_session(dsa_id, 90, iso(-2), t_arrays, "Solved sliding window problems", db_path)
    db.log_study_session(dbms_id, 60, iso(-1), t_norm, "Completed normalization notes", db_path)
    db.log_study_session(ml_id, 120, iso(-1), t_linreg, "Implemented gradient descent in NumPy", db_path)
    db.log_study_session(dsa_id, 45, iso(0), t_trees, "Practiced tree traversals", db_path)
    db.log_study_session(ml_id, 60, iso(0), t_eval, "Reviewed cross-validation splits", db_path)

    return True
