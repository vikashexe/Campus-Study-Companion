# 🎓 Campus Study Companion

A personal study productivity web app built with **Python**, **Streamlit**, and **SQLite** to manage semester coursework, daily tasks, MCQ practice, and learning progress in one place.

## Features

- **Dashboard Overview:** Live KPIs for subjects, syllabus completion, tasks, MCQ accuracy, and logged study hours.
- **Subject-wise Study Planning:** Create subjects with target hours and exam dates, break them down into syllabus topics, and track status (`Not Started`, `In Progress`, `Completed`).
- **Daily Task Management:** Add prioritized tasks (`High`, `Medium`, `Low`), link them to subjects, filter by today or pending, and check them off.
- **MCQ Practice:** Practice subject-wise or difficulty-filtered multiple-choice quizzes with instant explanations, plus a custom question bank manager.
- **Progress Tracking:** Log study sessions and visualize logged vs. target hours, syllabus mastery, and MCQ accuracy per subject.

## Tech Stack

- **Language:** Python 3
- **UI:** Streamlit
- **Database:** SQLite (`sqlite3`)
- **Analytics:** Pandas

## Project Structure

```text
campus-study-companion/
├── app.py                  # Streamlit app entry point & navigation
├── db.py                   # SQLite schema, connection helper & CRUD queries
├── seed_data.py            # Starter CSE/ML demo data
├── requirements.txt
├── views/
│   ├── dashboard.py
│   ├── study_planner.py
│   ├── task_manager.py
│   ├── mcq_practice.py
│   └── progress_tracker.py
└── tests/
    └── test_db.py          # Unit tests for SQLite persistence & metrics
```

## Getting Started

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the app:**
   ```bash
   python -m streamlit run app.py
   ```

4. **Run tests:**
   ```bash
   python -m unittest discover -s tests -v
   ```
