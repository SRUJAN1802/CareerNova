import os
import json
import hashlib

os.environ["CREWAI_TRACING_ENABLED"] = "false"
os.environ["OTEL_SDK_DISABLED"] = "true"

import streamlit as st

from database import (
    init_db,
    save_resume,
    get_latest_resume,
    save_resume_analysis,
    get_resume_analysis,
    delete_resume
)

from career_database import (
    init_career_db,
    get_latest_job_match,
    get_career_recommendations
)

from optimizer_database import (
    init_optimizer_db,
    get_latest_optimized_resume
)

from github_database import (
    init_github_db,
    get_github_context,
    get_latest_github_analysis,
    get_latest_github_enhanced_resume
)

from interview_database import (
    init_interview_db,
    get_interview_context,
    get_interview_statistics,
    get_interview_history,
    get_interview_session_summary,
    get_latest_evaluations,
    get_previous_interview_performance
)

from resource_database import (
    init_resource_db,
    get_latest_resource_plan,
    get_resource_history,
    delete_resource_plan,
    get_resource_source_hash
)

from roadmap_database import (
    init_roadmap_db,
    get_latest_roadmap,
    get_roadmap_history,
    delete_roadmap
)

from progress_database import (
    init_progress_db,
    get_progress_summary,
    delete_resume_progress
)

from modules.career_module import render_career_module
from modules.optimizer_module import render_optimizer_module
from modules.github_module import render_github_module

from modules.interview_module import (
    render_interview_module,
    load_approved_projects
)

from modules.resource_module import render_resource_module

from modules.roadmap_module import (
    render_roadmap_module,
    format_minutes
)

from modules.progress_module import (
    render_progress_module,
    display_progress_overview
)

from modules.report_module import render_pdf_reports

from agents.roadmap_agent import prepare_roadmap_context

from utils.resume_parser import (
    extract_resume_text,
    get_resume_statistics
)

from utils.resume_scoring import calculate_resume_score


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="PrepNPlace",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# DATABASE INITIALIZATION
# ============================================================

init_db()
init_career_db()
init_optimizer_db()
init_github_db()
init_interview_db()
init_resource_db()
init_roadmap_db()
init_progress_db()


# ============================================================
# APPLICATION STYLING
# ============================================================

st.markdown(
    """
    <style>

    .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
    }

    [data-testid="stMetric"] {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 12px;
        padding: 16px;
    }

    .stProgress > div > div > div > div {
        background-color: #2563EB;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# LOAD ACTIVE RESUME AND SAVED ANALYSES
# ============================================================

latest_resume = get_latest_resume()

analysis = (
    get_resume_analysis(latest_resume["id"])
    if latest_resume
    else None
)

job_match = (
    get_latest_job_match(
        latest_resume["id"],
        analysis
    )
    if latest_resume and analysis
    else None
)

careers = (
    get_career_recommendations(
        latest_resume["id"],
        analysis
    )
    if latest_resume and analysis
    else None
)

target_role = (
    job_match["target_role"]
    if job_match
    else "General Placement Preparation"
)

optimized_resume = (
    get_latest_optimized_resume(latest_resume["id"])
    if latest_resume
    else None
)


# ============================================================
# LOAD GITHUB ANALYSIS
# ============================================================

github_context = (
    get_github_context(
        latest_resume,
        analysis,
        job_match
    )
    if latest_resume and analysis
    else None
)

github_analysis = (
    get_latest_github_analysis(
        latest_resume["id"],
        github_context
    )
    if latest_resume and github_context
    else None
)

github_enhanced_resume = (
    get_latest_github_enhanced_resume(
        latest_resume["id"]
    )
    if latest_resume
    else None
)


# ============================================================
# LOAD INTERVIEW CONTEXT
# ============================================================

interview_projects = (
    load_approved_projects(
        latest_resume,
        analysis,
        job_match
    )
    if latest_resume and analysis
    else []
)

interview_context = (
    get_interview_context(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match,
        approved_projects=interview_projects
    )
    if latest_resume and analysis
    else None
)

interview_statistics = (
    get_interview_statistics(
        resume_id=latest_resume["id"],
        context_hash=interview_context
    )
    if latest_resume and interview_context
    else None
)

previous_interview_performance = (
    get_previous_interview_performance(
        resume_id=latest_resume["id"],
        context_hash=interview_context,
        target_role=target_role
    )
    if latest_resume and interview_context
    else None
)


# ============================================================
# LOAD PERSONALIZED STUDY RESOURCES
# ============================================================

resource_record = (
    get_latest_resource_plan(
        resume_id=latest_resume["id"],
        context_hash=interview_context
    )
    if latest_resume and interview_context
    else None
)

resource_plan = (
    resource_record["plan"]
    if resource_record
    else None
)


# ============================================================
# LOAD PERSONALIZED ROADMAP
# ============================================================

roadmap_record = (
    get_latest_roadmap(
        resume_id=latest_resume["id"],
        context_hash=interview_context
    )
    if latest_resume and interview_context
    else None
)

roadmap = (
    roadmap_record["roadmap"]
    if roadmap_record
    else None
)


# ============================================================
# CHECK ROADMAP VALIDITY
# ============================================================

roadmap_is_outdated = False

if roadmap_record:

    if not resource_record:

        roadmap_is_outdated = True

    else:

        current_roadmap_context = prepare_roadmap_context(
            resume_analysis=analysis,
            job_match=job_match,
            approved_projects=interview_projects,
            interview_performance=(
                previous_interview_performance or {}
            ),
            resource_plan=resource_plan
        )

        current_roadmap_hash = get_resource_source_hash(
            current_roadmap_context
        )

        current_profile_context = {
            key: value
            for key, value in current_roadmap_context.items()
            if key != "study_topics"
        }

        current_profile_hash = get_resource_source_hash(
            current_profile_context
        )

        roadmap_is_outdated = (
            roadmap_record["source_hash"] != current_roadmap_hash
            or
            resource_record["source_hash"] != current_profile_hash
        )


# ============================================================
# LOAD PREPARATION PROGRESS
# ============================================================

progress_summary = (
    get_progress_summary(
        resume_id=latest_resume["id"],
        context_hash=interview_context,
        roadmap=roadmap
    )
    if latest_resume and interview_context and roadmap
    else None
)

overall_progress = (
    progress_summary["completion_percentage"]
    if progress_summary
    else 0.0
)


# ============================================================
# COMMON HELPER FUNCTIONS
# ============================================================

def require_analysis():

    if not latest_resume:
        st.warning("Upload and save a resume first.")
        return False

    if not analysis:
        st.warning("Complete resume analysis first.")
        return False

    return True


def require_job_match():

    if not require_analysis():
        return False

    if not job_match:
        st.warning("Complete job matching first.")
        return False

    return True


def download_json(label, data, filename, key):

    st.download_button(
        label=label,
        data=json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
            default=str
        ),
        file_name=filename,
        mime="application/json",
        key=key,
        use_container_width=True
    )


def download_text(label, content, filename, key):

    st.download_button(
        label=label,
        data=content,
        file_name=filename,
        mime="text/plain",
        key=key,
        use_container_width=True
    )


def display_list(title, items):

    if not items:
        return

    st.markdown(f"**{title}**")

    for item in items:
        st.write("- " + str(item))


def display_metrics(metrics):

    columns = st.columns(len(metrics))

    for column, (label, value) in zip(columns, metrics):
        column.metric(label, value)


def show_percentage_progress(value):

    if value is not None:
        st.progress(
            max(0.0, min(1.0, float(value) / 100))
        )


def get_sorted_priorities():

    if not job_match:
        return []

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    return sorted(
        job_match.get("preparation_priorities", []),
        key=lambda item: priority_order.get(
            item.get("priority"),
            3
        )
    )


def get_approved_changes():

    if not optimized_resume:
        return []

    decisions = json.loads(
        optimized_resume["decisions_json"]
    )

    return [
        item
        for item in decisions
        if item["decision"] in [
            "Approve",
            "Edit and Approve"
        ]
    ]


def get_approved_github_projects():

    if not github_enhanced_resume:
        return []

    return json.loads(
        github_enhanced_resume["approved_projects_json"]
    )


def format_score(score):

    if score is None:
        return "Not evaluated"

    return f"{score:.1f}%"


# ============================================================
# RESUME ANALYSIS DISPLAY
# ============================================================

def display_analysis(result):

    st.subheader("Resume Analysis Overview")

    display_metrics([
        (
            "Resume Quality",
            f"{result['resume_score']:.0f}/100"
        ),
        (
            "Detected Sections",
            result["total_sections"]
        ),
        (
            "Competencies",
            result["total_competencies"]
        ),
        (
            "Extraction Coverage",
            f"{result['section_coverage']:.1f}%"
        )
    ])

    st.caption(
        "Custom AI-assisted documentation score. "
        "Not an employer ATS score or verified measure "
        "of placement readiness."
    )

    st.divider()

    st.subheader("Profile Summary")

    st.write(result["profile_summary"])

    st.divider()

    st.subheader("Dynamically Detected Sections")

    for index, section in enumerate(
        result["detected_sections"],
        start=1
    ):

        with st.expander(
            f"{index}. {section['section_name']}"
        ):

            st.caption(
                f"Heading: {section['heading_type']} | "
                f"Lines: {section['start_line']}–"
                f"{section['end_line']}"
            )

            st.markdown("**Original Content**")

            st.text(section["content"])

            st.markdown("**Extracted Information**")

            for item in section["extracted_information"]:

                st.write(
                    f"**{item['label']}:** {item['value']}"
                )

                st.caption(
                    "Evidence: " + item.get("evidence", "")
                )

    st.divider()

    st.subheader("Extracted Competencies")

    competencies = result["competencies"]

    evidence_types = sorted({
        item.get("evidence_type", "Unclassified")
        for item in competencies
    })

    if evidence_types:

        selected_types = st.multiselect(
            "Filter by Evidence Type",
            options=evidence_types,
            default=evidence_types,
            key=f"competency_filter_{latest_resume['id']}"
        )

        filtered = [
            item
            for item in competencies
            if item.get(
                "evidence_type",
                "Unclassified"
            ) in selected_types
        ]

        if filtered:

            st.dataframe(
                [
                    {
                        "Competency": item["name"],
                        "Category": item["category"],
                        "Evidence Type": item.get(
                            "evidence_type",
                            "Unclassified"
                        ),
                        "Source": item["source_section"],
                        "Evidence": item["evidence"]
                    }
                    for item in filtered
                ],
                use_container_width=True,
                hide_index=True
            )

        else:
            st.info("No matching competencies.")

    else:
        st.info("No verified competencies found.")

    st.caption(
        "Resume evidence does not establish actual proficiency."
    )

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("Strengths")

        if not result["strengths"]:
            st.info("No validated strengths returned.")

        for item in result["strengths"]:

            with st.container(border=True):

                st.success(item["finding"])

                st.caption(
                    "Evidence: " + item.get("evidence", "")
                )

                st.write(item["recommendation"])

    with col2:

        st.subheader("Areas for Improvement")

        if not result["weaknesses"]:
            st.info(
                "No validated weaknesses returned. "
                "Review the recommendations below."
            )

        for item in result["weaknesses"]:

            with st.container(border=True):

                st.warning(item["finding"])

                if item.get("evidence"):

                    st.caption(
                        "Evidence: " + item["evidence"]
                    )

                st.write(item["recommendation"])

    st.divider()

    st.subheader("Resume Quality Breakdown")

    for criterion, item in result["score_breakdown"].items():

        st.write(
            f"**{criterion}** — "
            f"{item['score']}/{item['maximum']}"
        )

        maximum = item["maximum"]

        if maximum > 0:

            progress = item["score"] / maximum

            st.progress(
                max(0.0, min(1.0, progress))
            )

        st.caption(item.get("justification", ""))

    st.divider()

    st.subheader("Recommended Improvements")

    for index, recommendation in enumerate(
        result["improvement_recommendations"],
        start=1
    ):

        st.write(f"{index}. {recommendation}")

    with st.expander("Analysis Limitations"):

        for item in result["analysis_limitations"]:
            st.write("- " + item)

        st.caption(
            "AI interpretations require user review."
        )

    if result.get("unclassified_content"):

        with st.expander("Unclassified Content"):

            st.dataframe(
                result["unclassified_content"],
                hide_index=True
            )

    download_json(
        "Download Complete Analysis JSON",
        result,
        "resume_analysis.json",
        "resume_analysis_download"
    )


# ============================================================
# OPTIMIZED RESUME SUMMARY
# ============================================================

def display_optimized_resume_summary(
    key_prefix,
    show_preview=False
):

    if not optimized_resume:

        st.info(
            "Visit Resume Optimizer to generate and approve "
            "personalized improvements."
        )

        return

    with st.container(border=True):

        st.success("Optimized resume available.")

        st.markdown(
            "**Optimization Target:** "
            + optimized_resume["target_role"]
        )

        st.caption(
            "Generated at: "
            + str(optimized_resume["created_at"])
        )

        approved_changes = get_approved_changes()

        display_metrics([
            (
                "Approved Changes",
                len(approved_changes)
            ),
            (
                "Original Words",
                len(latest_resume["resume_text"].split())
            ),
            (
                "Optimized Words",
                len(optimized_resume["optimized_text"].split())
            )
        ])

        if show_preview:

            with st.expander("Preview Optimized Resume"):

                st.text(
                    optimized_resume["optimized_text"]
                )

        download_text(
            "Download Optimized Resume TXT",
            optimized_resume["optimized_text"],
            "optimized_resume.txt",
            f"{key_prefix}_optimized_download"
        )

        if show_preview:

            decisions = json.loads(
                optimized_resume["decisions_json"]
            )

            download_json(
                "Download Optimization Approval History",
                decisions,
                "optimization_decisions.json",
                f"{key_prefix}_optimizer_decisions"
            )

        st.caption(
            "The original resume remains unchanged. "
            "The optimized version has not been "
            "automatically rescored."
        )

        if (
            job_match
            and optimized_resume["target_role"]
            != job_match["target_role"]
        ):

            st.warning(
                "This optimized resume was generated "
                "for a different target role."
            )


# ============================================================
# GITHUB ANALYSIS SUMMARY
# ============================================================

def display_github_analysis_summary(
    key_prefix,
    show_report=False
):

    if not github_analysis:

        st.info(
            "Visit GitHub Projects to analyze repositories "
            "against your resume and target role."
        )

        return

    github_result = github_analysis["analysis"]

    with st.container(border=True):

        st.markdown(
            "**Target Role:** "
            + github_analysis["target_role"]
        )

        st.caption(
            "Analyzed at: "
            + str(github_analysis["created_at"])
        )

        high_relevance = sum(
            project["relevance"] == "High"
            for project in github_result["projects"]
        )

        display_metrics([
            (
                "Analyzed Projects",
                github_result["total_analyzed"]
            ),
            (
                "Recommended Projects",
                github_result["recommended_projects"]
            ),
            (
                "High Relevance",
                high_relevance
            )
        ])

        st.write(github_result["analysis_summary"])

        recommended_projects = [

            project

            for project in github_result["projects"]

            if project["recommendation"] in [
                "Consider Adding",
                "Consider Improving"
            ]
        ]

        if recommended_projects:

            st.dataframe(
                [
                    {
                        "Project": project["project_title"],
                        "Relevance": project["relevance"],
                        "Recommendation": project["recommendation"]
                    }
                    for project in recommended_projects
                ],
                hide_index=True,
                use_container_width=True
            )

        if show_report:

            with st.expander(
                "Preview Project Recommendations"
            ):

                for project in github_result["projects"]:

                    st.markdown(
                        "**" + project["project_title"] + "**"
                    )

                    st.write(
                        f"Relevance: {project['relevance']}"
                    )

                    st.write(
                        f"Recommendation: "
                        f"{project['recommendation']}"
                    )

                    st.write(project["relevance_reason"])

                    st.divider()

            download_json(
                "Download GitHub Project Analysis",
                github_result,
                "github_project_analysis.json",
                f"{key_prefix}_github_analysis"
            )

        st.caption(
            "Repository evidence does not independently "
            "verify personal contribution."
        )


# ============================================================
# GITHUB ENHANCED RESUME SUMMARY
# ============================================================

def display_github_resume_summary(
    key_prefix,
    show_preview=False
):

    if not github_enhanced_resume:

        st.info(
            "Import GitHub projects and approve relevant "
            "project descriptions to enhance your resume."
        )

        return

    approved_projects = get_approved_github_projects()

    with st.container(border=True):

        st.success("GitHub enhanced resume available.")

        st.markdown(
            "**Target Role:** "
            + github_enhanced_resume["target_role"]
        )

        st.caption(
            "Generated at: "
            + str(github_enhanced_resume["created_at"])
        )

        display_metrics([
            (
                "Approved Projects",
                len(approved_projects)
            ),
            (
                "Original Words",
                len(latest_resume["resume_text"].split())
            ),
            (
                "Enhanced Words",
                len(
                    github_enhanced_resume[
                        "enhanced_text"
                    ].split()
                )
            )
        ])

        st.markdown("**Included Projects**")

        for project in approved_projects:

            st.write("- " + project["project_title"])

        if show_preview:

            with st.expander("Preview Approved Projects"):

                for project in approved_projects:

                    st.markdown(
                        "**" + project["project_title"] + "**"
                    )

                    st.write(
                        project["approved_description"]
                    )

                    st.caption(
                        "Confirmed contribution: "
                        + project["confirmed_contribution"]
                    )

                    st.divider()

            with st.expander(
                "Preview GitHub Enhanced Resume"
            ):

                st.text(
                    github_enhanced_resume["enhanced_text"]
                )

        download_text(
            "Download GitHub Enhanced Resume TXT",
            github_enhanced_resume["enhanced_text"],
            "github_enhanced_resume.txt",
            f"{key_prefix}_github_resume"
        )

        if show_preview:

            download_json(
                "Download Approved GitHub Projects",
                approved_projects,
                "approved_github_projects.json",
                f"{key_prefix}_approved_projects"
            )

        st.caption(
            "The original resume remains unchanged. "
            "This version has not been automatically rescored. "
            "Personal contributions are user-confirmed, "
            "not independently verified."
        )

        if (
            job_match
            and github_enhanced_resume["target_role"]
            != job_match["target_role"]
        ):

            st.warning(
                "This enhanced resume was generated "
                "for a different target role."
            )


# ============================================================
# INTERVIEW DASHBOARD
# ============================================================

def display_interview_dashboard():

    st.subheader("Interview Preparation Performance")

    if not interview_statistics:

        st.info(
            "Complete resume analysis to begin "
            "personalized interview preparation."
        )

        return

    statistics = interview_statistics

    display_metrics([
        (
            "Interview Sessions",
            statistics["total_sessions"]
        ),
        (
            "Completed Interviews",
            statistics["completed_sessions"]
        ),
        (
            "Independent Evaluations",
            statistics["total_evaluated_answers"]
        ),
        (
            "Average Practice Score",
            format_score(statistics["average_score"])
        )
    ])

    st.caption(
        "Statistics use the current resume, target job "
        "and approved project context. Assisted attempts "
        "are excluded from independent performance estimates."
    )

    if statistics["total_sessions"] == 0:

        st.info(
            "Visit Interview Preparation to generate "
            "your first interview."
        )

        return

    topic_performance = statistics.get(
        "topic_performance",
        []
    )

    if topic_performance:

        st.subheader("Topic-wise Interview Performance")

        st.dataframe(
            [
                {
                    "Topic": item["topic"],
                    "Average Score": round(
                        item["average_score"],
                        2
                    ),
                    "Questions Evaluated": item[
                        "questions_attempted"
                    ],
                    "Preparation Priority": item[
                        "preparation_priority"
                    ]
                }
                for item in topic_performance
            ],
            hide_index=True,
            use_container_width=True
        )

        st.bar_chart(
            {
                "Topic": [
                    item["topic"]
                    for item in topic_performance
                ],
                "Score": [
                    item["average_score"]
                    for item in topic_performance
                ]
            },
            x="Topic",
            y="Score"
        )

    high_priority_topics = statistics.get(
        "high_priority_topics",
        []
    )

    if high_priority_topics:

        st.subheader(
            "Assessment-Based Preparation Priorities"
        )

        for topic in high_priority_topics:
            st.warning(topic)

    elif topic_performance:

        st.info(
            "No high-priority topics were identified "
            "from the available independent assessments."
        )

    else:

        st.info(
            "Complete independent interview questions "
            "to establish preparation priorities."
        )

    st.caption(
        "AI-assisted practice scores are estimates, "
        "not verified competency measurements "
        "or predictions of placement success."
    )


# ============================================================
# STUDY RESOURCE DASHBOARD
# ============================================================

def display_resource_dashboard():

    st.subheader("Personalized Study Resources")

    if not resource_plan:

        st.info(
            "Visit Study Resources to generate "
            "your personalized learning plan."
        )

        return

    topics = resource_plan.get("topics", [])

    high_priority_topics = [
        topic
        for topic in topics
        if topic.get("priority") == "High"
    ]

    medium_priority_topics = [
        topic
        for topic in topics
        if topic.get("priority") == "Medium"
    ]

    st.markdown(
        "**Target Role:** "
        + resource_plan.get(
            "target_role",
            "General Placement Preparation"
        )
    )

    st.write(
        resource_plan.get("preparation_summary", "")
    )

    display_metrics([
        (
            "Learning Topics",
            len(topics)
        ),
        (
            "High Priority",
            len(high_priority_topics)
        ),
        (
            "Medium Priority",
            len(medium_priority_topics)
        ),
        (
            "Estimated Study Hours",
            resource_plan.get("total_estimated_hours", 0)
        )
    ])

    if topics:

        st.dataframe(
            [
                {
                    "Learning Topic": topic["topic"],
                    "Subject": topic["subject"],
                    "Priority": topic["priority"],
                    "Current Level": topic["current_level"],
                    "Study Hours": topic["estimated_hours"]
                }
                for topic in topics
            ],
            hide_index=True,
            use_container_width=True
        )

    if high_priority_topics:

        st.markdown(
            "**Recommended Immediate Preparation**"
        )

        for topic in high_priority_topics:

            with st.container(border=True):

                st.markdown(f"**{topic['topic']}**")

                st.write(topic["reason"])

                st.caption(
                    f"Estimated Study Time: "
                    f"{topic['estimated_hours']} hours"
                )

    retrieved_count = sum(
        len(topic.get("resources", []))
        for topic in topics
    )

    if retrieved_count:

        st.success(
            f"{retrieved_count} public learning "
            "references retrieved."
        )

    else:

        st.info(
            "Open Study Resources to retrieve "
            "online learning materials."
        )

    st.caption(
        "Regenerate study resources after new assessments "
        "to incorporate updated learning priorities."
    )


# ============================================================
# ROADMAP DASHBOARD
# ============================================================

def display_roadmap_dashboard():

    st.subheader(
        "Personalized Preparation Roadmap"
    )

    if not roadmap:

        st.info(
            "Visit Preparation Roadmap to generate "
            "your personalized daily study schedule."
        )

        return

    if roadmap_is_outdated:

        st.warning(
            "This saved roadmap may no longer reflect "
            "your current learning requirements. Update "
            "study resources and regenerate when necessary."
        )

    st.markdown(
        f"**Target Role:** {roadmap['target_role']}"
    )

    st.write(
        roadmap["preparation_strategy"]
    )

    display_metrics([
        (
            "Preparation Days",
            roadmap["duration_days"]
        ),
        (
            "Scheduled Study Time",
            format_minutes(roadmap["planned_minutes"])
        ),
        (
            "Total Learning Tasks",
            roadmap["total_tasks"]
        ),
        (
            "Learning Coverage",
            f"{roadmap['coverage_percentage']:.1f}%"
        )
    ])

    show_percentage_progress(
        roadmap["coverage_percentage"]
    )

    st.caption(
        "Learning coverage represents the portion of "
        "estimated learning requirements scheduled. "
        "It does not represent completed learning."
    )

    display_metrics([
        (
            "Available Time",
            format_minutes(roadmap["available_minutes"])
        ),
        (
            "Unallocated Time",
            format_minutes(roadmap["remaining_minutes"])
        ),
        (
            "Deferred Learning",
            format_minutes(roadmap["deferred_minutes"])
        )
    ])

    if roadmap["deferred_minutes"] > 0:

        st.warning(
            "Some learning requirements cannot fit within "
            "the current preparation time. Higher-priority "
            "topics have been scheduled first."
        )

    elif not roadmap_is_outdated:

        st.success(
            "All estimated learning requirements "
            "have been accommodated."
        )

    days = roadmap.get("days", [])

    if days:

        st.subheader("Daily Preparation Schedule")

        st.bar_chart(
            {
                "Day": [
                    day["day"]
                    for day in days
                ],
                "Study Hours": [
                    day["planned_hours"]
                    for day in days
                ]
            },
            x="Day",
            y="Study Hours"
        )

    allocations = roadmap.get(
        "topic_allocations",
        []
    )

    if allocations:

        st.subheader(
            "Topic-wise Time Allocation"
        )

        st.dataframe(
            [
                {
                    "Topic": topic["topic"],
                    "Priority": topic["priority"],
                    "Scheduled Hours": round(
                        topic["study_minutes"] / 60,
                        2
                    ),
                    "Revision Hours": round(
                        topic["review_minutes"] / 60,
                        2
                    ),
                    "Status": topic["coverage_status"]
                }
                for topic in allocations
            ],
            hide_index=True,
            use_container_width=True
        )


# ============================================================
# PREPARATION PROGRESS DASHBOARD
# ============================================================

def display_preparation_progress_dashboard():

    if roadmap_is_outdated:

        st.warning(
            "Progress below belongs to the saved roadmap. "
            "The roadmap may need updating because your "
            "learning priorities have changed."
        )

    display_progress_overview(progress_summary)

    if not progress_summary:
        return

    active_days = [
        day
        for day in progress_summary.get(
            "daily_progress",
            []
        )
        if not day["is_buffer_day"]
    ]

    if active_days:

        st.subheader("Daily Learning Progress")

        st.bar_chart(
            {
                "Day": [
                    day["day"]
                    for day in active_days
                ],
                "Completion (%)": [
                    day["completion_percentage"]
                    for day in active_days
                ]
            },
            x="Day",
            y="Completion (%)"
        )

    topics = progress_summary.get(
        "topic_progress",
        []
    )

    if topics:

        st.subheader(
            "Topic-wise Learning Completion"
        )

        st.dataframe(
            [
                {
                    "Topic": topic["topic"],
                    "Priority": topic["priority"],
                    "Completed Tasks": (
                        f"{topic['completed_tasks']}/"
                        f"{topic['total_tasks']}"
                    ),
                    "Completion (%)": topic[
                        "completion_percentage"
                    ],
                    "Study Time": format_minutes(
                        topic["actual_minutes"]
                    ),
                    "Status": topic["status"]
                }
                for topic in topics
            ],
            hide_index=True,
            use_container_width=True
        )

    pending_topics = [

        topic

        for topic in topics

        if topic["priority"] == "High"

        and topic["status"] in [
            "Not Started",
            "In Progress"
        ]
    ]

    if pending_topics:

        st.subheader(
            "Pending High-Priority Topics"
        )

        for topic in pending_topics:

            remaining_time = max(
                0,
                topic["planned_minutes"]
                - topic["completed_minutes"]
            )

            with st.container(border=True):

                st.warning(topic["topic"])

                st.caption(
                    "Remaining scheduled preparation: "
                    + format_minutes(remaining_time)
                )


# ============================================================
# INTERVIEW REPORTS
# ============================================================

def display_interview_reports():

    st.subheader("Interview Preparation Reports")

    if not latest_resume or not interview_context:

        st.info(
            "Complete resume analysis before "
            "generating interview reports."
        )

        return

    sessions = get_interview_history(
        resume_id=latest_resume["id"],
        context_hash=interview_context
    )

    if not sessions:

        st.info(
            "Generate an interview to create "
            "assessment reports."
        )

        return

    statistics = interview_statistics or {}

    display_metrics([
        (
            "Total Interviews",
            statistics.get("total_sessions", 0)
        ),
        (
            "Completed Interviews",
            statistics.get("completed_sessions", 0)
        ),
        (
            "Independent Average",
            format_score(statistics.get("average_score"))
        )
    ])

    session_map = {
        item["session_id"]: item
        for item in sessions
    }

    selected_id = st.selectbox(
        "Select Interview Report",
        options=list(session_map.keys()),
        format_func=lambda session_id: (
            f"{session_map[session_id]['category']} | "
            f"{session_map[session_id]['difficulty']} | "
            f"{session_map[session_id]['created_at']} | "
            f"{session_map[session_id]['status']}"
        ),
        key=f"report_interview_selector_{interview_context[:16]}"
    )

    session = session_map[selected_id]

    summary = get_interview_session_summary(
        selected_id
    )

    evaluations = get_latest_evaluations(
        selected_id
    )

    st.markdown(
        f"**Target Role:** {session['target_role']}"
    )

    st.caption(
        f"Status: {session['status']}"
    )

    display_metrics([
        (
            "Total Questions",
            session["total_questions"]
        ),
        (
            "Evaluated Questions",
            summary["attempted_questions"]
        ),
        (
            "Overall Session Score",
            format_score(
                summary["overall_session_score"]
            )
        )
    ])

    with st.expander(
        "Preview Assessment Results"
    ):

        evaluated_answers = [
            item
            for item in evaluations
            if item["status"] == "Evaluated"
        ]

        if not evaluated_answers:
            st.info("No answers have been evaluated.")

        for item in evaluated_answers:

            st.markdown(
                f"**Topic:** {item['topic']}"
            )

            st.write(
                f"Score: {item['answer_score']:.1f}/100"
            )

            st.write(
                item.get("feedback", "")
            )

            display_list(
                "Areas for Improvement",
                item.get("improvement_areas", [])
            )

            st.divider()

    report = {
        "session_id": selected_id,
        "target_role": session["target_role"],
        "category": session["category"],
        "difficulty": session["difficulty"],
        "status": session["status"],
        "summary": summary
    }

    if session["status"] == "Completed":

        report["question_set"] = session["question_set"]

        report["evaluations"] = evaluations

    download_json(
        "Download Interview Assessment Report",
        report,
        f"interview_report_{selected_id}.json",
        f"report_interview_{selected_id}"
    )

    download_json(
        "Download Historical Interview Performance",
        statistics,
        "interview_performance_history.json",
        "report_interview_history"
    )

    if previous_interview_performance:

        download_json(
            "Download Assessment-Based Preparation Priorities",
            previous_interview_performance,
            "assessment_preparation_priorities.json",
            "report_assessment_priorities"
        )


# ============================================================
# STUDY RESOURCE REPORTS
# ============================================================

def display_resource_reports():

    st.subheader(
        "Personalized Study Resource Report"
    )

    if not resource_plan:

        st.info(
            "Generate a personalized study plan "
            "before downloading learning resources."
        )

        return

    topics = resource_plan.get("topics", [])

    display_metrics([
        (
            "Learning Topics",
            len(topics)
        ),
        (
            "High Priority Topics",
            sum(
                topic["priority"] == "High"
                for topic in topics
            )
        ),
        (
            "Estimated Study Hours",
            resource_plan.get("total_estimated_hours", 0)
        )
    ])

    st.markdown(
        "**Target Role:** "
        + resource_plan.get(
            "target_role",
            "General Placement Preparation"
        )
    )

    with st.expander(
        "Preview Personalized Study Plan"
    ):

        st.write(
            resource_plan.get("preparation_summary", "")
        )

        for topic in topics:

            st.markdown(
                f"**{topic['topic']}**"
            )

            st.caption(
                f"Priority: {topic['priority']} | "
                f"Study Hours: {topic['estimated_hours']}"
            )

            st.write(topic["reason"])

            display_list(
                "Learning Objectives",
                topic.get("learning_objectives", [])
            )

            display_list(
                "Practice Tasks",
                topic.get("practice_tasks", [])
            )

            display_list(
                "Completion Criteria",
                topic.get("completion_criteria", [])
            )

            st.divider()

    download_json(
        "Download Personalized Study Resources",
        resource_plan,
        "personalized_study_resources.json",
        "report_personalized_resources"
    )


# ============================================================
# ROADMAP REPORTS
# ============================================================

def display_roadmap_reports():

    st.subheader(
        "Personalized Preparation Roadmap Report"
    )

    if not roadmap:

        st.info(
            "Generate a preparation roadmap "
            "before downloading the schedule."
        )

        return

    if roadmap_is_outdated:

        st.warning(
            "This report contains an older preparation "
            "roadmap that may require regeneration."
        )

    st.markdown(
        f"**Target Role:** {roadmap['target_role']}"
    )

    display_metrics([
        (
            "Preparation Days",
            roadmap["duration_days"]
        ),
        (
            "Daily Available Hours",
            roadmap["hours_per_day"]
        ),
        (
            "Total Tasks",
            roadmap["total_tasks"]
        ),
        (
            "Scheduled Time",
            format_minutes(roadmap["planned_minutes"])
        )
    ])

    st.write(
        roadmap["preparation_strategy"]
    )

    with st.expander(
        "Preview Preparation Roadmap"
    ):

        for day in roadmap.get("days", []):

            st.markdown(
                f"**Day {day['day']} — "
                f"{format_minutes(day['planned_minutes'])}**"
            )

            if not day["tasks"]:
                st.caption("Buffer Day")

            for task in day["tasks"]:

                st.write(
                    f"- {task['topic']}: "
                    f"{task['activity']} "
                    f"({task['duration_minutes']} min)"
                )

            st.divider()

    report = {
        "roadmap": roadmap,
        "outdated": roadmap_is_outdated
    }

    download_json(
        "Download Complete Preparation Roadmap",
        report,
        "preparation_roadmap.json",
        "report_preparation_roadmap"
    )


# ============================================================
# PROGRESS REPORTS
# ============================================================

def display_progress_reports():

    st.subheader(
        "Personalized Preparation Progress Report"
    )

    if not progress_summary:

        st.info(
            "Generate a roadmap and track your preparation "
            "activities to create a progress report."
        )

        return

    if roadmap_is_outdated:

        st.warning(
            "This progress report belongs to a "
            "roadmap that may require updating."
        )

    display_progress_overview(
        progress_summary
    )

    with st.expander(
        "Preview Topic-wise Preparation Progress"
    ):

        for topic in progress_summary.get(
            "topic_progress",
            []
        ):

            st.markdown(
                f"**{topic['topic']}**"
            )

            st.caption(
                f"Priority: {topic['priority']}"
            )

            st.write(
                f"Status: {topic['status']}"
            )

            completion = topic.get(
                "completion_percentage"
            )

            if completion is not None:

                show_percentage_progress(completion)

                st.write(
                    f"Completion: {completion:.1f}%"
                )

            st.write(
                "Recorded study time: "
                + format_minutes(
                    topic["actual_minutes"]
                )
            )

            st.divider()

    with st.expander(
        "Preview Daily Task Records"
    ):

        tasks = progress_summary.get(
            "task_details",
            []
        )

        if not tasks:
            st.info("No preparation tasks available.")

        for task in tasks:

            st.markdown(
                f"**Day {task['day']} — "
                f"{task['topic']}**"
            )

            st.write(task["activity"])

            st.caption(
                f"Status: {task['status']} | "
                f"Recorded Time: "
                f"{task['actual_minutes']} min"
            )

            if task.get("notes"):

                st.write(
                    "Notes: " + task["notes"]
                )

            st.divider()

    report = {
        "target_role": target_role,
        "roadmap_id": progress_summary["roadmap_id"],
        "roadmap_outdated": roadmap_is_outdated,
        "preparation_progress": progress_summary,
        "independent_interview_performance": (
            previous_interview_performance or {}
        )
    }

    download_json(
        "Download Complete Progress Report",
        report,
        "preparation_progress_report.json",
        "report_preparation_progress"
    )


# ============================================================
# CAREER RECOMMENDATIONS SUMMARY
# ============================================================

def display_career_summary():

    if not careers:
        return

    st.subheader("Recommended Career Paths")

    columns = st.columns(3)

    for index, role in enumerate(
        careers["recommended_roles"]
    ):

        with columns[index % 3]:

            with st.container(border=True):

                st.subheader(
                    role["job_role"]
                )

                st.caption(
                    role["career_domain"]
                )

                suitability = role["suitability"]

                if suitability == "Strong Alignment":

                    st.success(suitability)

                elif suitability == "Moderate Alignment":

                    st.info(suitability)

                else:

                    st.warning(suitability)

                st.write(
                    role["suitability_reason"]
                )


# ============================================================
# JOB MATCH SUMMARY
# ============================================================

def display_job_match_summary():

    if not job_match:
        return

    st.subheader("Latest Job Analysis")

    st.markdown(
        "**Target Role:** "
        + job_match["target_role"]
    )

    show_percentage_progress(
        job_match["match_score"]
    )

    display_metrics([
        (
            "Total Requirements",
            job_match["total_requirements"]
        ),
        (
            "Potential Gaps",
            job_match["total_potential_gaps"]
        ),
        (
            "Essential Gaps",
            job_match["total_essential_gaps"]
        )
    ])

    st.subheader(
        "High-Priority Preparation"
    )

    high_priority = [

        item

        for item in job_match.get(
            "preparation_priorities",
            []
        )

        if item["priority"] == "High"
    ]

    if not high_priority:

        st.info(
            "No high-priority topics identified."
        )

    for item in high_priority:

        with st.container(border=True):

            st.markdown(
                "**" + item["topic"] + "**"
            )

            st.write(item["reason"])


# ============================================================
# APPLICATION FEATURE CARDS
# ============================================================

def display_application_features():

    st.subheader("Explore PrepNPlace")

    features = [
        (
            "📄 Resume Analysis",
            "Dynamic section and competency extraction."
        ),
        (
            "💼 Job Matching",
            "Career recommendations and skill gap analysis."
        ),
        (
            "✨ Resume Optimizer",
            "Evidence-based rewriting and user approval."
        ),
        (
            "🐙 GitHub Integration",
            "Analyze repositories and add approved projects."
        ),
        (
            "🎤 Interview Preparation",
            "Dynamic interview questions, answer evaluation "
            "and adaptive reassessment."
        ),
        (
            "📚 Study Resources",
            "Personalized learning topics, study notes, "
            "exercises and public learning references."
        ),
        (
            "🗓️ Preparation Roadmap",
            "Personalized daily schedules based on learning "
            "requirements and available preparation time."
        ),
        (
            "📊 Progress Tracker",
            "Roadmap-based task tracking, study-time monitoring "
            "and assessment-based preparation guidance."
        ),
        (
            "📥 Reports",
            "Download formatted PDF resumes, placement reports, "
            "JSON analysis reports and preparation schedules."
        )
    ]

    columns = st.columns(3)

    for index, (title, description) in enumerate(
        features
    ):

        with columns[index % 3]:

            with st.container(border=True):

                st.subheader(title)

                st.write(description)

                st.success("Available")


# ============================================================
# JSON AND TEXT REPORTS
# ============================================================

def render_data_reports():

    if not latest_resume:

        st.info(
            "Upload a resume to generate reports."
        )

        return

    with st.container(border=True):

        st.subheader("Extracted Resume")

        download_text(
            "Download Extracted Resume",
            latest_resume["resume_text"],
            "resume_text.txt",
            "report_original_resume"
        )

    if analysis:

        with st.container(border=True):

            st.subheader(
                "Resume Analysis Report"
            )

            download_json(
                "Download Resume Analysis JSON",
                analysis,
                "resume_analysis.json",
                "report_resume"
            )

    st.subheader("Optimized Resume")

    display_optimized_resume_summary(
        key_prefix="report",
        show_preview=True
    )

    st.divider()

    st.subheader(
        "GitHub Project Analysis Report"
    )

    display_github_analysis_summary(
        key_prefix="report",
        show_report=True
    )

    st.divider()

    st.subheader(
        "GitHub Enhanced Resume"
    )

    display_github_resume_summary(
        key_prefix="report",
        show_preview=True
    )

    st.divider()

    if careers:

        with st.container(border=True):

            st.subheader(
                "Career Recommendations"
            )

            download_json(
                "Download Career Recommendations",
                careers,
                "career_recommendations.json",
                "report_careers"
            )

    if job_match:

        with st.container(border=True):

            st.subheader(
                "Job Compatibility Report"
            )

            st.markdown(
                "**Target Role:** "
                + job_match["target_role"]
            )

            st.metric(
                "Compatibility",
                f"{job_match['match_score']:.1f}%"
            )

            st.caption(
                "Compatibility is based on the "
                "original analyzed resume."
            )

            download_json(
                "Download Job Match Analysis",
                job_match,
                "job_match_analysis.json",
                "report_job_match"
            )

        with st.container(border=True):

            st.subheader(
                "Personalized Preparation Requirements"
            )

            preparation_report = {
                "target_role": job_match["target_role"],
                "match_score": job_match["match_score"],
                "essential_gaps": job_match["essential_gaps"],
                "potential_skill_gaps": job_match[
                    "potential_skill_gaps"
                ],
                "preparation_priorities": job_match[
                    "preparation_priorities"
                ],
                "interview_focus_areas": job_match[
                    "interview_focus_areas"
                ],
                "assessment_based_performance": (
                    previous_interview_performance or {}
                ),
                "personalized_study_plan": (
                    resource_plan or {}
                ),
                "preparation_roadmap": roadmap or {},
                "roadmap_outdated": roadmap_is_outdated,
                "preparation_progress": (
                    progress_summary or {}
                )
            }

            download_json(
                "Download Preparation Requirements",
                preparation_report,
                "preparation_requirements.json",
                "report_preparation"
            )

    st.divider()

    with st.container(border=True):

        display_interview_reports()

    st.divider()

    with st.container(border=True):

        display_resource_reports()

    st.divider()

    with st.container(border=True):

        display_roadmap_reports()

    st.divider()

    with st.container(border=True):

        display_progress_reports()

    st.divider()

    if analysis:

        with st.container(border=True):

            st.subheader(
                "Combined Placement Preparation Report"
            )

            combined_report = {
                "resume_analysis": analysis,
                "career_recommendations": careers or {},
                "job_match": job_match or {},
                "approved_github_projects": interview_projects,
                "interview_statistics": (
                    interview_statistics or {}
                ),
                "interview_performance": (
                    previous_interview_performance or {}
                ),
                "personalized_study_plan": (
                    resource_plan or {}
                ),
                "preparation_roadmap": roadmap or {},
                "roadmap_outdated": roadmap_is_outdated,
                "preparation_progress": (
                    progress_summary or {}
                ),
                "overall_preparation_completion": (
                    overall_progress
                    if progress_summary
                    else None
                )
            }

            download_json(
                "Download Complete Placement Preparation Report",
                combined_report,
                "complete_placement_preparation_report.json",
                "report_complete_placement"
            )


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.title("🎓 PrepNPlace")

    st.caption(
        "AI-Powered Placement Assistant"
    )

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "🏠 Dashboard",
            "📄 Resume Analyzer",
            "✨ Resume Optimizer",
            "💼 Job Matching",
            "🐙 GitHub Projects",
            "🎤 Interview Preparation",
            "📚 Study Resources",
            "🗓️ Preparation Roadmap",
            "📊 Progress Tracker",
            "📥 Reports"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.subheader("Active Resume")

    if latest_resume:

        st.write(
            latest_resume["filename"]
        )

        if analysis:

            st.success(
                "Analysis available"
            )

        else:

            st.info(
                "Analysis pending"
            )

        if optimized_resume:

            st.success(
                "Optimized resume available"
            )

            st.caption(
                "Optimization target: "
                + optimized_resume["target_role"]
            )

        if github_analysis:

            st.success(
                "GitHub analysis available"
            )

        if github_enhanced_resume:

            st.success(
                "GitHub enhanced resume available"
            )

            st.caption(
                f"{len(get_approved_github_projects())} "
                "approved projects"
            )

    else:

        st.caption(
            "No resume uploaded"
        )

    if job_match:

        st.divider()

        st.subheader(
            "Latest Target Role"
        )

        st.write(
            job_match["target_role"]
        )

        st.metric(
            "Compatibility",
            f"{job_match['match_score']:.1f}%"
        )

    if interview_statistics:

        st.divider()

        st.subheader(
            "Interview Practice"
        )

        st.metric(
            "Completed Interviews",
            interview_statistics["completed_sessions"]
        )

        st.metric(
            "Independent Practice Average",
            format_score(
                interview_statistics["average_score"]
            )
        )

    if resource_plan:

        st.divider()

        st.subheader(
            "Personalized Learning"
        )

        st.metric(
            "Learning Topics",
            resource_plan.get("total_topics", 0)
        )

        st.metric(
            "Estimated Study Hours",
            resource_plan.get(
                "total_estimated_hours",
                0
            )
        )

        st.success(
            "Personalized study plan available"
        )

    if roadmap:

        st.divider()

        st.subheader(
            "Preparation Roadmap"
        )

        st.metric(
            "Preparation Days",
            roadmap["duration_days"]
        )

        st.metric(
            "Scheduled Tasks",
            roadmap["total_tasks"]
        )

        st.metric(
            "Scheduled Study Time",
            format_minutes(
                roadmap["planned_minutes"]
            )
        )

        if roadmap_is_outdated:

            st.warning(
                "Roadmap may require updating"
            )

        else:

            st.success(
                "Preparation roadmap available"
            )

    st.divider()

    st.subheader(
        "Preparation Progress"
    )

    if progress_summary:

        show_percentage_progress(
            overall_progress
        )

        st.caption(
            f"{overall_progress:.1f}% of scheduled "
            "study time completed"
        )

        st.metric(
            "Completed Tasks",
            f"{progress_summary['completed_tasks']}/"
            f"{progress_summary['total_tasks']}"
        )

        st.metric(
            "Recorded Study Time",
            format_minutes(
                progress_summary["actual_study_minutes"]
            )
        )

        st.metric(
            "Completed Preparation Days",
            f"{progress_summary['completed_days']}/"
            f"{progress_summary['active_days']}"
        )

    else:

        st.info(
            "Generate a roadmap to begin tracking."
        )

    st.divider()

    st.caption(
        "Powered by CrewAI & Gemini"
    )


# ============================================================
# DASHBOARD PAGE
# ============================================================

if page == "🏠 Dashboard":

    st.title(
        "PrepNPlace Dashboard"
    )

    st.write(
        "Your personalized resume improvement "
        "and placement preparation platform."
    )

    display_metrics([
        (
            "Resume Quality",
            (
                f"{analysis['resume_score']:.0f}/100"
                if analysis
                else "Not evaluated"
            )
        ),
        (
            "Job Compatibility",
            (
                f"{job_match['match_score']:.1f}%"
                if job_match
                else "Not evaluated"
            )
        ),
        (
            "Potential Skill Gaps",
            (
                job_match["total_potential_gaps"]
                if job_match
                else "Not evaluated"
            )
        ),
        (
            "Preparation Progress",
            (
                f"{overall_progress:.1f}%"
                if progress_summary
                else "No roadmap"
            )
        )
    ])

    st.caption(
        "Resume quality and compatibility use the analyzed "
        "original resume. Preparation progress is calculated "
        "using the planned duration of roadmap tasks "
        "marked complete."
    )

    st.divider()

    if analysis:

        st.subheader("Your Profile")

        st.write(
            analysis["profile_summary"]
        )

        st.subheader(
            "Detected Competencies"
        )

        st.write(
            ", ".join(
                item["name"]
                for item in analysis["competencies"]
            )
        )

        st.divider()

    st.subheader(
        "Resume Optimization Status"
    )

    display_optimized_resume_summary(
        "dashboard"
    )

    st.divider()

    st.subheader(
        "GitHub Project Analysis"
    )

    display_github_analysis_summary(
        "dashboard"
    )

    st.divider()

    st.subheader(
        "GitHub Enhanced Resume Status"
    )

    display_github_resume_summary(
        "dashboard"
    )

    st.divider()

    if careers:

        display_career_summary()

        st.divider()

    if job_match:

        display_job_match_summary()

        st.divider()

    display_interview_dashboard()

    st.divider()

    display_resource_dashboard()

    st.divider()

    display_roadmap_dashboard()

    st.divider()

    display_preparation_progress_dashboard()

    st.divider()

    display_application_features()


# ============================================================
# RESUME ANALYZER PAGE
# ============================================================

elif page == "📄 Resume Analyzer":

    st.title(
        "Dynamic Resume Analyzer"
    )

    st.write(
        "Analyze your entire resume without "
        "predefined sections or skill dictionaries."
    )

    message = st.session_state.pop(
        "resume_message",
        None
    )

    if message:

        st.success(message)

    tab1, tab2, tab3 = st.tabs([
        "📤 Upload Resume",
        "📁 Saved Resume",
        "🤖 AI Analysis"
    ])


    # --------------------------------------------------------
    # UPLOAD RESUME
    # --------------------------------------------------------

    with tab1:

        resume = st.file_uploader(
            "Upload Your Resume",
            type=["pdf", "docx"],
            help="Maximum file size: 10 MB"
        )

        if resume is not None:

            try:

                if resume.size > 10 * 1024 * 1024:

                    st.error(
                        "Resume must not exceed 10 MB."
                    )

                else:

                    extracted_text = extract_resume_text(
                        resume
                    )

                    stats = get_resume_statistics(
                        extracted_text
                    )

                    display_metrics([
                        (
                            "File Format",
                            resume.name.rsplit(
                                ".",
                                1
                            )[-1].upper()
                        ),
                        (
                            "File Size",
                            f"{resume.size / 1024:.1f} KB"
                        ),
                        (
                            "Words",
                            stats["word_count"]
                        )
                    ])

                    file_hash = hashlib.sha256(
                        resume.getvalue()
                    ).hexdigest()

                    st.subheader(
                        "Review Extracted Text"
                    )

                    edited_text = st.text_area(
                        "Correct extraction errors "
                        "and remove personal identifiers",
                        value=extracted_text,
                        height=400,
                        key=f"preview_{file_hash}"
                    )

                    st.caption(
                        "Use fictional or redacted resumes. "
                        "Remove names, phone numbers, addresses, "
                        "personal emails and unnecessary identifiers."
                    )

                    text_hash = hashlib.sha256(
                        edited_text.encode("utf-8")
                    ).hexdigest()

                    consent = st.checkbox(
                        "I approve saving this reviewed "
                        "resume text locally.",
                        key=f"save_consent_{text_hash}"
                    )

                    if st.button(
                        "Save Resume",
                        type="primary",
                        disabled=not consent,
                        use_container_width=True
                    ):

                        if not edited_text.strip():

                            st.error(
                                "Resume text cannot be empty."
                            )

                        elif (
                            latest_resume
                            and latest_resume["filename"]
                            == resume.name
                            and latest_resume["resume_text"]
                            == edited_text.strip()
                        ):

                            st.info(
                                "Resume already saved."
                            )

                        else:

                            save_resume(
                                resume.name,
                                edited_text.strip()
                            )

                            st.session_state[
                                "resume_message"
                            ] = "Resume saved successfully."

                            st.rerun()

            except Exception as error:

                st.error(
                    "Unable to process the resume: "
                    + type(error).__name__
                )


    # --------------------------------------------------------
    # SAVED RESUME
    # --------------------------------------------------------

    with tab2:

        if latest_resume:

            st.subheader(
                latest_resume["filename"]
            )

            st.caption(
                "Saved at: "
                + str(latest_resume["created_at"])
            )

            st.text_area(
                "Saved Resume Content",
                value=latest_resume["resume_text"],
                height=400,
                disabled=True,
                key=f"saved_{latest_resume['id']}"
            )

            download_text(
                "Download Extracted Text",
                latest_resume["resume_text"],
                "resume_text.txt",
                "saved_resume_download"
            )

            confirm_delete = st.checkbox(
                "Confirm deletion of this resume and its linked "
                "database analyses, optimized resumes, GitHub "
                "enhanced versions, interview sessions, study "
                "resources, roadmaps, preparation progress "
                "and cached PDF reports.",
                key=f"delete_{latest_resume['id']}"
            )

            if st.button(
                "Delete Saved Resume",
                disabled=not confirm_delete
            ):

                try:

                    deleted_id = latest_resume["id"]

                    # Delete preparation progress

                    delete_resume_progress(
                        deleted_id
                    )

                    # Delete preparation roadmaps

                    saved_roadmaps = get_roadmap_history(
                        deleted_id
                    )

                    for record in saved_roadmaps:

                        delete_roadmap(
                            resume_id=deleted_id,
                            context_hash=record["context_hash"]
                        )

                    # Delete study resource plans

                    saved_resource_plans = get_resource_history(
                        deleted_id
                    )

                    for record in saved_resource_plans:

                        delete_resource_plan(
                            resume_id=deleted_id,
                            context_hash=record["context_hash"]
                        )

                    # Delete resume and linked database records

                    delete_resume(
                        deleted_id
                    )

                    # Clear resume-related session data

                    prefixes = (
                        f"github_{deleted_id}_",
                        f"interview_{deleted_id}_",
                        f"resources_{deleted_id}_",
                        f"roadmap_{deleted_id}_",
                        f"progress_{deleted_id}_",
                        f"pdf_{deleted_id}_"
                    )

                    for key in list(
                        st.session_state.keys()
                    ):

                        if key.startswith(prefixes):

                            del st.session_state[key]

                    st.session_state[
                        "resume_message"
                    ] = "Resume deleted successfully."

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Unable to delete resume data: "
                        + type(error).__name__
                    )

        else:

            st.info(
                "No saved resume available."
            )


    # --------------------------------------------------------
    # AI RESUME ANALYSIS
    # --------------------------------------------------------

    with tab3:

        if not latest_resume:

            st.info(
                "Upload and save a resume first."
            )

        else:

            st.subheader(
                "AI-Powered Resume Analysis"
            )

            st.write(
                "The agent identifies the actual resume "
                "structure, extracts competencies and "
                "evaluates documentation quality."
            )

            if analysis:

                st.success(
                    "Previously saved analysis loaded."
                )

            st.warning(
                "Analysis sends the saved resume text to "
                "Google's Gemini API. Remove personal "
                "identifiers before proceeding."
            )

            consent = st.checkbox(
                "I reviewed the saved text and approve sending "
                "this redacted or fictional resume to Gemini "
                "for analysis.",
                key=f"ai_consent_{latest_resume['id']}"
            )

            button_label = (
                "Reanalyze Resume"
                if analysis
                else "Analyze Resume"
            )

            if st.button(
                button_label,
                type="primary",
                disabled=not consent,
                use_container_width=True
            ):

                try:

                    from agents.resume_agent import (
                        analyze_resume
                    )

                    with st.spinner(
                        "Detecting sections, extracting "
                        "competencies and reviewing "
                        "resume quality..."
                    ):

                        result = analyze_resume(
                            latest_resume["resume_text"]
                        )

                        scoring = calculate_resume_score(
                            result
                        )

                        result.update(scoring)

                        save_resume_analysis(
                            latest_resume["id"],
                            result
                        )

                        # Remove previously generated PDF data
                        # associated with the older analysis.

                        pdf_prefix = (
                            f"pdf_{latest_resume['id']}_"
                        )

                        for key in list(
                            st.session_state.keys()
                        ):

                            if key.startswith(pdf_prefix):

                                del st.session_state[key]

                    st.session_state[
                        "resume_message"
                    ] = "Resume analysis completed."

                    st.rerun()

                except Exception as error:

                    st.error(
                        "Resume analysis failed: "
                        + type(error).__name__
                    )

                    st.caption(
                        "Check API configuration, model "
                        "availability and quota."
                    )

            if analysis:

                st.divider()

                display_analysis(
                    analysis
                )


# ============================================================
# RESUME OPTIMIZER PAGE
# ============================================================

elif page == "✨ Resume Optimizer":

    render_optimizer_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match
    )


# ============================================================
# JOB MATCHING PAGE
# ============================================================

elif page == "💼 Job Matching":

    render_career_module(
        latest_resume,
        analysis
    )


# ============================================================
# GITHUB PROJECTS PAGE
# ============================================================

elif page == "🐙 GitHub Projects":

    render_github_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match
    )


# ============================================================
# INTERVIEW PREPARATION PAGE
# ============================================================

elif page == "🎤 Interview Preparation":

    render_interview_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match
    )


# ============================================================
# STUDY RESOURCES PAGE
# ============================================================

elif page == "📚 Study Resources":

    render_resource_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match
    )


# ============================================================
# PREPARATION ROADMAP PAGE
# ============================================================

elif page == "🗓️ Preparation Roadmap":

    render_roadmap_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match
    )


# ============================================================
# PROGRESS TRACKER PAGE
# ============================================================

elif page == "📊 Progress Tracker":

    render_progress_module(
        resume=latest_resume,
        analysis=analysis,
        job_match=job_match,
        roadmap_is_outdated=roadmap_is_outdated
    )


# ============================================================
# REPORTS PAGE
# STEP 14 - PDF REPORT GENERATION INTEGRATION
# ============================================================

elif page == "📥 Reports":

    st.title(
        "Placement Reports and Downloads"
    )

    st.write(
        "Download professional PDF resumes, personalized "
        "placement preparation reports, interview assessments, "
        "study resources, roadmaps and progress reports."
    )

    if not latest_resume:

        st.info(
            "Upload and save a resume to begin "
            "generating placement reports."
        )

    else:

        with st.container(border=True):

            st.markdown(
                "**Active Resume:** "
                + latest_resume["filename"]
            )

            st.markdown(
                "**Target Role:** "
                + target_role
            )

            display_metrics([
                (
                    "Resume Quality",
                    (
                        f"{analysis['resume_score']:.0f}/100"
                        if analysis
                        else "Not evaluated"
                    )
                ),
                (
                    "Job Compatibility",
                    (
                        f"{job_match['match_score']:.1f}%"
                        if job_match
                        else "Not evaluated"
                    )
                ),
                (
                    "Preparation Progress",
                    (
                        f"{overall_progress:.1f}%"
                        if progress_summary
                        else "No roadmap"
                    )
                )
            ])

        if roadmap_is_outdated:

            st.warning(
                "Your saved roadmap may no longer reflect "
                "the latest preparation requirements. "
                "Regenerate it before downloading an "
                "updated preparation report."
            )

        pdf_tab, data_tab = st.tabs([
            "📄 PDF Reports",
            "📁 JSON and Text Reports"
        ])


        # ----------------------------------------------------
        # PDF REPORT GENERATION
        # ----------------------------------------------------

        with pdf_tab:

            render_pdf_reports(
                resume=latest_resume,
                analysis=analysis,
                job_match=job_match,
                careers=careers,
                optimized_resume=optimized_resume,
                github_analysis=github_analysis,
                github_enhanced_resume=github_enhanced_resume,
                approved_projects=interview_projects,
                interview_context=interview_context,
                interview_statistics=interview_statistics,
                interview_performance=(
                    previous_interview_performance
                ),
                resource_plan=resource_plan,
                roadmap=roadmap,
                progress_summary=progress_summary,
                roadmap_is_outdated=roadmap_is_outdated
            )


        # ----------------------------------------------------
        # JSON AND TEXT DOWNLOADS
        # ----------------------------------------------------

        with data_tab:

            render_data_reports()

        st.divider()

        st.caption(
            "Reports are generated from your saved resume "
            "analysis, job requirements, approved content, "
            "interview evaluations and preparation activities. "
            "Scores are internal evaluation estimates, "
            "not actual employer ATS scores."
        )