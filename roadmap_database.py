import json
import sqlite3

from pathlib import Path
from datetime import datetime, timezone
from contextlib import contextmanager


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(

    parents=True,

    exist_ok=True
)

DB_PATH = DATA_DIR / "preparation_roadmaps.db"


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

def init_roadmap_db():

    with get_connection() as connection:

        connection.execute("""

            CREATE TABLE IF NOT EXISTS preparation_roadmaps (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                resume_id TEXT NOT NULL,

                context_hash TEXT NOT NULL,

                source_hash TEXT NOT NULL,

                roadmap_id TEXT NOT NULL,

                target_role TEXT NOT NULL,

                duration_days INTEGER NOT NULL,

                hours_per_day REAL NOT NULL,

                roadmap_json TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                UNIQUE(resume_id, context_hash)
            )

        """)


# ==========================================
# SAVE ROADMAP
# ==========================================

def save_roadmap(

    resume_id,

    context_hash,

    source_hash,

    roadmap
):

    init_roadmap_db()

    timestamp = datetime.now(

        timezone.utc

    ).isoformat(timespec="seconds")

    roadmap_json = json.dumps(

        roadmap,

        ensure_ascii=False,

        default=str
    )

    with get_connection() as connection:

        connection.execute("""

            INSERT INTO preparation_roadmaps (

                resume_id,

                context_hash,

                source_hash,

                roadmap_id,

                target_role,

                duration_days,

                hours_per_day,

                roadmap_json,

                created_at,

                updated_at
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(resume_id, context_hash)

            DO UPDATE SET

                source_hash = excluded.source_hash,

                roadmap_id = excluded.roadmap_id,

                target_role = excluded.target_role,

                duration_days = excluded.duration_days,

                hours_per_day = excluded.hours_per_day,

                roadmap_json = excluded.roadmap_json,

                updated_at = excluded.updated_at

        """, (

            str(resume_id),

            context_hash,

            source_hash,

            roadmap["roadmap_id"],

            roadmap["target_role"],

            roadmap["duration_days"],

            roadmap["hours_per_day"],

            roadmap_json,

            timestamp,

            timestamp
        ))


# ==========================================
# LOAD LATEST ROADMAP
# ==========================================

def get_latest_roadmap(

    resume_id,

    context_hash
):

    init_roadmap_db()

    with get_connection() as connection:

        row = connection.execute("""

            SELECT *

            FROM preparation_roadmaps

            WHERE resume_id = ?

            AND context_hash = ?

        """, (

            str(resume_id),

            context_hash

        )).fetchone()

    if not row:

        return None

    record = dict(row)

    record["roadmap"] = json.loads(

        record["roadmap_json"]
    )

    return record


# ==========================================
# ROADMAP HISTORY
# ==========================================

def get_roadmap_history(resume_id):

    init_roadmap_db()

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *

            FROM preparation_roadmaps

            WHERE resume_id = ?

            ORDER BY updated_at DESC

        """, (

            str(resume_id),

        )).fetchall()

    history = []

    for row in rows:

        record = dict(row)

        record["roadmap"] = json.loads(

            record["roadmap_json"]
        )

        history.append(record)

    return history


# ==========================================
# DELETE ROADMAP
# ==========================================

def delete_roadmap(

    resume_id,

    context_hash
):

    init_roadmap_db()

    with get_connection() as connection:

        connection.execute("""

            DELETE FROM preparation_roadmaps

            WHERE resume_id = ?

            AND context_hash = ?

        """, (

            str(resume_id),

            context_hash
        ))