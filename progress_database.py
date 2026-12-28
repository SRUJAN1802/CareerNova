import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager

from utils.progress_scoring import calculate_progress


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

DB_PATH = DATA_DIR / "preparation_progress.db"

VALID_STATUSES = [
    "Not Started",
    "In Progress",
    "Completed"
]


# ==========================================
# DATABASE CONNECTION
# ==========================================

@contextmanager
def get_connection():

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=15
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    try:

        yield connection

        connection.commit()

    except Exception:

        connection.rollback()

        raise

    finally:

        connection.close()


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_progress_db():

    with get_connection() as connection:

        connection.executescript("""

            CREATE TABLE IF NOT EXISTS tracked_roadmaps (

                roadmap_id TEXT PRIMARY KEY,

                resume_id TEXT NOT NULL,

                context_hash TEXT NOT NULL,

                roadmap_json TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS task_progress (

                roadmap_id TEXT NOT NULL,

                task_id TEXT NOT NULL,

                status TEXT NOT NULL CHECK (
                    status IN (
                        'Not Started',
                        'In Progress',
                        'Completed'
                    )
                ),

                actual_minutes INTEGER NOT NULL
                    DEFAULT 0
                    CHECK (actual_minutes >= 0),

                notes TEXT NOT NULL DEFAULT '',

                updated_at TEXT NOT NULL,

                PRIMARY KEY (roadmap_id, task_id),

                FOREIGN KEY (roadmap_id)

                    REFERENCES tracked_roadmaps(roadmap_id)

                    ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS
                idx_tracked_roadmaps_resume

            ON tracked_roadmaps(resume_id);

        """)


# ==========================================
# SAVE DAILY TASK PROGRESS
# ==========================================

def save_day_progress(
    resume_id,
    context_hash,
    roadmap,
    day_number,
    updates
):

    init_progress_db()

    roadmap_id = roadmap["roadmap_id"]

    selected_day = next(
        (
            day
            for day in roadmap["days"]
            if day["day"] == day_number
        ),
        None
    )

    if selected_day is None:

        raise ValueError("Invalid preparation day.")

    valid_tasks = {
        task["task_id"]: task
        for task in selected_day["tasks"]
    }

    if set(updates) != set(valid_tasks):

        raise ValueError(
            "Updates must correspond to all tasks "
            "in the selected preparation day."
        )

    validated_updates = []

    total_actual_minutes = 0

    for task_id, data in updates.items():

        status = data.get(
            "status", "Not Started"
        )

        if status not in VALID_STATUSES:

            raise ValueError("Invalid task status.")

        actual_minutes = int(
            data.get("actual_minutes", 0)
        )

        if not 0 <= actual_minutes <= 1440:

            raise ValueError(
                "Actual study minutes must be between 0 and 1440."
            )

        if status == "Not Started" and actual_minutes > 0:

            raise ValueError(
                "A task marked Not Started cannot "
                "contain recorded study minutes."
            )

        notes = str(
            data.get("notes", "")
        ).strip()

        if len(notes) > 500:

            raise ValueError(
                "Task notes cannot exceed 500 characters."
            )

        total_actual_minutes += actual_minutes

        validated_updates.append({
            "task_id": task_id,
            "status": status,
            "actual_minutes": actual_minutes,
            "notes": notes
        })

    if total_actual_minutes > 1440:

        raise ValueError(
            "Recorded study time exceeds 24 hours for one day."
        )

    timestamp = datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")

    roadmap_json = json.dumps(
        roadmap,
        ensure_ascii=False,
        default=str
    )

    with get_connection() as connection:

        # Store a snapshot so progress remains accessible
        # even after the roadmap is regenerated.

        connection.execute("""
            INSERT OR IGNORE INTO tracked_roadmaps (

                roadmap_id,
                resume_id,
                context_hash,
                roadmap_json,
                created_at,
                updated_at

            )

            VALUES (?, ?, ?, ?, ?, ?)

        """, (
            roadmap_id,
            str(resume_id),
            context_hash,
            roadmap_json,
            timestamp,
            timestamp
        ))

        owner = connection.execute("""

            SELECT resume_id, context_hash

            FROM tracked_roadmaps

            WHERE roadmap_id = ?

        """, (roadmap_id,)).fetchone()

        if (
            not owner
            or owner["resume_id"] != str(resume_id)
            or owner["context_hash"] != context_hash
        ):

            raise ValueError(
                "Roadmap does not belong to the active profile."
            )

        for item in validated_updates:

            connection.execute("""

                INSERT INTO task_progress (

                    roadmap_id,
                    task_id,
                    status,
                    actual_minutes,
                    notes,
                    updated_at

                )

                VALUES (?, ?, ?, ?, ?, ?)

                ON CONFLICT(roadmap_id, task_id)

                DO UPDATE SET

                    status = excluded.status,

                    actual_minutes = excluded.actual_minutes,

                    notes = excluded.notes,

                    updated_at = excluded.updated_at

            """, (
                roadmap_id,
                item["task_id"],
                item["status"],
                item["actual_minutes"],
                item["notes"],
                timestamp
            ))

        connection.execute("""

            UPDATE tracked_roadmaps

            SET updated_at = ?

            WHERE roadmap_id = ?

        """, (
            timestamp,
            roadmap_id
        ))


# ==========================================
# GET TASK PROGRESS
# ==========================================

def get_task_progress(
    resume_id,
    context_hash,
    roadmap_id
):

    init_progress_db()

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT tp.*

            FROM task_progress tp

            INNER JOIN tracked_roadmaps tr

                ON tp.roadmap_id = tr.roadmap_id

            WHERE tr.resume_id = ?

            AND tr.context_hash = ?

            AND tr.roadmap_id = ?

        """, (
            str(resume_id),
            context_hash,
            roadmap_id
        )).fetchall()

    return {
        row["task_id"]: dict(row)
        for row in rows
    }


# ==========================================
# GET COMPLETE PROGRESS SUMMARY
# ==========================================

def get_progress_summary(
    resume_id,
    context_hash,
    roadmap
):

    if not roadmap:
        return None

    progress_records = get_task_progress(
        resume_id=resume_id,
        context_hash=context_hash,
        roadmap_id=roadmap["roadmap_id"]
    )

    return calculate_progress(
        roadmap,
        progress_records
    )


# ==========================================
# GET PROGRESS HISTORY
# ==========================================

def get_progress_history(resume_id):

    init_progress_db()

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *

            FROM tracked_roadmaps

            WHERE resume_id = ?

            ORDER BY updated_at DESC

        """, (
            str(resume_id),
        )).fetchall()

    history = []

    for row in rows:

        record = dict(row)

        roadmap = json.loads(
            record["roadmap_json"]
        )

        summary = get_progress_summary(
            resume_id=resume_id,
            context_hash=record["context_hash"],
            roadmap=roadmap
        )

        record["roadmap"] = roadmap

        record["summary"] = summary

        history.append(record)

    return history


# ==========================================
# DELETE SINGLE ROADMAP PROGRESS
# ==========================================

def delete_roadmap_progress(
    resume_id,
    roadmap_id
):

    init_progress_db()

    with get_connection() as connection:

        connection.execute("""

            DELETE FROM tracked_roadmaps

            WHERE resume_id = ?

            AND roadmap_id = ?

        """, (
            str(resume_id),
            roadmap_id
        ))


# ==========================================
# DELETE ALL RESUME-LINKED PROGRESS
# ==========================================

def delete_resume_progress(resume_id):

    init_progress_db()

    with get_connection() as connection:

        connection.execute("""

            DELETE FROM tracked_roadmaps

            WHERE resume_id = ?

        """, (
            str(resume_id),
        ))