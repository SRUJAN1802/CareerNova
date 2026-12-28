
import json

from pathlib import Path

from agents.career_agent import (

    recommend_careers,

    analyze_job_match
)

from utils.job_scoring import (
    calculate_job_score
)


# ==========================================
# LOAD EXISTING RESUME ANALYSIS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "outputs"

ANALYSIS_PATH = (
    OUTPUT_DIR / "resume_analysis.json"
)


def load_resume_analysis():

    if not ANALYSIS_PATH.exists():

        raise FileNotFoundError(

            "Resume analysis not found. "

            "Run test_resume_agent.py first."
        )

    with open(

        ANALYSIS_PATH,

        "r",

        encoding="utf-8"

    ) as file:

        return json.load(file)


def save_json(data, filename):

    OUTPUT_DIR.mkdir(exist_ok=True)

    path = OUTPUT_DIR / filename

    with open(

        path,

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            data,

            file,

            indent=4,

            ensure_ascii=False
        )

    print("\nOutput saved to:", path)


# ==========================================
# SAMPLE JOB DESCRIPTION
# ==========================================

sample_job_description = """
Job Role: Junior Machine Learning Engineer

Required Qualifications:

- Bachelor's degree in Computer Science,
  Artificial Intelligence or a related field.

- Knowledge of Python programming.

- Knowledge of machine learning algorithms.

- Experience with Pandas and NumPy.

- Familiarity with Scikit-learn.

- Knowledge of model evaluation techniques,
  including precision and recall.

- Knowledge of SQL and database fundamentals.

- Familiarity with REST API development.

- Understanding of Git version control.

Preferred Qualifications:

- Experience with Streamlit or similar tools.

- Familiarity with Docker.

- Basic understanding of cloud deployment.

- Good communication and teamwork skills.
"""


# ==========================================
# CAREER ADVISOR TEST
# ==========================================

if __name__ == "__main__":

    try:

        analysis = load_resume_analysis()

        print("\nResume analysis loaded.")

        print(

            "Available competencies:",

            analysis["total_competencies"]
        )

        # ----------------------------------
        # TEST 1: CAREER RECOMMENDATIONS
        # ----------------------------------

        print(

            "\nGenerating personalized "

            "career recommendations..."
        )

        careers = recommend_careers(
            analysis
        )

        print("\n" + "=" * 60)

        print("CAREER RECOMMENDATIONS")

        print("=" * 60)

        for index, role in enumerate(

            careers["recommended_roles"],

            start=1
        ):

            print(

                f"\n{index}. "

                f"{role['job_role']}"
            )

            print(

                "Domain:",

                role["career_domain"]
            )

            print(

                "Suitability:",

                role["suitability"]
            )

            print(

                "Reason:",

                role["suitability_reason"]
            )

            print("\nSupporting Competencies:")

            for skill in role[
                "supporting_competencies"
            ]:

                print("-", skill)

            print("\nPotential Skill Gaps:")

            for skill in role[
                "potential_skill_gaps"
            ]:

                print("-", skill)

            print("\nPreparation Priorities:")

            for topic in role[
                "preparation_priorities"
            ]:

                print("-", topic)

        save_json(

            careers,

            "career_recommendations.json"
        )

        # ----------------------------------
        # TEST 2: JOB MATCHING
        # ----------------------------------

        print(

            "\nAnalyzing target job role..."
        )

        job_match = analyze_job_match(

            analysis=analysis,

            target_role=(
                "Junior Machine Learning Engineer"
            ),

            job_description=(
                sample_job_description
            )
        )

        scoring = calculate_job_score(
            job_match
        )

        job_match.update(scoring)

        print("\n" + "=" * 60)

        print("JOB MATCH ANALYSIS")

        print("=" * 60)

        print(

            "\nTarget Role:",

            job_match["target_role"]
        )

        print(

            "Compatibility Score:",

            job_match["match_score"],

            "%"
        )

        print(

            "Total Requirements:",

            job_match["total_requirements"]
        )

        print("\nREQUIREMENT ANALYSIS")

        for index, item in enumerate(

            job_match["requirements"],

            start=1
        ):

            print(

                f"\n{index}. "

                f"{item['requirement']}"
            )

            print(

                "Importance:",

                item["importance"]
            )

            print(

                "Match Status:",

                item["match_status"]
            )

            print(

                "Resume Evidence:",

                item["resume_evidence"]

                or "Not available"
            )

            print(

                "Explanation:",

                item["explanation"]
            )

            print(

                "Preparation Action:",

                item["preparation_action"]
            )

        print("\nMATCHING SUMMARY")

        for status, count in job_match[
            "status_counts"
        ].items():

            print(f"{status}: {count}")

        print("\nPOTENTIAL SKILL GAPS")

        for skill in job_match[
            "potential_skill_gaps"
        ]:

            print("-", skill)

        print("\nESSENTIAL GAPS")

        for skill in job_match[
            "essential_gaps"
        ]:

            print("-", skill)

        print("\nPERSONALIZED PREPARATION")

        for item in job_match[
            "preparation_priorities"
        ]:

            print(

                f"\n{item['topic']} "

                f"({item['priority']})"
            )

            print(

                "Reason:",

                item["reason"]
            )

            print("Learning Objectives:")

            for objective in item[
                "learning_objectives"
            ]:

                print("-", objective)

            print(

                "Assessment:",

                item["assessment_method"]
            )

        print("\nINTERVIEW FOCUS AREAS")

        for topic in job_match[
            "interview_focus_areas"
        ]:

            print("-", topic)

        print("\nANALYSIS LIMITATIONS")

        for item in job_match[
            "limitations"
        ]:

            print("-", item)

        save_json(

            job_match,

            "job_match_analysis.json"
        )

        print("\n" + "=" * 60)

        print("CAREER ADVISOR TEST SUCCESSFUL")

        print("=" * 60)

    except Exception as error:

        print("\nCAREER ADVISOR TEST FAILED")

        print(type(error).__name__)

        print(error)

        raise
