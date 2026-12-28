
import sqlite3
import json

from pathlib import Path
from contextlib import contextmanager


BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"

DATA_DIR.mkdir(exist_ok=True)

DB_PATH = DATA_DIR / "prepnplace.db"


# ==========================================
# DATABASE CONNECTION
# ==========================================

@contextmanager
def get_connection():

    connection = sqlite3.connect(DB_PATH)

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

def init_db():

    with get_connection() as connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS resumes (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            filename TEXT NOT NULL,

            resume_text TEXT NOT NULL,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP
        );


        CREATE TABLE IF NOT EXISTS resume_analysis (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            resume_score REAL CHECK(
                resume_score BETWEEN 0 AND 100
            ),

            skills TEXT,

            strengths TEXT,

            weaknesses TEXT,

            recommendations TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS
        dynamic_resume_analysis (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL UNIQUE,

            analysis_version TEXT NOT NULL,

            analysis_json TEXT NOT NULL,

            resume_score REAL CHECK(
                resume_score BETWEEN 0 AND 100
            ),

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS job_matches (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            job_role TEXT NOT NULL,

            job_description TEXT,

            match_score REAL CHECK(
                match_score BETWEEN 0 AND 100
            ),

            matched_skills TEXT,

            missing_skills TEXT,

            recommendations TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS github_projects (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            username TEXT,

            project_name TEXT NOT NULL,

            description TEXT,

            technologies TEXT,

            repository_url TEXT,

            approved INTEGER DEFAULT 0
                CHECK(approved IN (0,1)),

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS
        interview_questions (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            category TEXT,

            difficulty TEXT,

            question TEXT NOT NULL,

            answer TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS roadmaps (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            resume_id INTEGER NOT NULL,

            target_role TEXT,

            duration INTEGER,

            study_hours REAL,

            roadmap_content TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY(resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE
        );


        CREATE TABLE IF NOT EXISTS study_progress (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            subject TEXT UNIQUE NOT NULL,

            progress INTEGER DEFAULT 0
                CHECK(progress BETWEEN 0 AND 100),

            updated_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP
        );

        """)

        subjects = [

            "Data Structures and Algorithms",

            "Database Management Systems",

            "Operating Systems",

            "Computer Networks",

            "Object-Oriented Programming",

            "Quantitative Aptitude",

            "Logical Reasoning",

            "Verbal Ability"
        ]

        connection.executemany(

            """
            INSERT OR IGNORE INTO study_progress
            (subject, progress)
            VALUES (?, 0)
            """,

            [(subject,) for subject in subjects]
        )


# ==========================================
# RESUME OPERATIONS
# ==========================================

def save_resume(filename, resume_text):

    with get_connection() as connection:

        cursor = connection.execute(

            """
            INSERT INTO resumes
            (filename, resume_text)
            VALUES (?, ?)
            """,

            (filename, resume_text)
        )

        return cursor.lastrowid


def get_latest_resume():

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT * FROM resumes
            ORDER BY id DESC
            LIMIT 1
            """

        ).fetchone()

        return dict(row) if row else None


def get_resume_by_id(resume_id):

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT * FROM resumes
            WHERE id = ?
            """,

            (resume_id,)

        ).fetchone()

        return dict(row) if row else None


def delete_resume(resume_id):

    with get_connection() as connection:

        connection.execute(

            "DELETE FROM resumes WHERE id = ?",

            (resume_id,)
        )


# ==========================================
# DYNAMIC ANALYSIS OPERATIONS
# ==========================================

def save_resume_analysis(resume_id, analysis):

    analysis_json = json.dumps(

        analysis,

        ensure_ascii=False
    )

    with get_connection() as connection:

        connection.execute(

            """
            INSERT INTO dynamic_resume_analysis (

                resume_id,

                analysis_version,

                analysis_json,

                resume_score
            )

            VALUES (?, ?, ?, ?)

            ON CONFLICT(resume_id)

            DO UPDATE SET

                analysis_version =
                    excluded.analysis_version,

                analysis_json =
                    excluded.analysis_json,

                resume_score =
                    excluded.resume_score,

                created_at =
                    CURRENT_TIMESTAMP
            """,

            (

                resume_id,

                analysis.get(
                    "analysis_version", "2.0"
                ),

                analysis_json,

                analysis["resume_score"]
            )
        )


def get_resume_analysis(resume_id):

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT analysis_json
            FROM dynamic_resume_analysis
            WHERE resume_id = ?
            """,

            (resume_id,)

        ).fetchone()

        if row:

            return json.loads(
                row["analysis_json"]
            )

        return None


# ==========================================
# STUDY PROGRESS OPERATIONS
# ==========================================

def get_study_progress():

    with get_connection() as connection:

        rows = connection.execute(

            """
            SELECT * FROM study_progress
            ORDER BY id
            """

        ).fetchall()

        return [dict(row) for row in rows]


def update_progress(subject, progress):

    with get_connection() as connection:

        connection.execute(

            """
            UPDATE study_progress

            SET progress = ?,

                updated_at = CURRENT_TIMESTAMP

            WHERE subject = ?
            """,

            (progress, subject)
        )


def get_overall_progress():

    with get_connection() as connection:

        row = connection.execute(

            """
            SELECT AVG(progress) AS average
            FROM study_progress
            """

        ).fetchone()

        return round(
            row["average"] or 0,
            2
        )


# ==========================================
# DATABASE TEST
# ==========================================

if __name__ == "__main__":

    init_db()

    print("Database initialized successfully.")

    print("Database location:", DB_PATH)

    with get_connection() as connection:

        tables = connection.execute(

            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """

        ).fetchall()

        print("\nAvailable tables:")

        for table in tables:

            print("-", table["name"])

    print(
        "\nOverall progress:",
        get_overall_progress()
    )
