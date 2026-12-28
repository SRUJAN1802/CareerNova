import json
import hashlib

import streamlit as st
import plotly.graph_objects as go

from interview_database import (
    init_interview_db,
    get_interview_context,
    save_interview_session,
    get_interview_session,
    get_interview_history,
    save_interview_attempt,
    get_interview_attempts,
    get_latest_evaluations,
    get_interview_session_summary,
    complete_interview_session,
    get_previous_interview_performance,
    get_interview_statistics,
    delete_interview_session
)

from github_database import (
    get_github_context,
    get_latest_github_enhanced_resume
)

from agents.interview_agent import (
    INTERVIEW_CATEGORIES,
    DIFFICULTY_LEVELS,
    prepare_interview_context,
    evaluate_interview_answer
)

from agents.adaptive_interview_agent import (
    PRACTICE_MODES,
    generate_adaptive_interview,
    load_question_history
)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def text_hash(text):
    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def display_list(title, items):
    if items:
        st.markdown(f"**{title}**")

        for item in items:
            st.write("- " + str(item))


def format_score(score):
    if score is None:
        return "Not evaluated"

    return f"{score:.1f}%"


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
        key=key
    )


# ==========================================
# APPROVED GITHUB PROJECTS
# ==========================================

def load_approved_projects(
    resume,
    analysis,
    job_match=None
):

    github_context = get_github_context(
        resume,
        analysis,
        job_match
    )

    enhanced_resume = (
        get_latest_github_enhanced_resume(
            resume["id"],
            github_context
        )
    )

    if not enhanced_resume:
        return []

    projects = json.loads(
        enhanced_resume["approved_projects_json"]
    )

    return [
        project
        for project in projects

        if project.get("contribution_confirmed")

        and project.get(
            "confirmed_contribution", ""
        ).strip()

        and project.get(
            "approved_description", ""
        ).strip()
    ]


# ==========================================
# PERSONALIZATION PROFILE
# ==========================================

def display_personalization_profile(
    analysis,
    job_match,
    approved_projects
):

    st.subheader("Personalization Profile")

    job_match = job_match or {}

    target_role = job_match.get(
        "target_role",
        "General Placement Preparation"
    )

    competencies = analysis.get(
        "competencies", []
    )

    requirements = job_match.get(
        "requirements", []
    )

    gaps = job_match.get(
        "potential_skill_gaps", []
    )

    st.markdown(f"**Target Role:** {target_role}")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Competencies", len(competencies))
    col2.metric("Job Requirements", len(requirements))
    col3.metric("Potential Skill Gaps", len(gaps))
    col4.metric("Approved Projects", len(approved_projects))

    with st.expander("Detected Competencies"):

        for item in competencies:
            st.write(
                item.get("name", str(item))
                if isinstance(item, dict)
                else str(item)
            )

    with st.expander("Job Requirements and Skill Gaps"):

        for requirement in requirements:

            if isinstance(requirement, dict):

                st.markdown(
                    f"**{requirement.get('requirement', '')}**"
                )

                st.caption(
                    requirement.get("match_status", "")
                )

            else:
                st.write(requirement)

        display_list("Potential Skill Gaps", gaps)

    with st.expander("Approved GitHub Projects"):

        for project in approved_projects:

            st.markdown(
                f"**{project['project_title']}**"
            )

            st.write(project["approved_description"])

            st.caption(
                "Confirmed contribution: "
                + project["confirmed_contribution"]
            )

    st.caption(
        "Missing resume evidence does not necessarily "
        "mean missing knowledge."
    )


# ==========================================
# PERFORMANCE CHART
# ==========================================

def display_topic_chart(topic_performance, key):

    if not topic_performance:
        st.info("No evaluated topic performance available.")
        return

    topics = [
        item["topic"]
        for item in topic_performance
    ]

    scores = [
        item["average_score"]
        for item in topic_performance
    ]

    colors = [
        "#DC2626" if score < 50
        else "#D97706" if score < 75
        else "#16A34A"
        for score in scores
    ]

    figure = go.Figure(
        go.Bar(
            x=scores,
            y=topics,
            orientation="h",
            marker_color=colors,
            text=[
                f"{score:.1f}%"
                for score in scores
            ],
            textposition="auto"
        )
    )

    figure.update_layout(
        title="Topic-wise Performance",
        xaxis=dict(range=[0, 100]),
        yaxis=dict(autorange="reversed"),
        height=max(300, len(topics) * 50),
        showlegend=False
    )

    st.plotly_chart(
        figure,
        use_container_width=True,
        key=key
    )


# ==========================================
# PREPARATION PRIORITIES
# ==========================================

def display_preparation_priorities(topics):

    if not topics:
        return

    st.subheader("Personalized Preparation Priorities")

    for item in topics:

        with st.container(border=True):

            st.markdown(f"**{item['topic']}**")

            priority = item.get(
                "preparation_priority", "Unknown"
            )

            if priority == "High":
                st.error("High Priority")

            elif priority == "Medium":
                st.warning("Medium Priority")

            else:
                st.info(f"{priority} Priority")

            col1, col2 = st.columns(2)

            col1.metric(
                "Average Score",
                format_score(item.get("average_score"))
            )

            col2.metric(
                "Questions Attempted",
                item.get("questions_attempted", 0)
            )

            display_list(
                "Improvement Areas",
                item.get("improvement_areas", [])
            )

            if item.get("limited_evidence"):

                st.caption(
                    "Limited assessment evidence is available."
                )


# ==========================================
# GENERATE INTERVIEW
# ==========================================

def render_generate_interview(
    resume,
    analysis,
    job_match,
    approved_projects,
    context_hash,
    prefix
):

    display_personalization_profile(
        analysis,
        job_match,
        approved_projects
    )

    st.divider()

    st.subheader("Generate Personalized Interview")

    col1, col2 = st.columns(2)

    category = col1.selectbox(
        "Interview Category",
        INTERVIEW_CATEGORIES,
        key=f"{prefix}_category"
    )

    difficulty = col2.selectbox(
        "Difficulty Level",
        DIFFICULTY_LEVELS,
        key=f"{prefix}_difficulty"
    )

    practice_mode = st.radio(
        "Practice Mode",
        PRACTICE_MODES,
        horizontal=True,
        key=f"{prefix}_practice_mode"
    )

    descriptions = {
        "New Practice":
            "Generate new questions while avoiding previous questions.",

        "Adaptive Reassessment":
            "Focus on previously identified weak topics.",

        "Revision":
            "Revisit important concepts using fresh questions."
    }

    st.info(
        descriptions.get(practice_mode, "")
    )

    number_of_questions = st.slider(
        "Number of Questions",
        min_value=1,
        max_value=30,
        value=5,
        key=f"{prefix}_count"
    )

    target_role = (
        job_match["target_role"]
        if job_match
        else "General Placement Preparation"
    )

    previous_performance = (
        get_previous_interview_performance(
            resume_id=resume["id"],
            context_hash=context_hash,
            target_role=target_role,
            category=category
        )
    )

    historical_questions = load_question_history(
        resume["id"],
        context_hash,
        category
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Previous Questions",
        len(historical_questions)
    )

    col2.metric(
        "Independent Evaluations",
        previous_performance.get(
            "total_evaluated_answers", 0
        )
    )

    col3.metric(
        "Previous Average",
        format_score(
            previous_performance.get("average_score")
        )
    )

    display_list(
        "High Priority Topics",
        previous_performance.get(
            "high_priority_topics", []
        )
    )

    context = prepare_interview_context(
        resume_analysis=analysis,
        job_match=job_match,
        approved_projects=approved_projects,
        previous_performance=previous_performance
    )

    payload = {
        "resume_analysis": context["resume_analysis"],
        "job_match": context["job_match"],
        "approved_projects": context["approved_github_projects"],
        "previous_performance": context["previous_performance"]
    }

    payload_text = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False
    )

    with st.expander("Review and Redact AI Input"):

        st.warning(
            "Remove personal information and sensitive "
            "data before submitting to Gemini."
        )

        reviewed_payload = st.text_area(
            "Personalization Data",
            value=payload_text,
            height=350,
            key=f"{prefix}_payload_{text_hash(payload_text)}"
        )

        st.markdown("**Recent Question History**")

        st.json(historical_questions[:40])

        st.caption(
            "Historical questions may also be sent to Gemini "
            "to reduce repetition. Do not proceed if they "
            "contain sensitive information."
        )

    request_hash = text_hash(
        json.dumps(
            {
                "payload": reviewed_payload,
                "history": historical_questions[:40],
                "category": category,
                "difficulty": difficulty,
                "mode": practice_mode,
                "count": number_of_questions
            },
            default=str,
            sort_keys=True
        )
    )

    consent = st.checkbox(
        "I reviewed the information and agree to AI processing.",
        key=f"{prefix}_consent_{request_hash}"
    )

    if st.button(
        "Generate Interview Questions",
        type="primary",
        disabled=not consent,
        use_container_width=True,
        key=f"{prefix}_generate"
    ):

        try:

            reviewed = json.loads(reviewed_payload)

            reviewed_analysis = reviewed["resume_analysis"]

            if not isinstance(reviewed_analysis, dict):
                raise ValueError("Invalid resume analysis.")

            if not reviewed_analysis:
                raise ValueError("Resume analysis cannot be empty.")

            reviewed_job = reviewed.get("job_match") or {}

            if not isinstance(reviewed_job, dict):
                raise ValueError("Invalid job match.")

            if job_match:
                reviewed_job["target_role"] = target_role

            else:
                reviewed_job = None

            reviewed_projects = reviewed.get(
                "approved_projects", []
            )

            if not isinstance(reviewed_projects, list):
                raise ValueError("Invalid project list.")

            approved_titles = {
                item["project_title"]
                for item in payload["approved_projects"]
            }

            validated_projects = []
            seen_titles = set()

            for project in reviewed_projects:

                title = project.get("project_title")

                if (
                    title not in approved_titles
                    or title in seen_titles
                ):
                    raise ValueError(
                        "Only previously approved projects are allowed."
                    )

                seen_titles.add(title)

                validated_projects.append({
                    "project_title": title,
                    "approved_description":
                        project["approved_description"],
                    "confirmed_contribution":
                        project["confirmed_contribution"],
                    "contribution_confirmed": True
                })

            reviewed_performance = reviewed.get(
                "previous_performance", {}
            )

            if not isinstance(reviewed_performance, dict):
                raise ValueError("Invalid performance data.")

            with st.spinner(
                "Analyzing profile, performance and previous "
                "questions..."
            ):

                question_set = generate_adaptive_interview(
                    resume_id=resume["id"],
                    context_hash=context_hash,
                    resume_analysis=reviewed_analysis,
                    job_match=reviewed_job,
                    approved_projects=validated_projects,
                    category=category,
                    difficulty=difficulty,
                    number_of_questions=number_of_questions,
                    previous_performance=reviewed_performance,
                    practice_mode=practice_mode,
                    max_attempts=3
                )

                if not question_set.get("questions"):

                    st.error(
                        "No suitable unique questions were generated."
                    )

                    return

                session_id = save_interview_session(
                    resume_id=resume["id"],
                    context_hash=context_hash,
                    question_set=question_set
                )

            st.session_state[
                f"{prefix}_pending_session"
            ] = session_id

            st.session_state[
                f"{prefix}_generation_result"
            ] = {
                "count": len(question_set["questions"]),
                "requested": number_of_questions,
                "statistics": question_set.get(
                    "diversity_statistics", {}
                )
            }

            st.rerun()

        except (ValueError, KeyError, TypeError) as error:

            st.error(f"Invalid input: {error}")

        except Exception as error:

            st.error(
                f"Interview generation failed: "
                f"{type(error).__name__}. "
                "Check your Gemini connection and configuration."
            )

    result = st.session_state.pop(
        f"{prefix}_generation_result",
        None
    )

    if result:

        st.success(
            f"{result['count']} personalized questions generated. "
            "Open the Practice Interview tab."
        )

        if result["count"] < result["requested"]:

            st.warning(
                "Fewer questions were accepted because of "
                "duplicate filtering or validation."
            )

        with st.expander("Question Diversity Statistics"):
            st.json(result["statistics"])


# ==========================================
# DISPLAY ANSWER EVALUATION
# ==========================================

def display_answer_evaluation(question, evaluation):

    st.divider()

    st.subheader("Answer Evaluation")

    if evaluation.get("status") == "Unanswered":

        st.info("No evaluated answer is available.")
        return

    score = evaluation.get("answer_score", 0)

    col1, col2 = st.columns(2)

    col1.metric("Answer Score", f"{score:.1f}/100")

    col2.metric(
        "Performance",
        evaluation.get("performance_level", "")
    )

    st.progress(
        max(0.0, min(score / 100, 1.0))
    )

    if evaluation.get("hint_used"):
        st.caption("Hint-assisted attempt.")

    if evaluation.get("answer_revealed"):
        st.caption("Model-answer-assisted attempt.")

    st.markdown("**Your Submitted Answer**")

    st.code(
        evaluation.get("student_answer", ""),
        language=None
    )

    st.markdown("**AI Feedback**")

    st.write(evaluation.get("feedback", ""))

    score_breakdown = evaluation.get(
        "score_breakdown", {}
    )

    if score_breakdown:

        st.dataframe(
            [
                {
                    "Criterion": name.replace("_", " ").title(),
                    "Score": item.get("weighted_score"),
                    "Maximum": item.get("weight")
                }
                for name, item in score_breakdown.items()
            ],
            hide_index=True,
            use_container_width=True
        )

    for title, field in [
        ("Strengths", "strengths"),
        ("Improvement Areas", "improvement_areas"),
        ("Missing Key Points", "missing_key_points"),
        ("Incorrect Claims", "incorrect_claims"),
        ("Recommended Topics", "recommended_topics")
    ]:

        display_list(
            title,
            evaluation.get(field, [])
        )

    with st.expander("Improved Answer", expanded=True):

        st.write(
            evaluation.get("improved_answer", "")
        )

    with st.expander("Expected Answer"):

        st.write(
            question.get("expected_answer", "")
        )

        display_list(
            "Key Answer Points",
            question.get("key_answer_points", [])
        )

    if evaluation.get("follow_up_question"):

        st.markdown("**Follow-up Question**")

        st.write(
            evaluation["follow_up_question"]
        )

    display_list(
        "Evaluation Limitations",
        evaluation.get("evaluation_limitations", [])
    )


# ==========================================
# SESSION SUMMARY
# ==========================================

def display_session_summary(summary, prefix):

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Attempted Average",
        format_score(summary.get("attempted_average"))
    )

    col2.metric(
        "Evaluated Questions",
        f"{summary['attempted_questions']}/"
        f"{summary['total_questions']}"
    )

    col3.metric(
        "Completion",
        format_score(summary["completion_percentage"])
    )

    col4.metric(
        "Overall Score",
        format_score(summary["overall_session_score"])
    )

    st.progress(
        max(
            0.0,
            min(summary["completion_percentage"] / 100, 1.0)
        )
    )

    st.caption(
        "Overall score includes unanswered questions. "
        "Attempted average uses evaluated answers only."
    )

    topics = summary.get("topic_performance", [])

    display_topic_chart(
        topics,
        f"{prefix}_chart"
    )

    display_preparation_priorities(topics)

    display_list(
        "Assessment Limitations",
        summary.get("limitations", [])
    )


# ==========================================
# INTERACTIVE INTERVIEW PRACTICE
# ==========================================

def render_practice_interview(
    resume,
    context_hash,
    prefix
):

    st.subheader("Interactive Interview Practice")

    sessions = get_interview_history(
        resume["id"],
        context_hash
    )

    if not sessions:

        st.info("Generate an interview to begin.")
        return

    session_map = {
        item["session_id"]: item
        for item in sessions
    }

    session_ids = list(session_map)

    selector_key = f"{prefix}_session_selector"

    pending = st.session_state.pop(
        f"{prefix}_pending_session",
        None
    )

    if pending in session_map:

        st.session_state[selector_key] = pending

    elif st.session_state.get(selector_key) not in session_map:

        st.session_state[selector_key] = session_ids[0]

    session_id = st.selectbox(
        "Select Interview Session",
        session_ids,
        format_func=lambda sid: (
            f"{session_map[sid]['category']} | "
            f"{session_map[sid]['difficulty']} | "
            f"{session_map[sid]['created_at']} | "
            f"{session_map[sid]['status']}"
        ),
        key=selector_key
    )

    st.session_state[
        f"{prefix}_active_session"
    ] = session_id

    session = get_interview_session(session_id)

    questions = session["question_set"]["questions"]

    if not questions:

        st.warning("No questions available.")
        return

    summary = get_interview_session_summary(session_id)

    evaluations = get_latest_evaluations(session_id)

    evaluation_map = {
        item["question_id"]: item
        for item in evaluations
    }

    session_prefix = f"{prefix}_{session_id}"

    completed = session["status"] == "Completed"

    st.caption(
        f"{session['target_role']} | "
        f"{session['category']} | "
        f"{session['difficulty']}"
    )

    if completed:
        st.success("Interview completed.")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Questions", len(questions))

    col2.metric(
        "Evaluated",
        summary["attempted_questions"]
    )

    col3.metric(
        "Unanswered",
        summary["unanswered_questions"]
    )

    st.progress(
        max(
            0.0,
            min(summary["completion_percentage"] / 100, 1.0)
        )
    )

    index_key = f"{session_prefix}_question_index"

    if index_key not in st.session_state:

        st.session_state[index_key] = next(
            (
                i for i, question in enumerate(questions)

                if question["question_id"] not in evaluation_map

                or evaluation_map[
                    question["question_id"]
                ].get("status") != "Evaluated"
            ),
            0
        )

    index = max(
        0,
        min(
            st.session_state[index_key],
            len(questions) - 1
        )
    )

    nav1, nav2, nav3 = st.columns([1, 2, 1])

    if nav1.button(
        "Previous",
        disabled=index == 0,
        key=f"{session_prefix}_previous"
    ):

        st.session_state[index_key] = index - 1
        st.rerun()

    nav2.markdown(
        f"**Question {index + 1} of {len(questions)}**"
    )

    if nav3.button(
        "Next",
        disabled=index == len(questions) - 1,
        key=f"{session_prefix}_next"
    ):

        st.session_state[index_key] = index + 1
        st.rerun()

    question = questions[index]

    question_id = question["question_id"]

    question_prefix = f"{session_prefix}_{question_id}"

    evaluation = evaluation_map.get(question_id)

    evaluated = (
        evaluation is not None
        and evaluation.get("status") == "Evaluated"
    )

    attempts = [
        item
        for item in get_interview_attempts(session_id)
        if item["question_id"] == question_id
    ]

    hint_key = f"{question_prefix}_hint_used"

    reveal_key = f"{question_prefix}_answer_revealed"

    if hint_key not in st.session_state:

        st.session_state[hint_key] = any(
            item.get("hint_used")
            for item in attempts
        )

    if reveal_key not in st.session_state:

        st.session_state[reveal_key] = any(
            item.get("answer_revealed")
            or item.get("evaluation_status") == "Evaluated"
            for item in attempts
        )

    def persist_assistance():

        if not evaluated:

            result = evaluate_interview_answer(
                question=question,
                student_answer=""
            )

            save_interview_attempt(
                session_id=session_id,
                evaluation=result,
                hint_used=st.session_state[hint_key],
                answer_revealed=st.session_state[reveal_key]
            )

    with st.container(border=True):

        st.caption(
            f"Topic: {question['topic']} | "
            f"Difficulty: {question['difficulty']}"
        )

        st.subheader(f"Question {index + 1}")

        st.write(question["question"])

        with st.expander("Why was this question generated?"):

            st.write(
                question.get("question_purpose", "")
            )

            st.caption(
                question.get("grounding_status", "")
            )

            for evidence in question.get(
                "source_evidence", []
            ):

                st.markdown(
                    f"**{evidence.get('source', '')}**"
                )

                st.text(evidence.get("evidence", ""))

            display_list(
                "Related Competencies",
                question.get("related_competencies", [])
            )

            display_list(
                "Related Job Requirements",
                question.get("related_job_requirements", [])
            )

        if not completed:

            if st.button(
                "Show Hint",
                key=f"{question_prefix}_hint"
            ):

                st.session_state[hint_key] = True

                persist_assistance()

                st.rerun()

            if st.session_state[hint_key]:

                st.info(
                    question.get("hint", "No hint available.")
                )

            answer = st.text_area(
                "Your Answer",
                value=(
                    evaluation.get("student_answer", "")
                    if evaluation else ""
                ),
                height=220,
                max_chars=12000,
                key=f"{question_prefix}_answer"
            )

            evaluation_payload = json.dumps(
                {
                    "question": question,
                    "student_answer": answer
                },
                sort_keys=True,
                ensure_ascii=False
            )

            with st.expander("Review AI Evaluation Input"):

                st.write(question["question"])

                st.text(answer)

                st.caption(
                    "Gemini also receives the stored question "
                    "rubric, expected answer and source evidence. "
                    "The rubric remains hidden to preserve "
                    "independent assessment."
                )

                if st.button(
                    "Review Full Payload — Reveals Answer",
                    key=f"{question_prefix}_full_payload"
                ):

                    st.session_state[reveal_key] = True

                    persist_assistance()

                    st.rerun()

                if st.session_state[reveal_key]:

                    st.json(
                        json.loads(evaluation_payload)
                    )

            consent = st.checkbox(
                "I consent to sending the evaluation data to Gemini.",
                key=(
                    f"{question_prefix}_consent_"
                    f"{text_hash(evaluation_payload)}"
                )
            )

            submit_col, skip_col = st.columns(2)

            if submit_col.button(
                "Evaluate Again" if evaluated
                else "Evaluate Answer",
                disabled=not answer.strip() or not consent,
                type="primary",
                use_container_width=True,
                key=f"{question_prefix}_submit"
            ):

                try:

                    with st.spinner("Evaluating your answer..."):

                        result = evaluate_interview_answer(
                            question=question,
                            student_answer=answer
                        )

                        save_interview_attempt(
                            session_id=session_id,
                            evaluation=result,
                            hint_used=st.session_state[hint_key],
                            answer_revealed=st.session_state[reveal_key]
                        )

                    # Future attempts are assisted because
                    # feedback exposes the expected answer.

                    st.session_state[reveal_key] = True

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Evaluation failed: "
                        f"{type(error).__name__}"
                    )

            if skip_col.button(
                "Skip Question",
                disabled=evaluated,
                use_container_width=True,
                key=f"{question_prefix}_skip"
            ):

                persist_assistance()

                if index < len(questions) - 1:

                    st.session_state[index_key] = index + 1

                st.rerun()

            if st.button(
                "Reveal Model Answer",
                key=f"{question_prefix}_reveal"
            ):

                st.session_state[reveal_key] = True

                persist_assistance()

                st.rerun()

        if completed or st.session_state[reveal_key]:

            with st.expander("Model Answer"):

                st.write(
                    question.get("expected_answer", "")
                )

                display_list(
                    "Key Points",
                    question.get("key_answer_points", [])
                )

    if evaluation:

        display_answer_evaluation(
            question,
            evaluation
        )

    if attempts:

        with st.expander("Previous Attempts"):

            st.dataframe(
                [
                    {
                        "Attempt": item.get("id"),
                        "Status": item.get("evaluation_status"),
                        "Score": item.get("answer_score"),
                        "Hint Used": bool(item.get("hint_used")),
                        "Answer Revealed": bool(item.get("answer_revealed")),
                        "Date": item.get("created_at")
                    }

                    for item in attempts
                ],
                hide_index=True,
                use_container_width=True
            )

    st.divider()

    if not completed:

        if summary["unanswered_questions"]:

            st.warning(
                f"{summary['unanswered_questions']} "
                "questions remain unevaluated."
            )

        confirm = st.checkbox(
            "Finish the interview and preserve current results.",
            key=f"{session_prefix}_finish_confirm"
        )

        if st.button(
            "Complete Interview",
            type="primary",
            disabled=not confirm,
            use_container_width=True,
            key=f"{session_prefix}_complete"
        ):

            complete_interview_session(session_id)

            st.rerun()


# ==========================================
# PERFORMANCE ANALYSIS
# ==========================================

def render_performance_analysis(
    resume,
    context_hash,
    prefix
):

    st.subheader("Interview Performance Analysis")

    statistics = get_interview_statistics(
        resume["id"],
        context_hash
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Sessions",
        statistics.get("total_sessions", 0)
    )

    col2.metric(
        "Completed Sessions",
        statistics.get("completed_sessions", 0)
    )

    col3.metric(
        "Independent Evaluations",
        statistics.get("total_evaluated_answers", 0)
    )

    col4.metric(
        "Independent Average",
        format_score(statistics.get("average_score"))
    )

    st.caption(
        "Independent assessment excludes hint-assisted "
        "and model-answer-assisted attempts."
    )

    sessions = get_interview_history(
        resume["id"],
        context_hash
    )

    if not sessions:

        st.info("No interview history available.")
        return

    session_map = {
        item["session_id"]: item
        for item in sessions
    }

    selected_id = st.selectbox(
        "Select Session",
        list(session_map),
        format_func=lambda sid: (
            f"{session_map[sid]['category']} | "
            f"{session_map[sid]['created_at']} | "
            f"{session_map[sid]['status']}"
        ),
        key=f"{prefix}_performance_session"
    )

    session = session_map[selected_id]

    summary = get_interview_session_summary(
        selected_id
    )

    display_session_summary(
        summary,
        f"{prefix}_performance_{selected_id}"
    )

    evaluations = get_latest_evaluations(selected_id)

    evaluated = [
        item
        for item in evaluations
        if item.get("status") == "Evaluated"
    ]

    if evaluated:

        st.subheader("Question-wise Results")

        st.dataframe(
            [
                {
                    "Topic": item.get("topic"),
                    "Difficulty": item.get("difficulty"),
                    "Score": item.get("answer_score"),
                    "Performance": item.get("performance_level"),
                    "Assisted": bool(
                        item.get("hint_used")
                        or item.get("answer_revealed")
                    )
                }

                for item in evaluated
            ],
            hide_index=True,
            use_container_width=True
        )

    st.divider()

    st.subheader("Historical Preparation Priorities")

    topics = statistics.get(
        "topic_performance", []
    )

    display_topic_chart(
        topics,
        f"{prefix}_historical_chart"
    )

    display_preparation_priorities(topics)

    report = {
        "session_id": selected_id,
        "target_role": session["target_role"],
        "session_status": session["status"],
        "session_summary": summary,
        "historical_performance": statistics
    }

    # Do not expose model answers in reports for
    # unfinished interview sessions.

    if session["status"] == "Completed":

        report["question_set"] = session["question_set"]

        report["evaluations"] = evaluations

    download_json(
        "Download Performance Report",
        report,
        "interview_performance_report.json",
        f"{prefix}_performance_download"
    )


# ==========================================
# INTERVIEW HISTORY
# ==========================================

def render_interview_history(
    resume,
    context_hash,
    prefix
):

    st.subheader("Saved Interview Sessions")

    scope = st.radio(
        "History Scope",
        [
            "Current Resume and Job Context",
            "All Sessions for This Resume"
        ],
        horizontal=True,
        key=f"{prefix}_history_scope"
    )

    sessions = get_interview_history(
        resume["id"],
        context_hash
        if scope == "Current Resume and Job Context"
        else None
    )

    if not sessions:

        st.info("No saved interviews.")
        return

    table = []

    for item in sessions:

        summary = get_interview_session_summary(
            item["session_id"]
        )

        table.append({
            "Target Role": item["target_role"],
            "Category": item["category"],
            "Difficulty": item["difficulty"],
            "Questions": item["total_questions"],
            "Evaluated": summary["attempted_questions"],
            "Average": summary["attempted_average"],
            "Status": item["status"],
            "Created": item["created_at"]
        })

    st.dataframe(
        table,
        hide_index=True,
        use_container_width=True
    )

    session_map = {
        item["session_id"]: item
        for item in sessions
    }

    selected_id = st.selectbox(
        "Select Saved Interview",
        list(session_map),
        format_func=lambda sid: (
            f"{session_map[sid]['category']} | "
            f"{session_map[sid]['created_at']}"
        ),
        key=f"{prefix}_history_select_{scope}"
    )

    session = session_map[selected_id]

    summary = get_interview_session_summary(selected_id)

    current_context = (
        session["context_hash"] == context_hash
    )

    if not current_context:

        st.warning(
            "This session belongs to an older profile context."
        )

    else:

        if st.button(
            "Open Interview Session",
            key=f"{prefix}_open_{selected_id}"
        ):

            st.session_state[
                f"{prefix}_pending_session"
            ] = selected_id

            st.session_state[
                f"{prefix}_history_opened"
            ] = True

            st.rerun()

    if st.session_state.pop(
        f"{prefix}_history_opened",
        False
    ):

        st.success(
            "Session selected. Open Practice Interview."
        )

    with st.expander("Session Performance Summary"):

        display_session_summary(
            summary,
            f"{prefix}_history_{selected_id}"
        )

    evaluations = get_latest_evaluations(selected_id)

    evaluation_map = {
        item["question_id"]: item
        for item in evaluations
    }

    with st.expander("Review Questions and Answers"):

        for question in session["question_set"]["questions"]:

            st.markdown(
                f"**Question {question['question_number']}**"
            )

            st.write(question["question"])

            evaluation = evaluation_map.get(
                question["question_id"]
            )

            evaluated = (
                evaluation is not None
                and evaluation.get("status") == "Evaluated"
            )

            if evaluated:

                st.write(
                    evaluation.get("student_answer", "")
                )

                st.caption(
                    f"Score: {evaluation['answer_score']}/100"
                )

                st.write(
                    evaluation.get("feedback", "")
                )

            else:
                st.caption("Not evaluated.")

            if evaluated or session["status"] == "Completed":

                st.markdown("**Expected Answer**")

                st.write(
                    question.get("expected_answer", "")
                )

            st.divider()

    if session["status"] == "Completed":

        download_json(
            "Download Saved Interview",
            {
                "session": session,
                "evaluations": evaluations,
                "summary": summary
            },
            "saved_interview_session.json",
            f"{prefix}_history_download_{selected_id}"
        )

    with st.expander("Delete Interview Session"):

        st.warning(
            "This permanently removes the selected session "
            "and its saved attempts."
        )

        confirm = st.checkbox(
            "Confirm deletion",
            key=f"{prefix}_delete_confirm_{selected_id}"
        )

        if st.button(
            "Delete Session",
            disabled=not confirm,
            key=f"{prefix}_delete_{selected_id}"
        ):

            delete_interview_session(
                session_id=selected_id,
                resume_id=resume["id"]
            )

            st.rerun()


# ==========================================
# MAIN INTERVIEW MODULE
# ==========================================

def render_interview_module(
    resume,
    analysis,
    job_match=None
):

    init_interview_db()

    st.title("🎤 Interview Preparation")

    st.write(
        "Personalized interviews based on your resume, "
        "target job, approved projects and previous performance."
    )

    if not resume:

        st.warning("Upload your resume first.")
        return

    if not analysis:

        st.warning("Complete resume analysis first.")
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

    prefix = (
        f"interview_{resume['id']}_"
        f"{context_hash[:16]}"
    )

    generate_tab, practice_tab, performance_tab, history_tab = (
        st.tabs([
            "✨ Generate Interview",
            "🎤 Practice Interview",
            "📊 Performance Analysis",
            "🕒 Interview History"
        ])
    )

    with generate_tab:

        render_generate_interview(
            resume,
            analysis,
            job_match,
            approved_projects,
            context_hash,
            prefix
        )

    with practice_tab:

        render_practice_interview(
            resume,
            context_hash,
            prefix
        )

    with performance_tab:

        render_performance_analysis(
            resume,
            context_hash,
            prefix
        )

    with history_tab:

        render_interview_history(
            resume,
            context_hash,
            prefix
        )