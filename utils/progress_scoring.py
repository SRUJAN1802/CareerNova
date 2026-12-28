from collections import defaultdict


# ==========================================
# CALCULATE COMPLETION PERCENTAGE
# ==========================================

def calculate_percentage(completed, total):

    if total <= 0:
        return 0.0

    return round(
        max(
            0,
            min(100, completed / total * 100)
        ),
        2
    )


# ==========================================
# CALCULATE ROADMAP PROGRESS
# ==========================================

def calculate_progress(roadmap, progress_records=None):

    progress_records = progress_records or {}

    days = roadmap.get("days", [])

    total_tasks = 0
    completed_tasks = 0
    in_progress_tasks = 0
    not_started_tasks = 0

    total_planned_minutes = 0
    completed_planned_minutes = 0
    actual_study_minutes = 0

    completed_days = 0
    active_days = 0

    daily_progress = []

    topic_progress = defaultdict(
        lambda: {
            "total_tasks": 0,
            "completed_tasks": 0,
            "planned_minutes": 0,
            "completed_minutes": 0,
            "actual_minutes": 0
        }
    )

    task_details = []

    for day in days:

        day_tasks = day.get("tasks", [])

        day_total_minutes = 0
        day_completed_minutes = 0
        day_completed_tasks = 0
        day_actual_minutes = 0

        if day_tasks:
            active_days += 1

        for task in day_tasks:

            task_id = task["task_id"]

            planned_minutes = int(
                task["duration_minutes"]
            )

            record = progress_records.get(
                task_id, {}
            )

            status = record.get(
                "status", "Not Started"
            )

            actual_minutes = int(
                record.get("actual_minutes", 0)
            )

            total_tasks += 1

            total_planned_minutes += planned_minutes

            actual_study_minutes += actual_minutes

            day_total_minutes += planned_minutes

            day_actual_minutes += actual_minutes

            topic_id = task["topic_id"]

            topic = topic_progress[topic_id]

            topic["total_tasks"] += 1

            topic["planned_minutes"] += planned_minutes

            topic["actual_minutes"] += actual_minutes

            if status == "Completed":

                completed_tasks += 1

                completed_planned_minutes += planned_minutes

                day_completed_tasks += 1

                day_completed_minutes += planned_minutes

                topic["completed_tasks"] += 1

                topic["completed_minutes"] += planned_minutes

            elif status == "In Progress":

                in_progress_tasks += 1

            else:

                status = "Not Started"

                not_started_tasks += 1

            task_details.append({
                "task_id": task_id,
                "day": day["day"],
                "topic_id": topic_id,
                "topic": task["topic"],
                "priority": task["priority"],
                "activity": task["activity"],
                "activity_type": task["activity_type"],
                "status": status,
                "planned_minutes": planned_minutes,
                "actual_minutes": actual_minutes,
                "notes": record.get("notes", ""),
                "updated_at": record.get("updated_at")
            })

        if (
            day_tasks
            and day_completed_tasks == len(day_tasks)
        ):

            completed_days += 1

        daily_progress.append({
            "day": day["day"],

            "total_tasks": len(day_tasks),

            "completed_tasks": day_completed_tasks,

            "planned_minutes": day_total_minutes,

            "actual_minutes": day_actual_minutes,

            "completion_percentage": (
                calculate_percentage(
                    day_completed_minutes,
                    day_total_minutes
                )
                if day_tasks
                else None
            ),

            "is_buffer_day": not bool(day_tasks)
        })

    # ======================================
    # TOPIC-WISE COMPLETION
    # ======================================

    topic_results = []

    for allocation in roadmap.get(
        "topic_allocations", []
    ):

        topic_id = allocation["topic_id"]

        values = topic_progress[topic_id]

        planned_minutes = values["planned_minutes"]

        completion = calculate_percentage(
            values["completed_minutes"],
            planned_minutes
        )

        if planned_minutes == 0:

            status = "Not Scheduled"

        elif completion == 100:

            status = "Completed"

        elif any(
            task["topic_id"] == topic_id
            and task["status"] != "Not Started"
            for task in task_details
        ):

            status = "In Progress"

        else:

            status = "Not Started"

        topic_results.append({

            "topic_id": topic_id,

            "topic": allocation["topic"],

            "priority": allocation["priority"],

            "status": status,

            "coverage_status": allocation["coverage_status"],

            "total_tasks": values["total_tasks"],

            "completed_tasks": values["completed_tasks"],

            "planned_minutes": planned_minutes,

            "completed_minutes": values["completed_minutes"],

            "actual_minutes": values["actual_minutes"],

            "completion_percentage": (
                completion
                if planned_minutes > 0
                else None
            ),

            "deferred_minutes": allocation.get(
                "deferred_minutes", 0
            )
        })

    # ======================================
    # OVERALL PROGRESS
    # ======================================

    return {

        "roadmap_id": roadmap["roadmap_id"],

        "target_role": roadmap["target_role"],

        "total_tasks": total_tasks,

        "completed_tasks": completed_tasks,

        "in_progress_tasks": in_progress_tasks,

        "not_started_tasks": not_started_tasks,

        "total_planned_minutes": total_planned_minutes,

        "completed_planned_minutes":
            completed_planned_minutes,

        "actual_study_minutes": actual_study_minutes,

        "remaining_planned_minutes": max(
            0,
            total_planned_minutes - completed_planned_minutes
        ),

        "completion_percentage": calculate_percentage(
            completed_planned_minutes,
            total_planned_minutes
        ),

        "task_completion_percentage": calculate_percentage(
            completed_tasks,
            total_tasks
        ),

        "completed_days": completed_days,

        "active_days": active_days,

        "total_days": len(days),

        "daily_progress": daily_progress,

        "topic_progress": topic_results,

        "task_details": task_details
    }