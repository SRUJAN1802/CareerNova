
import json

from database import get_connection
from career_database import get_profile_hash


# ==========================================
# INITIALIZE DATABASE
# ==========================================

def init_github_db():

    with get_connection() as connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS github_analyses (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            context_hash TEXT NOT NULL,

            github_url TEXT NOT NULL,

            target_role TEXT NOT NULL,

            analysis_json TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS github_enhanced_resumes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            github_analysis_id INTEGER NOT NULL,

            target_role TEXT NOT NULL,

            enhanced_text TEXT NOT NULL,

            approved_projects_json TEXT NOT NULL,

            base_resume_hash TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE,

            FOREIGN KEY(github_analysis_id)
                REFERENCES github_analyses(id)
                ON DELETE CASCADE
        );


        CREATE INDEX IF NOT EXISTS idx_github_analysis

        ON github_analyses (
            resume_id,
            context_hash
        );


        CREATE INDEX IF NOT EXISTS idx_github_resume

        ON github_enhanced_resumes (
            resume_id
        );

        """)


# ==========================================
# GENERATE CONTEXT HASH
# ==========================================

def get_github_context(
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
# SAVE GITHUB ANALYSIS
# ==========================================

def save_github_analysis(
    resume_id,
    context_hash,
    github_url,
    result
):

    with get_connection() as connection:

        cursor = connection.execute(

            """
            INSERT INTO github_analyses (

                resume_id,
                context_hash,
                github_url,
                target_role,
                analysis_json
            )

            VALUES (?, ?, ?, ?, ?)
            """,

            (
                resume_id,

                context_hash,

                github_url,

                result["target_role"],

                json.dumps(
                    result,
                    ensure_ascii=False
                )
            )
        )

        return cursor.lastrowid


# ==========================================
# GET LATEST GITHUB ANALYSIS
# ==========================================

def get_latest_github_analysis(
    resume_id,
    context_hash
):

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT *

            FROM github_analyses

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

        result["analysis"] = json.loads(
            result["analysis_json"]
        )

        return result


# ==========================================
# GET ANALYSIS HISTORY
# ==========================================

def get_github_analysis_history(resume_id):

    with get_connection() as connection:

        rows = connection.execute(

            """
            SELECT *

            FROM github_analyses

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
# SAVE ENHANCED RESUME
# ==========================================

def save_github_enhanced_resume(
    resume_id,
    github_analysis_id,
    target_role,
    enhanced_text,
    approved_projects,
    base_resume_hash
):

    if not enhanced_text.strip():

        raise ValueError(
            "Enhanced resume cannot be empty."
        )

    if not approved_projects:

        raise ValueError(
            "At least one approved project is required."
        )

    with get_connection() as connection:

        source = connection.execute(

            """
            SELECT resume_id,
                   target_role,
                   analysis_json

            FROM github_analyses

            WHERE id = ?
            """,

            (github_analysis_id,)

        ).fetchone()

        if (
            not source
            or source["resume_id"] != resume_id
            or source["target_role"] != target_role
        ):

            raise ValueError(
                "Invalid GitHub analysis reference."
            )

        analysis = json.loads(
            source["analysis_json"]
        )

        allowed_ids = {

            project["repository_id"]

            for project in analysis["projects"]

            if project["recommendation"]
            == "Consider Adding"

            and project["resume_status"]
            == "Not Evidenced"

            and project["supporting_evidence"]
        }

        seen = set()

        for project in approved_projects:

            repository_id = project["repository_id"]

            if repository_id not in allowed_ids:

                raise ValueError(
                    "Project is not eligible for addition."
                )

            if repository_id in seen:

                raise ValueError(
                    "Duplicate approved project."
                )

            seen.add(repository_id)

            if not project.get("contribution_confirmed"):

                raise ValueError(
                    "Contribution confirmation is required."
                )

            if not project.get(
                "confirmed_contribution", ""
            ).strip():

                raise ValueError(
                    "Contribution details are required."
                )

            if not project.get(
                "approved_description", ""
            ).strip():

                raise ValueError(
                    "Project description is required."
                )

        cursor = connection.execute(

            """
            INSERT INTO github_enhanced_resumes (

                resume_id,

                github_analysis_id,

                target_role,

                enhanced_text,

                approved_projects_json,

                base_resume_hash
            )

            VALUES (?, ?, ?, ?, ?, ?)
            """,

            (
                resume_id,

                github_analysis_id,

                target_role,

                enhanced_text,

                json.dumps(
                    approved_projects,
                    ensure_ascii=False
                ),

                base_resume_hash
            )
        )

        return cursor.lastrowid


# ==========================================
# GET LATEST ENHANCED RESUME
# ==========================================

def get_latest_github_enhanced_resume(
    resume_id,
    context_hash=None
):

    query = """

        SELECT github_enhanced_resumes.*

        FROM github_enhanced_resumes

        JOIN github_analyses

        ON github_enhanced_resumes.github_analysis_id
            = github_analyses.id

        WHERE github_enhanced_resumes.resume_id = ?
    """

    parameters = [resume_id]

    if context_hash is not None:

        query += """

            AND github_analyses.context_hash = ?
        """

        parameters.append(context_hash)

    query += """

        ORDER BY github_enhanced_resumes.id DESC

        LIMIT 1
    """

    with get_connection() as connection:

        row = connection.execute(

            query,

            parameters

        ).fetchone()

        return dict(row) if row else None


# ==========================================
# GET ENHANCED RESUME HISTORY
# ==========================================

def get_github_resume_history(resume_id):

    with get_connection() as connection:

        rows = connection.execute(

            """
            SELECT *

            FROM github_enhanced_resumes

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
# INITIALIZATION TEST
# ==========================================

if __name__ == "__main__":

    from database import init_db

    init_db()

    init_github_db()

    print("=" * 50)

    print("GitHub database initialized successfully.")

    print("=" * 50)

    print("Tables created:")

    print("1. github_analyses")

    print("2. github_enhanced_resumes")

    print("Existing records preserved.")
