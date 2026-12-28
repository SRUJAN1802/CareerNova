
import json
import hashlib

from database import get_connection


# ==========================================
# INITIALIZE CAREER TABLES
# ==========================================

def init_career_db():

    with get_connection() as connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS
        career_recommendations (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL UNIQUE,

            profile_hash TEXT NOT NULL,

            recommendations_json TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS
        dynamic_job_matches (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            profile_hash TEXT NOT NULL,

            target_role TEXT NOT NULL,

            job_description TEXT NOT NULL,

            match_score REAL NOT NULL
                CHECK(match_score BETWEEN 0 AND 100),

            analysis_json TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            UNIQUE(
                resume_id,
                profile_hash,
                target_role,
                job_description
            ),

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );

        """)


# ==========================================
# PROFILE FINGERPRINT
# ==========================================

def get_profile_hash(analysis):

    serialized = json.dumps(

        analysis,

        sort_keys=True,

        ensure_ascii=False
    )

    return hashlib.sha256(

        serialized.encode("utf-8")

    ).hexdigest()


# ==========================================
# SAVE CAREER RECOMMENDATIONS
# ==========================================

def save_career_recommendations(

    resume_id,

    analysis,

    recommendations
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        connection.execute(

            """
            INSERT INTO career_recommendations (

                resume_id,

                profile_hash,

                recommendations_json
            )

            VALUES (?, ?, ?)

            ON CONFLICT(resume_id)

            DO UPDATE SET

                profile_hash =
                    excluded.profile_hash,

                recommendations_json =
                    excluded.recommendations_json,

                created_at =
                    CURRENT_TIMESTAMP
            """,

            (

                resume_id,

                profile_hash,

                json.dumps(

                    recommendations,

                    ensure_ascii=False
                )
            )
        )


# ==========================================
# RETRIEVE CAREER RECOMMENDATIONS
# ==========================================

def get_career_recommendations(

    resume_id,

    analysis
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT recommendations_json

            FROM career_recommendations

            WHERE resume_id = ?

            AND profile_hash = ?
            """,

            (

                resume_id,

                profile_hash
            )

        ).fetchone()

        if row:

            return json.loads(

                row["recommendations_json"]
            )

        return None


# ==========================================
# SAVE JOB MATCH
# ==========================================

def save_job_match(

    resume_id,

    analysis,

    target_role,

    job_description,

    job_match
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        connection.execute(

            """
            INSERT INTO dynamic_job_matches (

                resume_id,

                profile_hash,

                target_role,

                job_description,

                match_score,

                analysis_json
            )

            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(

                resume_id,

                profile_hash,

                target_role,

                job_description
            )

            DO UPDATE SET

                match_score =
                    excluded.match_score,

                analysis_json =
                    excluded.analysis_json,

                created_at =
                    CURRENT_TIMESTAMP
            """,

            (

                resume_id,

                profile_hash,

                target_role.strip(),

                job_description.strip(),

                job_match["match_score"],

                json.dumps(

                    job_match,

                    ensure_ascii=False
                )
            )
        )


# ==========================================
# GET EXISTING JOB MATCH
# ==========================================

def get_job_match(

    resume_id,

    analysis,

    target_role,

    job_description
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT analysis_json

            FROM dynamic_job_matches

            WHERE resume_id = ?

            AND profile_hash = ?

            AND target_role = ?

            AND job_description = ?
            """,

            (

                resume_id,

                profile_hash,

                target_role.strip(),

                job_description.strip()
            )

        ).fetchone()

        if row:

            return json.loads(
                row["analysis_json"]
            )

        return None


# ==========================================
# GET LATEST JOB MATCH
# ==========================================

def get_latest_job_match(

    resume_id,

    analysis
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT analysis_json

            FROM dynamic_job_matches

            WHERE resume_id = ?

            AND profile_hash = ?

            ORDER BY created_at DESC, id DESC

            LIMIT 1
            """,

            (

                resume_id,

                profile_hash
            )

        ).fetchone()

        if row:

            return json.loads(
                row["analysis_json"]
            )

        return None


# ==========================================
# GET JOB MATCH HISTORY
# ==========================================

def get_job_match_history(

    resume_id,

    analysis
):

    profile_hash = get_profile_hash(
        analysis
    )

    with get_connection() as connection:

        rows = connection.execute(

            """
            SELECT *

            FROM dynamic_job_matches

            WHERE resume_id = ?

            AND profile_hash = ?

            ORDER BY created_at DESC, id DESC
            """,

            (

                resume_id,

                profile_hash
            )

        ).fetchall()

        return [

            dict(row)

            for row in rows
        ]


# ==========================================
# DATABASE TEST
# ==========================================

if __name__ == "__main__":

    from database import init_db

    init_db()

    init_career_db()

    print(
        "Career database initialized successfully."
    )
