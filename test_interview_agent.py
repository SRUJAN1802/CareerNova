
import json

from pathlib import Path

from agents.interview_agent import (

    INTERVIEW_CATEGORIES,

    DIFFICULTY_LEVELS,

    prepare_interview_context,

    generate_interview_questions,

    evaluate_interview_answer
)

from utils.interview_scoring import (
    calculate_session_score
)


BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)


# ==========================================
# FICTIONAL TEST PROFILE
# ==========================================

def get_demo_profile():

    resume_analysis = {

        "profile_summary": (

            "Artificial Intelligence student "

            "interested in machine learning "

            "and software development."
        ),

        "detected_sections": [

            {

                "section_name": "Technical Skills",

                "content": (

                    "Python, SQL, Pandas, NumPy, "

                    "Scikit-learn and Machine Learning."
                )
            },

            {

                "section_name": "Academic Projects",

                "content": (

                    "E-commerce Recommendation System "

                    "using Python, Pandas and "

                    "cosine similarity."
                )
            },

            {

                "section_name": "Education",

                "content": (

                    "Bachelor of Technology in "

                    "Artificial Intelligence."
                )
            }
        ],

        "competencies": [

            {

                "name": "Python",

                "category": "Programming",

                "evidence": "Python"
            },

            {

                "name": "SQL",

                "category": "Database",

                "evidence": "SQL"
            },

            {

                "name": "Pandas",

                "category": "Data Processing",

                "evidence": "Pandas"
            },

            {

                "name": "NumPy",

                "category": "Numerical Computing",

                "evidence": "NumPy"
            },

            {

                "name": "Scikit-learn",

                "category": "Machine Learning",

                "evidence": "Scikit-learn"
            },

            {

                "name": "Cosine Similarity",

                "category": "Recommendation Systems",

                "evidence": "cosine similarity"
            }
        ],

        "strengths": [

            {

                "finding": (

                    "Documented recommendation "

                    "system project."
                )
            }
        ],

        "weaknesses": [],

        "analysis_limitations": [

            "Resume evidence does not establish "

            "actual proficiency."
        ]
    }

    job_match = {

        "target_role": "Junior Machine Learning Engineer",

        "requirements": [

            {

                "requirement": "Python programming",

                "importance": "Essential",

                "match_status": "Demonstrated"
            },

            {

                "requirement": "Machine learning algorithms",

                "importance": "Essential",

                "match_status": "Listed"
            },

            {

                "requirement": "Model evaluation",

                "importance": "Essential",

                "match_status": "Not Evidenced"
            },

            {

                "requirement": "Feature engineering",

                "importance": "Essential",

                "match_status": "Not Evidenced"
            },

            {

                "requirement": "SQL",

                "importance": "Preferred",

                "match_status": "Listed"
            }
        ],

        "potential_skill_gaps": [

            "Model evaluation",

            "Feature engineering"
        ],

        "essential_gaps": [

            "Model evaluation",

            "Feature engineering"
        ],

        "preparation_priorities": [

            {

                "topic": "Model Evaluation",

                "priority": "High",

                "reason": (

                    "No explicit evaluation "

                    "metrics documented."
                ),

                "learning_objectives": [

                    "Understand precision and recall",

                    "Interpret confusion matrices"
                ]
            },

            {

                "topic": "Feature Engineering",

                "priority": "High",

                "reason": (

                    "Feature engineering is "

                    "not documented."
                ),

                "learning_objectives": [

                    "Understand feature selection",

                    "Identify data leakage"
                ]
            }
        ]
    }

    approved_projects = [

        {

            "repository_id": 101,

            "project_title": (

                "Delivery Delay Prediction"
            ),

            "approved_description": (

                "Machine learning classification "

                "project using Random Forest "

                "and Scikit-learn."
            ),

            "confirmed_contribution": (

                "Implemented data preprocessing, "

                "model training and evaluation "

                "using precision and recall."
            ),

            "contribution_confirmed": True
        }
    ]

    return (

        resume_analysis,

        job_match,

        approved_projects
    )


# ==========================================
# LOAD SAVED PREPNPLACE PROFILE
# ==========================================

def get_saved_profile():

    from database import (

        init_db,

        get_latest_resume,

        get_resume_analysis
    )

    from career_database import (

        init_career_db,

        get_latest_job_match
    )

    from github_database import (

        init_github_db,

        get_github_context,

        get_latest_github_enhanced_resume
    )

    init_db()

    init_career_db()

    init_github_db()

    resume = get_latest_resume()

    if not resume:

        raise ValueError(
            "No saved resume available."
        )

    resume_analysis = get_resume_analysis(
        resume["id"]
    )

    if not resume_analysis:

        raise ValueError(
            "Complete resume analysis first."
        )

    job_match = get_latest_job_match(

        resume["id"],

        resume_analysis
    )

    context_hash = get_github_context(

        resume,

        resume_analysis,

        job_match
    )

    enhanced_resume = (

        get_latest_github_enhanced_resume(

            resume["id"],

            context_hash
        )
    )

    approved_projects = []

    if enhanced_resume:

        approved_projects = json.loads(

            enhanced_resume[
                "approved_projects_json"
            ]
        )

    return (

        resume_analysis,

        job_match,

        approved_projects
    )


# ==========================================
# SAVE JSON OUTPUT
# ==========================================

def save_json(filename, data):

    path = OUTPUT_DIR / filename

    path.write_text(

        json.dumps(

            data,

            indent=4,

            ensure_ascii=False
        ),

        encoding="utf-8"
    )

    print("\nSaved output:", path)


# ==========================================
# SELECT FROM AVAILABLE OPTIONS
# ==========================================

def select_option(title, options):

    print("\n" + title)

    for index, option in enumerate(

        options,

        start=1
    ):

        print(f"{index}. {option}")

    while True:

        choice = input(
            "Enter option number: "
        ).strip()

        if choice.isdigit():

            index = int(choice) - 1

            if 0 <= index < len(options):

                return options[index]

        print("Invalid option. Try again.")


# ==========================================
# REVIEW DATA BEFORE EXTERNAL AI CALL
# ==========================================

def review_ai_context(
    resume_analysis,
    job_match,
    approved_projects
):

    context = prepare_interview_context(

        resume_analysis=resume_analysis,

        job_match=job_match,

        approved_projects=approved_projects
    )

    print("\n" + "=" * 60)

    print("REVIEW DATA BEFORE SENDING TO GEMINI")

    print("=" * 60)

    print(

        json.dumps(

            context,

            indent=2,

            ensure_ascii=False
        )
    )

    print(

        "\nUse fictional or redacted information only."

        "\nDo not send personal identifiers, contact "

        "information, credentials or private details."
    )

    consent = input(

        "\nConfirm reviewed data is safe "

        "to send to Gemini (yes/no): "

    ).strip().casefold()

    return consent == "yes"


# ==========================================
# READ MULTILINE ANSWER
# ==========================================

def read_student_answer():

    print(

        "\nEnter your answer below."

        "\nType END on a separate line to submit."

        "\nType END immediately to skip."
    )

    lines = []

    while True:

        line = input()

        if line.strip() == "END":

            break

        lines.append(line)

    return "\n".join(lines).strip()


# ==========================================
# DISPLAY QUESTION
# ==========================================

def display_question(question):

    print("\n" + "=" * 60)

    print(

        f"QUESTION "

        f"{question['question_number']}"
    )

    print("=" * 60)

    print("Topic:", question["topic"])

    print("Difficulty:", question["difficulty"])

    print("Category:", question["category"])

    print("\n" + question["question"])


# ==========================================
# DISPLAY ANSWER EVALUATION
# ==========================================

def display_evaluation(
    question,
    evaluation
):

    print("\n" + "-" * 60)

    print("ANSWER EVALUATION")

    print("-" * 60)

    if evaluation["status"] == "Unanswered":

        print("Question skipped.")

        print(

            "\nExpected Answer:\n",

            question["expected_answer"]
        )

        return

    print(

        "Score:",

        f"{evaluation['answer_score']}/100"
    )

    print(

        "Performance:",

        evaluation["performance_level"]
    )

    print("\nScore Breakdown:")

    for criterion, item in evaluation[
        "score_breakdown"
    ].items():

        print(

            f"- {criterion}: "

            f"{item['weighted_score']}"

            f"/{item['weight']}"
        )

    print(

        "\nFeedback:",

        evaluation["feedback"]
    )

    print("\nStrengths:")

    for item in evaluation["strengths"]:

        print("-", item)

    print("\nAreas for Improvement:")

    for item in evaluation[
        "improvement_areas"
    ]:

        print("-", item)

    print("\nMissing Key Points:")

    for item in evaluation[
        "missing_key_points"
    ]:

        print("-", item)

    print("\nIncorrect Claims:")

    for item in evaluation[
        "incorrect_claims"
    ]:

        print("-", item)

    print("\nImproved Answer:")

    print(
        evaluation["improved_answer"]
    )

    print("\nRecommended Topics:")

    for topic in evaluation[
        "recommended_topics"
    ]:

        print("-", topic)

    print("\nFollow-up Question:")

    print(
        evaluation["follow_up_question"]
    )


# ==========================================
# DISPLAY SESSION SUMMARY
# ==========================================

def display_session_summary(summary):

    print("\n" + "=" * 60)

    print("INTERVIEW SESSION SUMMARY")

    print("=" * 60)

    print(

        "Total Questions:",

        summary["total_questions"]
    )

    print(

        "Attempted Questions:",

        summary["attempted_questions"]
    )

    print(

        "Unanswered Questions:",

        summary["unanswered_questions"]
    )

    print(

        "Completion:",

        f"{summary['completion_percentage']}%"
    )

    print(

        "Attempted Average:",

        summary["attempted_average"]
    )

    print(

        "Overall Session Score:",

        f"{summary['overall_session_score']}/100"
    )

    print(

        "Performance:",

        summary["performance_level"]
    )

    print("\nTOPIC-WISE PERFORMANCE")

    for item in summary[
        "topic_performance"
    ]:

        print("\nTopic:", item["topic"])

        print(

            "Average Score:",

            item["average_score"]
        )

        print(

            "Preparation Priority:",

            item["preparation_priority"]
        )

        print(

            "Questions Attempted:",

            item["questions_attempted"]
        )

        if item["limited_evidence"]:

            print(

                "Note: Limited assessment evidence."
            )

        for improvement in item[
            "improvement_areas"
        ]:

            print("-", improvement)

    print("\nHigh-Priority Topics:")

    for topic in summary[
        "high_priority_topics"
    ]:

        print("-", topic)

    print("\nLimitations:")

    for limitation in summary[
        "limitations"
    ]:

        print("-", limitation)


# ==========================================
# MAIN INTERVIEW TEST
# ==========================================

def main():

    print("=" * 60)

    print("PREPNPLACE - INTERVIEW COACH AGENT")

    print("=" * 60)

    mode = select_option(

        "Select Test Mode",

        [

            "Fictional Demo Profile",

            "Saved PrepNPlace Profile"
        ]
    )

    if mode == "Fictional Demo Profile":

        (

            resume_analysis,

            job_match,

            approved_projects

        ) = get_demo_profile()

    else:

        (

            resume_analysis,

            job_match,

            approved_projects

        ) = get_saved_profile()

    if not review_ai_context(

        resume_analysis,

        job_match,

        approved_projects
    ):

        print(

            "Analysis cancelled. "

            "No AI request was made."
        )

        return

    category = select_option(

        "Select Interview Category",

        INTERVIEW_CATEGORIES
    )

    difficulty = select_option(

        "Select Difficulty",

        DIFFICULTY_LEVELS
    )

    while True:

        count_input = input(

            "\nNumber of questions (1-10): "

        ).strip()

        if (

            count_input.isdigit()

            and 1 <= int(count_input) <= 10
        ):

            number_of_questions = int(
                count_input
            )

            break

        print("Enter a number between 1 and 10.")

    print(

        "\nGenerating personalized "

        "interview questions..."
    )

    question_set = generate_interview_questions(

        resume_analysis=resume_analysis,

        job_match=job_match,

        approved_projects=approved_projects,

        category=category,

        difficulty=difficulty,

        number_of_questions=number_of_questions
    )

    print(

        "\nTarget Role:",

        question_set["target_role"]
    )

    print(

        "Questions Generated:",

        question_set["total_questions"]
    )

    print(

        "Personalization Summary:",

        question_set["personalization_summary"]
    )

    save_json(

        "interview_questions.json",

        question_set
    )

    if question_set["rejected_questions"]:

        print(

            "\nRejected candidate questions:",

            len(
                question_set["rejected_questions"]
            )
        )

    if (

        question_set["total_questions"]

        < number_of_questions
    ):

        print(

            "Warning: Fewer valid questions "

            "were generated than requested."
        )

    question_ids = {

        question["question_id"]

        for question in question_set["questions"]
    }

    assert len(question_ids) == (
        question_set["total_questions"]
    )

    assert all(

        question["category"] == category

        for question in question_set["questions"]
    )

    assert all(

        question["source_evidence"]

        for question in question_set["questions"]
    )

    print("\nQuestion structure validation passed.")

    practice = input(

        "\nStart interactive interview? (yes/no): "

    ).strip().casefold()

    if practice != "yes":

        print(

            "\nQuestion generation test completed."

            "\nAnswer evaluation was not tested."
        )

        return

    evaluations = []

    for question in question_set["questions"]:

        display_question(question)

        show_hint = input(

            "\nShow hint? (yes/no): "

        ).strip().casefold()

        if show_hint == "yes":

            print(

                "\nHint:",

                question["hint"]
            )

        answer = read_student_answer()

        if answer:

            print(

                "\nYour answer will be sent to Gemini "

                "for evaluation. Remove any personal "

                "or sensitive information."
            )

            consent = input(

                "Submit answer for AI evaluation? "

                "(yes/no): "

            ).strip().casefold()

            if consent != "yes":

                answer = ""

        evaluation = evaluate_interview_answer(

            question=question,

            student_answer=answer
        )

        evaluation["hint_used"] = (
            show_hint == "yes"
        )

        evaluations.append(evaluation)

        display_evaluation(

            question,

            evaluation
        )

        # Save completed evaluations after each answer.

        save_json(

            "interview_evaluations.json",

            evaluations
        )

    summary = calculate_session_score(

        questions=question_set["questions"],

        evaluations=evaluations
    )

    display_session_summary(summary)

    final_report = {

        "session_id": question_set["session_id"],

        "target_role": question_set["target_role"],

        "category": category,

        "difficulty": difficulty,

        "questions": question_set["questions"],

        "evaluations": evaluations,

        "session_summary": summary
    }

    save_json(

        "interview_session_report.json",

        final_report
    )

    print("\n" + "=" * 60)

    if summary["attempted_questions"] > 0:

        print(

            "INTERVIEW GENERATION AND "

            "EVALUATION TEST COMPLETED"
        )

    else:

        print(

            "QUESTIONS GENERATED. "

            "NO ANSWERS EVALUATED."
        )

    print("=" * 60)


# ==========================================
# RUN TEST
# ==========================================

if __name__ == "__main__":

    try:

        main()

    except KeyboardInterrupt:

        print("\nInterview test stopped.")

    except Exception as error:

        print("\nINTERVIEW TEST FAILED")

        print(

            "Error Type:",

            type(error).__name__
        )

        print(

            "Error Message:",

            str(error)
        )

        raise
