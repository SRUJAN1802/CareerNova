import json

import streamlit as st

from agents.resource_agent import (
    prepare_resource_context,
    generate_study_resources,
    retrieve_learning_resources
)

from resource_database import (
    init_resource_db,
    get_resource_source_hash,
    save_resource_plan,
    get_latest_resource_plan,
    get_resource_history,
    delete_resource_plan
)

from interview_database import (
    init_interview_db,
    get_interview_context,
    get_previous_interview_performance
)

from modules.interview_module import (
    load_approved_projects
)


# ==========================================
# ERROR DIAGNOSTICS
# ==========================================

def display_generation_error(error):

    error_type = type(error).__name__

    error_code = getattr(
        error,
        "code",
        None
    )

    error_status = getattr(
        error,
        "status",
        None
    )

    error_message = (
        getattr(error, "message", None)
        or str(error)
    )

    st.error("Resource generation failed.")

    st.markdown(
        f"**Error Type:** {error_type}"
    )

    st.markdown(
        f"**Error Code:** {error_code or 'Unknown'}"
    )

    st.markdown(
        f"**Error Status:** {error_status or 'Unknown'}"
    )

    # Display detailed information in the local terminal.

    print("\n" + "=" * 60, flush=True)

    print(
        "RESOURCE GENERATION ERROR",
        flush=True
    )

    print("=" * 60, flush=True)

    print(
        f"Error Type: {error_type}",
        flush=True
    )

    print(
        f"Error Code: {error_code}",
        flush=True
    )

    print(
        f"Error Status: {error_status}",
        flush=True
    )

    print(
        f"Error Message: {error_message}",
        flush=True
    )

    print("=" * 60 + "\n", flush=True)

    if str(error_code) == "400":

        st.warning(
            "Gemini rejected the request. "
            "Check the request parameters and "
            "structured output schema."
        )

    elif str(error_code) in ["401", "403"]:

        st.warning(
            "Gemini authentication or access failed. "
            "Check your API key and permissions."
        )

    elif str(error_code) == "404":

        st.warning(
            "The selected Gemini model was not found "
            "or is unavailable to your account."
        )

    elif str(error_code) == "429":

        st.warning(
            "Gemini API quota or rate limit exceeded. "
            "Check your API usage."
        )

    elif str(error_code) == "503":

        st.warning(
            "Gemini is temporarily unavailable. "
            "Try again later."
        )

    else:

        st.info(
            "Check the VS Code terminal for the "
            "complete error details."
        )


# ==========================================
# DISPLAY LIST
# ==========================================

def display_list(title, items):

    if not items:
        return

    st.markdown(f"**{title}**")

    for item in items:

        st.write(f"- {item}")


# ==========================================
# DISPLAY PERSONALIZATION PROFILE
# ==========================================

def display_profile(
    analysis,
    job_match,
    approved_projects,
    performance
):

    job_match = job_match or {}

    performance = performance or {}

    st.subheader(
        "Your Preparation Profile"
    )

    st.markdown(

        "**Target Role:** "

        + job_match.get(
            "target_role",
            "General Placement Preparation"
        )
    )

    competencies = analysis.get(
        "competencies", []
    )

    gaps = job_match.get(
        "potential_skill_gaps", []
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Resume Competencies",

        len(competencies)
    )

    col2.metric(

        "Potential Skill Gaps",

        len(gaps)
    )

    col3.metric(

        "Approved Projects",

        len(approved_projects)
    )

    col4.metric(

        "Evaluated Answers",

        performance.get(
            "total_evaluated_answers", 0
        )
    )

    with st.expander(
        "Detected Resume Skills"
    ):

        if not competencies:

            st.info(
                "No competencies were extracted."
            )

        for item in competencies:

            if isinstance(item, dict):

                st.write(

                    "- "

                    + item.get(
                        "name",
                        str(item)
                    )
                )

            else:

                st.write(f"- {item}")

    with st.expander("Skill Gaps"):

        if gaps:

            for gap in gaps:

                st.write(gap)

        else:

            st.info(

                "No job-specific skill gaps available."
            )

    with st.expander(
        "Interview Performance"
    ):

        average = performance.get(
            "average_score"
        )

        if average is not None:

            st.metric(

                "Independent Average Score",

                f"{average:.1f}%"
            )

        else:

            st.info(

                "Complete an interview assessment "
                "to improve personalization."
            )

        display_list(

            "High Priority Topics",

            performance.get(
                "high_priority_topics", []
            )
        )

        display_list(

            "Medium Priority Topics",

            performance.get(
                "medium_priority_topics", []
            )
        )

        display_list(

            "Low Priority Topics",

            performance.get(
                "low_priority_topics", []
            )
        )


# ==========================================
# DISPLAY INDIVIDUAL LEARNING TOPIC
# ==========================================

def display_learning_topic(topic):

    with st.container(border=True):

        st.subheader(topic["topic"])

        st.caption(topic["subject"])

        col1, col2, col3 = st.columns(3)

        col1.metric(

            "Priority",

            topic["priority"]
        )

        col2.metric(

            "Difficulty",

            topic["difficulty"]
        )

        col3.metric(

            "Estimated Study Time",

            f"{topic['estimated_hours']} hrs"
        )

        st.markdown(

            f"**Current Level:** "

            f"{topic['current_level']}"
        )

        st.markdown(
            "**Why You Should Study This**"
        )

        st.write(topic["reason"])

        if topic["priority"] == "High":

            st.error(
                "High Preparation Priority"
            )

        elif topic["priority"] == "Medium":

            st.warning(
                "Medium Preparation Priority"
            )

        else:

            st.info(
                "Low Preparation Priority"
            )

        with st.expander(
            "Supporting Evidence"
        ):

            display_list(

                "Evidence Used",

                topic.get(
                    "supporting_evidence", []
                )
            )

        with st.expander(
            "Learning Objectives"
        ):

            display_list(

                "What You Need to Learn",

                topic.get(
                    "learning_objectives", []
                )
            )

        with st.expander(
            "AI-Generated Study Notes"
        ):

            display_list(

                "Important Concepts",

                topic.get(
                    "study_notes", []
                )
            )

        with st.expander(
            "Practical Exercises"
        ):

            display_list(

                "Practice Tasks",

                topic.get(
                    "practice_tasks", []
                )
            )

        with st.expander(
            "Completion Criteria"
        ):

            display_list(

                "You Should Be Able To",

                topic.get(
                    "completion_criteria", []
                )
            )

        resources = topic.get(
            "resources", []
        )

        search_links = topic.get(
            "search_links", []
        )

        with st.expander(
            "Learning Resources"
        ):

            if resources:

                st.markdown(
                    "**Retrieved References**"
                )

                for resource in resources:

                    st.link_button(

                        f"{resource['title']} "

                        f"({resource['source']})",

                        resource["url"]
                    )

            else:

                st.info(

                    "No direct learning references "
                    "have been retrieved for "
                    "this topic."
                )

            if search_links:

                st.markdown(
                    "**Find Additional Materials**"
                )

                for resource in search_links:

                    st.link_button(

                        resource["title"],

                        resource["url"]
                    )

                st.caption(

                    "These open educational searches, "
                    "not individually verified tutorials."
                )


# ==========================================
# DISPLAY COMPLETE RESOURCE PLAN
# ==========================================

def display_resource_plan(
    plan,
    prefix
):

    st.subheader(
        "Your Personalized Study Plan"
    )

    st.write(

        plan.get(
            "preparation_summary", ""
        )
    )

    topics = plan.get(
        "topics", []
    )

    high_priority = [

        topic

        for topic in topics

        if topic["priority"] == "High"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Learning Topics",

        len(topics)
    )

    col2.metric(

        "High Priority Topics",

        len(high_priority)
    )

    col3.metric(

        "Estimated Study Hours",

        plan.get(
            "total_estimated_hours", 0
        )
    )

    subjects = sorted({

        topic["subject"]

        for topic in topics
    })

    col1, col2 = st.columns(2)

    selected_subject = col1.selectbox(

        "Filter by Subject",

        ["All Subjects"] + subjects,

        key=f"{prefix}_subject"
    )

    selected_priority = col2.selectbox(

        "Filter by Priority",

        [
            "All Priorities",
            "High",
            "Medium",
            "Low"
        ],

        key=f"{prefix}_priority"
    )

    filtered_topics = []

    for topic in topics:

        subject_match = (

            selected_subject == "All Subjects"

            or topic["subject"] == selected_subject
        )

        priority_match = (

            selected_priority == "All Priorities"

            or topic["priority"] == selected_priority
        )

        if subject_match and priority_match:

            filtered_topics.append(topic)

    if not filtered_topics:

        st.info(

            "No topics match the selected filters."
        )

    for topic in filtered_topics:

        display_learning_topic(topic)

    limitations = plan.get(
        "limitations", []
    )

    if limitations:

        with st.expander(
            "Preparation Plan Limitations"
        ):

            display_list(

                "Limitations",

                limitations
            )

    st.download_button(

        "Download Personalized Study Plan",

        data=json.dumps(

            plan,

            indent=4,

            ensure_ascii=False,

            default=str
        ),

        file_name="personalized_study_plan.json",

        mime="application/json",

        use_container_width=True,

        key=f"{prefix}_download"
    )


# ==========================================
# VALIDATE REVIEWED AI INPUT
# ==========================================

def validate_reviewed_context(
    reviewed,
    original
):

    if not isinstance(reviewed, dict):

        raise ValueError(

            "AI input must be a JSON object."
        )

    analysis = reviewed.get(
        "resume_analysis"
    )

    if (

        not isinstance(analysis, dict)

        or not analysis
    ):

        raise ValueError(

            "A valid resume analysis is required."
        )

    for field in [

        "job_match",

        "interview_performance"
    ]:

        if not isinstance(

            reviewed.get(field, {}),

            dict
        ):

            raise ValueError(

                f"Invalid {field}."
            )

    projects = reviewed.get(

        "approved_github_projects",

        []
    )

    if not isinstance(projects, list):

        raise ValueError(

            "Invalid approved project list."
        )

    approved_titles = {

        item["project_title"]

        for item in original[
            "approved_github_projects"
        ]
    }

    seen_titles = set()

    validated_projects = []

    for project in projects:

        if not isinstance(project, dict):

            raise ValueError(

                "Invalid project record."
            )

        title = project.get(
            "project_title"
        )

        if (

            title not in approved_titles

            or title in seen_titles
        ):

            raise ValueError(

                "Only previously approved projects "
                "can be used."
            )

        seen_titles.add(title)

        validated_projects.append({

            "project_title":
                title,

            "approved_description":
                project.get(
                    "approved_description", ""
                ),

            "confirmed_contribution":
                project.get(
                    "confirmed_contribution", ""
                )
        })

    return {

        "target_role":
            original["target_role"],

        "resume_analysis":
            analysis,

        "job_match":
            reviewed.get(
                "job_match", {}
            ),

        "approved_github_projects":
            validated_projects,

        "interview_performance":
            reviewed.get(
                "interview_performance", {}
            )
    }


# ==========================================
# MAIN RESOURCE MODULE
# ==========================================

def render_resource_module(
    resume,
    analysis,
    job_match=None
):

    init_resource_db()

    init_interview_db()

    st.title(
        "📚 Personalized Placement Resources"
    )

    st.write(

        "Your learning materials are generated "
        "from your resume, skill gaps, target job "
        "and interview performance."
    )

    if not resume:

        st.warning(
            "Upload your resume first."
        )

        return

    if not analysis:

        st.warning(

            "Complete resume analysis before "
            "generating study resources."
        )

        return

    approved_projects = load_approved_projects(

        resume,

        analysis,

        job_match
    )

    context_hash = get_interview_context(

        resume=resume,

        analysis=analysis,

        job_match=job_match,

        approved_projects=approved_projects
    )

    target_role = (

        job_match["target_role"]

        if job_match

        else "General Placement Preparation"
    )

    performance = get_previous_interview_performance(

        resume_id=resume["id"],

        context_hash=context_hash,

        target_role=target_role

    ) or {}

    context = prepare_resource_context(

        resume_analysis=analysis,

        job_match=job_match,

        approved_projects=approved_projects,

        interview_performance=performance
    )

    source_hash = get_resource_source_hash(
        context
    )

    prefix = (

        f"resources_{resume['id']}_"

        f"{context_hash[:16]}"
    )

    saved = get_latest_resource_plan(

        resume["id"],

        context_hash
    )

    generate_tab, study_tab, history_tab = st.tabs([

        "✨ Generate Resources",

        "📖 My Study Plan",

        "🕒 Saved Plans"
    ])


    # ======================================
    # GENERATE RESOURCES TAB
    # ======================================

    with generate_tab:

        display_profile(

            analysis,

            job_match,

            approved_projects,

            performance
        )

        st.divider()

        number_of_topics = st.slider(

            "Maximum Number of Learning Topics",

            min_value=3,

            max_value=12,

            value=6,

            key=f"{prefix}_topic_count"
        )

        payload = json.dumps(

            context,

            indent=2,

            ensure_ascii=False,

            default=str
        )

        with st.expander(
            "Review and Redact AI Input"
        ):

            st.warning(

                "Remove personal details, credentials "
                "and sensitive information before "
                "sending the profile to Gemini."
            )

            reviewed_payload = st.text_area(

                "Personalization Data",

                value=payload,

                height=350,

                key=(

                    f"{prefix}_payload_"

                    f"{source_hash}"
                )
            )

        consent_hash = get_resource_source_hash({

            "payload":
                reviewed_payload,

            "number_of_topics":
                number_of_topics
        })

        consent = st.checkbox(

            "I reviewed the information and "
            "consent to AI processing.",

            key=f"{prefix}_consent_{consent_hash}"
        )

        if st.button(

            "Generate Personalized Study Resources",

            type="primary",

            disabled=not consent,

            use_container_width=True,

            key=f"{prefix}_generate"
        ):

            # Validate user input separately from
            # Gemini generation.

            try:

                reviewed = json.loads(
                    reviewed_payload
                )

                validated_context = (
                    validate_reviewed_context(

                        reviewed,

                        context
                    )
                )

            except (
                ValueError,
                KeyError,
                TypeError
            ) as error:

                st.error(

                    f"Invalid input: {error}"
                )

            else:

                # ==================================
                # AI GENERATION AND ERROR DIAGNOSTICS
                # ==================================

                try:

                    print(

                        "\nStarting Personalized "
                        "Resource Generation...",

                        flush=True
                    )

                    print(

                        f"Requested Topics: "
                        f"{number_of_topics}",

                        flush=True
                    )

                    with st.spinner(

                        "Analyzing your skills, "
                        "job requirements and "
                        "interview performance..."
                    ):

                        plan = generate_study_resources(

                            context=validated_context,

                            number_of_topics=number_of_topics
                        )

                    if (

                        not isinstance(plan, dict)

                        or not plan.get("topics")
                    ):

                        raise ValueError(

                            "The agent did not return "
                            "a valid study plan."
                        )

                except Exception as error:

                    display_generation_error(error)

                else:

                    try:

                        save_resource_plan(

                            resume_id=resume["id"],

                            context_hash=context_hash,

                            source_hash=source_hash,

                            plan=plan
                        )

                        saved = get_latest_resource_plan(

                            resume["id"],

                            context_hash
                        )

                        print(

                            "\nRESOURCE GENERATION "
                            "SUCCESSFUL",

                            flush=True
                        )

                        print(

                            f"Generated Topics: "

                            f"{len(plan['topics'])}",

                            flush=True
                        )

                        st.success(

                            "Personalized study plan "
                            "generated successfully. "
                            "Open the My Study Plan tab."
                        )

                    except Exception as error:

                        st.error(

                            "The study plan was generated "
                            "but could not be saved."
                        )

                        print(

                            "RESOURCE DATABASE ERROR:",

                            str(error),

                            flush=True
                        )

                        st.download_button(

                            "Download Unsaved Study Plan",

                            data=json.dumps(

                                plan,

                                indent=4,

                                ensure_ascii=False,

                                default=str
                            ),

                            file_name=(
                                "unsaved_study_plan.json"
                            ),

                            mime="application/json",

                            key=f"{prefix}_unsaved_plan"
                        )


    # ======================================
    # MY STUDY PLAN TAB
    # ======================================

    with study_tab:

        if not saved:

            st.info(

                "Generate personalized resources "
                "to view your study plan."
            )

        else:

            plan = saved["plan"]

            if saved["source_hash"] != source_hash:

                st.warning(

                    "Your preparation profile or "
                    "interview performance has changed. "
                    "Regenerate the plan to include "
                    "the latest evidence."
                )

            st.caption(

                f"Last updated: {saved['updated_at']}"
            )

            with st.expander(

                "Find Relevant Online Learning Materials"
            ):

                st.write(

                    "Review the educational search "
                    "queries before retrieving "
                    "public references."
                )

                reviewed_queries = {}

                for topic in plan["topics"]:

                    topic_id = topic["topic_id"]

                    topic_hash = get_resource_source_hash({

                        "topic":
                            topic["topic"],

                        "learning":
                            topic["learning_query"],

                        "practice":
                            topic["practice_query"]
                    })

                    st.markdown(

                        f"**{topic['topic']}**"
                    )

                    learning_query = st.text_input(

                        "Learning Search Query",

                        value=topic["learning_query"],

                        max_chars=200,

                        key=(

                            f"{prefix}_{topic_id}_"

                            f"learn_{topic_hash}"
                        )
                    )

                    practice_query = st.text_input(

                        "Practice Search Query",

                        value=topic["practice_query"],

                        max_chars=200,

                        key=(

                            f"{prefix}_{topic_id}_"

                            f"practice_{topic_hash}"
                        )
                    )

                    reviewed_queries[topic_id] = {

                        "learning_query":
                            learning_query,

                        "practice_query":
                            practice_query
                    }

                queries_hash = get_resource_source_hash(

                    reviewed_queries
                )

                search_consent = st.checkbox(

                    "These queries contain only "
                    "educational terms and are "
                    "safe to search publicly.",

                    key=(

                        f"{prefix}_search_consent_"

                        f"{queries_hash}"
                    )
                )

                if st.button(

                    "Retrieve Learning Materials",

                    disabled=not search_consent,

                    type="primary",

                    key=f"{prefix}_retrieve"
                ):

                    try:

                        with st.spinner(

                            "Finding relevant public "
                            "learning references..."
                        ):

                            updated_plan = (
                                retrieve_learning_resources(

                                    plan=plan,

                                    reviewed_queries=reviewed_queries
                                )
                            )

                            save_resource_plan(

                                resume_id=resume["id"],

                                context_hash=context_hash,

                                source_hash=saved[
                                    "source_hash"
                                ],

                                plan=updated_plan
                            )

                            plan = updated_plan

                        st.success(

                            "Resource retrieval completed. "
                            "Check each learning topic."
                        )

                    except Exception as error:

                        st.error(

                            "Resource retrieval failed: "

                            + type(error).__name__
                        )

                        print(

                            "\nRESOURCE RETRIEVAL ERROR:",

                            str(error),

                            flush=True
                        )

            if plan.get(
                "retrieval_errors"
            ):

                st.warning(

                    "Some public reference searches "
                    "failed. Alternative educational "
                    "search links are still available."
                )

            display_resource_plan(

                plan,

                prefix
            )


    # ======================================
    # SAVED PLANS TAB
    # ======================================

    with history_tab:

        history = get_resource_history(

            resume["id"]
        )

        if not history:

            st.info(

                "No saved study plans available."
            )

        else:

            st.subheader(

                "Saved Preparation Plans"
            )

            st.dataframe(

                [

                    {

                        "Target Role":
                            item["target_role"],

                        "Learning Topics":
                            item["total_topics"],

                        "Estimated Hours":
                            item["estimated_hours"],

                        "Updated":
                            item["updated_at"]
                    }

                    for item in history
                ],

                hide_index=True,

                use_container_width=True
            )

            history_map = {

                item["context_hash"]: item

                for item in history
            }

            selected_context = st.selectbox(

                "Select Saved Plan",

                list(history_map),

                format_func=lambda value: (

                    history_map[value]["target_role"]

                    + " | "

                    + history_map[value]["updated_at"]
                ),

                key=f"{prefix}_history_select"
            )

            selected = history_map[
                selected_context
            ]

            st.write(

                selected["plan"].get(

                    "preparation_summary", ""
                )
            )

            st.download_button(

                "Download Saved Study Plan",

                data=json.dumps(

                    selected["plan"],

                    indent=4,

                    ensure_ascii=False,

                    default=str
                ),

                file_name="saved_study_plan.json",

                mime="application/json",

                key=f"{prefix}_history_download"
            )

            with st.expander(
                "Delete Saved Plan"
            ):

                st.warning(

                    "The selected saved study plan "
                    "will be permanently removed."
                )

                confirmation = st.checkbox(

                    "Confirm deletion",

                    key=(

                        f"{prefix}_delete_"

                        f"{selected_context}"
                    )
                )

                if st.button(

                    "Delete Study Plan",

                    disabled=not confirmation,

                    key=f"{prefix}_delete_button"
                ):

                    try:

                        delete_resource_plan(

                            resume_id=resume["id"],

                            context_hash=selected_context
                        )

                        st.rerun()

                    except Exception as error:

                        st.error(

                            "Unable to delete the "
                            "selected study plan."
                        )

                        print(

                            "RESOURCE DELETION ERROR:",

                            str(error),

                            flush=True
                        )