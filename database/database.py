"""
database.py
------------------------------------------------------------
SQLite persistence layer for RecruitAI.

Tables:
    jobs        -- job requirements / open roles
    candidates  -- parsed candidate profiles
    pipeline    -- links a candidate to a job with a hiring stage
    activity    -- audit log of actions (for the analytics/viva story)

Design notes for the viva:
    - SQLite is used per Track A's suggested stack; the schema is
      written so a swap to PostgreSQL (Track B) only requires
      changing the connection string, since we avoid SQLite-only
      syntax where possible.
    - Candidate PII (email/phone) is stored as-is for MVP purposes;
      see README "Privacy & Compliance" for the production hardening
      path (encryption at rest, consent flags, deletion endpoint).
"""

import sqlite3
import os
import json
from datetime import datetime
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "recruitai.db")

PIPELINE_STAGES = [
    "Applied",
    "Screening",
    "Shortlisted",
    "Interview Scheduled",
    "Interviewed",
    "Offer Extended",
    "Hired",
    "Rejected",
]


@contextmanager
def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def create_database():
    """Idempotent schema creation. Safe to call on every app start."""
    with get_connection() as conn:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                department TEXT,
                location TEXT,
                experience_min INTEGER DEFAULT 0,
                experience_max INTEGER DEFAULT 15,
                required_skills TEXT,      -- JSON list
                nice_to_have_skills TEXT,  -- JSON list
                education_requirement TEXT,
                description TEXT,
                notice_period_pref TEXT,
                created_at TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                email TEXT,
                phone TEXT,
                education TEXT,
                skills TEXT,           -- JSON list
                experience TEXT,
                experience_years REAL DEFAULT 0,
                projects TEXT,
                certifications TEXT,
                notice_period TEXT,
                current_ctc TEXT,
                expected_ctc TEXT,
                location TEXT,
                resume_filename TEXT,
                raw_text TEXT,
                extraction_mode TEXT,   -- "llm" or "rule_based"
                created_at TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS pipeline (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                candidate_id INTEGER NOT NULL,
                job_id INTEGER NOT NULL,
                stage TEXT DEFAULT 'Applied',
                match_score REAL DEFAULT 0,
                score_breakdown TEXT,   -- JSON dict
                notes TEXT,
                updated_at TEXT,
                FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                UNIQUE(candidate_id, job_id)
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS activity (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                action TEXT,
                detail TEXT,
                created_at TEXT
            )
        """)


def log_activity(action: str, detail: str = ""):
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO activity (action, detail, created_at) VALUES (?, ?, ?)",
            (action, detail, datetime.utcnow().isoformat()),
        )


# ------------------------------------------------------------
# CANDIDATES
# ------------------------------------------------------------

def save_candidate(name, email, phone, education, skills, experience,
                    projects, certifications, experience_years=0,
                    notice_period="", current_ctc="", expected_ctc="",
                    location="", resume_filename="", raw_text="",
                    extraction_mode="rule_based"):
    skills_json = json.dumps(skills) if isinstance(skills, list) else json.dumps(
        [s.strip() for s in str(skills).split(",") if s.strip()]
    )

    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO candidates
                (name, email, phone, education, skills, experience,
                 experience_years, projects, certifications, notice_period,
                 current_ctc, expected_ctc, location, resume_filename,
                 raw_text, extraction_mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, email, phone, education, skills_json, experience,
            experience_years, projects, certifications, notice_period,
            current_ctc, expected_ctc, location, resume_filename,
            raw_text, extraction_mode, datetime.utcnow().isoformat()
        ))
        candidate_id = cur.lastrowid

    log_activity("candidate_added", f"{name} ({email})")
    return candidate_id


def get_candidates():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM candidates ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]


def get_candidate_by_id(candidate_id):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM candidates WHERE id = ?", (candidate_id,)
        ).fetchone()
        return dict(row) if row else None


def delete_candidate(candidate_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM candidates WHERE id = ?", (candidate_id,))
    log_activity("candidate_deleted", f"id={candidate_id}")


# ------------------------------------------------------------
# JOBS
# ------------------------------------------------------------

def save_job(title, department, location, experience_min, experience_max,
             required_skills, nice_to_have_skills, education_requirement,
             description, notice_period_pref=""):
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO jobs
                (title, department, location, experience_min, experience_max,
                 required_skills, nice_to_have_skills, education_requirement,
                 description, notice_period_pref, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            title, department, location, experience_min, experience_max,
            json.dumps(required_skills), json.dumps(nice_to_have_skills),
            education_requirement, description, notice_period_pref,
            datetime.utcnow().isoformat()
        ))
        job_id = cur.lastrowid
    log_activity("job_created", title)
    return job_id


def get_jobs():
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]


def get_job_by_id(job_id):
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None


def delete_job(job_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    log_activity("job_deleted", f"id={job_id}")


# ------------------------------------------------------------
# PIPELINE
# ------------------------------------------------------------

def upsert_pipeline_entry(candidate_id, job_id, match_score=0,
                           score_breakdown=None, stage="Applied", notes=""):
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM pipeline WHERE candidate_id=? AND job_id=?",
            (candidate_id, job_id)
        ).fetchone()

        breakdown_json = json.dumps(score_breakdown or {})

        if existing:
            conn.execute("""
                UPDATE pipeline
                SET match_score=?, score_breakdown=?, updated_at=?
                WHERE id=?
            """, (match_score, breakdown_json, datetime.utcnow().isoformat(), existing["id"]))
            return existing["id"]
        else:
            cur = conn.execute("""
                INSERT INTO pipeline
                    (candidate_id, job_id, stage, match_score, score_breakdown, notes, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (candidate_id, job_id, stage, match_score, breakdown_json, notes,
                  datetime.utcnow().isoformat()))
            return cur.lastrowid


def update_pipeline_stage(pipeline_id, stage):
    with get_connection() as conn:
        conn.execute(
            "UPDATE pipeline SET stage=?, updated_at=? WHERE id=?",
            (stage, datetime.utcnow().isoformat(), pipeline_id)
        )
    log_activity("stage_updated", f"pipeline_id={pipeline_id} -> {stage}")


def get_pipeline_for_job(job_id):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT p.*, c.name, c.email, c.skills, c.experience_years, c.location
            FROM pipeline p
            JOIN candidates c ON c.id = p.candidate_id
            WHERE p.job_id = ?
            ORDER BY p.match_score DESC
        """, (job_id,)).fetchall()
        return [dict(r) for r in rows]


def get_pipeline_summary():
    """Stage counts across all jobs — used for the funnel chart."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT stage, COUNT(*) as count FROM pipeline GROUP BY stage
        """).fetchall()
        return {r["stage"]: r["count"] for r in rows}


def get_recent_activity(limit=20):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM activity ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
