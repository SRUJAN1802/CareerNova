
import json

import streamlit as st

from optimizer_database import (
    init_optimizer_db,
    get_optimization_context,
    save_optimization,
    get_latest_optimization,
    save_optimized_resume,
    get_latest_optimized_resume,
    get_optimized_resume_history
)

from utils.resume_optimizer import (
    apply_approved_suggestions
)


# ==========================================
# DISPLAY INFORMATION REQUESTS
# ==========================================

def display_information_requests(result):

    st.subheader("Additional Information Required")

    requests = result.get(
        "information_requests",
        []
    )

    if not requests:

        st.info(
            "No additional information requested."
        )

        return

    for index, item in enumerate(
        requests,
        start=1
    ):

        with st.container(border=True):

            st.markdown(
                f"**{index}. {item['section_name']}**"
            )

            st.write(
                "**Information Needed:**",
                item["information_needed"]
            )

            st.write(
                "**Reason:**",
                item["reason"]
            )

            st.info(
                item["question_for_user"]
            )

    st.caption(
        "These details are not automatically added "
        "to the resume. Update the original resume "
        "with verified information if applicable."
    )


# ==========================================
# DISPLAY RECOMMENDATIONS
# ==========================================

def display_recommendations(result):

    st.subheader("Structural Recommendations")

    recommendations = result.get(
        "structural_recommendations",
        []
    )

    if recommendations:

        for item in recommendations:

            st.write("- " + item)

    else:

        st.info(
            "No structural changes recommended."
        )

    st.divider()

    st.subheader("Supported Keyword Recommendations")

    keywords = result.get(
        "keyword_recommendations",
        []
    )

    if keywords:

        st.write(", ".join(keywords))

    else:

        st.info(
            "No additional keywords recommended."
        )

    st.caption(
        "Only include keywords that accurately "
        "represent your experience."
    )

    st.divider()

    display_information_requests(result)

    with st.expander("Optimization Limitations"):

        for item in result.get(
            "limitations",
            []
        ):

            st.write("- " + item)

    rejected = result.get(
        "rejected_suggestions",
        []
    )

    if rejected:

        with st.expander(
            f"Automatically Rejected Suggestions "
            f"({len(rejected)})"
        ):

            for item in rejected:

                st.write(
                    "**Original:**",
                    item.get("original_text", "")
                )

                st.write(
                    "**Proposed Rewrite:**",
                    item.get("improved_text", "")
                )

                for error in item.get(
                    "validation_errors",
                    []
                ):

                    st.warning(error)

                st.divider()


# ==========================================
# SUGGESTION REVIEW WORKFLOW
# ==========================================

def render_suggestion_review(
    resume,
    optimization_record
):

    result = optimization_record["optimization"]

    optimization_id = optimization_record["id"]

    suggestions = result.get(
        "suggestions",
        []
    )

    st.subheader("Optimization Overview")

    st.write(
        result["optimization_summary"]
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Available Suggestions",
        len(suggestions)
    )

    col2.metric(
        "Rejected by Validation",
        result.get("total_rejected", 0)
    )

    col3.metric(
        "Information Requests",
        len(result.get("information_requests", []))
    )

    st.caption(
        "Source validation does not guarantee "
        "that every rewritten statement is accurate. "
        "Review each suggestion before approval."
    )

    st.divider()

    if not suggestions:

        st.info(
            "No valid text replacement suggestions "
            "are available."
        )

        return

    st.subheader("Review Individual Suggestions")

    approved_ids = []

    edited_suggestions = {}

    decisions = []

    priority_order = {

        "High": 0,

        "Medium": 1,

        "Low": 2
    }

    ordered_suggestions = sorted(

        suggestions,

        key=lambda item: priority_order.get(
            item["priority"],
            3
        )
    )

    for item in ordered_suggestions:

        suggestion_id = item["suggestion_id"]

        prefix = (
            f"optimizer_{optimization_id}_"
            f"{suggestion_id}"
        )

        with st.container(border=True):

            col1, col2 = st.columns([3, 1])

            with col1:

                st.subheader(
                    item["section_name"]
                )

                st.caption(
                    item["improvement_type"]
                )

            with col2:

                if item["priority"] == "High":

                    st.error("High Priority")

                elif item["priority"] == "Medium":

                    st.warning("Medium Priority")

                else:

                    st.info("Low Priority")

            # ----------------------------------
            # ORIGINAL AND IMPROVED CONTENT
            # ----------------------------------

            original_col, improved_col = st.columns(2)

            with original_col:

                st.markdown("**Original Content**")

                st.text_area(

                    "Original",

                    value=item["original_text"],

                    height=180,

                    disabled=True,

                    label_visibility="collapsed",

                    key=f"{prefix}_original"
                )

            with improved_col:

                st.markdown("**Suggested Improvement**")

                st.text_area(

                    "Improved",

                    value=item["improved_text"],

                    height=180,

                    disabled=True,

                    label_visibility="collapsed",

                    key=f"{prefix}_improved"
                )

            st.markdown("**Reason for Improvement**")

            st.write(item["reason"])

            # ----------------------------------
            # SUPPORTING EVIDENCE
            # ----------------------------------

            with st.expander("View Supporting Evidence"):

                for evidence in item[
                    "supporting_evidence"
                ]:

                    st.write("- " + evidence)

                requirements = item.get(
                    "related_job_requirements",
                    []
                )

                if requirements:

                    st.markdown(
                        "**Related Job Requirements**"
                    )

                    for requirement in requirements:

                        st.write("- " + requirement)

                st.caption(
                    item.get(
                        "validation_status",
                        "Human review required"
                    )
                )

            # ----------------------------------
            # APPROVAL CONTROLS
            # ----------------------------------

            decision = st.radio(

                "Your Decision",

                [
                    "Pending",
                    "Approve",
                    "Edit and Approve",
                    "Reject"
                ],

                horizontal=True,

                key=f"{prefix}_decision"
            )

            edited_text = None

            if decision == "Approve":

                approved_ids.append(
                    suggestion_id
                )

            elif decision == "Edit and Approve":

                edited_text = st.text_area(

                    "Edit the suggested content",

                    value=item["improved_text"],

                    height=180,

                    key=f"{prefix}_edited"
                )

                approved_ids.append(
                    suggestion_id
                )

                edited_suggestions[
                    suggestion_id
                ] = edited_text

            decisions.append({

                "suggestion_id": suggestion_id,

                "decision": decision,

                "edited_text": edited_text
            })

    # ======================================
    # APPROVAL SUMMARY
    # ======================================

    st.divider()

    st.subheader("Review Summary")

    rejected_count = sum(

        item["decision"] == "Reject"

        for item in decisions
    )

    pending_count = sum(

        item["decision"] == "Pending"

        for item in decisions
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Approved",
        len(approved_ids)
    )

    col2.metric(
        "Rejected",
        rejected_count
    )

    col3.metric(
        "Pending",
        pending_count
    )

    st.caption(
        "Pending and rejected suggestions "
        "will not modify the original resume."
    )

    # ======================================
    # GENERATE OPTIMIZED RESUME
    # ======================================

    confirmed = st.checkbox(

        "I have reviewed the approved changes "
        "and confirm that they accurately "
        "represent my qualifications and experience.",

        key=f"confirm_optimizer_{optimization_id}"
    )

    if st.button(

        "Generate and Save Optimized Resume",

        type="primary",

        disabled=(
            not approved_ids
            or not confirmed
        ),

        use_container_width=True,

        key=f"generate_optimized_{optimization_id}"
    ):

        try:

            optimized_text = apply_approved_suggestions(

                resume_text=resume["resume_text"],

                optimization=result,

                approved_ids=approved_ids,

                edited_suggestions=edited_suggestions
            )

            save_optimized_resume(

                optimization_id=optimization_id,

                resume_id=resume["id"],

                target_role=result["target_role"],

                optimized_text=optimized_text,

                decisions=decisions
            )

            st.session_state[
                "optimizer_success_message"
            ] = "Optimized resume generated and saved."

            st.rerun()

        except ValueError as error:

            st.error(str(error))

        except Exception as error:

            st.error(
                "Resume generation failed: "
                + type(error).__name__
            )


# ==========================================
# DISPLAY OPTIMIZED RESUME
# ==========================================

def display_optimized_resume(
    resume,
    saved_resume,
    key_prefix
):

    st.subheader("Optimized Resume")

    st.write(
        "**Target Role:**",
        saved_resume["target_role"]
    )

    st.caption(
        "Generated at: "
        + str(saved_resume["created_at"])
    )

    original_text = resume["resume_text"]

    optimized_text = saved_resume["optimized_text"]

    decisions = json.loads(
        saved_resume["decisions_json"]
    )

    approved_count = sum(

        item["decision"] in [
            "Approve",
            "Edit and Approve"
        ]

        for item in decisions
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(

        "Original Words",

        len(original_text.split())
    )

    col2.metric(

        "Optimized Words",

        len(optimized_text.split())
    )

    col3.metric(

        "Approved Changes",

        approved_count
    )

    original_col, optimized_col = st.columns(2)

    with original_col:

        st.markdown("**Original Resume**")

        st.text_area(

            "Original Resume",

            value=original_text,

            height=550,

            disabled=True,

            label_visibility="collapsed",

            key=f"{key_prefix}_original"
        )

    with optimized_col:

        st.markdown("**Optimized Resume**")

        st.text_area(

            "Optimized Resume",

            value=optimized_text,

            height=550,

            disabled=True,

            label_visibility="collapsed",

            key=f"{key_prefix}_optimized"
        )

    st.success(
        "Your original resume remains unchanged."
    )

    st.download_button(

        "Download Optimized Resume",

        data=optimized_text,

        file_name="optimized_resume.txt",

        mime="text/plain",

        use_container_width=True,

        key=f"{key_prefix}_download"
    )

    st.download_button(

        "Download Approval History",

        data=json.dumps(
            decisions,
            indent=4,
            ensure_ascii=False
        ),

        file_name="optimization_decisions.json",

        mime="application/json",

        use_container_width=True,

        key=f"{key_prefix}_decisions"
    )

    st.caption(
        "Formatted ATS-friendly PDF export "
        "will be implemented in Step 14."
    )


# ==========================================
# MAIN OPTIMIZER MODULE
# ==========================================

def render_optimizer_module(
    resume,
    analysis,
    job_match=None
):

    init_optimizer_db()

    st.title("AI Resume Optimizer")

    st.write(
        "Improve resume clarity, professional wording "
        "and relevance using verified resume evidence "
        "and personalized career requirements."
    )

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

    message = st.session_state.pop(

        "optimizer_success_message",

        None
    )

    if message:

        st.success(message)

    # ======================================
    # OPTIMIZATION MODE
    # ======================================

    modes = ["General Resume Improvement"]

    if job_match:

        modes.append(
            "Target Role Optimization"
        )

    mode = st.radio(

        "Optimization Mode",

        modes,

        index=len(modes) - 1,

        horizontal=True,

        key=f"optimization_mode_{resume['id']}"
    )

    selected_match = (

        job_match

        if mode == "Target Role Optimization"

        else None
    )

    target_role = (

        selected_match["target_role"]

        if selected_match

        else "General Resume Improvement"
    )

    st.write(
        "**Optimization Target:**",
        target_role
    )

    context_hash = get_optimization_context(

        resume,

        analysis,

        selected_match
    )

    prefix = (
        f"{resume['id']}_{context_hash[:12]}"
    )

    optimization_record = get_latest_optimization(

        resume["id"],

        context_hash
    )

    latest_optimized = get_latest_optimized_resume(

        resume["id"],

        context_hash
    )

    # ======================================
    # NAVIGATION TABS
    # ======================================

    tab1, tab2, tab3, tab4 = st.tabs([

        "Generate Suggestions",

        "Review and Approve",

        "Optimized Resume",

        "Saved Resumes"
    ])

    # ======================================
    # TAB 1: GENERATE SUGGESTIONS
    # ======================================

    with tab1:

        st.subheader("Personalized Resume Optimization")

        if selected_match:

            st.metric(

                "Current Job Compatibility",

                f"{selected_match['match_score']:.1f}%"
            )

            with st.expander(
                "Role-Specific Improvement Requirements"
            ):

                for item in selected_match.get(

                    "resume_improvement_suggestions",

                    []
                ):

                    st.write("- " + item)

        else:

            st.info(
                "General mode improves documentation "
                "without targeting a particular job."
            )

        with st.expander("Review Data Sent to Gemini"):

            st.text(resume["resume_text"])

            st.json(analysis, expanded=False)

            if selected_match:

                st.json(
                    selected_match,
                    expanded=False
                )

        st.warning(
            "Use a fictional or redacted resume. "
            "The reviewed resume, analysis and selected "
            "job match will be sent to Gemini."
        )

        consent = st.checkbox(

            "I approve processing the reviewed, "
            "redacted optimization data.",

            key=f"optimizer_consent_{prefix}"
        )

        button_label = (

            "Regenerate Optimization Suggestions"

            if optimization_record

            else "Generate Optimization Suggestions"
        )

        if st.button(

            button_label,

            type="primary",

            disabled=not consent,

            use_container_width=True,

            key=f"run_optimizer_{prefix}"
        ):

            try:

                from agents.optimizer_agent import (
                    optimize_resume
                )

                with st.spinner(
                    "Analyzing resume evidence and "
                    "generating personalized improvements..."
                ):

                    result = optimize_resume(

                        resume_text=resume["resume_text"],

                        analysis=analysis,

                        job_match=selected_match,

                        target_role=target_role
                    )

                    save_optimization(

                        resume_id=resume["id"],

                        context_hash=context_hash,

                        result=result
                    )

                st.session_state[
                    "optimizer_success_message"
                ] = "Optimization suggestions generated."

                st.rerun()

            except Exception as error:

                st.error(

                    "Optimization failed: "

                    + type(error).__name__
                )

                st.caption(
                    "Check Gemini availability, "
                    "API quota and terminal logs."
                )

        if optimization_record:

            result = optimization_record[
                "optimization"
            ]

            st.success(
                "Saved optimization suggestions loaded."
            )

            st.write(
                result["optimization_summary"]
            )

            st.metric(

                "Suggestions Available for Review",

                result["total_suggestions"]
            )

            st.divider()

            display_recommendations(result)

            st.download_button(

                "Download Optimization Analysis",

                data=json.dumps(

                    result,

                    indent=4,

                    ensure_ascii=False
                ),

                file_name="resume_optimization.json",

                mime="application/json",

                key=f"optimization_download_{prefix}"
            )

    # ======================================
    # TAB 2: REVIEW AND APPROVE
    # ======================================

    with tab2:

        if not optimization_record:

            st.info(
                "Generate optimization suggestions first."
            )

        else:

            render_suggestion_review(

                resume,

                optimization_record
            )

    # ======================================
    # TAB 3: OPTIMIZED RESUME
    # ======================================

    with tab3:

        if not latest_optimized:

            st.info(
                "Review and approve suggestions "
                "to generate your optimized resume."
            )

        else:

            if (
                optimization_record
                and latest_optimized["optimization_id"]
                != optimization_record["id"]
            ):

                st.warning(
                    "This resume was generated from an "
                    "earlier set of suggestions."
                )

            display_optimized_resume(

                resume,

                latest_optimized,

                key_prefix=(
                    f"latest_optimized_"
                    f"{latest_optimized['id']}"
                )
            )

    # ======================================
    # TAB 4: SAVED RESUMES
    # ======================================

    with tab4:

        st.subheader("Optimization History")

        history = get_optimized_resume_history(

            resume["id"]
        )

        if not history:

            st.info(
                "No optimized resumes saved yet."
            )

        else:

            st.metric(
                "Saved Resume Versions",
                len(history)
            )

            st.dataframe(

                [

                    {

                        "Version": item["id"],

                        "Target Role": item["target_role"],

                        "Created At": item["created_at"]
                    }

                    for item in history
                ],

                hide_index=True,

                use_container_width=True
            )

            history_by_id = {

                item["id"]: item

                for item in history
            }

            selected_id = st.selectbox(

                "Select Resume Version",

                options=list(
                    history_by_id.keys()
                ),

                format_func=lambda value: (

                    f"Version {value} — "

                    f"{history_by_id[value]['target_role']}"
                ),

                key=f"optimizer_history_{prefix}"
            )

            display_optimized_resume(

                resume,

                history_by_id[selected_id],

                key_prefix=f"history_resume_{selected_id}"
            )
