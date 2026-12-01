"""Map timetable change logs to student notification rows (ST 05.10)."""

from __future__ import annotations

from datetime import datetime

from beanie import PydanticObjectId

from app.modules.academics.models import TimetableChangeLog
from app.modules.academics.curriculum_models import CourseRecord
from app.modules.students.integrations.timetable_reader import (
    student_section_keys,
    timetable_changes_for_student,
)

_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def format_when_label(dt: datetime) -> str:
    d = dt.date()
    return f"{d.day:02d} {_MONTH_ABBR[d.month - 1]}"


async def roster_subject_labels(
    tenant_id: PydanticObjectId,
    user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
) -> dict[str, str]:
    sections = await student_section_keys(tenant_id, user_id, year=year, semester=semester)
    labels: dict[str, str] = {}
    for _course_id, code, _section in sections:
        if code in labels:
            continue
        rec = await CourseRecord.find_one({"tenant_id": tenant_id, "course_code": code})
        labels[code] = rec.name if rec else code
    return labels


def subject_label_for_change(
    change: TimetableChangeLog,
    *,
    course_names: dict[str, str],
    course_codes: set[str],
) -> str:
    for payload in (change.new_values, change.previous_values):
        if not payload:
            continue
        code = payload.get("course_code")
        if isinstance(code, str):
            return course_names.get(code, code)
    summary = change.summary
    lower = summary.lower()
    for code in course_codes:
        if code.lower() in lower:
            return course_names.get(code, code)
    return "—"


async def student_timetable_change_logs(
    tenant_id: PydanticObjectId,
    user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    limit: int = 50,
) -> list[TimetableChangeLog]:
    return await timetable_changes_for_student(
        tenant_id,
        user_id,
        year=year,
        semester=semester,
        limit=limit,
    )