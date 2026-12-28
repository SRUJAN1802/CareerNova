
import re
import unicodedata

from difflib import SequenceMatcher


STOP_WORDS = {
    "a", "an", "the", "is", "are", "was",
    "were", "of", "to", "in", "for", "on",
    "with", "and", "or", "you", "your",
    "can", "could", "would", "please"
}


def normalize_question(question):

    question = unicodedata.normalize(
        "NFKC",
        str(question)
    ).casefold()

    question = re.sub(
        r"[^\w\s]",
        " ",
        question
    )

    return " ".join(question.split())


def tokenize_question(question):

    return {
        word
        for word in normalize_question(
            question
        ).split()
        if word not in STOP_WORDS
    }


def calculate_similarity(question1, question2):

    first = normalize_question(question1)
    second = normalize_question(question2)

    if not first or not second:
        return 0.0

    if first == second:
        return 1.0

    sequence_score = SequenceMatcher(
        None,
        first,
        second
    ).ratio()

    tokens1 = tokenize_question(first)
    tokens2 = tokenize_question(second)

    union = tokens1 | tokens2

    token_score = (
        len(tokens1 & tokens2) / len(union)
        if union
        else 0.0
    )

    return max(
        sequence_score,
        token_score
    )


def is_duplicate_question(
    question,
    existing_questions,
    threshold=0.85
):

    for existing in existing_questions:

        if isinstance(existing, dict):

            existing = existing.get(
                "question", ""
            )

        if not existing:
            continue

        similarity = calculate_similarity(
            question,
            existing
        )

        if similarity >= threshold:

            return True

    return False


def extract_historical_questions(
    interview_history,
    category=None
):

    import json

    historical_questions = []

    seen = set()

    for session in interview_history:

        if (
            category
            and session.get("category") != category
        ):
            continue

        question_set = session.get(
            "question_set", {}
        )

        if isinstance(question_set, str):

            question_set = json.loads(
                question_set
            )

        if isinstance(question_set, list):

            questions = question_set

        else:

            questions = question_set.get(
                "questions", []
            )

        for item in questions:

            question = item.get(
                "question", ""
            ).strip()

            normalized = normalize_question(
                question
            )

            if not normalized:
                continue

            if normalized in seen:
                continue

            seen.add(normalized)

            historical_questions.append({
                "question": question,

                "topic": item.get(
                    "topic", ""
                ),

                "difficulty": item.get(
                    "difficulty", ""
                ),

                "category": item.get(
                    "category",
                    session.get("category", "")
                )
            })

    return historical_questions


def filter_diverse_questions(
    generated_questions,
    historical_questions=None,
    accepted_questions=None,
    practice_mode="New Practice",
    threshold=0.85
):

    valid_modes = [
        "New Practice",
        "Adaptive Reassessment",
        "Revision"
    ]

    if practice_mode not in valid_modes:

        raise ValueError(
            "Invalid practice mode."
        )

    historical_questions = (
        historical_questions or []
    )

    accepted_questions = (
        accepted_questions or []
    )

    accepted = []
    rejected = []

    comparison_questions = list(
        accepted_questions
    )

    if practice_mode != "Revision":

        comparison_questions.extend(
            historical_questions
        )

    for item in generated_questions:

        question = item.get(
            "question", ""
        ).strip()

        if not question:

            rejected.append({
                "question": question,
                "reason": "Empty question"
            })

            continue

        duplicate = is_duplicate_question(
            question,
            comparison_questions,
            threshold=threshold
        )

        if duplicate:

            rejected.append({
                "question": question,
                "reason": (
                    "Identical or highly similar "
                    "question already exists"
                )
            })

            continue

        accepted.append(item)

        comparison_questions.append(item)

    return accepted, rejected


def build_diversity_guidance(
    historical_questions,
    previous_performance=None,
    practice_mode="New Practice",
    history_limit=40
):

    previous_performance = (
        previous_performance or {}
    )

    topics = previous_performance.get(
        "topic_performance", []
    )

    weak_topics = []
    strong_topics = []

    for item in topics:

        score = item.get(
            "average_score"
        )

        if score is None:
            continue

        topic = item.get("topic", "")

        if not topic:
            continue

        if score < 75:

            weak_topics.append(topic)

        elif (
            score >= 85
            and item.get(
                "questions_attempted", 0
            ) >= 3
        ):

            strong_topics.append(topic)

    instructions = {

        "New Practice": (
            "Generate previously unseen questions. "
            "Avoid paraphrasing historical questions. "
            "Explore relevant concepts, applications "
            "and scenarios not previously tested."
        ),

        "Adaptive Reassessment": (
            "Prioritize weak topics identified through "
            "previous assessments. Test the same "
            "concepts using different scenarios, "
            "examples or reasoning tasks. Increase "
            "difficulty only when sufficient previous "
            "performance evidence supports it."
        ),

        "Revision": (
            "Revisit previously studied concepts. "
            "Historical questions may be repeated "
            "when useful for revision. Avoid duplicate "
            "questions within the current interview."
        )
    }

    return {
        "practice_mode": practice_mode,

        "instructions": instructions[
            practice_mode
        ],

        "historical_question_count": len(
            historical_questions
        ),

        "recent_questions": historical_questions[
            :history_limit
        ],

        "weak_topics": list(
            dict.fromkeys(weak_topics)
        ),

        "strong_topics": list(
            dict.fromkeys(strong_topics)
        )
    }


if __name__ == "__main__":

    history = [
        {
            "question": "What is Random Forest?",
            "topic": "Random Forest"
        }
    ]

    generated = [
        {
            "question": "What is Random Forest?"
        },

        {
            "question": (
                "How does Random Forest reduce "
                "variance through bagging?"
            )
        }
    ]

    accepted, rejected = filter_diverse_questions(
        generated,
        historical_questions=history
    )

    assert len(accepted) == 1
    assert len(rejected) == 1

    print("Question diversity test passed.")

    print("\nAccepted questions:")

    for item in accepted:

        print(item["question"])

    print("\nRejected questions:")

    for item in rejected:

        print(item["question"])
