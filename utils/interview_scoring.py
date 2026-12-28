
import math
from collections import defaultdict


# ==========================================
# CATEGORY-SPECIFIC EVALUATION WEIGHTS
# ==========================================

CATEGORY_WEIGHTS = {

    "Technical Interview": {
        "correctness": 40,
        "completeness": 25,
        "reasoning": 20,
        "clarity": 10,
        "practical_understanding": 5
    },

    "Coding Interview": {
        "correctness": 40,
        "completeness": 20,
        "reasoning": 25,
        "clarity": 5,
        "practical_understanding": 10
    },

    "Project-Based Interview": {
        "correctness": 30,
        "completeness": 25,
        "reasoning": 20,
        "clarity": 10,
        "practical_understanding": 15
    },

    "Aptitude": {
        "correctness": 50,
        "completeness": 20,
        "reasoning": 25,
        "clarity": 5,
        "practical_understanding": 0
    },

    "HR Interview": {
        "correctness": 15,
        "completeness": 25,
        "reasoning": 20,
        "clarity": 25,
        "practical_understanding": 15
    }
}


# ==========================================
# GET CATEGORY RUBRIC
# ==========================================

def get_category_weights(category):

    if category not in CATEGORY_WEIGHTS:

        raise ValueError(
            f"Unsupported interview category: {category}"
        )

    return CATEGORY_WEIGHTS[category].copy()


# ==========================================
# VALIDATE AI CRITERION SCORE
# ==========================================

def validate_criterion_score(value):

    if isinstance(value, bool):

        raise ValueError(
            "Boolean values are not valid scores."
        )

    try:

        score = float(value)

    except (TypeError, ValueError):

        raise ValueError(
            f"Invalid criterion score: {value}"
        )

    if not math.isfinite(score):

        raise ValueError(
            "Score must be a finite number."
        )

    if not 0 <= score <= 10:

        raise ValueError(
            "Criterion scores must be between 0 and 10."
        )

    return score


# ==========================================
# PERFORMANCE CLASSIFICATION
# ==========================================

def classify_performance(score):

    if score >= 85:

        return "Strong Practice Performance"

    if score >= 70:

        return "Good Practice Performance"

    if score >= 50:

        return "Needs Improvement"

    return "Requires Further Preparation"


# ==========================================
# CALCULATE INDIVIDUAL ANSWER SCORE
# ==========================================

def calculate_answer_score(category, evaluation):

    weights = get_category_weights(category)

    criterion_scores = evaluation.get(
        "criterion_scores"
    )

    if not isinstance(criterion_scores, dict):

        raise ValueError(
            "Evaluation must contain criterion scores."
        )

    total_score = 0.0

    score_breakdown = {}

    for criterion, weight in weights.items():

        if criterion not in criterion_scores:

            raise ValueError(
                f"Missing evaluation criterion: {criterion}"
            )

        raw_score = validate_criterion_score(
            criterion_scores[criterion]
        )

        weighted_score = (
            raw_score / 10
        ) * weight

        total_score += weighted_score

        score_breakdown[criterion] = {

            "raw_score": raw_score,

            "maximum_raw_score": 10,

            "weight": weight,

            "weighted_score": round(
                weighted_score, 2
            )
        }

    final_score = round(total_score, 2)

    return {

        "answer_score": final_score,

        "maximum_score": 100,

        "performance_level": classify_performance(
            final_score
        ),

        "score_breakdown": score_breakdown,

        "score_type": (
            "AI-assisted interview practice score"
        )
    }


# ==========================================
# DETERMINE TOPIC PREPARATION PRIORITY
# ==========================================

def determine_topic_priority(average_score):

    if average_score < 50:

        return "High"

    if average_score < 75:

        return "Medium"

    return "Low"


# ==========================================
# GENERATE TOPIC PERFORMANCE SUMMARY
# ==========================================

def summarize_topic_performance(evaluations):

    topic_results = defaultdict(list)

    for evaluation in evaluations:

        if evaluation.get("status") != "Evaluated":

            continue

        topic = evaluation.get(
            "topic",
            "Unclassified"
        )

        topic_results[topic].append(evaluation)

    summaries = []

    for topic, results in topic_results.items():

        scores = [
            result["answer_score"]
            for result in results
        ]

        average_score = round(
            sum(scores) / len(scores),
            2
        )

        improvement_areas = []

        for result in results:

            improvement_areas.extend(
                result.get("improvement_areas", [])
            )

        improvement_areas = list(
            dict.fromkeys(improvement_areas)
        )

        summaries.append({

            "topic": topic,

            "questions_attempted": len(scores),

            "average_score": average_score,

            "preparation_priority":
                determine_topic_priority(
                    average_score
                ),

            "improvement_areas":
                improvement_areas,

            "limited_evidence": len(scores) < 3
        })

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    return sorted(

        summaries,

        key=lambda item: (
            priority_order[
                item["preparation_priority"]
            ],
            item["average_score"]
        )
    )


# ==========================================
# CALCULATE INTERVIEW SESSION PERFORMANCE
# ==========================================

def calculate_session_score(
    questions,
    evaluations
):

    question_map = {

        question["question_id"]: question

        for question in questions
    }

    if len(question_map) != len(questions):

        raise ValueError(
            "Duplicate question IDs detected."
        )

    evaluation_map = {}

    for evaluation in evaluations:

        question_id = evaluation["question_id"]

        if question_id not in question_map:

            raise ValueError(
                "Evaluation contains an unknown question."
            )

        if question_id in evaluation_map:

            raise ValueError(
                "Duplicate answer evaluation detected."
            )

        evaluation_map[question_id] = evaluation

    evaluated_answers = [

        evaluation

        for evaluation in evaluation_map.values()

        if evaluation.get("status") == "Evaluated"
    ]

    total_questions = len(questions)

    attempted_questions = len(evaluated_answers)

    unanswered_questions = (
        total_questions - attempted_questions
    )

    scores = []

    for evaluation in evaluated_answers:

        score = float(
            evaluation["answer_score"]
        )

        if (
            not math.isfinite(score)
            or not 0 <= score <= 100
        ):

            raise ValueError(
                "Invalid answer score."
            )

        scores.append(score)

    attempted_average = (

        round(sum(scores) / len(scores), 2)

        if scores else None
    )

    overall_score = (

        round(sum(scores) / total_questions, 2)

        if total_questions else 0
    )

    completion_percentage = (

        round(
            attempted_questions
            / total_questions
            * 100,
            2
        )

        if total_questions else 0
    )

    topic_performance = summarize_topic_performance(
        evaluated_answers
    )

    return {

        "total_questions": total_questions,

        "attempted_questions": attempted_questions,

        "unanswered_questions":
            unanswered_questions,

        "completion_percentage":
            completion_percentage,

        "attempted_average":
            attempted_average,

        "overall_session_score":
            overall_score,

        "performance_level": (

            classify_performance(
                attempted_average
            )

            if attempted_average is not None

            else "Not Evaluated"
        ),

        "topic_performance":
            topic_performance,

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

            "Scores are AI-assisted practice estimates.",

            "Unanswered questions reduce the overall "
            "session score but do not establish "
            "lack of knowledge.",

            "Topic estimates based on fewer than "
            "three answers have limited evidence.",

            "Scores from different difficulty levels "
            "are not directly comparable."
        ]
    }


# ==========================================
# RECOMMEND NEXT DIFFICULTY
# ==========================================

def recommend_next_difficulty(
    topic,
    previous_performance=None
):

    if not previous_performance:

        return "Beginner"

    topic_records = previous_performance.get(
        "topic_performance",
        []
    )

    for record in topic_records:

        if record["topic"].casefold() != topic.casefold():

            continue

        average = record["average_score"]

        attempts = record["questions_attempted"]

        if attempts < 3:

            return "Beginner"

        if average >= 85:

            return "Advanced"

        if average >= 65:

            return "Intermediate"

        return "Beginner"

    return "Beginner"


# ==========================================
# BASIC SCORING TEST
# ==========================================

if __name__ == "__main__":

    sample_evaluation = {

        "criterion_scores": {

            "correctness": 8,

            "completeness": 7,

            "reasoning": 8,

            "clarity": 9,

            "practical_understanding": 6
        }
    }

    result = calculate_answer_score(

        "Technical Interview",

        sample_evaluation
    )

    assert result["answer_score"] == 77.5

    print("Interview scoring test passed.")

    print(result)
