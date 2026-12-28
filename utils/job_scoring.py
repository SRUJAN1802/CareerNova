
# ==========================================
# JOB COMPATIBILITY SCORING
# ==========================================

def calculate_job_score(job_analysis):

    requirements = job_analysis.get(
        "requirements", []
    )

    if not requirements:

        raise ValueError(
            "Job requirements are unavailable."
        )

    status_weights = {

        "Demonstrated": 1.0,

        "Listed": 0.6,

        "Partial": 0.3,

        "Not Evidenced": 0.0
    }

    importance_weights = {

        "Essential": 2,

        "Preferred": 1
    }

    earned_score = 0

    maximum_score = 0

    status_counts = {

        "Demonstrated": 0,

        "Listed": 0,

        "Partial": 0,

        "Not Evidenced": 0
    }

    demonstrated_skills = []

    listed_skills = []

    partial_skills = []

    potential_skill_gaps = []

    essential_gaps = []

    for item in requirements:

        status = item["match_status"]

        importance = item["importance"]

        weight = importance_weights[
            importance
        ]

        match_value = status_weights[
            status
        ]

        earned_score += weight * match_value

        maximum_score += weight

        status_counts[status] += 1

        requirement = item["requirement"]

        if status == "Demonstrated":

            demonstrated_skills.append(
                requirement
            )

        elif status == "Listed":

            listed_skills.append(
                requirement
            )

        elif status == "Partial":

            partial_skills.append(
                requirement
            )

        elif status == "Not Evidenced":

            potential_skill_gaps.append(
                requirement
            )

        if (

            importance == "Essential"

            and status in [
                "Partial",
                "Not Evidenced"
            ]
        ):

            essential_gaps.append(
                requirement
            )

    compatibility_score = round(

        earned_score / maximum_score * 100,

        2

    ) if maximum_score else 0

    return {

        "match_score": compatibility_score,

        "score_type": (
            "Resume Evidence Compatibility"
        ),

        "total_requirements": len(
            requirements
        ),

        "status_counts": status_counts,

        "demonstrated_skills": (
            demonstrated_skills
        ),

        "listed_skills": listed_skills,

        "partial_skills": partial_skills,

        "potential_skill_gaps": (
            potential_skill_gaps
        ),

        "essential_gaps": essential_gaps,

        "total_potential_gaps": len(
            potential_skill_gaps
        ),

        "total_essential_gaps": len(
            essential_gaps
        ),

        "score_breakdown": {

            "earned_score": round(
                earned_score, 2
            ),

            "maximum_score": maximum_score
        }
    }
