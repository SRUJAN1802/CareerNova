
import json

import streamlit as st
import plotly.express as px

from career_database import (
    get_profile_hash,
    save_career_recommendations,
    get_career_recommendations,
    save_job_match,
    get_job_match,
    get_job_match_history
)

from utils.job_scoring import calculate_job_score


# ==========================================
# DOWNLOAD JSON REPORT
# ==========================================

def download_report(label, result, filename, key):

    st.download_button(
        label=label,
        data=json.dumps(
            result,
            indent=4,
            ensure_ascii=False
        ),
        file_name=filename,
        mime="application/json",
        key=key,
        use_container_width=True
    )


# ==========================================
# DISPLAY CAREER RECOMMENDATIONS
# ==========================================

def display_career_recommendations(result):

    st.subheader("Recommended Career Paths")

    st.write(result["profile_summary"])

    roles = result["recommended_roles"]

    if not roles:
        st.info("No career recommendations generated.")
        return

    for index, role in enumerate(roles, start=1):

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(
                    f"{index}. {role['job_role']}"
                )

                st.caption(role["career_domain"])

            with col2:

                suitability = role["suitability"]

                if suitability == "Strong Alignment":

                    st.success(suitability)

                elif suitability == "Moderate Alignment":

                    st.info(suitability)

                else:

                    st.warning(suitability)

            st.write(role["suitability_reason"])

            st.markdown("**Supporting Competencies**")

            st.write(
                ", ".join(
                    role["supporting_competencies"]
                )
                or "No supporting competencies identified."
            )

            col1, col2 = st.columns(2)

            with col1:

                st.markdown("**Potential Skill Gaps**")

                gaps = role["potential_skill_gaps"]

                if gaps:

                    for skill in gaps:
                        st.write("- " + skill)

                else:

                    st.info("No potential gaps identified.")

            with col2:

                st.markdown("**Preparation Priorities**")

                for topic in role["preparation_priorities"]:

                    st.write("- " + topic)

    st.divider()

    st.subheader("Career Guidance")

    for item in result["career_guidance"]:

        st.write("- " + item)

    with st.expander("Recommendation Limitations"):

        for item in result["limitations"]:

            st.write("- " + item)

    download_report(
        "Download Career Recommendations",
        result,
        "career_recommendations.json",
        "download_career_recommendations"
    )


# ==========================================
# DISPLAY JOB MATCH ANALYSIS
# ==========================================

def display_job_match(result, key_prefix="match"):

    st.subheader(result["target_role"])

    st.write(result["role_summary"])

    # --------------------------------------
    # SUMMARY METRICS
    # --------------------------------------

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Compatibility",
        f"{result['match_score']:.1f}%"
    )

    col2.metric(
        "Requirements",
        result["total_requirements"]
    )

    col3.metric(
        "Potential Gaps",
        result["total_potential_gaps"]
    )

    col4.metric(
        "Essential Gaps",
        result["total_essential_gaps"]
    )

    progress = result["match_score"] / 100

    st.progress(
        max(0.0, min(1.0, progress))
    )

    st.caption(
        "Compatibility measures documented resume "
        "alignment, not actual proficiency, employer "
        "ATS performance or hiring probability."
    )

    if any(
        item["requirement_source"]
        == "Inferred Role Requirement"
        for item in result["requirements"]
    ):

        st.warning(
            "Some requirements are AI-inferred rather "
            "than taken directly from an employer job "
            "description. Review them before use."
        )

    st.divider()

    # --------------------------------------
    # REQUIREMENT DISTRIBUTION
    # --------------------------------------

    st.subheader("Requirement Distribution")

    counts = result["status_counts"]

    if counts and sum(counts.values()) > 0:

        chart = px.pie(
            names=list(counts.keys()),
            values=list(counts.values()),
            hole=0.55,
            color=list(counts.keys()),
            color_discrete_map={
                "Demonstrated": "#16A34A",
                "Listed": "#2563EB",
                "Partial": "#F59E0B",
                "Not Evidenced": "#94A3B8"
            }
        )

        chart.update_traces(
            textposition="inside",
            textinfo="percent+label"
        )

        chart.update_layout(
            height=350,
            margin=dict(
                t=20,
                b=20,
                l=20,
                r=20
            ),
            legend_title_text="Matching Status"
        )

        st.plotly_chart(
            chart,
            use_container_width=True,
            key=f"{key_prefix}_distribution"
        )

    else:

        st.info("No requirement distribution available.")

    # --------------------------------------
    # DETAILED REQUIREMENT MATCHING
    # --------------------------------------

    st.subheader("Detailed Requirement Matching")

    statuses = [
        "Demonstrated",
        "Listed",
        "Partial",
        "Not Evidenced"
    ]

    status_filter = st.multiselect(
        "Filter matching status",
        options=statuses,
        default=statuses,
        key=f"{key_prefix}_status_filter"
    )

    rows = [

        {
            "Requirement": item["requirement"],

            "Category": item["category"],

            "Importance": item["importance"],

            "Status": item["match_status"],

            "Matched Competencies": ", ".join(
                item["matched_competencies"]
            ),

            "Resume Evidence": (
                item["resume_evidence"]
                or "Not available"
            )
        }

        for item in result["requirements"]

        if item["match_status"] in status_filter
    ]

    if rows:

        st.dataframe(
            rows,
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info("No requirements match the selected filters.")

    # --------------------------------------
    # INDIVIDUAL REQUIREMENT EXPLANATIONS
    # --------------------------------------

    st.subheader("Requirement Explanations")

    for index, item in enumerate(
        result["requirements"],
        start=1
    ):

        with st.expander(
            f"{index}. {item['requirement']} "
            f"— {item['match_status']}"
        ):

            st.write(
                "**Importance:**",
                item["importance"]
            )

            st.write(
                "**Requirement Source:**",
                item["requirement_source"]
            )

            if item["requirement_evidence"]:

                st.write(
                    "**Job Description Evidence:**",
                    item["requirement_evidence"]
                )

            st.write(
                "**Matched Competencies:**",
                ", ".join(
                    item["matched_competencies"]
                )
                or "None identified"
            )

            st.write(
                "**Resume Evidence:**",
                item["resume_evidence"]
                or "No supporting evidence found."
            )

            st.write(
                "**Explanation:**",
                item["explanation"]
            )

            st.write(
                "**Preparation Action:**",
                item["preparation_action"]
            )

    st.divider()

    # --------------------------------------
    # SKILL GAP ANALYSIS
    # --------------------------------------

    st.subheader("Potential Skill Gap Analysis")

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("**Essential Preparation Gaps**")

        if result["essential_gaps"]:

            for skill in result["essential_gaps"]:

                st.warning(skill)

        else:

            st.success(
                "No essential preparation gaps identified."
            )

    with col2:

        st.markdown("**Potential Skill Gaps**")

        if result["potential_skill_gaps"]:

            for skill in result["potential_skill_gaps"]:

                st.write("- " + skill)

        else:

            st.info("No potential skill gaps identified.")

    st.caption(
        "Missing resume evidence does not prove "
        "that the student lacks a skill. Actual "
        "competency should be verified through assessment."
    )

    st.divider()

    # --------------------------------------
    # PERSONALIZED PREPARATION PRIORITIES
    # --------------------------------------

    st.subheader("Personalized Preparation Priorities")

    st.write(
        "These preparation topics are generated "
        "from the resume analysis and target job "
        "requirements rather than a predefined syllabus."
    )

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    priorities = sorted(
        result["preparation_priorities"],
        key=lambda item: priority_order.get(
            item["priority"],
            3
        )
    )

    if not priorities:

        st.info("No preparation priorities generated.")

    for item in priorities:

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(item["topic"])

            with col2:

                if item["priority"] == "High":

                    st.error("High Priority")

                elif item["priority"] == "Medium":

                    st.warning("Medium Priority")

                else:

                    st.info(
                        item["priority"] + " Priority"
                    )

            st.markdown("**Why this topic?**")

            st.write(item["reason"])

            st.markdown("**Learning Objectives**")

            for objective in item["learning_objectives"]:

                st.write("- " + objective)

            st.markdown("**Assessment Method**")

            st.write(item["assessment_method"])

    st.divider()

    # --------------------------------------
    # INTERVIEW FOCUS AREAS
    # --------------------------------------

    st.subheader("Personalized Interview Focus")

    if result["interview_focus_areas"]:

        for index, topic in enumerate(
            result["interview_focus_areas"],
            start=1
        ):

            st.write(f"{index}. {topic}")

    else:

        st.info("No interview focus areas generated.")

    st.divider()

    # --------------------------------------
    # RESUME IMPROVEMENT SUGGESTIONS
    # --------------------------------------

    st.subheader("Role-Specific Resume Improvements")

    for item in result["resume_improvement_suggestions"]:

        st.write("- " + item)

    # --------------------------------------
    # LIMITATIONS
    # --------------------------------------

    with st.expander("Analysis Limitations"):

        for item in result["limitations"]:

            st.write("- " + item)

    # --------------------------------------
    # DOWNLOAD REPORT
    # --------------------------------------

    download_report(
        "Download Job Match Analysis",
        result,
        "job_match_analysis.json",
        f"{key_prefix}_download"
    )


# ==========================================
# MAIN CAREER MODULE
# ==========================================

def render_career_module(resume, analysis):

    st.title("Career Advisor and Job Matching")

    st.write(
        "Discover suitable career paths, compare job "
        "requirements, identify skill gaps and generate "
        "personalized placement preparation priorities."
    )

    # --------------------------------------
    # VALIDATE ACTIVE RESUME
    # --------------------------------------

    if not resume:

        st.warning(
            "Upload and save a resume first."
        )

        return

    if not analysis:

        st.warning(
            "Complete AI resume analysis first."
        )

        return

    resume_id = resume["id"]

    profile_hash = get_profile_hash(analysis)

    prefix = f"{resume_id}_{profile_hash[:12]}"

    careers = get_career_recommendations(
        resume_id,
        analysis
    )

    # --------------------------------------
    # SUCCESS MESSAGE
    # --------------------------------------

    message = st.session_state.pop(
        "career_success_message",
        None
    )

    if message:

        st.success(message)

    # --------------------------------------
    # ACTIVE COMPETENCY PROFILE
    # --------------------------------------

    with st.expander("Your Resume Competency Profile"):

        st.write(analysis["profile_summary"])

        st.markdown("**Extracted Competencies**")

        competencies = analysis.get(
            "competencies",
            []
        )

        if competencies:

            st.write(
                ", ".join(
                    item["name"]
                    for item in competencies
                )
            )

            st.metric(
                "Total Extracted Competencies",
                len(competencies)
            )

        else:

            st.info("No competencies available.")

    # --------------------------------------
    # PRIVACY AND CONSENT
    # --------------------------------------

    st.caption(
        "Career analysis uses your saved resume "
        "analysis as its input."
    )

    with st.expander("Review data sent to Gemini"):

        st.json(analysis, expanded=False)

        st.warning(
            "Use a fictional or redacted profile. "
            "Remove personal identifiers before "
            "sending information to Gemini."
        )

    consent = st.checkbox(
        "I approve sending my reviewed, redacted "
        "resume analysis to Gemini.",
        key=f"career_consent_{prefix}"
    )

    # --------------------------------------
    # NAVIGATION TABS
    # --------------------------------------

    tab1, tab2, tab3 = st.tabs(
        [
            "Career Recommendations",
            "Job Matching",
            "Saved Analyses"
        ]
    )

    # ======================================
    # TAB 1: CAREER RECOMMENDATIONS
    # ======================================

    with tab1:

        st.subheader("Discover Suitable Careers")

        st.write(
            "The Career Advisor analyzes your complete "
            "resume profile, academic background, "
            "projects, competencies and interests "
            "to recommend suitable career paths."
        )

        if careers:

            st.success(
                "Previously saved recommendations loaded."
            )

        button_label = (
            "Regenerate Career Recommendations"
            if careers
            else "Generate Career Recommendations"
        )

        if st.button(
            button_label,
            type="primary",
            disabled=not consent,
            use_container_width=True,
            key=f"generate_careers_{prefix}"
        ):

            try:

                from agents.career_agent import (
                    recommend_careers
                )

                with st.spinner(
                    "Analyzing your profile and "
                    "identifying suitable career paths..."
                ):

                    result = recommend_careers(
                        analysis
                    )

                    save_career_recommendations(
                        resume_id,
                        analysis,
                        result
                    )

                st.session_state[
                    "career_success_message"
                ] = "Career recommendations generated successfully."

                st.rerun()

            except Exception as error:

                st.error(
                    "Career recommendation failed: "
                    + type(error).__name__
                )

                st.caption(
                    "Check the terminal, API configuration "
                    "and Gemini model availability."
                )

        if careers:

            st.divider()

            display_career_recommendations(
                careers
            )

    # ======================================
    # TAB 2: JOB MATCHING
    # ======================================

    with tab2:

        st.subheader("Analyze Your Target Job Role")

        st.write(
            "Select a recommended role or enter "
            "any job role you want to prepare for."
        )

        recommended_roles = []

        if careers:

            recommended_roles = list(
                dict.fromkeys(
                    item["job_role"]
                    for item in careers["recommended_roles"]
                )
            )

        options = [
            "Enter Custom Role"
        ] + recommended_roles

        selected_role = st.selectbox(
            "Select Target Role",
            options=options,
            key=f"target_role_{prefix}"
        )

        if selected_role == "Enter Custom Role":

            target_role = st.text_input(
                "Enter Your Target Job Role",
                placeholder="Junior Machine Learning Engineer",
                max_chars=150,
                key=f"custom_role_{prefix}"
            )

        else:

            target_role = selected_role

        job_description = st.text_area(
            "Job Description (Optional)",
            height=250,
            max_chars=20000,
            placeholder=(
                "Paste the job description, "
                "required skills, qualifications "
                "and preferred experience here."
            ),
            key=f"job_description_{prefix}"
        )

        if not job_description.strip():

            st.info(
                "Without a job description, the agent "
                "will infer typical entry-level "
                "requirements for the selected role."
            )

        input_hash = get_profile_hash({
            "target_role": target_role.strip(),
            "job_description": job_description.strip()
        })

        job_consent = st.checkbox(
            "I approve sending this target role and "
            "reviewed job description to Gemini.",
            key=f"job_consent_{prefix}_{input_hash[:12]}"
        )

        # ----------------------------------
        # LOAD EXISTING MATCH
        # ----------------------------------

        existing_match = None

        if target_role.strip():

            existing_match = get_job_match(
                resume_id,
                analysis,
                target_role,
                job_description
            )

        if existing_match:

            st.success(
                "Previously saved job analysis available."
            )

        button_label = (
            "Reanalyze Job Compatibility"
            if existing_match
            else "Analyze Job Compatibility"
        )

        # ----------------------------------
        # EXECUTE CAREER ADVISOR
        # ----------------------------------

        if st.button(
            button_label,
            type="primary",
            disabled=(
                not consent
                or not job_consent
                or not target_role.strip()
            ),
            use_container_width=True,
            key=f"analyze_job_{prefix}"
        ):

            try:

                from agents.career_agent import (
                    analyze_job_match
                )

                with st.spinner(
                    "Extracting job requirements, "
                    "matching resume evidence, "
                    "identifying skill gaps and "
                    "generating preparation priorities..."
                ):

                    result = analyze_job_match(
                        analysis=analysis,
                        target_role=target_role.strip(),
                        job_description=job_description.strip()
                    )

                    scoring = calculate_job_score(
                        result
                    )

                    result.update(scoring)

                    save_job_match(
                        resume_id,
                        analysis,
                        target_role,
                        job_description,
                        result
                    )

                st.session_state[
                    "career_success_message"
                ] = "Job compatibility analysis completed successfully."

                st.rerun()

            except Exception as error:

                st.error(
                    "Job matching failed: "
                    + type(error).__name__
                )

                st.caption(
                    "Check the terminal for API errors "
                    "or output validation issues."
                )

        # ----------------------------------
        # DISPLAY MATCH RESULTS
        # ----------------------------------

        if existing_match:

            st.divider()

            display_job_match(
                existing_match,
                key_prefix=f"current_job_{prefix}"
            )

    # ======================================
    # TAB 3: SAVED ANALYSES
    # ======================================

    with tab3:

        st.subheader("Job Analysis History")

        history = get_job_match_history(
            resume_id,
            analysis
        )

        if not history:

            st.info(
                "No saved job analyses are available "
                "for the current resume profile."
            )

        else:

            st.metric(
                "Saved Job Analyses",
                len(history)
            )

            history_rows = [

                {
                    "Target Role": item["target_role"],

                    "Compatibility": (
                        f"{item['match_score']:.1f}%"
                    ),

                    "Analyzed At": item["created_at"]
                }

                for item in history
            ]

            st.dataframe(
                history_rows,
                use_container_width=True,
                hide_index=True
            )

            history_by_id = {
                item["id"]: item
                for item in history
            }

            selected_id = st.selectbox(
                "Select Saved Analysis",
                options=list(history_by_id.keys()),
                format_func=lambda value: (
                    f"{history_by_id[value]['target_role']} "
                    f"— {history_by_id[value]['created_at']} "
                    f"(#{value})"
                ),
                key=f"history_{prefix}"
            )

            selected = history_by_id[selected_id]

            saved_result = json.loads(
                selected["analysis_json"]
            )

            if selected["job_description"]:

                with st.expander("Original Job Description"):

                    st.text(
                        selected["job_description"]
                    )

            st.divider()

            display_job_match(
                saved_result,
                key_prefix=f"history_{selected_id}"
            )
