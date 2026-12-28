import json

import streamlit as st

from agents.roadmap_agent import (

    prepare_roadmap_context,

    generate_preparation_roadmap
)

from roadmap_database import (

    init_roadmap_db,

    save_roadmap,

    get_latest_roadmap,

    get_roadmap_history,

    delete_roadmap
)

from resource_database import (

    get_latest_resource_plan,

    get_resource_source_hash
)

from interview_database import (

    init_interview_db,

    get_interview_context,

    get_previous_interview_performance
)

from modules.interview_module import (

    load_approved_projects
)

from modules.resource_module import (

    validate_reviewed_context,

    display_generation_error
)


# ==========================================
# FORMAT STUDY TIME
# ==========================================

def format_minutes(minutes):

    hours, remaining = divmod(

        int(minutes),

        60
    )

    if hours == 0:

        return f"{remaining} min"

    if remaining == 0:

        return f"{hours} hrs"

    return f"{hours} hrs {remaining} min"


# ==========================================
# VALIDATE REVIEWED CONTEXT
# ==========================================

def validate_roadmap_context(

    reviewed,

    original
):

    validated = validate_reviewed_context(

        reviewed,

        original
    )

    topics = reviewed.get(
        "study_topics", []
    )

    if not isinstance(topics, list) or not topics:

        raise ValueError(

            "At least one valid study topic is required."
        )

    original_topics = {

        topic["topic_id"]: topic

        for topic in original["study_topics"]
    }

    validated_topics = []

    seen_ids = set()

    for topic in topics:

        if not isinstance(topic, dict):

            raise ValueError(

                "Invalid study topic."
            )

        topic_id = topic.get(
            "topic_id"
        )

        if topic_id not in original_topics:

            raise ValueError(

                "Unknown study topic ID."
            )

        if topic_id in seen_ids:

            raise ValueError(

                "Duplicate study topic ID."
            )

        original_topic = original_topics[topic_id]

        if topic.get("topic") != original_topic["topic"]:

            raise ValueError(

                "Topic names must match the saved "
                "study plan. Remove sensitive topics "
                "instead of renaming them here."
            )

        seen_ids.add(topic_id)

        clean_topic = {

            field: topic[field]

            for field in original_topic

            if field in topic
        }

        clean_topic["estimated_hours"] = (

            original_topic["estimated_hours"]
        )

        clean_topic["subject"] = topic.get(

            "subject",

            "General Preparation"
        )

        validated_topics.append(clean_topic)

    validated["study_topics"] = validated_topics

    return validated


# ==========================================
# DISPLAY ROADMAP SUMMARY
# ==========================================

def display_roadmap_summary(roadmap):

    st.subheader(

        "Personalized Preparation Overview"
    )

    st.markdown(

        f"**Target Role:** "

        f"{roadmap['target_role']}"
    )

    st.write(

        roadmap["preparation_strategy"]
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(

        "Preparation Days",

        roadmap["duration_days"]
    )

    col2.metric(

        "Available Hours",

        format_minutes(
            roadmap["available_minutes"]
        )
    )

    col3.metric(

        "Scheduled Study Time",

        format_minutes(
            roadmap["planned_minutes"]
        )
    )

    col4.metric(

        "Learning Coverage",

        f"{roadmap['coverage_percentage']:.1f}%"
    )

    st.progress(

        max(

            0.0,

            min(

                1.0,

                roadmap["coverage_percentage"] / 100
            )
        )
    )

    st.caption(

        "Learning coverage measures scheduled learning "
        "time against estimated learning requirements. "
        "It does not measure actual skill mastery."
    )

    col1, col2 = st.columns(2)

    col1.metric(

        "Unallocated Time",

        format_minutes(

            roadmap["remaining_minutes"]
        )
    )

    col2.metric(

        "Deferred Learning Time",

        format_minutes(

            roadmap["deferred_minutes"]
        )
    )

    if roadmap["deferred_minutes"] > 0:

        st.warning(

            "Your available preparation time is "
            "insufficient for the full study plan. "
            "Higher-priority topics have been "
            "allocated time first."
        )

    else:

        st.success(

            "All estimated learning requirements "
            "have been accommodated."
        )

    st.caption(

        "Up to 20% of the time budget is reserved "
        "for revision and assessment. Unallocated "
        "time remains available for additional practice."
    )


# ==========================================
# DISPLAY TOPIC ALLOCATION
# ==========================================

def display_topic_allocations(roadmap):

    st.subheader(

        "Prioritized Learning Requirements"
    )

    topics = roadmap["topic_allocations"]

    st.dataframe(

        [

            {

                "Topic":
                    topic["topic"],

                "Priority":
                    topic["priority"],

                "Required Hours":

                    round(

                        topic["estimated_minutes"] / 60,

                        2
                    ),

                "Scheduled Hours":

                    round(

                        topic["study_minutes"] / 60,

                        2
                    ),

                "Revision Hours":

                    round(

                        topic["review_minutes"] / 60,

                        2
                    ),

                "Status":
                    topic["coverage_status"]
            }

            for topic in topics
        ],

        hide_index=True,

        use_container_width=True
    )

    for topic in topics:

        with st.expander(

            f"{topic['topic']} — "

            f"{topic['priority']} Priority"
        ):

            st.write(topic["reason"])

            st.caption(

                f"Coverage: {topic['coverage_status']}"
            )

            st.markdown(

                "**Learning Activities**"
            )

            for step in topic["learning_steps"]:

                st.write(f"- {step}")

            st.markdown(

                "**Revision and Assessment**"
            )

            st.write(topic["review_task"])

            st.markdown(

                "**Completion Criteria**"
            )

            for criterion in topic.get(

                "completion_criteria", []
            ):

                st.write(f"- {criterion}")


# ==========================================
# DISPLAY DAILY SCHEDULE
# ==========================================

def display_daily_schedule(

    roadmap,

    prefix
):

    st.subheader(

        "Day-by-Day Preparation Schedule"
    )

    days = roadmap["days"]

    st.bar_chart(

        {

            "Day": [

                day["day"]

                for day in days
            ],

            "Planned Hours": [

                day["planned_hours"]

                for day in days
            ]
        },

        x="Day",

        y="Planned Hours"
    )

    selected_day = st.selectbox(

        "Select Preparation Day",

        options=days,

        format_func=lambda day: (

            f"Day {day['day']} | "

            f"{format_minutes(day['planned_minutes'])} | "

            f"{day['day_type']}"
        ),

        key=f"{prefix}_selected_day"
    )

    st.subheader(

        f"Day {selected_day['day']} Activities"
    )

    st.metric(

        "Planned Study Duration",

        format_minutes(

            selected_day["planned_minutes"]
        )
    )

    if not selected_day["tasks"]:

        st.info(

            "Buffer day. Use this time for rest, "
            "revision or additional practice as needed."
        )

    for index, task in enumerate(

        selected_day["tasks"],

        start=1
    ):

        with st.container(border=True):

            st.markdown(

                f"**Task {index}: {task['topic']}**"
            )

            col1, col2 = st.columns(2)

            col1.metric(

                "Duration",

                format_minutes(

                    task["duration_minutes"]
                )
            )

            col2.metric(

                "Priority",

                task["priority"]
            )

            st.caption(

                task["activity_type"]
            )

            st.write(

                task["activity"]
            )

    with st.expander(

        "View Complete Daily Schedule"
    ):

        for day in days:

            st.markdown(

                f"**Day {day['day']} — "

                f"{format_minutes(day['planned_minutes'])}**"
            )

            if not day["tasks"]:

                st.caption("Buffer day")

            for task in day["tasks"]:

                st.write(

                    f"- {task['topic']}: "

                    f"{task['activity']} "

                    f"({task['duration_minutes']} min)"
                )

            st.divider()


# ==========================================
# MAIN ROADMAP MODULE
# ==========================================

def render_roadmap_module(

    resume,

    analysis,

    job_match=None
):

    init_roadmap_db()

    init_interview_db()

    st.title(

        "🗓️ Adaptive Preparation Roadmap"
    )

    st.write(

        "Create a personalized daily placement "
        "preparation schedule based on your "
        "learning priorities and available time."
    )

    if not resume or not analysis:

        st.warning(

            "Complete resume analysis first."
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

    resource_record = get_latest_resource_plan(

        resume_id=resume["id"],

        context_hash=context_hash
    )

    if not resource_record:

        st.warning(

            "Generate your personalized study "
            "resources before creating a roadmap."
        )

        return

    resource_plan = resource_record["plan"]

    context = prepare_roadmap_context(

        resume_analysis=analysis,

        job_match=job_match,

        approved_projects=approved_projects,

        interview_performance=performance,

        resource_plan=resource_plan
    )

    profile_context = {

        field: value

        for field, value in context.items()

        if field != "study_topics"
    }

    current_profile_hash = (

        get_resource_source_hash(
            profile_context
        )
    )

    resource_plan_outdated = (

        resource_record["source_hash"]

        != current_profile_hash
    )

    source_hash = get_resource_source_hash(

        context
    )

    prefix = (

        f"roadmap_{resume['id']}_"

        f"{context_hash[:16]}"
    )

    saved = get_latest_roadmap(

        resume["id"],

        context_hash
    )

    generate_tab, view_tab, history_tab = st.tabs([

        "✨ Generate Roadmap",

        "🗓️ Daily Schedule",

        "🕒 Saved Roadmaps"
    ])


    # ======================================
    # GENERATE ROADMAP
    # ======================================

    with generate_tab:

        st.subheader(

            "Preparation Configuration"
        )

        st.markdown(

            f"**Target Role:** {target_role}"
        )

        if resource_plan_outdated:

            st.warning(

                "Your interview performance or profile "
                "has changed since the study resources "
                "were generated. Regenerate Study "
                "Resources before creating a new roadmap."
            )

        col1, col2 = st.columns(2)

        duration_days = col1.selectbox(

            "Available Preparation Days",

            [7, 15, 30, 60, 90],

            index=2,

            key=f"{prefix}_duration"
        )

        hours_per_day = col2.slider(

            "Available Study Hours Per Day",

            min_value=1.0,

            max_value=6.0,

            value=2.0,

            step=0.5,

            key=f"{prefix}_hours"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric(

            "Available Hours",

            duration_days * hours_per_day
        )

        col2.metric(

            "Learning Topics",

            len(context["study_topics"])
        )

        col3.metric(

            "Estimated Learning Hours",

            resource_plan[
                "total_estimated_hours"
            ]
        )

        with st.expander(

            "Personalized Learning Priorities"
        ):

            for topic in context["study_topics"]:

                st.markdown(

                    f"**{topic['topic']}**"
                )

                st.caption(

                    f"{topic['priority']} Priority | "

                    f"{topic['estimated_hours']} hours"
                )

                st.write(

                    topic.get("reason", "")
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

                "Remove personal or sensitive information "
                "before sending the profile to Gemini."
            )

            reviewed_payload = st.text_area(

                "Roadmap Personalization Data",

                value=payload,

                height=350,

                key=(

                    f"{prefix}_payload_{source_hash}"
                )
            )

        consent_hash = get_resource_source_hash({

            "payload":
                reviewed_payload,

            "days":
                duration_days,

            "hours":
                hours_per_day
        })

        consent = st.checkbox(

            "I reviewed the data and consent "
            "to AI processing.",

            key=(

                f"{prefix}_consent_{consent_hash}"
            )
        )

        if saved:

            st.caption(

                "Generating a new roadmap replaces "
                "the latest plan for this profile context."
            )

        if st.button(

            "Generate Personalized Roadmap",

            type="primary",

            disabled=(

                not consent

                or resource_plan_outdated
            ),

            use_container_width=True,

            key=f"{prefix}_generate"
        ):

            try:

                reviewed = json.loads(

                    reviewed_payload
                )

                validated_context = (
                    validate_roadmap_context(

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

                try:

                    with st.spinner(

                        "Prioritizing topics and creating "
                        "your daily preparation schedule..."
                    ):

                        roadmap = (
                            generate_preparation_roadmap(

                                context=validated_context,

                                duration_days=duration_days,

                                hours_per_day=hours_per_day
                            )
                        )

                        save_roadmap(

                            resume_id=resume["id"],

                            context_hash=context_hash,

                            source_hash=source_hash,

                            roadmap=roadmap
                        )

                    saved = get_latest_roadmap(

                        resume["id"],

                        context_hash
                    )

                    st.success(

                        "Personalized roadmap generated. "
                        "Open the Daily Schedule tab."
                    )

                except Exception as error:

                    display_generation_error(error)


    # ======================================
    # VIEW DAILY ROADMAP
    # ======================================

    with view_tab:

        if not saved:

            st.info(

                "Generate a personalized preparation "
                "roadmap first."
            )

        else:

            roadmap = saved["roadmap"]

            if (

                saved["source_hash"] != source_hash

                or resource_plan_outdated
            ):

                st.warning(

                    "Your profile or learning requirements "
                    "have changed. Generate an updated "
                    "study plan and roadmap."
                )

            display_prefix = (

                f"{prefix}_{roadmap['roadmap_id']}"
            )

            display_roadmap_summary(

                roadmap
            )

            st.divider()

            display_topic_allocations(

                roadmap
            )

            st.divider()

            display_daily_schedule(

                roadmap,

                display_prefix
            )

            limitations = roadmap.get(

                "limitations", []
            )

            if limitations:

                with st.expander(

                    "Roadmap Limitations"
                ):

                    for limitation in limitations:

                        st.write(

                            f"- {limitation}"
                        )

            st.download_button(

                "Download Preparation Roadmap",

                data=json.dumps(

                    roadmap,

                    indent=4,

                    ensure_ascii=False
                ),

                file_name="preparation_roadmap.json",

                mime="application/json",

                use_container_width=True,

                key=f"{display_prefix}_download"
            )


    # ======================================
    # SAVED ROADMAPS
    # ======================================

    with history_tab:

        history = get_roadmap_history(

            resume["id"]
        )

        if not history:

            st.info(

                "No saved roadmaps available."
            )

        else:

            st.dataframe(

                [

                    {

                        "Target Role":

                            item["target_role"],

                        "Preparation Days":

                            item["duration_days"],

                        "Daily Hours":

                            item["hours_per_day"],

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

            selected = st.selectbox(

                "Select Saved Roadmap",

                list(history_map),

                format_func=lambda value: (

                    history_map[value]["target_role"]

                    + " | "

                    + history_map[value]["updated_at"]
                ),

                key=f"{prefix}_history_select"
            )

            selected_record = history_map[
                selected
            ]

            st.write(

                selected_record["roadmap"][
                    "preparation_strategy"
                ]
            )

            st.download_button(

                "Download Saved Roadmap",

                data=json.dumps(

                    selected_record["roadmap"],

                    indent=4,

                    ensure_ascii=False
                ),

                file_name="saved_roadmap.json",

                mime="application/json",

                key=f"{prefix}_history_download"
            )

            with st.expander(

                "Delete Saved Roadmap"
            ):

                confirmation = st.checkbox(

                    "Confirm permanent deletion.",

                    key=f"{prefix}_delete_{selected}"
                )

                if st.button(

                    "Delete Roadmap",

                    disabled=not confirmation,

                    key=f"{prefix}_delete_button"
                ):

                    delete_roadmap(

                        resume_id=resume["id"],

                        context_hash=selected
                    )

                    st.rerun()