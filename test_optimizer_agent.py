
import json
from pathlib import Path

from agents.optimizer_agent import optimize_resume

from utils.resume_optimizer import (
    apply_approved_suggestions
)


# ==========================================
# FICTIONAL RESUME
# ==========================================

resume_text = """
ABOUT MYSELF

Artificial Intelligence graduate interested
in machine learning and software development.

ACADEMIC JOURNEY

Bachelor of Technology in Artificial Intelligence
CGPA: 8.5

TOOLS I WORK WITH

Python, SQL, Pandas, NumPy and Scikit-learn.

THINGS I HAVE BUILT

E-commerce Recommendation System

Developed a product recommendation system
using Python, Pandas and cosine similarity.
Created an interactive interface using Streamlit.

Delivery Delay Prediction

Implemented a Random Forest model to predict
e-commerce delivery delays.
Evaluated performance using precision and recall.

LEARNING EXPERIENCES

Completed a Machine Learning fundamentals course.
Participated in a Generative AI workshop.

RESEARCH INTERESTS

Explainable Artificial Intelligence
Machine Learning for Cybersecurity

BEYOND ACADEMICS

Organized a college-level technical event.
Worked with a team of four students.
""".strip()


# ==========================================
# SAMPLE RESUME ANALYSIS
# ==========================================

analysis = {

    "profile_summary": (
        "Artificial Intelligence graduate with "
        "machine learning project experience."
    ),

    "competencies": [

        {
            "name": "Python",
            "evidence": "Python, SQL, Pandas, NumPy and Scikit-learn."
        },

        {
            "name": "Random Forest",
            "evidence": "Implemented a Random Forest model"
        },

        {
            "name": "Streamlit",
            "evidence": "Created an interactive interface using Streamlit."
        },

        {
            "name": "Cosine Similarity",
            "evidence": "using Python, Pandas and cosine similarity."
        }
    ],

    "improvement_recommendations": [

        "Improve project descriptions.",

        "Include verified evaluation results if available.",

        "Clarify technical contributions."
    ]
}


# ==========================================
# SAMPLE JOB MATCH
# ==========================================

job_match = {

    "target_role": "Junior Machine Learning Engineer",

    "match_score": 70,

    "essential_gaps": [
        "REST API development",
        "Git version control"
    ],

    "potential_skill_gaps": [
        "Docker",
        "Cloud deployment"
    ],

    "resume_improvement_suggestions": [

        "Highlight machine learning projects.",

        "Emphasize model evaluation methods.",

        "Clarify implementation contributions."
    ]
}


# ==========================================
# MAIN TEST
# ==========================================

if __name__ == "__main__":

    try:

        print("\nStarting Resume Optimization...\n")

        result = optimize_resume(

            resume_text=resume_text,

            analysis=analysis,

            job_match=job_match
        )

        print("\n" + "=" * 60)

        print("RESUME OPTIMIZATION SUCCESSFUL")

        print("=" * 60)

        print("\nTARGET ROLE")

        print(result["target_role"])

        print("\nOPTIMIZATION SUMMARY")

        print(result["optimization_summary"])

        print("\nVALIDATED SUGGESTIONS")

        for item in result["suggestions"]:

            print("\n" + "-" * 50)

            print(
                "Suggestion:",
                item["suggestion_id"]
            )

            print(
                "Section:",
                item["section_name"]
            )

            print(
                "Priority:",
                item["priority"]
            )

            print(
                "\nOriginal:",
                item["original_text"]
            )

            print(
                "\nImproved:",
                item["improved_text"]
            )

            print(
                "\nReason:",
                item["reason"]
            )

            print("\nSupporting Evidence:")

            for evidence in item["supporting_evidence"]:

                print("-", evidence)

        print("\nINFORMATION REQUESTS")

        for item in result["information_requests"]:

            print(
                "\nSection:",
                item["section_name"]
            )

            print(
                "Information Needed:",
                item["information_needed"]
            )

            print(
                "Question:",
                item["question_for_user"]
            )

        print("\nSTRUCTURAL RECOMMENDATIONS")

        for item in result["structural_recommendations"]:

            print("-", item)

        print("\nSUPPORTED KEYWORDS")

        for item in result["keyword_recommendations"]:

            print("-", item)

        print("\nREJECTED SUGGESTIONS")

        for item in result["rejected_suggestions"]:

            print(
                "\nSuggestion:",
                item["suggestion_id"]
            )

            for error in item["validation_errors"]:

                print("-", error)

        print("\nANALYSIS STATISTICS")

        print(
            "Validated Suggestions:",
            result["total_suggestions"]
        )

        print(
            "Rejected Suggestions:",
            result["total_rejected"]
        )

        print(
            "Information Requests:",
            len(result["information_requests"])
        )

        # ==================================
        # USER APPROVAL TEST
        # ==================================

        print("\nAPPROVAL WORKFLOW")

        approved_ids = []

        for item in result["suggestions"]:

            print("\nOriginal:")

            print(item["original_text"])

            print("\nImproved:")

            print(item["improved_text"])

            decision = input(
                "\nApprove this suggestion? (y/N): "
            ).strip().lower()

            if decision == "y":

                approved_ids.append(
                    item["suggestion_id"]
                )

        optimized_resume = apply_approved_suggestions(

            resume_text=resume_text,

            optimization=result,

            approved_ids=approved_ids
        )

        print("\nOPTIMIZED RESUME")

        print("=" * 60)

        print(optimized_resume)

        # ==================================
        # SAVE TEST OUTPUTS
        # ==================================

        output_dir = Path("outputs")

        output_dir.mkdir(exist_ok=True)

        analysis_path = (
            output_dir / "resume_optimization.json"
        )

        resume_path = (
            output_dir / "optimized_resume.txt"
        )

        result["approved_suggestion_ids"] = approved_ids

        analysis_path.write_text(

            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            ),

            encoding="utf-8"
        )

        resume_path.write_text(

            optimized_resume,

            encoding="utf-8"
        )

        print("\nFILES SAVED")

        print(analysis_path)

        print(resume_path)

        print("\nOPTIMIZER TEST COMPLETED")

    except Exception as error:

        print("\nOPTIMIZER TEST FAILED")

        print(type(error).__name__)

        print(error)

        raise
