
import sqlite3
import json
import uuid

from datetime import datetime
from pathlib import Path


DB_PATH = Path(__file__).parent / "data" / "requests.db"


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS requests (
                request_id TEXT PRIMARY KEY,
                title TEXT,
                description TEXT,
                area TEXT,
                impact TEXT,
                category TEXT,
                priority TEXT,
                assigned_team TEXT,
                confidence TEXT,
                summary TEXT,
                requirements TEXT,
                questions TEXT,
                next_steps TEXT,
                acceptance_criteria TEXT,
                status TEXT DEFAULT 'New',
                created_at TEXT,
                review_status TEXT DEFAULT 'Pending',
                reviewed_category TEXT,
                reviewed_priority TEXT,
                reviewed_team TEXT,
                reviewer_comment TEXT,
                reviewed_at TEXT
            )
        """)

        existing = {
            row[1]
            for row in conn.execute(
                "PRAGMA table_info(requests)"
            ).fetchall()
        }

        migrations = {
            "review_status": "TEXT DEFAULT 'Pending'",
            "reviewed_category": "TEXT",
            "reviewed_priority": "TEXT",
            "reviewed_team": "TEXT",
            "reviewer_comment": "TEXT",
            "reviewed_at": "TEXT",
        }

        for column, definition in migrations.items():
            if column not in existing:
                conn.execute(
                    f"ALTER TABLE requests ADD COLUMN "
                    f"{column} {definition}"
                )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_history (
                history_id TEXT PRIMARY KEY,
                request_id TEXT NOT NULL,
                reviewer_name TEXT,
                original_category TEXT,
                original_priority TEXT,
                original_team TEXT,
                reviewed_category TEXT,
                reviewed_priority TEXT,
                reviewed_team TEXT,
                reviewer_comment TEXT,
                review_status TEXT,
                reviewed_at TEXT
            )
        """)


def save_request(title, description, area, impact, result):
    request_id = "SFR-" + uuid.uuid4().hex[:8].upper()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO requests (
                request_id, title, description, area, impact,
                category, priority, assigned_team, confidence,
                summary, requirements, questions, next_steps,
                acceptance_criteria, status, created_at, review_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request_id,
            title,
            description,
            area,
            impact,
            result.get("category", "General IT Request"),
            result.get("priority", "Medium"),
            result.get("assigned_team", "Shop Floor IT Service Desk"),
            result.get("confidence", "Unknown"),
            result.get("summary", ""),
            json.dumps(result.get("requirements", [])),
            json.dumps(
                result.get(
                    "missing_information",
                    result.get("questions", [])
                )
            ),
            json.dumps(result.get("next_steps", [])),
            json.dumps(result.get("acceptance_criteria", [])),
            "New",
            created_at,
            "Pending",
        ))

    return request_id


def decode_record(row):
    if row is None:
        return None

    item = dict(row)

    for field in [
        "requirements",
        "questions",
        "next_steps",
        "acceptance_criteria",
    ]:
        try:
            item[field] = json.loads(item.get(field) or "[]")
        except (json.JSONDecodeError, TypeError):
            item[field] = []

    return item


def list_requests():
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM requests
            ORDER BY created_at DESC
        """).fetchall()

    return [decode_record(row) for row in rows]


def get_request(request_id):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        row = conn.execute("""
            SELECT *
            FROM requests
            WHERE request_id = ?
        """, (request_id,)).fetchone()

    return decode_record(row)


def update_request_status(request_id, status):
    with get_connection() as conn:
        conn.execute("""
            UPDATE requests
            SET status = ?
            WHERE request_id = ?
        """, (status, request_id))


def save_review(
    request_id,
    category,
    priority,
    assigned_team,
    reviewer_comment,
    review_status,
    reviewer_name="Not specified",
):
    reviewed_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    history_id = "REV-" + uuid.uuid4().hex[:8].upper()

    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        original = conn.execute("""
            SELECT category, priority, assigned_team
            FROM requests
            WHERE request_id = ?
        """, (request_id,)).fetchone()

        if original is None:
            raise ValueError("Request not found.")

        # Store a separate snapshot for every review decision.
        conn.execute("""
            INSERT INTO review_history (
                history_id,
                request_id,
                reviewer_name,
                original_category,
                original_priority,
                original_team,
                reviewed_category,
                reviewed_priority,
                reviewed_team,
                reviewer_comment,
                review_status,
                reviewed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            history_id,
            request_id,
            reviewer_name,
            original["category"],
            original["priority"],
            original["assigned_team"],
            category,
            priority,
            assigned_team,
            reviewer_comment,
            review_status,
            reviewed_at,
        ))

        # Update the latest review state on the request.
        conn.execute("""
            UPDATE requests
            SET
                reviewed_category = ?,
                reviewed_priority = ?,
                reviewed_team = ?,
                reviewer_comment = ?,
                review_status = ?,
                reviewed_at = ?
            WHERE request_id = ?
        """, (
            category,
            priority,
            assigned_team,
            reviewer_comment,
            review_status,
            reviewed_at,
            request_id,
        ))


def get_review_history(request_id):
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT *
            FROM review_history
            WHERE request_id = ?
            ORDER BY rowid DESC
        """, (request_id,)).fetchall()

    return [dict(row) for row in rows]


def list_all_review_history():
    """
    Return every recorded review decision, including request details.
    Used for the global audit-history CSV export.
    """
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row

        rows = conn.execute("""
            SELECT
                h.history_id,
                h.request_id,
                r.title AS request_title,
                r.area AS production_area,
                r.impact AS business_impact,
                h.reviewer_name,
                h.original_category,
                h.reviewed_category,
                h.original_priority,
                h.reviewed_priority,
                h.original_team,
                h.reviewed_team,
                h.reviewer_comment,
                h.review_status,
                h.reviewed_at
            FROM review_history AS h
            LEFT JOIN requests AS r
                ON r.request_id = h.request_id
            ORDER BY h.rowid DESC
        """).fetchall()

    return [dict(row) for row in rows]
