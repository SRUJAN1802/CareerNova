
import json

from pathlib import Path

from agents.github_analysis import analyze_github_projects


# ==========================================
# SAMPLE GITHUB REPOSITORIES
# ==========================================

github_data = {

    "username": "demo-student",

    "total_repositories": 3,

    "repositories": [

        {
            "repository_id": 101,

            "name": "recommendation-system",

            "description": "E-commerce product recommendation system",

            "repository_url": "https://example.com/recommendation-system",

            "languages": {
                "Python": 100
            },

            "topics": [
                "machine-learning",
                "recommendation-system",
                "streamlit"
            ],

            "readme": (
                "The project recommends similar products "
                "using cosine similarity. Pandas is used "
                "for data processing. The application "
                "provides a Streamlit interface."
            ),

            "is_fork": False
        },

        {
            "repository_id": 102,

            "name": "delivery-delay-prediction",

            "description": "Machine learning delivery delay prediction",

            "repository_url": "https://example.com/delivery-delay",

            "languages": {
                "Python": 100
            },

            "topics": [
                "machine-learning",
                "classification"
            ],

            "readme": (
                "The project predicts delivery delays "
                "using a Random Forest classifier. "
                "Scikit-learn is used for model training. "
                "Evaluation uses precision and recall."
            ),

            "is_fork": False
        },

        {
            "repository_id": 103,

            "name": "portfolio-website",

            "description": "Static portfolio website",

            "repository_url": "https://example.com/portfolio",

            "languages": {
                "HTML": 65,
                "CSS": 35
            },

            "topics": [
                "portfolio",
                "web-development"
            ],

            "readme": (
                "A static portfolio website "
                "built using HTML and CSS."
            ),

            "is_fork": False
        }
    ]
}


# ==========================================
# SAMPLE RESUME ANALYSIS
# ==========================================

resume_analysis = {

    "profile_summary": (
        "Artificial Intelligence graduate "
        "interested in machine learning."
    ),

    "detected_sections": [

        {
            "section_name": "Technical Skills",

            "content": (
                "Python, Pandas, NumPy, Scikit-learn"
            )
        },

        {
            "section_name": "Academic Projects",

            "content": (
                "E-commerce Recommendation System "
                "using Python, Pandas and cosine similarity."
            )
        }
    ],

    "competencies": [

        {"name": "Python"},

        {"name": "Pandas"},

        {"name": "NumPy"},

        {"name": "Scikit-learn"},

        {"name": "Cosine Similarity"}
    ]
}


# ==========================================
# SAMPLE JOB MATCH ANALYSIS
# ==========================================

job_match = {

    "target_role": "Junior Machine Learning Engineer",

    "requirements": [

        {"requirement": "Python programming"},

        {"requirement": "Machine learning models"},

        {"requirement": "Data preprocessing"},

        {"requirement": "Model evaluation"},

        {"requirement": "Application development"}
    ],

    "potential_skill_gaps": [

        "Model evaluation",

        "Classification projects"
    ]
}


# ==========================================
# EXECUTE GITHUB ANALYSIS TEST
# ==========================================

if __name__ == "__main__":

    try:

        print("=" * 60)

        print("PREPNPLACE - GITHUB PROJECT ANALYSIS")

        print("=" * 60)

        print("\nStarting AI project analysis...")

        result = analyze_github_projects(

            github_data=github_data,

            resume_analysis=resume_analysis,

            job_match=job_match
        )

        print("\nTarget Role:")

        print(result["target_role"])

        print("\nAnalysis Summary:")

        print(result["analysis_summary"])


        # ==================================
        # DISPLAY PROJECT RECOMMENDATIONS
        # ==================================

        for index, project in enumerate(
            result["projects"],
            start=1
        ):

            print("\n" + "-" * 60)

            print(f"PROJECT {index}")

            print("-" * 60)

            print(
                "Project Title:",
                project["project_title"]
            )

            print(
                "Repository:",
                project["repository_name"]
            )

            print(
                "Summary:",
                project["project_summary"]
            )

            print(
                "Technologies:",
                ", ".join(project["technologies"])
            )

            print(
                "Relevance:",
                project["relevance"]
            )

            print(
                "Relevance Reason:",
                project["relevance_reason"]
            )

            print(
                "Resume Status:",
                project["resume_status"]
            )

            print(
                "Recommendation:",
                project["recommendation"]
            )

            print("\nDetected Features:")

            for feature in project["detected_features"]:

                print("-", feature)

            print("\nRelated Job Requirements:")

            for requirement in project[
                "related_job_requirements"
            ]:

                print("-", requirement)

            print("\nSuggested Resume Description:")

            print(
                project["suggested_resume_description"]
            )

            print("\nContribution Questions:")

            for question in project[
                "contribution_questions"
            ]:

                print("-", question)

            print("\nSupporting Evidence:")

            for evidence in project[
                "supporting_evidence"
            ]:

                print(
                    f"- {evidence['source']}: "
                    f"{evidence['evidence']}"
                )


        # ==================================
        # ANALYSIS STATISTICS
        # ==================================

        print("\n" + "=" * 60)

        print("ANALYSIS STATISTICS")

        print("=" * 60)

        print(
            "Total Repositories:",
            github_data["total_repositories"]
        )

        print(
            "Total Analyzed:",
            result["total_analyzed"]
        )

        print(
            "Recommended Projects:",
            result["recommended_projects"]
        )

        print(
            "Unanalyzed Repository IDs:",
            result["unanalyzed_repository_ids"]
        )

        print("\nLimitations:")

        for limitation in result["limitations"]:

            print("-", limitation)


        # ==================================
        # SAVE JSON OUTPUT
        # ==================================

        output_dir = Path("outputs")

        output_dir.mkdir(exist_ok=True)

        output_path = (
            output_dir / "github_project_analysis.json"
        )

        output_path.write_text(

            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            ),

            encoding="utf-8"
        )

        print("\nOutput saved to:", output_path)

        if result["unanalyzed_repository_ids"]:

            raise RuntimeError(
                "Some repositories were not analyzed."
            )

        if result["rejected_projects"]:

            raise RuntimeError(
                "Invalid or duplicate project results detected."
            )

        if result["total_analyzed"] != github_data["total_repositories"]:

            raise RuntimeError(
                "Repository analysis count mismatch."
            )

        print("\n" + "=" * 60)

        print("GITHUB ANALYSIS TEST COMPLETED SUCCESSFULLY")

        print("=" * 60)


    except Exception as error:

        print("\nTEST FAILED")

        print("Error Type:", type(error).__name__)

        print("Error Message:", str(error))

        raise
