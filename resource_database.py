import json
import sqlite3
import hashlib

from pathlib import Path
from datetime import datetime, timezone


# ==========================================
# DATABASE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(
    parents=True,
    exist_ok=True
)

DB_PATH = DATA_DIR / "placement_resources.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

def get_connection():

    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=15
    )

    connection.row_factory = sqlite3.Row

    return connection


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_resource_db():

    connection = get_connection()

    try:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS resource_plans (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                resume_id TEXT NOT NULL,

                context_hash TEXT NOT NULL,

                source_hash TEXT NOT NULL,

                target_role TEXT NOT NULL,

                total_topics INTEGER NOT NULL,

                estimated_hours REAL NOT NULL,

                plan_json TEXT NOT NULL,

                created_at TEXT NOT NULL,

                updated_at TEXT NOT NULL,

                UNIQUE(resume_id, context_hash)

            )
        """)

        connection.commit()

    finally:

        connection.close()


# ==========================================
# GENERATE SOURCE HASH
# ==========================================

def get_resource_source_hash(context):

    serialized = json.dumps(
        context,
        sort_keys=True,
        ensure_ascii=False,
        default=str
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


# ==========================================
# SAVE RESOURCE PLAN
# ==========================================

def save_resource_plan(
    resume_id,
    context_hash,
    source_hash,
    plan
):

    init_resource_db()

    connection = get_connection()

    timestamp = datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")

    plan_json = json.dumps(
        plan,
        ensure_ascii=False,
        default=str
    )

    try:

        connection.execute("""
            INSERT INTO resource_plans (

                resume_id,

                context_hash,

                source_hash,

                target_role,

                total_topics,

                estimated_hours,

                plan_json,

                created_at,

                updated_at

            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(resume_id, context_hash)

            DO UPDATE SET

                source_hash = excluded.source_hash,

                target_role = excluded.target_role,

                total_topics = excluded.total_topics,

                estimated_hours = excluded.estimated_hours,

                plan_json = excluded.plan_json,

                updated_at = excluded.updated_at

        """, (

            str(resume_id),

            context_hash,

            source_hash,

            plan.get(
                "target_role",
                "General Placement Preparation"
            ),

            plan.get("total_topics", 0),

            plan.get("total_estimated_hours", 0),

            plan_json,

            timestamp,

            timestamp
        ))

        connection.commit()

    finally:

        connection.close()


# ==========================================
# GET SAVED RESOURCE PLAN
# ==========================================

def get_latest_resource_plan(
    resume_id,
    context_hash
):

    init_resource_db()

    connection = get_connection()

    try:

        row = connection.execute("""
            SELECT *

            FROM resource_plans

            WHERE resume_id = ?

            AND context_hash = ?

        """, (

            str(resume_id),

            context_hash

        )).fetchone()

        if not row:
            return None

        record = dict(row)

        record["plan"] = json.loads(
            record["plan_json"]
        )

        return record

    finally:

        connection.close()


# ==========================================
# GET ALL RESOURCE PLANS
# ==========================================

def get_resource_history(resume_id):

    init_resource_db()

    connection = get_connection()

    try:

        rows = connection.execute("""
            SELECT *

            FROM resource_plans

            WHERE resume_id = ?

            ORDER BY updated_at DESC

        """, (

            str(resume_id),

        )).fetchall()

        history = []

        for row in rows:

            record = dict(row)

            record["plan"] = json.loads(
                record["plan_json"]
            )

            history.append(record)

        return history

    finally:

        connection.close()


# ==========================================
# DELETE RESOURCE PLAN
# ==========================================

def delete_resource_plan(
    resume_id,
    context_hash
):

    init_resource_db()

    connection = get_connection()

    try:

        connection.execute("""
            DELETE FROM resource_plans

            WHERE resume_id = ?

            AND context_hash = ?

        """, (

            str(resume_id),

            context_hash

        ))

        connection.commit()

    finally:

        connection.close()