
# ==========================================
# RESUME QUALITY SCORING
# ==========================================

def calculate_resume_score(analysis):

    assessment = analysis.get(
        "quality_assessment", {}
    )

    weights = {

        "clarity": 20,

        "completeness": 25,

        "specificity": 20,

        "supporting_evidence": 25,

        "organization": 10
    }

    breakdown = {}

    total_score = 0

    for criterion, maximum in weights.items():

        if criterion not in assessment:

            raise ValueError(
                f"Missing quality assessment: "
                f"{criterion}"
            )

        evaluation = assessment[criterion]

        rating = evaluation["rating"]

        if not 0 <= rating <= 5:

            raise ValueError(
                "Invalid quality rating."
            )

        score = round(
            rating / 5 * maximum,
            2
        )

        breakdown[
            criterion.replace("_", " ").title()
        ] = {

            "score": score,

            "maximum": maximum,

            "rating": rating,

            "justification": evaluation[
                "justification"
            ]
        }

        total_score += score

    return {

        "resume_score": round(total_score, 2),

        "score_type": "AI-Assisted Resume Quality Score",

        "score_breakdown": breakdown
    }
