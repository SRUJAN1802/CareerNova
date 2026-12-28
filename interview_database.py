
import json
import math

from database import get_connection

from career_database import get_profile_hash

from utils.interview_scoring import (
    calculate_session_score,
    summarize_topic_performance
)


# ==========================================
# INITIALIZE INTERVIEW DATABASE
# ==========================================

def init_interview_db():

    with get_connection() as connection:

        connection.executescript("""

        CREATE TABLE IF NOT EXISTS interview_sessions (

            session_id TEXT PRIMARY KEY,

            resume_id INTEGER NOT NULL,

            context_hash TEXT NOT NULL,

            target_role TEXT NOT NULL,

            category TEXT NOT NULL,

            difficulty TEXT NOT NULL,

            total_questions INTEGER NOT NULL,

            question_set_json TEXT NOT NULL,

            status TEXT NOT NULL DEFAULT 'In Progress',

            summary_json TEXT,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            updated_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            completed_at TIMESTAMP,

            FOREIGN KEY (resume_id)
                REFERENCES resumes(id)
                ON DELETE CASCADE,

            CHECK (
                status IN (
                    'In Progress',
                    'Completed'
                )
            ),

            CHECK (total_questions > 0)
        );


        CREATE TABLE IF NOT EXISTS interview_attempts (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            session_id TEXT NOT NULL,

            question_id TEXT NOT NULL,

            question_number INTEGER,

            topic TEXT NOT NULL,

            category TEXT NOT NULL,

            difficulty TEXT NOT NULL,

            student_answer TEXT NOT NULL,

            answer_score REAL,

            evaluation_status TEXT NOT NULL,

            evaluation_json TEXT NOT NULL,

            hint_used INTEGER NOT NULL DEFAULT 0,

            answer_revealed INTEGER NOT NULL DEFAULT 0,

            created_at TIMESTAMP
                DEFAULT CURRENT_TIMESTAMP,

            FOREIGN KEY (session_id)
                REFERENCES interview_sessions(session_id)
                ON DELETE CASCADE,

            CHECK (
                evaluation_status IN (
                    'Evaluated',
                    'Unanswered'
                )
            ),

            CHECK (
                answer_score IS NULL
                OR answer_score BETWEEN 0 AND 100
            )
        );


        CREATE INDEX IF NOT EXISTS
            idx_interview_session_context

        ON interview_sessions (
            resume_id,
            context_hash
        );


        CREATE INDEX IF NOT EXISTS
            idx_interview_attempt_session

        ON interview_attempts (
            session_id,
            question_id,
            id
        );

        """)


# ==========================================
# GENERATE INTERVIEW CONTEXT HASH
# ==========================================

def get_interview_context(
    resume,
    analysis,
    job_match=None,
    approved_projects=None
):

    return get_profile_hash({

        "resume_text": resume["resume_text"],

        "resume_analysis": analysis,

        "job_match": job_match or {},

        "approved_projects": approved_projects or []
    })


# ==========================================
# SAVE NEW INTERVIEW SESSION
# ==========================================

def save_interview_session(
    resume_id,
    context_hash,
    question_set
):

    questions = question_set.get(
        "questions", []
    )

    if not questions:

        raise ValueError(
            "Cannot save an empty interview session."
        )

    question_ids = [

        question["question_id"]

        for question in questions
    ]

    if len(question_ids) != len(set(question_ids)):

        raise ValueError(
            "Duplicate question IDs detected."
        )

    if question_set["total_questions"] != len(questions):

        raise ValueError(
            "Question count does not match."
        )

    with get_connection() as connection:

        connection.execute("""

            INSERT INTO interview_sessions (

                session_id,

                resume_id,

                context_hash,

                target_role,

                category,

                difficulty,

                total_questions,

                question_set_json,

                status
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            question_set["session_id"],

            resume_id,

            context_hash,

            question_set["target_role"],

            question_set["category"],

            question_set["requested_difficulty"],

            len(questions),

            json.dumps(
                question_set,
                ensure_ascii=False
            ),

            "In Progress"
        ))

    return question_set["session_id"]


# ==========================================
# PARSE SAVED SESSION RECORD
# ==========================================

def parse_session_record(row):

    if row is None:

        return None

    record = dict(row)

    record["question_set"] = json.loads(
        record["question_set_json"]
    )

    record["summary"] = (

        json.loads(record["summary_json"])

        if record["summary_json"]

        else None
    )

    return record


# ==========================================
# RETRIEVE SPECIFIC SESSION
# ==========================================

def get_interview_session(session_id):

    with get_connection() as connection:

        row = connection.execute("""

            SELECT *

            FROM interview_sessions

            WHERE session_id = ?

        """, (

            session_id,

        )).fetchone()

    return parse_session_record(row)


# ==========================================
# RETRIEVE LATEST INTERVIEW SESSION
# ==========================================

def get_latest_interview_session(
    resume_id,
    context_hash=None
):

    query = """

        SELECT *

        FROM interview_sessions

        WHERE resume_id = ?

    """

    parameters = [resume_id]

    if context_hash is not None:

        query += " AND context_hash = ?"

        parameters.append(context_hash)

    query += """

        ORDER BY created_at DESC, rowid DESC

        LIMIT 1
    """

    with get_connection() as connection:

        row = connection.execute(

            query,

            parameters

        ).fetchone()

    return parse_session_record(row)


# ==========================================
# RETRIEVE INTERVIEW SESSION HISTORY
# ==========================================

def get_interview_history(
    resume_id,
    context_hash=None
):

    query = """

        SELECT *

        FROM interview_sessions

        WHERE resume_id = ?

    """

    parameters = [resume_id]

    if context_hash is not None:

        query += " AND context_hash = ?"

        parameters.append(context_hash)

    query += """

        ORDER BY created_at DESC, rowid DESC

    """

    with get_connection() as connection:

        rows = connection.execute(

            query,

            parameters

        ).fetchall()

    return [

        parse_session_record(row)

        for row in rows
    ]


# ==========================================
# SAVE INDIVIDUAL ANSWER ATTEMPT
# ==========================================

def save_interview_attempt(
    session_id,
    evaluation,
    hint_used=False,
    answer_revealed=False
):

    with get_connection() as connection:

        # Acquire a write lock before validating
        # session status and inserting the attempt.

        connection.execute("BEGIN IMMEDIATE")

        session_row = connection.execute("""

            SELECT *

            FROM interview_sessions

            WHERE session_id = ?

        """, (

            session_id,

        )).fetchone()

        if session_row is None:

            raise ValueError(
                "Interview session does not exist."
            )

        session = parse_session_record(
            session_row
        )

        if session["status"] == "Completed":

            raise ValueError(
                "Completed sessions cannot be modified."
            )

        questions = session[
            "question_set"
        ]["questions"]

        question_map = {

            question["question_id"]: question

            for question in questions
        }

        question_id = evaluation["question_id"]

        if question_id not in question_map:

            raise ValueError(
                "Question does not belong to this session."
            )

        question = question_map[question_id]

        status = evaluation.get("status")

        if status not in [

            "Evaluated",

            "Unanswered"
        ]:

            raise ValueError(
                "Invalid evaluation status."
            )

        student_answer = evaluation.get(
            "student_answer", ""
        )

        score = evaluation.get("answer_score")

        if status == "Evaluated":

            if not student_answer.strip():

                raise ValueError(
                    "Evaluated answers cannot be empty."
                )

            if isinstance(score, bool):

                raise ValueError(
                    "Invalid answer score."
                )

            try:

                score = float(score)

            except (TypeError, ValueError):

                raise ValueError(
                    "Invalid answer score."
                )

            if (

                not math.isfinite(score)

                or not 0 <= score <= 100
            ):

                raise ValueError(
                    "Answer score must be between 0 and 100."
                )

        else:

            score = None

            student_answer = ""

        # Preserve authoritative question metadata.

        evaluation = dict(evaluation)

        evaluation.update({

            "question_id": question_id,

            "question_number": question.get(
                "question_number"
            ),

            "topic": question["topic"],

            "category": question["category"],

            "difficulty": question["difficulty"],

            "student_answer": student_answer,

            "answer_score": score,

            "hint_used": bool(hint_used),

            "answer_revealed": bool(answer_revealed)
        })

        cursor = connection.execute("""

            INSERT INTO interview_attempts (

                session_id,

                question_id,

                question_number,

                topic,

                category,

                difficulty,

                student_answer,

                answer_score,

                evaluation_status,

                evaluation_json,

                hint_used,

                answer_revealed
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

        """, (

            session_id,

            question_id,

            question.get("question_number"),

            question["topic"],

            question["category"],

            question["difficulty"],

            student_answer,

            score,

            status,

            json.dumps(
                evaluation,
                ensure_ascii=False
            ),

            int(bool(hint_used)),

            int(bool(answer_revealed))
        ))

        connection.execute("""

            UPDATE interview_sessions

            SET updated_at = CURRENT_TIMESTAMP

            WHERE session_id = ?

        """, (

            session_id,

        ))

        return cursor.lastrowid


# ==========================================
# GET ALL ANSWER ATTEMPTS
# ==========================================

def get_interview_attempts(session_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT *

            FROM interview_attempts

            WHERE session_id = ?

            ORDER BY id ASC

        """, (

            session_id,

        )).fetchall()

    attempts = []

    for row in rows:

        record = dict(row)

        record["evaluation"] = json.loads(
            record["evaluation_json"]
        )

        attempts.append(record)

    return attempts


# ==========================================
# GET LATEST EVALUATION PER QUESTION
# ==========================================

def get_latest_evaluations(session_id):

    with get_connection() as connection:

        rows = connection.execute("""

            SELECT a.*

            FROM interview_attempts a

            INNER JOIN (

                SELECT

                    question_id,

                    MAX(id) AS latest_id

                FROM interview_attempts

                WHERE session_id = ?

                GROUP BY question_id

            ) latest

            ON a.id = latest.latest_id

            ORDER BY a.question_number ASC

        """, (

            session_id,

        )).fetchall()

    return [

        json.loads(row["evaluation_json"])

        for row in rows
    ]


# ==========================================
# GET LIVE SESSION PERFORMANCE
# ==========================================

def get_interview_session_summary(session_id):

    session = get_interview_session(
        session_id
    )

    if session is None:

        raise ValueError(
            "Interview session not found."
        )

    if (

        session["status"] == "Completed"

        and session["summary"] is not None
    ):

        return session["summary"]

    evaluations = get_latest_evaluations(
        session_id
    )

    return calculate_session_score(

        questions=session[
            "question_set"
        ]["questions"],

        evaluations=evaluations
    )


# ==========================================
# COMPLETE INTERVIEW SESSION
# ==========================================

def complete_interview_session(session_id):

    with get_connection() as connection:

        connection.execute("BEGIN IMMEDIATE")

        row = connection.execute("""

            SELECT *

            FROM interview_sessions

            WHERE session_id = ?

        """, (

            session_id,

        )).fetchone()

        if row is None:

            raise ValueError(
                "Interview session not found."
            )

        session = parse_session_record(row)

        if session["status"] == "Completed":

            return session["summary"]

        rows = connection.execute("""

            SELECT a.evaluation_json

            FROM interview_attempts a

            INNER JOIN (

                SELECT

                    question_id,

                    MAX(id) AS latest_id

                FROM interview_attempts

                WHERE session_id = ?

                GROUP BY question_id

            ) latest

            ON a.id = latest.latest_id

        """, (

            session_id,

        )).fetchall()

        evaluations = [

            json.loads(item["evaluation_json"])

            for item in rows
        ]

        summary = calculate_session_score(

            questions=session[
                "question_set"
            ]["questions"],

            evaluations=evaluations
        )

        connection.execute("""

            UPDATE interview_sessions

            SET

                status = 'Completed',

                summary_json = ?,

                completed_at = CURRENT_TIMESTAMP,

                updated_at = CURRENT_TIMESTAMP

            WHERE session_id = ?

        """, (

            json.dumps(
                summary,
                ensure_ascii=False
            ),

            session_id
        ))

    return summary


# ==========================================
# GET HISTORICAL ASSESSMENT PERFORMANCE
# ==========================================

def get_previous_interview_performance(
    resume_id,
    context_hash=None,
    target_role=None,
    category=None
):

    query = """

        SELECT

            a.*,

            s.target_role

        FROM interview_attempts a

        INNER JOIN interview_sessions s

        ON a.session_id = s.session_id

        WHERE s.resume_id = ?

        AND a.evaluation_status = 'Evaluated'

    """

    parameters = [resume_id]

    if context_hash is not None:

        query += " AND s.context_hash = ?"

        parameters.append(context_hash)

    if target_role is not None:

        query += " AND s.target_role = ?"

        parameters.append(target_role)

    if category is not None:

        query += " AND s.category = ?"

        parameters.append(category)

    query += " ORDER BY a.id DESC"

    with get_connection() as connection:

        rows = connection.execute(

            query,

            parameters

        ).fetchall()

    evaluations = []

    seen_questions = set()

    for row in rows:

        record = dict(row)

        question_key = (

            record["session_id"],

            record["question_id"]
        )

        if question_key in seen_questions:

            continue

        # Only use the latest evaluated attempt
        # for each question.

        seen_questions.add(question_key)

        # Exclude assisted answers from the
        # independent adaptive performance estimate.

        if (

            record["hint_used"]

            or record["answer_revealed"]
        ):

            continue

        evaluation = json.loads(
            record["evaluation_json"]
        )

        evaluations.append(evaluation)

    topic_performance = summarize_topic_performance(
        evaluations
    )

    scores = [

        item["answer_score"]

        for item in evaluations
    ]

    return {

        "total_evaluated_answers": len(scores),

        "average_score": (

            round(sum(scores) / len(scores), 2)

            if scores

            else None
        ),

        "topic_performance": topic_performance,

        "high_priority_topics": [

            item["topic"]

            for item in topic_performance

            if item["preparation_priority"] == "High"
        ],

        "medium_priority_topics": [

            item["topic"]

            for item in topic_performance

            if item["preparation_priority"] == "Medium"
        ],

        "low_priority_topics": [

            item["topic"]

            for item in topic_performance

            if item["preparation_priority"] == "Low"
        ],

        "limitations": [

            "Assisted attempts are excluded from "
            "adaptive performance estimates.",

            "Scores are AI-assisted practice estimates.",

            "Different difficulty levels may not "
            "be directly comparable."
        ]
    }


# ==========================================
# GET INTERVIEW DASHBOARD STATISTICS
# ==========================================

def get_interview_statistics(
    resume_id,
    context_hash=None
):

    sessions = get_interview_history(

        resume_id,

        context_hash
    )

    completed_sessions = [

        session

        for session in sessions

        if session["status"] == "Completed"
    ]

    performance = get_previous_interview_performance(

        resume_id=resume_id,

        context_hash=context_hash
    )

    return {

        "total_sessions": len(sessions),

        "completed_sessions":
            len(completed_sessions),

        "in_progress_sessions": (

            len(sessions)

            - len(completed_sessions)
        ),

        "total_evaluated_answers":
            performance["total_evaluated_answers"],

        "average_score":
            performance["average_score"],

        "high_priority_topics":
            performance["high_priority_topics"],

        "topic_performance":
            performance["topic_performance"]
    }


# ==========================================
# DELETE INTERVIEW SESSION
# ==========================================

def delete_interview_session(
    session_id,
    resume_id
):

    with get_connection() as connection:

        cursor = connection.execute("""

            DELETE FROM interview_sessions

            WHERE session_id = ?

            AND resume_id = ?

        """, (

            session_id,

            resume_id
        ))

        return cursor.rowcount > 0


# ==========================================
# INITIALIZATION TEST
# ==========================================

if __name__ == "__main__":

    from database import init_db

    init_db()

    init_interview_db()

    print(
        "Interview database initialized successfully."
    )

    print(
        "Interview sessions table created."
    )

    print(
        "Interview attempts table created."
    )
