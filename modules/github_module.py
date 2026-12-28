
import json
import hashlib
import re
import logging

import streamlit as st

from utils.github_client import (
    parse_github_input,
    collect_github_projects
)

from github_database import (
    init_github_db,
    get_github_context,
    save_github_analysis,
    get_latest_github_analysis,
    get_github_analysis_history,
    save_github_enhanced_resume,
    get_latest_github_enhanced_resume,
    get_github_resume_history
)

from optimizer_database import (
    get_latest_optimized_resume,
    get_optimization_context
)


logger = logging.getLogger(__name__)


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def text_hash(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


def normalize_text(text):

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        text.casefold()
    ).strip()


def download_json(label, data, filename, key):

    st.download_button(
        label=label,
        data=json.dumps(
            data,
            indent=4,
            ensure_ascii=False
        ),
        file_name=filename,
        mime="application/json",
        key=key
    )


# ==========================================
# DISPLAY COLLECTED REPOSITORIES
# ==========================================

def display_repositories(github_data):

    repositories = github_data["repositories"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Repositories",
        len(repositories)
    )

    col2.metric(
        "README Available",
        sum(
            repo.get("has_readme", False)
            for repo in repositories
        )
    )

    col3.metric(
        "Programming Languages",
        len({
            language
            for repo in repositories
            for language in repo.get("languages", {})
        })
    )

    if not repositories:

        st.info("No eligible public repositories found.")

        return

    for repository in repositories:

        with st.container(border=True):

            st.subheader(repository["name"])

            st.write(
                repository["description"]
                or "No repository description available."
            )

            st.caption(
                f"Primary language: "
                f"{repository.get('primary_language') or 'Unknown'}"
            )

            if repository.get("is_fork"):

                st.warning(
                    "Forked repository — verify your contribution."
                )

            languages = ", ".join(
                repository.get("languages", {}).keys()
            ) or "Not available"

            topics = ", ".join(
                repository.get("topics", [])
            ) or "Not available"

            st.markdown(f"**Languages:** {languages}")

            st.markdown(f"**Topics:** {topics}")

            st.caption(
                repository.get("repository_url", "")
            )

            with st.expander("Repository README"):

                st.text(
                    repository.get("readme")
                    or "README not available."
                )


# ==========================================
# DISPLAY AI PROJECT ANALYSIS
# ==========================================

def display_project_analysis(result):

    st.subheader("Project Analysis Summary")

    st.write(result["analysis_summary"])

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Projects Analyzed",
        result["total_analyzed"]
    )

    col2.metric(
        "Recommended Projects",
        result["recommended_projects"]
    )

    col3.metric(
        "High Relevance",
        sum(
            project["relevance"] == "High"
            for project in result["projects"]
        )
    )

    if result.get("unanalyzed_repository_ids"):

        st.warning(
            "Some repositories were not analyzed."
        )

    priority_order = {
        "High": 0,
        "Medium": 1,
        "Low": 2
    }

    projects = sorted(
        result["projects"],
        key=lambda project: priority_order.get(
            project["relevance"], 3
        )
    )

    for project in projects:

        with st.container(border=True):

            st.subheader(project["project_title"])

            col1, col2 = st.columns(2)

            # FIXED: Single argument per column call

            col1.markdown(
                f"**Relevance:** {project['relevance']}"
            )

            col2.markdown(
                f"**Resume Status:** {project['resume_status']}"
            )

            recommendation = project["recommendation"]

            if recommendation == "Consider Adding":

                st.success(recommendation)

            elif recommendation == "Consider Improving":

                st.info(recommendation)

            else:

                st.warning(recommendation)

            st.write(project["project_summary"])

            technologies = ", ".join(
                project["technologies"]
            ) or "Not established"

            st.markdown(
                f"**Technologies:** {technologies}"
            )

            st.markdown("**Detected Features**")

            for feature in project["detected_features"]:

                st.write("- " + feature)

            st.markdown("**Job Relevance**")

            st.write(project["relevance_reason"])

            for requirement in project[
                "related_job_requirements"
            ]:

                st.write("- " + requirement)

            st.markdown("**Suggested Resume Description**")

            st.write(
                project["suggested_resume_description"]
                or "Insufficient evidence."
            )

            with st.expander("Supporting Evidence"):

                for item in project["supporting_evidence"]:

                    st.markdown(
                        f"**{item['source']}:**"
                    )

                    st.text(item["evidence"])

            with st.expander("Contribution Questions"):

                for question in project[
                    "contribution_questions"
                ]:

                    st.write("- " + question)

    with st.expander("Analysis Limitations"):

        for limitation in result.get("limitations", []):

            st.write("- " + limitation)


# ==========================================
# BUILD ENHANCED RESUME
# ==========================================

def build_enhanced_resume(
    base_resume,
    approved_projects
):

    if not approved_projects:

        raise ValueError(
            "No approved projects selected."
        )

    normalized_resume = normalize_text(base_resume)

    entries = []

    seen = set()

    for project in approved_projects:

        title = project["project_title"].strip()

        description = project[
            "approved_description"
        ].strip()

        normalized_title = normalize_text(title)

        if not normalized_title or not description:

            raise ValueError(
                "Project title and description are required."
            )

        if (
            normalized_title in seen
            or normalized_title in normalized_resume
        ):

            raise ValueError(
                f"Possible duplicate project: {title}"
            )

        seen.add(normalized_title)

        entries.append(
            f"{title}\n{description}"
        )

    project_section = (
        "\n\nADDITIONAL PROJECTS\n\n"
        + "\n\n".join(entries)
    )

    return base_resume.rstrip() + project_section


# ==========================================
# PROJECT APPROVAL
# ==========================================

def render_project_review(
    resume,
    analysis,
    job_match,
    analysis_record
):

    result = analysis_record["analysis"]

    analysis_id = analysis_record["id"]

    prefix = f"github_review_{analysis_id}"

    st.subheader("Review Recommended Projects")

    eligible_projects = [
        project
        for project in result["projects"]
        if project["recommendation"] == "Consider Adding"
        and project["resume_status"] == "Not Evidenced"
        and project["supporting_evidence"]
    ]

    existing_projects = [
        project
        for project in result["projects"]
        if project["recommendation"] == "Consider Improving"
    ]

    if existing_projects:

        with st.expander(
            "Projects Already Documented in Resume"
        ):

            for project in existing_projects:

                st.markdown(
                    f"**{project['project_title']}**"
                )

                st.write(
                    project["suggested_resume_description"]
                )

            st.caption(
                "Use the Resume Optimizer to improve "
                "existing entries without creating duplicates."
            )

    if not eligible_projects:

        st.info(
            "No additional projects are eligible "
            "for resume inclusion."
        )

        return

    approved_projects = []

    incomplete_approvals = False

    for project in eligible_projects:

        project_id = project["repository_id"]

        project_key = f"{prefix}_{project_id}"

        with st.container(border=True):

            st.subheader(project["project_title"])

            st.markdown(
                f"**Relevance:** {project['relevance']}"
            )

            technologies = ", ".join(
                project["technologies"]
            )

            st.markdown(
                f"**Technologies:** {technologies}"
            )

            st.markdown("**Suggested Description**")

            st.write(
                project["suggested_resume_description"]
            )

            if project.get("is_fork"):

                st.warning(
                    "Describe only your own contribution "
                    "to this forked repository."
                )

            with st.expander(
                "Contribution Verification Questions"
            ):

                for question in project[
                    "contribution_questions"
                ]:

                    st.write("- " + question)

            decision = st.radio(
                "Project Decision",
                [
                    "Pending",
                    "Approve",
                    "Reject"
                ],
                horizontal=True,
                key=f"{project_key}_decision"
            )

            if decision == "Approve":

                contribution = st.text_area(
                    "What did you personally implement?",
                    placeholder=(
                        "Describe your actual contribution "
                        "to this project."
                    ),
                    key=f"{project_key}_contribution"
                )

                title = st.text_input(
                    "Project Title",
                    value=project["project_title"],
                    key=f"{project_key}_title"
                )

                description = st.text_area(
                    "Edit and verify project description",
                    value=project[
                        "suggested_resume_description"
                    ],
                    height=140,
                    key=f"{project_key}_description"
                )

                confirmation_hash = text_hash(
                    json.dumps(
                        {
                            "title": title,
                            "description": description,
                            "contribution": contribution
                        },
                        sort_keys=True
                    )
                )

                confirmed = st.checkbox(
                    "I confirm this description accurately "
                    "represents my contribution.",
                    key=(
                        f"{project_key}_confirmed_"
                        f"{confirmation_hash[:16]}"
                    )
                )

                if (
                    confirmed
                    and contribution.strip()
                    and description.strip()
                    and title.strip()
                ):

                    approved_projects.append({
                        "repository_id": project_id,

                        "project_title": title.strip(),

                        "repository_url": project[
                            "repository_url"
                        ],

                        "approved_description": (
                            description.strip()
                        ),

                        "confirmed_contribution": (
                            contribution.strip()
                        ),

                        "contribution_confirmed": True
                    })

                else:

                    incomplete_approvals = True

    st.divider()

    st.subheader("Select Base Resume")

    original_resume = resume["resume_text"]

    optimization_context = get_optimization_context(
        resume,
        analysis,
        job_match
    )

    optimized_resume = get_latest_optimized_resume(
        resume["id"],
        optimization_context
    )

    options = ["Original Resume"]

    if optimized_resume:

        options.append("Optimized Resume")

    base_choice = st.radio(
        "Resume version",
        options,
        index=len(options) - 1,
        horizontal=True,
        key=f"{prefix}_base"
    )

    base_resume = (
        optimized_resume["optimized_text"]
        if base_choice == "Optimized Resume"
        and optimized_resume
        else original_resume
    )

    st.metric(
        "Approved Projects",
        len(approved_projects)
    )

    if incomplete_approvals:

        st.warning(
            "Complete all contribution confirmations "
            "before generating the resume."
        )

    final_hash = text_hash(
        json.dumps(
            {
                "base_resume": base_resume,
                "approved_projects": approved_projects
            },
            sort_keys=True,
            ensure_ascii=False
        )
    )

    confirmed_final = st.checkbox(
        "I have checked the approved projects for "
        "accuracy and duplicate entries.",
        key=f"{prefix}_final_{final_hash[:16]}"
    )

    if st.button(
        "Generate GitHub Enhanced Resume",
        type="primary",
        disabled=(
            not approved_projects
            or incomplete_approvals
            or not confirmed_final
        ),
        key=f"{prefix}_generate"
    ):

        try:

            enhanced_text = build_enhanced_resume(
                base_resume,
                approved_projects
            )

            save_github_enhanced_resume(
                resume_id=resume["id"],
                github_analysis_id=analysis_id,
                target_role=result["target_role"],
                enhanced_text=enhanced_text,
                approved_projects=approved_projects,
                base_resume_hash=text_hash(base_resume)
            )

            st.session_state[
                f"{prefix}_success"
            ] = True

            st.rerun()

        except ValueError as error:

            st.error(str(error))

        except Exception:

            logger.exception(
                "Enhanced resume generation failed."
            )

            st.error(
                "Unable to save enhanced resume. "
                "Check the terminal for details."
            )

    if st.session_state.pop(
        f"{prefix}_success", False
    ):

        st.success(
            "GitHub enhanced resume saved successfully."
        )


# ==========================================
# DISPLAY ENHANCED RESUME
# ==========================================

def display_enhanced_resume(
    resume,
    saved_resume,
    key_prefix
):

    approved_projects = json.loads(
        saved_resume["approved_projects_json"]
    )

    st.subheader("GitHub Enhanced Resume")

    st.caption(
        f"Target role: {saved_resume['target_role']}"
    )

    st.caption(
        f"Created: {saved_resume['created_at']}"
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Projects Added",
        len(approved_projects)
    )

    col2.metric(
        "Original Words",
        len(resume["resume_text"].split())
    )

    col3.metric(
        "Enhanced Words",
        len(saved_resume["enhanced_text"].split())
    )

    left, right = st.columns(2)

    version_id = saved_resume["id"]

    with left:

        st.text_area(
            "Original Resume",
            value=resume["resume_text"],
            height=500,
            disabled=True,
            key=f"{key_prefix}_{version_id}_original"
        )

    with right:

        st.text_area(
            "Enhanced Resume",
            value=saved_resume["enhanced_text"],
            height=500,
            disabled=True,
            key=f"{key_prefix}_{version_id}_enhanced"
        )

    st.subheader("Included GitHub Projects")

    for project in approved_projects:

        with st.container(border=True):

            st.markdown(
                f"**{project['project_title']}**"
            )

            st.write(
                project["approved_description"]
            )

            st.caption(
                "Confirmed contribution: "
                + project["confirmed_contribution"]
            )

    st.download_button(
        "Download Enhanced Resume",
        data=saved_resume["enhanced_text"],
        file_name="github_enhanced_resume.txt",
        mime="text/plain",
        key=f"{key_prefix}_{version_id}_download"
    )

    download_json(
        "Download Approved Projects",
        approved_projects,
        "approved_github_projects.json",
        f"{key_prefix}_{version_id}_json"
    )

    st.caption(
        "Original resume preserved. "
        "PDF export will be integrated in Step 14."
    )


# ==========================================
# MAIN GITHUB MODULE
# ==========================================

def render_github_module(
    resume,
    analysis,
    job_match=None
):

    init_github_db()

    st.title("🐙 GitHub Project Integration")

    st.write(
        "Discover relevant projects and enhance "
        "your resume using repository evidence."
    )

    if not resume:

        st.warning("Upload a resume first.")

        return

    if not analysis:

        st.warning("Complete resume analysis first.")

        return

    resume_id = resume["id"]

    context_hash = get_github_context(
        resume,
        analysis,
        job_match
    )

    prefix = f"github_{resume_id}_{context_hash[:12]}"

    target_role = (
        job_match["target_role"]
        if job_match
        else "General Career Profile"
    )

    st.caption(f"Target Role: {target_role}")

    analysis_record = get_latest_github_analysis(
        resume_id,
        context_hash
    )

    saved_resume = get_latest_github_enhanced_resume(
        resume_id,
        context_hash
    )

    import_tab, analysis_tab, review_tab, resume_tab = st.tabs([
        "Import Projects",
        "AI Project Analysis",
        "Review and Approve",
        "Enhanced Resume"
    ])


    # ======================================
    # TAB 1: IMPORT PROJECTS
    # ======================================

    with import_tab:

        st.subheader("Connect GitHub Projects")

        github_input = st.text_input(
            "GitHub Username or URL",
            placeholder=(
                "Username, profile URL or repository URL"
            ),
            key=f"{prefix}_input"
        )

        st.caption(
            "Supports public profiles and individual "
            "public repository root URLs."
        )

        parsed = None

        if github_input.strip():

            try:

                parsed = parse_github_input(
                    github_input
                )

                st.success(
                    f"{parsed['input_type'].title()} "
                    "input detected."
                )

                if parsed["repository"]:

                    st.markdown(
                        f"**Selected Repository:** "
                        f"{parsed['repository']}"
                    )

            except ValueError as error:

                st.error(str(error))

        max_repositories = 1

        include_forks = False

        if parsed and parsed["input_type"] == "profile":

            max_repositories = st.slider(
                "Maximum repositories to retrieve",
                min_value=1,
                max_value=10,
                value=5,
                key=f"{prefix}_limit"
            )

            include_forks = st.checkbox(
                "Include forked repositories",
                value=False,
                key=f"{prefix}_forks"
            )

        if st.button(
            "Import GitHub Projects",
            type="primary",
            disabled=parsed is None,
            key=f"{prefix}_import"
        ):

            try:

                with st.spinner(
                    "Retrieving public repositories..."
                ):

                    github_data = collect_github_projects(
                        github_input=github_input,
                        max_repositories=max_repositories,
                        include_forks=include_forks
                    )

                st.session_state[
                    f"{prefix}_data"
                ] = github_data

                st.success(
                    f"Imported "
                    f"{github_data['total_repositories']} "
                    "repositories."
                )

            except Exception as error:

                st.error(str(error))

        github_data = st.session_state.get(
            f"{prefix}_data"
        )

        if github_data:

            st.caption(
                "Imported source: "
                + github_data["github_url"]
            )

            display_repositories(github_data)

            if st.button(
                "Clear Imported Projects",
                key=f"{prefix}_clear"
            ):

                st.session_state.pop(
                    f"{prefix}_data", None
                )

                st.rerun()


    # ======================================
    # TAB 2: AI PROJECT ANALYSIS
    # ======================================

    with analysis_tab:

        st.subheader("Personalized Project Analysis")

        github_data = st.session_state.get(
            f"{prefix}_data"
        )

        if github_data and github_data["repositories"]:

            st.write(
                "Compare imported projects with "
                "your resume and selected job role."
            )

            repository_options = {
                repo["repository_id"]: repo["name"]
                for repo in github_data["repositories"]
            }

            selected_ids = st.multiselect(
                "Select projects for analysis",
                options=list(repository_options),
                default=list(repository_options),
                format_func=lambda repository_id: (
                    repository_options[repository_id]
                ),
                key=(
                    f"{prefix}_selected_"
                    + text_hash(
                        json.dumps(repository_options)
                    )[:12]
                )
            )

            selected_repositories = [
                repo
                for repo in github_data["repositories"]
                if repo["repository_id"] in selected_ids
            ]

            with st.expander(
                "Review and redact data before AI analysis"
            ):

                st.warning(
                    "Remove names, contact information, "
                    "credentials and other personal details. "
                    "Use fictional or redacted resume data."
                )

                ai_payload = {
                    "repositories": [
                        {
                            "repository_id": repo[
                                "repository_id"
                            ],

                            "name": repo["name"],

                            "description": repo["description"],

                            "readme": repo["readme"],

                            "languages": repo["languages"],

                            "topics": repo["topics"],

                            "is_fork": repo["is_fork"]
                        }
                        for repo in selected_repositories
                    ],

                    "resume_analysis": analysis,

                    "job_match": job_match or {}
                }

                payload_hash = text_hash(
                    json.dumps(
                        ai_payload,
                        sort_keys=True,
                        ensure_ascii=False
                    )
                )

                reviewed_payload = st.text_area(
                    "AI input JSON",
                    value=json.dumps(
                        ai_payload,
                        indent=2,
                        ensure_ascii=False
                    ),
                    height=350,
                    key=f"{prefix}_payload_{payload_hash}"
                )

            reviewed_hash = text_hash(reviewed_payload)

            consent = st.checkbox(
                "I reviewed the data, removed sensitive "
                "information and agree to send it to Gemini.",
                key=f"{prefix}_consent_{reviewed_hash}"
            )

            if st.button(
                "Analyze Selected Projects",
                type="primary",
                disabled=(
                    not consent
                    or not selected_repositories
                ),
                key=f"{prefix}_analyze"
            ):

                try:

                    reviewed = json.loads(
                        reviewed_payload
                    )

                    if not isinstance(reviewed, dict):

                        raise ValueError(
                            "AI input must be a JSON object."
                        )

                    original_map = {
                        repo["repository_id"]: repo
                        for repo in selected_repositories
                    }

                    reviewed_repositories = []

                    seen_ids = set()

                    for repo in reviewed["repositories"]:

                        repo_id = repo["repository_id"]

                        if (
                            repo_id not in original_map
                            or repo_id in seen_ids
                        ):

                            raise ValueError(
                                "Invalid or duplicate repository ID."
                            )

                        seen_ids.add(repo_id)

                        original = original_map[repo_id]

                        clean_repo = {
                            field: repo[field]
                            for field in [
                                "repository_id",
                                "name",
                                "description",
                                "readme",
                                "languages",
                                "topics",
                                "is_fork"
                            ]
                        }

                        # Keep original repository URL locally.

                        clean_repo["repository_url"] = (
                            original["repository_url"]
                        )

                        clean_repo["is_fork"] = (
                            original["is_fork"]
                        )

                        reviewed_repositories.append(
                            clean_repo
                        )

                    if not reviewed_repositories:

                        raise ValueError(
                            "No repositories selected."
                        )

                    reviewed_analysis = reviewed[
                        "resume_analysis"
                    ]

                    if not isinstance(
                        reviewed_analysis, dict
                    ):

                        raise ValueError(
                            "Invalid resume analysis."
                        )

                    if job_match:

                        reviewed_job = reviewed.get(
                            "job_match"
                        )

                        if not isinstance(
                            reviewed_job, dict
                        ) or not reviewed_job:

                            raise ValueError(
                                "Target job analysis is required."
                            )

                        reviewed_job["target_role"] = (
                            target_role
                        )

                    else:

                        reviewed_job = None

                    from agents.github_analysis import (
                        analyze_github_projects
                    )

                    with st.spinner(
                        "AI is analyzing project relevance..."
                    ):

                        result = analyze_github_projects(
                            github_data={
                                "repositories":
                                    reviewed_repositories
                            },
                            resume_analysis=reviewed_analysis,
                            job_match=reviewed_job
                        )

                    save_github_analysis(
                        resume_id=resume_id,
                        context_hash=context_hash,
                        github_url=github_data[
                            "github_url"
                        ],
                        result=result
                    )

                    st.session_state[
                        f"{prefix}_analysis_success"
                    ] = True

                    st.rerun()

                except (
                    ValueError,
                    KeyError,
                    TypeError
                ) as error:

                    st.error(
                        f"Invalid analysis input: {error}"
                    )

                except Exception:

                    logger.exception(
                        "GitHub AI analysis failed."
                    )

                    st.error(
                        "Project analysis failed. "
                        "Check API configuration and terminal."
                    )

        elif not analysis_record:

            st.info(
                "Import GitHub projects from the first tab."
            )

        if st.session_state.pop(
            f"{prefix}_analysis_success", False
        ):

            st.success(
                "GitHub project analysis completed."
            )

        if analysis_record:

            result = analysis_record["analysis"]

            st.divider()

            st.caption(
                "Saved analysis source: "
                + analysis_record["github_url"]
            )

            display_project_analysis(result)

            download_json(
                "Download Project Analysis",
                result,
                "github_project_analysis.json",
                f"{prefix}_analysis_download"
            )


    # ======================================
    # TAB 3: REVIEW AND APPROVE
    # ======================================

    with review_tab:

        if not analysis_record:

            st.info(
                "Complete AI project analysis first."
            )

        else:

            render_project_review(
                resume,
                analysis,
                job_match,
                analysis_record
            )


    # ======================================
    # TAB 4: ENHANCED RESUME
    # ======================================

    with resume_tab:

        if saved_resume:

            display_enhanced_resume(
                resume,
                saved_resume,
                f"{prefix}_latest"
            )

        else:

            st.info(
                "Approve projects to generate "
                "an enhanced resume."
            )

        history = get_github_resume_history(
            resume_id
        )

        if history:

            st.divider()

            st.subheader("Saved Resume Versions")

            version_map = {
                item["id"]: item
                for item in history
            }

            selected_version = st.selectbox(
                "Select a saved version",
                options=list(version_map),
                format_func=lambda version_id: (
                    f"Version {version_id} | "
                    f"{version_map[version_id]['target_role']} | "
                    f"{version_map[version_id]['created_at']}"
                ),
                key=f"{prefix}_history"
            )

            with st.expander("Preview Saved Version"):

                display_enhanced_resume(
                    resume,
                    version_map[selected_version],
                    f"{prefix}_history_{selected_version}"
                )

        with st.expander("Project Analysis History"):

            history = get_github_analysis_history(
                resume_id
            )

            if history:

                st.dataframe(
                    [
                        {
                            "ID": item["id"],

                            "GitHub Source": item[
                                "github_url"
                            ],

                            "Target Role": item[
                                "target_role"
                            ],

                            "Created At": item[
                                "created_at"
                            ]
                        }
                        for item in history
                    ],
                    hide_index=True,
                    use_container_width=True
                )

            else:

                st.info("No saved project analyses.")
