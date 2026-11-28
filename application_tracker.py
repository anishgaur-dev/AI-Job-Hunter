
import sqlite3
import pandas as pd

DB_NAME = "applications.db"


def init_db():
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            Company TEXT,
            "Job Title" TEXT,
            Location TEXT,
            "Apply Link" TEXT,
            Status TEXT DEFAULT 'Shortlisted',
            "Application Date" TEXT,
            Notes TEXT,
            UNIQUE(Company, "Job Title", "Apply Link")
        )
    """)

    conn.commit()
    conn.close()


def load_applications():
    init_db()

    conn = sqlite3.connect(DB_NAME)

    df = pd.read_sql_query(
        "SELECT * FROM applications ORDER BY id DESC",
        conn
    )

    conn.close()

    if not df.empty:
        df = df.set_index("id")

    return df


def add_application(job):
    init_db()

    conn = sqlite3.connect(DB_NAME)

    try:
        conn.execute("""
            INSERT INTO applications
            (Company, "Job Title", Location, "Apply Link",
             Status, "Application Date", Notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            job.get("Company", ""),
            job.get("Job Title", ""),
            job.get("Location", ""),
            job.get("Apply Link", ""),
            "Shortlisted",
            pd.Timestamp.today().strftime("%Y-%m-%d"),
            ""
        ))

        conn.commit()
        return True

    except sqlite3.IntegrityError:
        return False

    finally:
        conn.close()


def update_application(
    application_id,
    status,
    application_date,
    notes
):
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute("""
        UPDATE applications
        SET Status = ?,
            "Application Date" = ?,
            Notes = ?
        WHERE id = ?
    """, (
        status,
        application_date,
        notes,
        int(application_id)
    ))

    conn.commit()

    success = cursor.rowcount > 0

    conn.close()

    return success


def delete_application(application_id):
    conn = sqlite3.connect(DB_NAME)

    cursor = conn.execute(
        "DELETE FROM applications WHERE id = ?",
        (int(application_id),)
    )

    conn.commit()

    success = cursor.rowcount > 0

    conn.close()

    return success


init_db()
