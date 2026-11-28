
import sqlite3
import hashlib
from datetime import datetime
from pathlib import Path


DB_PATH = Path(__file__).with_name("job_alerts.db")


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS discovered_jobs (
                job_id TEXT PRIMARY KEY,
                company TEXT,
                job_title TEXT,
                location TEXT,
                apply_link TEXT,
                source TEXT,
                first_seen TEXT
            )
        """)

        conn.commit()


def create_job_id(job):

    company = str(job.get("Company", "")).strip().lower()
    title = str(job.get("Job Title", "")).strip().lower()
    location = str(job.get("Location", "")).strip().lower()
    link = str(job.get("Apply Link", "")).strip().lower()

    # Prefer application link for identifying a listing.
    if link:
        unique_value = link.rstrip("/")
    else:
        unique_value = f"{company}|{title}|{location}"

    return hashlib.sha256(
        unique_value.encode("utf-8")
    ).hexdigest()


def record_new_jobs(jobs):
    """
    Save discovered jobs and return only previously unseen jobs.
    """

    initialize_database()

    new_jobs = []

    with get_connection() as conn:

        for job in jobs:

            job_id = create_job_id(job)

            cursor = conn.execute("""
                INSERT OR IGNORE INTO discovered_jobs (
                    job_id,
                    company,
                    job_title,
                    location,
                    apply_link,
                    source,
                    first_seen
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                job_id,
                str(job.get("Company", "")),
                str(job.get("Job Title", "")),
                str(job.get("Location", "")),
                str(job.get("Apply Link", "")),
                str(job.get("Source", "")),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))

            if cursor.rowcount == 1:
                new_jobs.append(job)

        conn.commit()

    return new_jobs


def load_alert_history(limit=100):
    """Return recently discovered jobs."""

    initialize_database()

    with get_connection() as conn:

        cursor = conn.execute("""
            SELECT
                company AS Company,
                job_title AS 'Job Title',
                location AS Location,
                apply_link AS 'Apply Link',
                source AS Source,
                first_seen AS 'First Seen'
            FROM discovered_jobs
            ORDER BY first_seen DESC
            LIMIT ?
        """, (limit,))

        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchall()

    import pandas as pd

    return pd.DataFrame(rows, columns=columns)


def get_total_discovered():

    initialize_database()

    with get_connection() as conn:

        result = conn.execute("""
            SELECT COUNT(*)
            FROM discovered_jobs
        """).fetchone()

    return result[0]


initialize_database()
