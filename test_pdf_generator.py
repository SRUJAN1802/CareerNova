from pathlib import Path
from io import BytesIO

from pypdf import PdfReader

from utils.pdf_generator import (
    build_resume_pdf,
    build_report_pdf
)


resume_text = """
Sample Student

EDUCATION

Bachelor of Technology in Computer Science

TECHNICAL SKILLS

Python, SQL, Machine Learning

PROJECTS

Recommendation System
- Developed a recommendation system using Python.
- Built an interactive interface using Streamlit.
"""


print("Testing resume PDF generation...")


resume_pdf = build_resume_pdf(
    resume_text
)


output_directory = Path("outputs")

output_directory.mkdir(
    exist_ok=True
)


resume_path = (
    output_directory
    / "test_resume.pdf"
)

resume_path.write_bytes(
    resume_pdf
)


reader = PdfReader(
    BytesIO(resume_pdf)
)

extracted_text = "\n".join(

    page.extract_text() or ""

    for page in reader.pages
)


assert "Sample Student" in extracted_text

assert "Python" in extracted_text

assert "Recommendation System" in extracted_text


print(
    "Resume PDF generated successfully."
)

print(
    "Selectable text extraction verified."
)

print(
    f"Pages: {len(reader.pages)}"
)

print(
    f"Saved to: {resume_path}"
)


print("\nTesting report PDF generation...")


report_pdf = build_report_pdf(

    title="PrepNPlace Test Report",

    subtitle="Target Role: Python Developer",

    sections=[

        (
            "Resume Analysis",

            {
                "resume_quality_score": 85,

                "competencies": [
                    "Python",
                    "SQL"
                ]
            }
        ),

        (
            "Learning Priorities",

            [
                "Data Structures",

                "Database Management Systems",

                "API Development"
            ]
        ),

        (
            "Preparation Progress",

            {
                "completed_tasks": 5,

                "total_tasks": 10,

                "completion_percentage": 50
            }
        )
    ]
)


report_path = (

    output_directory

    / "test_placement_report.pdf"
)

report_path.write_bytes(
    report_pdf
)


report_reader = PdfReader(
    BytesIO(report_pdf)
)


report_text = "\n".join(

    page.extract_text() or ""

    for page in report_reader.pages
)


assert "Resume Analysis" in report_text

assert "Learning Priorities" in report_text

assert "Preparation Progress" in report_text


print(
    "Placement report PDF generated successfully."
)

print(
    f"Pages: {len(report_reader.pages)}"
)

print(
    f"Saved to: {report_path}"
)

print("\nALL PDF GENERATION TESTS PASSED.")