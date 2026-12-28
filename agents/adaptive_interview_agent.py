
import uuid

from agents.interview_agent import (
    generate_interview_questions
)

from interview_database import (
    get_interview_history
)

from utils.question_diversity import (
    extract_historical_questions,
    filter_diverse_questions,
    build_diversity_guidance
)


PRACTICE_MODES = [
    "New Practice",
    "Adaptive Reassessment",
    "Revision"
]


def load_question_history(
    resume_id,
    context_hash,
    category
):

    sessions = get_interview_history(
        resume_id=resume_id,
        context_hash=context_hash
    )

    return extract_historical_questions(
        sessions,
        category=category
    )


def generate_adaptive_interview(
    resume_id,
    context_hash,
    resume_analysis,
    job_match=None,
    approved_projects=None,
    category="Technical Interview",
    difficulty="Adaptive",
    number_of_questions=5,
    previous_performance=None,
    practice_mode="New Practice",
    max_attempts=3
):

    if practice_mode not in PRACTICE_MODES:

        raise ValueError(
            "Invalid practice mode."
        )

    if (
        not isinstance(
            number_of_questions, int
        )
        or isinstance(
            number_of_questions, bool
        )
        or not 1 <= number_of_questions <= 30
    ):

        raise ValueError(
            "Question count must be between 1 and 30."
        )

    if not resume_analysis:

        raise ValueError(
            "Resume analysis is required."
        )

    history = load_question_history(
        resume_id,
        context_hash,
        category
    )

    performance = dict(
        previous_performance or {}
    )

    accepted_questions = []
    rejected_questions = []
    limitations = []
    personalization_summaries = []

    target_role = (
        job_match.get(
            "target_role",
            "General Placement Preparation"
        )
        if job_match
        else "General Placement Preparation"
    )

    attempts = 0

    for attempt in range(max_attempts):

        remaining = (
            number_of_questions
            - len(accepted_questions)
        )

        if remaining <= 0:
            break

        attempts += 1

        print(
            f"Question generation attempt "
            f"{attempt + 1}/{max_attempts}"
        )

        print(
            f"Historical questions: {len(history)}"
        )

        print(
            f"Remaining questions: {remaining}"
        )

        guidance = build_diversity_guidance(
            historical_questions=(
                accepted_questions + history
            ),

            previous_performance=performance,

            practice_mode=practice_mode
        )

        generation_context = {
            **performance,

            "question_diversity_guidance":
                guidance
        }

        requested_count = min(
            30,
            remaining + 2
        )

        result = generate_interview_questions(

            resume_analysis=resume_analysis,

            job_match=job_match,

            approved_projects=approved_projects,

            category=category,

            difficulty=difficulty,

            number_of_questions=requested_count,

            previous_performance=generation_context
        )

        target_role = result.get(
            "target_role",
            target_role
        )

        personalization_summaries.append(
            result.get(
                "personalization_summary", ""
            )
        )

        limitations.extend(
            result.get("limitations", [])
        )

        rejected_questions.extend(
            result.get("rejected_questions", [])
        )

        accepted, rejected = (
            filter_diverse_questions(

                generated_questions=result.get(
                    "questions", []
                ),

                historical_questions=history,

                accepted_questions=accepted_questions,

                practice_mode=practice_mode
            )
        )

        accepted_questions.extend(
            accepted[:remaining]
        )

        rejected_questions.extend(rejected)

    if not accepted_questions:

        raise RuntimeError(
            "Unable to generate sufficiently "
            "different interview questions. "
            "Try another category, difficulty "
            "or Revision mode."
        )

    for index, question in enumerate(
        accepted_questions,
        start=1
    ):

        question["question_number"] = index

    if len(accepted_questions) < number_of_questions:

        limitations.append(
            "Fewer questions were returned than "
            "requested because repeated questions "
            "were filtered."
        )

    limitations.append(
        "Duplicate detection uses lexical text "
        "similarity. It may not identify every "
        "semantically equivalent question."
    )

    limitations.append(
        "Question history is scoped to the active "
        "resume, personalization context and "
        "interview category."
    )

    return {

        "session_id": str(uuid.uuid4()),

        "target_role": target_role,

        "category": category,

        "requested_difficulty": difficulty,

        "requested_questions":
            number_of_questions,

        "total_questions":
            len(accepted_questions),

        "practice_mode":
            practice_mode,

        "personalization_summary": " ".join(
            dict.fromkeys(
                item
                for item in personalization_summaries
                if item
            )
        ),

        "questions":
            accepted_questions,

        "rejected_questions":
            rejected_questions,

        "diversity_statistics": {

            "historical_questions":
                len(history),

            "accepted_questions":
                len(accepted_questions),

            "rejected_questions":
                len(rejected_questions),

            "generation_attempts":
                attempts,

            "practice_mode":
                practice_mode
        },

        "limitations": list(
            dict.fromkeys(limitations)
        )
    }
