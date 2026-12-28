import json
import re

import streamlit as st

from progress_database import (
    init_progress_db,
    save_day_progress,
    get_task_progress,
    get_progress_summary,
    get_progress_history,
    delete_roadmap_progress
)

from roadmap_database import (
    get_latest_roadmap
)

from interview_database import (
    init_interview_db,
    get_interview_context,
    get_previous_interview_performance
)

from modules.interview_module import (
    load_approved_projects
)

from modules.roadmap_module import (
    format_minutes
)


STATUSES = [
    "Not Started",
    "In Progress",
    "Completed"
]


# ==========================================
# NORMALIZE TOPIC NAMES
# ==========================================

def normalize_topic(topic):

    return " ".join(
        re.sub(
            r"[^a-z0-9\s]",
            " ",
            str(topic).casefold()
        ).split()
    )


# ==========================================
# DISPLAY PROGRESS OVERVIEW
# ==========================================

def display_progress_overview(summary):

    st.subheader("Personalized Preparation Progress")

    if not summary:

        st.info(
            "Generate a personalized preparation "
            "roadmap to start progress tracking."
        )

        return

    completion = summary["completion_percentage"]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Overall Progress",
        f"{completion:.1f}%"
    )

    col2.metric(
        "Completed Tasks",
        f"{summary['completed_tasks']}/"
        f"{summary['total_tasks']}"
    )

    col3.metric(
        "Completed Study Days",
        f"{summary['completed_days']}/"
        f"{summary['active_days']}"
    )

    col4.metric(
        "Recorded Study Time",
        format_minutes(summary["actual_study_minutes"])
    )

    st.progress(
        max(
            0.0,
            min(1.0, completion / 100)
        )
    )

    st.caption(
        "Progress is calculated using the scheduled "
        "duration of tasks marked as completed. "
        "It represents self-reported activity completion, "
        "not verified skill mastery."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Completed",
        summary["completed_tasks"]
    )

    col2.metric(
        "In Progress",
        summary["in_progress_tasks"]
    )

    col3.metric(
        "Not Started",
        summary["not_started_tasks"]
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Completed Scheduled Time",
        format_minutes(
            summary["completed_planned_minutes"]
        )
    )

    col2.metric(
        "Remaining Scheduled Time",
        format_minutes(
            summary["remaining_planned_minutes"]
        )
    )

    if summary["total_tasks"] > 0 and completion == 100:

        st.success(
            "All scheduled roadmap tasks are marked complete. "
            "Use interview reassessment to test your understanding."
        )


# ==========================================
# DISPLAY DAILY PROGRESS
# ==========================================

def display_daily_progress(summary):

    st.subheader("Daily Preparation Progress")

    active_days = [
        day
        for day in summary["daily_progress"]
        if not day["is_buffer_day"]
    ]

    if not active_days:

        st.info("No scheduled preparation activities.")

        return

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

    st.dataframe(
        [
            {
                "Day": day["day"],

                "Completed Tasks": (
                    f"{day['completed_tasks']}/"
                    f"{day['total_tasks']}"
                ),

                "Planned Time": format_minutes(
                    day["planned_minutes"]
                ),

                "Recorded Time": format_minutes(
                    day["actual_minutes"]
                ),

                "Completion (%)":
                    day["completion_percentage"]
            }
            for day in active_days
        ],
        hide_index=True,
        use_container_width=True
    )


# ==========================================
# DISPLAY TOPIC-WISE PROGRESS
# ==========================================

def display_topic_progress(summary):

    st.subheader("Topic-wise Learning Progress")

    for topic in summary["topic_progress"]:

        with st.container(border=True):

            st.markdown(
                f"**{topic['topic']}**"
            )

            st.caption(
                f"{topic['priority']} Priority"
            )

            if topic["status"] == "Not Scheduled":

                st.warning(
                    "Not scheduled in the current roadmap."
                )

                continue

            completion = topic["completion_percentage"]

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Progress",
                f"{completion:.1f}%"
            )

            col2.metric(
                "Tasks Completed",
                f"{topic['completed_tasks']}/"
                f"{topic['total_tasks']}"
            )

            col3.metric(
                "Recorded Study Time",
                format_minutes(topic["actual_minutes"])
            )

            st.progress(completion / 100)

            if topic["status"] == "Completed":

                st.success("Scheduled activities completed")

            elif topic["status"] == "In Progress":

                st.warning("Learning in progress")

            else:

                st.info("Not started")

            if topic["deferred_minutes"] > 0:

                st.caption(
                    "Additional learning time deferred: "
                    + format_minutes(
                        topic["deferred_minutes"]
                    )
                )


# ==========================================
# TRACK INDIVIDUAL ROADMAP TASKS
# ==========================================

def render_task_tracker(
    resume,
    context_hash,
    roadmap,
    prefix
):

    st.subheader("Track Daily Preparation Tasks")

    days = roadmap.get("days", [])

    if not days:

        st.info("No preparation days available.")

        return

    day_map = {
        day["day"]: day
        for day in days
    }

    progress_records = get_task_progress(
        resume_id=resume["id"],
        context_hash=context_hash,
        roadmap_id=roadmap["roadmap_id"]
    )

    selected_day_number = st.selectbox(
        "Select Preparation Day",
        options=list(day_map.keys()),
        format_func=lambda number: (
            f"Day {number} | "
            f"{format_minutes(day_map[number]['planned_minutes'])}"
        ),
        key=f"{prefix}_task_day"
    )

    day = day_map[selected_day_number]

    if not day["tasks"]:

        st.info(
            "This is a buffer day. Use it for "
            "revision, practice or rest."
        )

        return

    st.caption(
        "Enter cumulative actual study minutes for each task. "
        "Enter 0 if study time was not recorded."
    )

    with st.form(
        f"{prefix}_day_form_{selected_day_number}"
    ):

        updates = {}

        for index, task in enumerate(
            day["tasks"],
            start=1
        ):

            task_id = task["task_id"]

            regular_record = progress_records.get(
                task_id, {}
            )

            previous_status = regular_record.get(
                "status", "Not Started"
            )

            task_prefix = (
                f"{prefix}_{task_id}"
            )

            with st.container(border=True):

                st.markdown(
                    f"**Task {index}: {task['topic']}**"
                )

                st.write(
                    task["activity"]
                )

                st.caption(
                    f"{task['activity_type']} | "
                    f"{task['priority']} Priority | "
                    f"Scheduled: {task['duration_minutes']} min"
                )

                col1, col2 = st.columns(2)

                status = col1.selectbox(
                    "Task Status",
                    STATUSES,
                    index=STATUSES.index(previous_status),
                    key=f"{task_prefix}_status"
                )

                actual_minutes = col2.number_input(
                    "Actual Study Minutes",
                    min_value=0,
                    max_value=1440,
                    value=int(
                        regular_record.get("actual_minutes", 0)
                    ),
                    step=5,
                    key=f"{task_prefix}_minutes"
                )

                notes = st.text_area(
                    "Learning Notes or Difficulties",
                    value=regular_record.get("notes", ""),
                    height=80,
                    max_chars=500,
                    key=f"{task_prefix}_notes"
                )

                updates[task_id] = {
                    "status": status,
                    "actual_minutes": actual_minutes,
                    "notes": notes
                }

        save = st.form_submit_button(
            "Save Daily Progress",
            type="primary",
            use_container_width=True
        )

        if save:

            try:

                save_day_progress(
                    resume_id=resume["id"],
                    context_hash=context_hash,
                    roadmap=roadmap,
                    day_number=selected_day_number,
                    updates=updates
                )

                st.session_state[
                    f"{prefix}_saved"
                ] = True

                st.rerun()

            except ValueError as error:

                st.error(str(error))

            except Exception as error:

                st.error(
                    f"Unable to save progress: "
                    f"{type(error).__name__}"
                )

    if st.session_state.pop(
        f"{prefix}_saved", False
    ):

        st.success("Daily preparation progress saved.")


# ==========================================
# ASSESSMENT-BASED RECOMMENDATIONS
# ==========================================

def display_assessment_guidance(
    summary,
    performance
):

    st.subheader("Adaptive Preparation Recommendations")

    performance = performance or {}

    evaluated_answers = performance.get(
        "total_evaluated_answers", 0
    )

    average_score = performance.get(
        "average_score"
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Independent Evaluations",
        evaluated_answers
    )

    col2.metric(
        "Independent Practice Average",
        f"{average_score:.1f}%"
        if average_score is not None
        else "Not evaluated"
    )

    st.caption(
        "Interview scores are kept separate from "
        "self-reported study completion."
    )

    pending_topics = [

        topic

        for topic in summary["topic_progress"]

        if topic["priority"] == "High"

        and topic["status"] in [
            "Not Started",
            "In Progress"
        ]
    ]

    if pending_topics:

        st.markdown("**Pending High-Priority Learning**")

        for topic in pending_topics:

            remaining = max(
                0,
                topic["planned_minutes"]
                - topic["completed_minutes"]
            )

            with st.container(border=True):

                st.warning(topic["topic"])

                st.write(
                    "Remaining scheduled study time: "
                    + format_minutes(remaining)
                )

    deferred_topics = [
        topic
        for topic in summary["topic_progress"]
        if topic["deferred_minutes"] > 0
    ]

    if deferred_topics:

        st.markdown("**Deferred Learning Requirements**")

        for topic in deferred_topics:

            st.write(
                f"- {topic['topic']}: "
                f"{format_minutes(topic['deferred_minutes'])}"
            )

    topic_performance = performance.get(
        "topic_performance", []
    )

    if not topic_performance:

        st.info(
            "Complete an independent interview assessment "
            "to identify knowledge gaps."
        )

        return

    st.subheader("Interview-Based Topic Performance")

    st.dataframe(
        [
            {
                "Topic": item["topic"],

                "Average Score": item["average_score"],

                "Questions Attempted":
                    item["questions_attempted"],

                "Preparation Priority":
                    item["preparation_priority"],

                "Limited Evidence":
                    bool(item.get("limited_evidence"))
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

            "Average Score": [
                item["average_score"]
                for item in topic_performance
            ]
        },
        x="Topic",
        y="Average Score"
    )

    weak_topics = [
        item
        for item in topic_performance
        if item["preparation_priority"] == "High"
    ]

    completed_topic_names = {

        normalize_topic(topic["topic"])

        for topic in summary["topic_progress"]

        if topic["status"] == "Completed"
    }

    weak_after_study = [
        item
        for item in weak_topics
        if normalize_topic(item["topic"])
        in completed_topic_names
    ]

    if weak_after_study:

        st.subheader(
            "Completed Study Topics Requiring Reassessment"
        )

        for item in weak_after_study:

            with st.container(border=True):

                st.warning(item["topic"])

                st.write(
                    f"Independent practice average: "
                    f"{item['average_score']:.1f}%"
                )

                st.write(
                    "Scheduled study activities are marked "
                    "complete, but the available assessment "
                    "evidence identifies this as a priority. "
                    "Reassess the topic before considering "
                    "it mastered."
                )

                if item.get("limited_evidence"):

                    st.caption(
                        "Limited assessment evidence is available."
                    )

    if weak_topics:

        st.markdown("**Recommended Interview Preparation**")

        for item in weak_topics:

            st.write(
                f"- {item['topic']} — "
                f"{item['average_score']:.1f}%"
            )

        st.info(
            "Use Adaptive Reassessment in Interview "
            "Preparation. After new assessments, regenerate "
            "Study Resources and the Preparation Roadmap "
            "if your learning priorities have changed."
        )

    else:

        st.info(
            "No high-priority topics have been identified "
            "from the available independent assessments."
        )

    st.caption(
        "Topic comparisons use normalized exact topic names. "
        "Different names for related concepts may remain "
        "unmatched. Historical assessment averages do not "
        "necessarily measure performance after study."
    )


# ==========================================
# DISPLAY PROGRESS HISTORY
# ==========================================

def display_progress_history(
    resume,
    current_roadmap_id,
    prefix
):

    st.subheader("Saved Preparation Progress")

    history = get_progress_history(
        resume["id"]
    )

    if not history:

        st.info("No saved preparation progress.")

        return

    st.dataframe(
        [
            {
                "Target Role":
                    item["roadmap"]["target_role"],

                "Preparation Days":
                    item["roadmap"]["duration_days"],

                "Completion (%)":
                    item["summary"]["completion_percentage"],

                "Completed Tasks":
                    item["summary"]["completed_tasks"],

                "Study Time": format_minutes(
                    item["summary"]["actual_study_minutes"]
                ),

                "Roadmap":
                    "Current"
                    if item["roadmap_id"] == current_roadmap_id
                    else "Previous",

                "Updated":
                    item["updated_at"]
            }
            for item in history
        ],
        hide_index=True,
        use_container_width=True
    )

    history_map = {
        item["roadmap_id"]: item
        for item in history
    }

    selected_id = st.selectbox(
        "Select Saved Progress",
        options=list(history_map.keys()),
        format_func=lambda roadmap_id: (
            f"{history_map[roadmap_id]['roadmap']['target_role']} | "
            f"{history_map[roadmap_id]['updated_at']}"
        ),
        key=f"{prefix}_history_select"
    )

    selected = history_map[selected_id]

    selected_summary = selected["summary"]

    st.metric(
        "Saved Preparation Progress",
        f"{selected_summary['completion_percentage']:.1f}%"
    )

    st.download_button(
        "Download Saved Progress Report",
        data=json.dumps(
            selected_summary,
            indent=4,
            ensure_ascii=False,
            default=str
        ),
        file_name="saved_preparation_progress.json",
        mime="application/json",
        key=f"{prefix}_history_download"
    )

    with st.expander("Delete Saved Progress"):

        st.warning(
            "This removes the selected roadmap's saved "
            "completion records and learning notes."
        )

        confirmed = st.checkbox(
            "Confirm deletion",
            key=f"{prefix}_delete_{selected_id}"
        )

        if st.button(
            "Delete Saved Progress",
            disabled=not confirmed,
            key=f"{prefix}_delete_button"
        ):

            delete_roadmap_progress(
                resume_id=resume["id"],
                roadmap_id=selected_id
            )

            # Clear cached task widgets for the deleted plan.

            for key in list(st.session_state.keys()):

                if key.startswith(
                    f"progress_{resume['id']}_{selected_id}_"
                ):

                    del st.session_state[key]

            st.rerun()


# ==========================================
# MAIN PROGRESS MODULE
# ==========================================

def render_progress_module(
    resume,
    analysis,
    job_match=None,
    roadmap_is_outdated=False
):

    init_progress_db()

    init_interview_db()

    st.title("📊 Intelligent Progress Tracker")

    st.write(
        "Track your personalized preparation activities, "
        "monitor study completion and identify topics "
        "requiring additional interview practice."
    )

    if not resume or not analysis:

        st.warning(
            "Upload and analyze your resume first."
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

    roadmap_record = get_latest_roadmap(
        resume_id=resume["id"],
        context_hash=context_hash
    )

    roadmap = (
        roadmap_record["roadmap"]
        if roadmap_record
        else None
    )

    summary = (
        get_progress_summary(
            resume_id=resume["id"],
            context_hash=context_hash,
            roadmap=roadmap
        )
        if roadmap
        else None
    )

    roadmap_id = (
        roadmap["roadmap_id"]
        if roadmap
        else "no_roadmap"
    )

    prefix = (
        f"progress_{resume['id']}_{roadmap_id}"
    )

    if roadmap_is_outdated:

        st.warning(
            "The current roadmap may require updating "
            "because your preparation profile has changed. "
            "Existing task records remain saved."
        )

    overview_tab, tasks_tab, assessment_tab, history_tab = (
        st.tabs([
            "📊 Progress Overview",
            "✅ Track Activities",
            "🧠 Assessment Guidance",
            "🕒 Progress History"
        ])
    )

    # ======================================
    # OVERVIEW
    # ======================================

    with overview_tab:

        if not summary:

            st.info(
                "Generate a personalized roadmap "
                "before tracking your preparation."
            )

        else:

            display_progress_overview(summary)

            st.divider()

            display_daily_progress(summary)

            st.divider()

            display_topic_progress(summary)

            report = {
                "target_role": target_role,
                "roadmap_outdated": roadmap_is_outdated,
                "progress": summary,
                "independent_interview_performance":
                    performance
            }

            st.download_button(
                "Download Preparation Progress Report",
                data=json.dumps(
                    report,
                    indent=4,
                    ensure_ascii=False,
                    default=str
                ),
                file_name="preparation_progress_report.json",
                mime="application/json",
                use_container_width=True,
                key=f"{prefix}_download"
            )

    # ======================================
    # TASK COMPLETION
    # ======================================

    with tasks_tab:

        if not roadmap:

            st.info(
                "Generate a preparation roadmap first."
            )

        else:

            render_task_tracker(
                resume=resume,
                context_hash=context_hash,
                roadmap=roadmap,
                prefix=prefix
            )

    # ======================================
    # ADAPTIVE ASSESSMENT GUIDANCE
    # ======================================

    with assessment_tab:

        if not summary:

            st.info(
                "Generate a roadmap to compare your "
                "learning activities and assessment performance."
            )

        else:

            display_assessment_guidance(
                summary,
                performance
            )

    # ======================================
    # SAVED PROGRESS
    # ======================================

    with history_tab:

        display_progress_history(
            resume=resume,
            current_roadmap_id=roadmap_id,
            prefix=prefix
        )