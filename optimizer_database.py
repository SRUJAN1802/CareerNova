
import json

from database import get_connection
from career_database import get_profile_hash


# ==========================================
# INITIALIZE OPTIMIZER DATABASE
# ==========================================

def init_optimizer_db():

    with get_connection() as connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS resume_optimizations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            context_hash TEXT NOT NULL,

            target_role TEXT NOT NULL,

            optimization_json TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS optimized_resumes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            optimization_id INTEGER NOT NULL,

            resume_id INTEGER NOT NULL,

            target_role TEXT NOT NULL,

            optimized_text TEXT NOT NULL,

            decisions_json TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(optimization_id)
                REFERENCES resume_optimizations(id)
                ON DELETE CASCADE,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE INDEX IF NOT EXISTS idx_optimization_context

        ON resume_optimizations (
            resume_id,
            context_hash
        );


        CREATE INDEX IF NOT EXISTS idx_optimized_resume

        ON optimized_resumes (
            resume_id
        );

        """)


# ==========================================
# GENERATE OPTIMIZATION CONTEXT HASH
# ==========================================

def get_optimization_context(
    resume,
    analysis,
    job_match
):

    return get_profile_hash({

        "resume_text": resume["resume_text"],

        "analysis": analysis,

        "job_match": job_match or {}
    })


# ==========================================
# SAVE OPTIMIZATION SUGGESTIONS
# ==========================================

def save_optimization(
    resume_id,
    context_hash,
    result
):

    with get_connection() as connection:

        cursor = connection.execute(

            """
            INSERT INTO resume_optimizations (

                resume_id,
                context_hash,
                target_role,
                optimization_json
            )

            VALUES (?, ?, ?, ?)
            """,

            (
                resume_id,

                context_hash,

                result["target_role"],

                json.dumps(
                    result,
                    ensure_ascii=False
                )
            )
        )

        return cursor.lastrowid


# ==========================================
# GET LATEST OPTIMIZATION
# ==========================================

def get_latest_optimization(
    resume_id,
    context_hash
):

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT *

            FROM resume_optimizations

            WHERE resume_id = ?

            AND context_hash = ?

            ORDER BY id DESC

            LIMIT 1
            """,

            (
                resume_id,
                context_hash
            )

        ).fetchone()

        if not row:

            return None

        result = dict(row)

        result["optimization"] = json.loads(

            result["optimization_json"]
        )

        return result


# ==========================================
# SAVE APPROVED OPTIMIZED RESUME
# ==========================================

def save_optimized_resume(
    optimization_id,
    resume_id,
    target_role,
    optimized_text,
    decisions
):

    if not optimized_text.strip():

        raise ValueError(
            "Optimized resume cannot be empty."
        )

    with get_connection() as connection:

        source = connection.execute(

            """
            SELECT resume_id, target_role

            FROM resume_optimizations

            WHERE id = ?
            """,

            (optimization_id,)

        ).fetchone()

        # Validate optimization reference

        if (
            not source
            or source["resume_id"] != resume_id
            or source["target_role"] != target_role
        ):

            raise ValueError(
                "Invalid optimization reference."
            )

        cursor = connection.execute(

            """
            INSERT INTO optimized_resumes (

                optimization_id,
                resume_id,
                target_role,
                optimized_text,
                decisions_json
            )

            VALUES (?, ?, ?, ?, ?)
            """,

            (
                optimization_id,

                resume_id,

                target_role,

                optimized_text,

                json.dumps(
                    decisions,
                    ensure_ascii=False
                )
            )
        )

        return cursor.lastrowid


# ==========================================
# GET LATEST OPTIMIZED RESUME
# ==========================================

def get_latest_optimized_resume(
    resume_id,
    context_hash=None
):

    query = """
        SELECT optimized_resumes.*

        FROM optimized_resumes

        JOIN resume_optimizations

        ON optimized_resumes.optimization_id
            = resume_optimizations.id

        WHERE optimized_resumes.resume_id = ?
    """

    parameters = [resume_id]

    if context_hash is not None:

        query += """
            AND resume_optimizations.context_hash = ?
        """

        parameters.append(context_hash)

    query += """
        ORDER BY optimized_resumes.id DESC

        LIMIT 1
    """

    with get_connection() as connection:

        row = connection.execute(

            query,

            parameters

        ).fetchone()

        return dict(row) if row else None


# ==========================================
# GET OPTIMIZED RESUME HISTORY
# ==========================================

def get_optimized_resume_history(resume_id):

    with get_connection() as connection:

        rows = connection.execute(

            """
            SELECT *

            FROM optimized_resumes

            WHERE resume_id = ?

            ORDER BY id DESC
            """,

            (resume_id,)

        ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


# ==========================================
# DATABASE INITIALIZATION TEST
# ==========================================

if __name__ == "__main__":

    from database import init_db

    init_db()

    init_optimizer_db()

    print("=" * 50)

    print("Optimizer database initialized successfully.")

    print("=" * 50)

    print("\nTables created:")

    print("1. resume_optimizations")

    print("2. optimized_resumes")

    print("\nExisting database records are preserved.")

    print("Resume Optimizer database is ready.")
