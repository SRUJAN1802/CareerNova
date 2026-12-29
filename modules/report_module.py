import json
import hashlib

import streamlit as st

from utils.pdf_generator import (
    build_resume_pdf,
    build_report_pdf
)

from interview_database import (
    get_interview_history,
    get_interview_session_summary,
    get_latest_evaluations
)


# ==========================================
# GENERATE PDF CACHE HASH
# ==========================================

def get_pdf_context_hash(payload):

    serialized = json.dumps(
        payload,
        sort_keys=True,
        ensure_ascii=False,
        default=str
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


# ==========================================
# PDF GENERATION AND DOWNLOAD
# ==========================================

def offer_pdf_download(
    title,
    payload,
    filename,
    key,
    generator
):

    context_hash = get_pdf_context_hash(payload)

    cache_key = f"{key}_cache"

    cached = st.session_state.get(cache_key)

    if cached and cached["hash"] != context_hash:

        st.session_state.pop(
            cache_key,
            None
        )

    if st.button(
        f"Prepare {title}",
        key=f"{key}_prepare",
        use_container_width=True
    ):

        try:

            with st.spinner(
                f"Generating {title}..."
            ):

                pdf_bytes = generator(payload)

                if (
                    not pdf_bytes
                    or not pdf_bytes.startswith(b"%PDF")
                ):

                    raise ValueError(
                        "Invalid PDF output."
                    )

                st.session_state[cache_key] = {
                    "hash": context_hash,
                    "pdf": pdf_bytes
                }

            st.success(
                "PDF generated successfully."
            )

        except Exception as error:

            st.error(
                f"PDF generation failed: {type(error).__name__}"
            )

            st.caption(str(error))

    cached = st.session_state.get(cache_key)

    if cached and cached["hash"] == context_hash:

        st.download_button(
            label=f"Download {title}",
            data=cached["pdf"],
            file_name=filename,
            mime="application/pdf",
            key=f"{key}_download_{context_hash[:12]}",
            type="primary",
            use_container_width=True
        )


# ==========================================
# RESUME PDF DOWNLOAD
# ==========================================

def offer_resume_pdf(
    title,
    resume_text,
    filename,
    key
):

    with st.container(border=True):

        st.subheader(title)

        if not resume_text:

            st.info(
                "This resume version is not available."
            )

            return

        st.caption(
            "Single-column PDF generated using "
            "the saved resume content."
        )

        with st.expander(
            "Preview Resume Content"
        ):

            st.text(resume_text)

        offer_pdf_download(
            title=title,
            payload={
                "resume_text": resume_text
            },
            filename=filename,
            key=key,
            generator=lambda payload: build_resume_pdf(
                payload["resume_text"]
            )
        )


# ==========================================
# STRUCTURED REPORT PDF DOWNLOAD
# ==========================================

def offer_report_pdf(
    title,
    sections,
    filename,
    key,
    subtitle=""
):

    with st.container(border=True):

        st.subheader(title)

        available_sections = [

            (heading, data)

            for heading, data in sections

            if data is not None
            and data != {}
            and data != []
            and data != ""
        ]

        if not available_sections:

            st.info(
                "Generate the required analysis "
                "before exporting this report."
            )

            return

        st.caption(
            "Includes: "
            + ", ".join(
                heading
                for heading, _ in available_sections
            )
        )

        payload = {
            "title": title,
            "sections": available_sections,
            "subtitle": subtitle
        }

        offer_pdf_download(
            title=title,
            payload=payload,
            filename=filename,
            key=key,
            generator=lambda data: build_report_pdf(
                title=data["title"],
                sections=data["sections"],
                subtitle=data["subtitle"]
            )
        )


# ==========================================
# RESUME ANALYSIS REPORT SECTIONS
# ==========================================

def prepare_resume_analysis_sections(analysis):

    if not analysis:

        return []

    overview = {
        "resume_quality_score": analysis.get(
            "resume_score"
        ),

        "maximum_score": 100,

        "detected_sections": analysis.get(
            "total_sections"
        ),

        "extracted_competencies": analysis.get(
            "total_competencies"
        ),

        "extraction_coverage_percentage": analysis.get(
            "section_coverage"
        )
    }

    return [

        (
            "Resume Evaluation Overview",
            overview
        ),

        (
            "Profile Summary",
            analysis.get(
                "profile_summary",
                ""
            )
        ),

        (
            "Detected Resume Sections",
            analysis.get(
                "detected_sections",
                []
            )
        ),

        (
            "Extracted Competencies",
            analysis.get(
                "competencies",
                []
            )
        ),

        (
            "Resume Quality Breakdown",
            analysis.get(
                "score_breakdown",
                {}
            )
        ),

        (
            "Strengths",
            analysis.get(
                "strengths",
                []
            )
        ),

        (
            "Areas for Improvement",
            analysis.get(
                "weaknesses",
                []
            )
        ),

        (
            "Recommended Improvements",
            analysis.get(
                "improvement_recommendations",
                []
            )
        ),

        (
            "Analysis Limitations",
            analysis.get(
                "analysis_limitations",
                []
            )
        )
    ]


# ==========================================
# CAREER AND JOB MATCH REPORT SECTIONS
# ==========================================

def prepare_career_sections(
    careers,
    job_match
):

    sections = []

    if careers:

        sections.append((
            "Career Recommendations",
            careers
        ))

    if job_match:

        overview = {

            "target_role": job_match.get(
                "target_role"
            ),

            "job_compatibility_percentage": job_match.get(
                "match_score"
            ),

            "total_requirements": job_match.get(
                "total_requirements"
            ),

            "potential_skill_gaps": job_match.get(
                "total_potential_gaps"
            ),

            "essential_gaps": job_match.get(
                "total_essential_gaps"
            )
        }

        sections.extend([

            (
                "Job Compatibility Overview",
                overview
            ),

            (
                "Job Requirement Analysis",
                job_match.get(
                    "requirements",
                    []
                )
            ),

            (
                "Essential Skill Gaps",
                job_match.get(
                    "essential_gaps",
                    []
                )
            ),

            (
                "Potential Skill Gaps",
                job_match.get(
                    "potential_skill_gaps",
                    []
                )
            ),

            (
                "Preparation Priorities",
                job_match.get(
                    "preparation_priorities",
                    []
                )
            ),

            (
                "Interview Focus Areas",
                job_match.get(
                    "interview_focus_areas",
                    []
                )
            ),

            (
                "Complete Job Match Analysis",
                job_match
            )
        ])

    return sections


# ==========================================
# GITHUB REPORT SECTIONS
# ==========================================

def prepare_github_sections(
    github_analysis,
    approved_projects
):

    sections = []

    if github_analysis:

        sections.append((

            "GitHub Project Analysis",

            github_analysis.get(
                "analysis",
                github_analysis
            )
        ))

    if approved_projects:

        sections.append((
            "User-Approved GitHub Projects",
            approved_projects
        ))

    return sections


# ==========================================
# PERSONALIZED STUDY RESOURCE SECTIONS
# ==========================================

def prepare_resource_sections(resource_plan):

    if not resource_plan:

        return []

    return [

        (
            "Preparation Overview",

            {
                "target_role": resource_plan.get(
                    "target_role"
                ),

                "preparation_summary": resource_plan.get(
                    "preparation_summary"
                ),

                "total_topics": resource_plan.get(
                    "total_topics"
                ),

                "estimated_study_hours": resource_plan.get(
                    "total_estimated_hours"
                )
            }
        ),

        (
            "Personalized Learning Topics",

            resource_plan.get(
                "topics",
                []
            )
        ),

        (
            "Study Plan Limitations",

            resource_plan.get(
                "limitations",
                []
            )
        )
    ]


# ==========================================
# PREPARATION ROADMAP REPORT SECTIONS
# ==========================================

def prepare_roadmap_sections(
    roadmap,
    roadmap_is_outdated=False
):

    if not roadmap:

        return []

    return [

        (
            "Preparation Roadmap Overview",

            {

                "target_role": roadmap[
                    "target_role"
                ],

                "preparation_strategy": roadmap[
                    "preparation_strategy"
                ],

                "duration_days": roadmap[
                    "duration_days"
                ],

                "available_hours_per_day": roadmap[
                    "hours_per_day"
                ],

                "total_available_hours": (
                    roadmap["available_minutes"] / 60
                ),

                "scheduled_study_hours": (
                    roadmap["planned_minutes"] / 60
                ),

                "deferred_learning_hours": (
                    roadmap["deferred_minutes"] / 60
                ),

                "learning_coverage_percentage": roadmap[
                    "coverage_percentage"
                ],

                "total_tasks": roadmap[
                    "total_tasks"
                ],

                "roadmap_may_require_updating": (
                    roadmap_is_outdated
                )
            }
        ),

        (
            "Topic-wise Preparation Allocation",

            roadmap.get(
                "topic_allocations",
                []
            )
        ),

        (
            "Day-by-Day Preparation Schedule",

            roadmap.get(
                "days",
                []
            )
        ),

        (
            "Roadmap Limitations",

            roadmap.get(
                "limitations",
                []
            )
        )
    ]


# ==========================================
# PREPARATION PROGRESS REPORT SECTIONS
# ==========================================

def prepare_progress_sections(
    progress_summary,
    interview_performance=None
):

    sections = []

    if progress_summary:

        overview = {

            "target_role": progress_summary[
                "target_role"
            ],

            "preparation_completion_percentage": progress_summary[
                "completion_percentage"
            ],

            "total_tasks": progress_summary[
                "total_tasks"
            ],

            "completed_tasks": progress_summary[
                "completed_tasks"
            ],

            "tasks_in_progress": progress_summary[
                "in_progress_tasks"
            ],

            "not_started_tasks": progress_summary[
                "not_started_tasks"
            ],

            "recorded_study_hours": (
                progress_summary["actual_study_minutes"] / 60
            ),

            "remaining_scheduled_hours": (
                progress_summary["remaining_planned_minutes"] / 60
            ),

            "completed_days": progress_summary[
                "completed_days"
            ],

            "active_preparation_days": progress_summary[
                "active_days"
            ]
        }

        sections.extend([

            (
                "Preparation Progress Overview",
                overview
            ),

            (
                "Daily Preparation Progress",

                progress_summary.get(
                    "daily_progress",
                    []
                )
            ),

            (
                "Topic-wise Learning Progress",

                progress_summary.get(
                    "topic_progress",
                    []
                )
            ),

            (
                "Individual Task Completion Records",

                progress_summary.get(
                    "task_details",
                    []
                )
            )
        ])

    if interview_performance:

        sections.append((

            "Independent Interview Performance",

            interview_performance
        ))

    return sections


# ==========================================
# INTERVIEW REPORT SECTIONS
# ==========================================

def prepare_interview_sections(session):

    session_id = session["session_id"]

    summary = get_interview_session_summary(
        session_id
    )

    sections = [

        (
            "Interview Configuration",

            {

                "target_role": session[
                    "target_role"
                ],

                "category": session[
                    "category"
                ],

                "difficulty": session[
                    "difficulty"
                ],

                "status": session[
                    "status"
                ],

                "total_questions": session[
                    "total_questions"
                ]
            }
        ),

        (
            "Interview Performance Summary",

            summary
        )
    ]

    if session["status"] == "Completed":

        sections.extend([

            (
                "Personalized Interview Questions",

                session["question_set"]
            ),

            (
                "Answer Evaluations and Feedback",

                get_latest_evaluations(
                    session_id
                )
            )
        ])

    else:

        sections.append((

            "Assessment Status",

            "This interview is still in progress. "
            "Expected answers and complete question "
            "records are withheld until completion."
        ))

    return sections


# ==========================================
# CAREERNOVA PDF REPORTS MODULE
# ==========================================

def render_pdf_reports(
    resume,
    analysis=None,
    job_match=None,
    careers=None,
    optimized_resume=None,
    github_analysis=None,
    github_enhanced_resume=None,
    approved_projects=None,
    interview_context=None,
    interview_statistics=None,
    interview_performance=None,
    resource_plan=None,
    roadmap=None,
    progress_summary=None,
    roadmap_is_outdated=False
):

    st.subheader(
        "PDF Resume and Placement Reports"
    )

    st.write(
        "Export approved resumes and personalized "
        "placement preparation reports as PDF documents."
    )

    if not resume:

        st.info(
            "Upload a resume to enable PDF exports."
        )

        return

    target_role = (
        job_match["target_role"]
        if job_match
        else "General Placement Preparation"
    )

    subtitle = f"Target Role: {target_role}"

    prefix = f"pdf_{resume['id']}"

    (
        resume_tab,
        analysis_tab,
        interview_tab,
        preparation_tab,
        combined_tab
    ) = st.tabs([

        "📄 Resume PDFs",

        "📊 Analysis Reports",

        "🎤 Interview Reports",

        "📚 Preparation Reports",

        "📥 Complete Report"
    ])


    # ======================================
    # RESUME PDF TAB
    # ======================================

    with resume_tab:

        offer_resume_pdf(

            title="Original Resume PDF",

            resume_text=resume[
                "resume_text"
            ],

            filename="original_resume.pdf",

            key=f"{prefix}_original"
        )

        offer_resume_pdf(

            title="Optimized Resume PDF",

            resume_text=(
                optimized_resume["optimized_text"]
                if optimized_resume
                else None
            ),

            filename="optimized_resume.pdf",

            key=f"{prefix}_optimized"
        )

        offer_resume_pdf(

            title="GitHub Enhanced Resume PDF",

            resume_text=(
                github_enhanced_resume["enhanced_text"]
                if github_enhanced_resume
                else None
            ),

            filename="github_enhanced_resume.pdf",

            key=f"{prefix}_github_enhanced"
        )

        if (
            job_match
            and optimized_resume
            and optimized_resume["target_role"]
            != job_match["target_role"]
        ):

            st.warning(
                "The saved optimized resume was generated "
                "for a different target role."
            )

        if (
            job_match
            and github_enhanced_resume
            and github_enhanced_resume["target_role"]
            != job_match["target_role"]
        ):

            st.warning(
                "The saved GitHub enhanced resume was generated "
                "for a different target role."
            )

        st.caption(
            "PDF rendering does not add fictional skills "
            "or qualifications. Review the approved resume "
            "content before submitting it to employers."
        )


    # ======================================
    # ANALYSIS REPORTS TAB
    # ======================================

    with analysis_tab:

        offer_report_pdf(

            title="Resume Analysis Report",

            sections=prepare_resume_analysis_sections(
                analysis
            ),

            filename="resume_analysis_report.pdf",

            key=f"{prefix}_resume_analysis",

            subtitle=subtitle
        )

        offer_report_pdf(

            title="Career and Skill Gap Report",

            sections=prepare_career_sections(
                careers,
                job_match
            ),

            filename="career_skill_gap_report.pdf",

            key=f"{prefix}_career_report",

            subtitle=subtitle
        )

        offer_report_pdf(

            title="GitHub Project Analysis Report",

            sections=prepare_github_sections(
                github_analysis,
                approved_projects
            ),

            filename="github_project_report.pdf",

            key=f"{prefix}_github_report",

            subtitle=subtitle
        )


    # ======================================
    # INTERVIEW REPORTS TAB
    # ======================================

    with interview_tab:

        offer_report_pdf(

            title="Interview Performance Report",

            sections=[

                (
                    "Interview Statistics",

                    interview_statistics or {}
                ),

                (
                    "Independent Assessment Performance",

                    interview_performance or {}
                )
            ],

            filename="interview_performance_report.pdf",

            key=f"{prefix}_interview_performance",

            subtitle=subtitle
        )

        if not interview_context:

            st.info(
                "Complete resume analysis first."
            )

        else:

            sessions = get_interview_history(

                resume_id=resume["id"],

                context_hash=interview_context
            )

            if not sessions:

                st.info(
                    "No personalized interviews are available."
                )

            else:

                session_map = {

                    session["session_id"]: session

                    for session in sessions
                }

                selected_session_id = st.selectbox(

                    "Select Interview Session",

                    options=list(
                        session_map.keys()
                    ),

                    format_func=lambda session_id: (

                        f"{session_map[session_id]['category']} | "

                        f"{session_map[session_id]['difficulty']} | "

                        f"{session_map[session_id]['created_at']} | "

                        f"{session_map[session_id]['status']}"
                    ),

                    key=f"{prefix}_session_selector"
                )

                offer_report_pdf(

                    title="Individual Interview Report",

                    sections=prepare_interview_sections(
                        session_map[selected_session_id]
                    ),

                    filename="individual_interview_report.pdf",

                    key=f"{prefix}_individual_interview",

                    subtitle=subtitle
                )


    # ======================================
    # PREPARATION REPORTS TAB
    # ======================================

    with preparation_tab:

        offer_report_pdf(

            title="Personalized Study Resources Report",

            sections=prepare_resource_sections(
                resource_plan
            ),

            filename="personalized_study_resources.pdf",

            key=f"{prefix}_study_resources",

            subtitle=subtitle
        )

        offer_report_pdf(

            title="Preparation Roadmap Report",

            sections=prepare_roadmap_sections(
                roadmap,
                roadmap_is_outdated
            ),

            filename="preparation_roadmap.pdf",

            key=f"{prefix}_roadmap",

            subtitle=subtitle
        )

        offer_report_pdf(

            title="Preparation Progress Report",

            sections=prepare_progress_sections(
                progress_summary,
                interview_performance
            ),

            filename="preparation_progress_report.pdf",

            key=f"{prefix}_progress",

            subtitle=subtitle
        )

        if roadmap_is_outdated:

            st.warning(
                "The saved roadmap and related progress "
                "may not reflect the latest learning requirements."
            )


    # ======================================
    # COMPLETE CAREERNOVA PLACEMENT REPORT
    # ======================================

    with combined_tab:

        if not analysis:

            st.info(
                "Complete resume analysis before "
                "generating a combined report."
            )

        else:

            sections = []

            sections.extend(

                prepare_resume_analysis_sections(
                    analysis
                )
            )

            sections.extend(

                prepare_career_sections(
                    careers,
                    job_match
                )
            )

            sections.extend(

                prepare_github_sections(
                    github_analysis,
                    approved_projects
                )
            )

            if interview_statistics:

                sections.append((

                    "Interview Performance Statistics",

                    interview_statistics
                ))

            sections.extend(

                prepare_resource_sections(
                    resource_plan
                )
            )

            sections.extend(

                prepare_roadmap_sections(
                    roadmap,
                    roadmap_is_outdated
                )
            )

            sections.extend(

                prepare_progress_sections(
                    progress_summary,
                    interview_performance
                )
            )

            offer_report_pdf(

                title="Complete Placement Preparation Report",

                sections=sections,

                filename="CareerNova_Complete_Placement_Report.pdf",

                key=f"{prefix}_complete_report",

                subtitle=subtitle
            )

            st.caption(
                "This report combines all currently available "
                "preparation results, including personalized "
                "learning activities and independent "
                "assessment performance."
            )