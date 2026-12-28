
import json

from pathlib import Path

from agents.resume_agent import analyze_resume

from utils.resume_scoring import calculate_resume_score


# ==========================================
# SAMPLE RESUME
# ==========================================

sample_resume = """
Alex Morgan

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
"""


# ==========================================
# EXECUTE ANALYSIS
# ==========================================

if __name__ == "__main__":

    try:

        print("\nStarting Dynamic Resume Analysis...")

        analysis = analyze_resume(sample_resume)

        scoring = calculate_resume_score(analysis)

        analysis.update(scoring)

        print("\n" + "=" * 60)

        print("RESUME ANALYSIS SUCCESSFUL")

        print("=" * 60)

        print("\nPROFILE SUMMARY")

        print(analysis["profile_summary"])

        print("\nDETECTED SECTIONS")

        for index, section in enumerate(

            analysis["detected_sections"],

            start=1
        ):

            print(
                f"\n{index}. "
                f"{section['section_name']}"
            )

            print(
                "Heading type:",
                section["heading_type"]
            )

            print(
                "Content:",
                section["content"]
            )

            print("Extracted information:")

            for item in section[
                "extracted_information"
            ]:

                print(
                    f"  - {item['label']}: "
                    f"{item['value']}"
                )

        print("\nEXTRACTED COMPETENCIES")

        for competency in analysis["competencies"]:

            print(
                f"- {competency['name']} "
                f"({competency['category']})"
            )

            print(
                f"  Source: "
                f"{competency['source_section']}"
            )

            print(
                f"  Evidence: "
                f"{competency['evidence']}"
            )

        print("\nSTRENGTHS")

        for item in analysis["strengths"]:

            print("-", item["finding"])

        print("\nWEAKNESSES")

        for item in analysis["weaknesses"]:

            print("-", item["finding"])

        print("\nRECOMMENDATIONS")

        for item in analysis[
            "improvement_recommendations"
        ]:

            print("-", item)

        print("\nANALYSIS LIMITATIONS")

        for item in analysis[
            "analysis_limitations"
        ]:

            print("-", item)

        print("\nANALYSIS STATISTICS")

        print(
            "Detected sections:",
            analysis["total_sections"]
        )

        print(
            "Extracted competencies:",
            analysis["total_competencies"]
        )

        print(
            "Section coverage:",
            analysis["section_coverage"],
            "%"
        )

        print(
            "Resume documentation score:",
            analysis["resume_score"],
            "/ 100"
        )

        print("\nSCORE BREAKDOWN")

        for name, item in analysis[
            "score_breakdown"
        ].items():

            print(
                f"{name}: "
                f"{item['score']} / "
                f"{item['maximum']}"
            )

        # Save complete structured output
        output_dir = Path("outputs")

        output_dir.mkdir(exist_ok=True)

        output_path = (
            output_dir / "resume_analysis.json"
        )

        with open(
            output_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                analysis,
                file,
                indent=4,
                ensure_ascii=False
            )

        print(
            "\nAnalysis saved to:",
            output_path
        )

    except Exception as error:

        print("\nRESUME ANALYSIS FAILED")

        print(type(error).__name__)

        print(error)
