"""Build ST 06 session table rows (subjects, history, export)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from beanie import PydanticObjectId

from app.common.mongo_time import _parse_time_value
from app.modules.academics.enums import TimetableEntryStatus
from app.modules.academics.models import ClassSession, TimetableEntry
from app.modules.attendance.models import AttendanceSession
from app.modules.students.integrations.attendance_reader import (
    StudentAttendanceBundle,
    effective_status,
    mark_status_label_tone,
    session_type_label,
)
from app.modules.students.student_schedule_schemas import AttendanceHistorySessionRowRead

_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
from zoneinfo import ZoneInfo

_IST = ZoneInfo("Asia/Kolkata")


def _format_time_range(start: str, end: str) -> str:
    try:
        s = _parse_time_value(start)
        e = _parse_time_value(end)
        return f"{s.strftime('%H:%M')} - {e.strftime('%H:%M')}"
    except (TypeError, ValueError):
        return "—"


@dataclass
class SessionRowContext:
    class_by_id: dict[PydanticObjectId, ClassSession] = field(default_factory=dict)
    faculty_labels: dict[PydanticObjectId, str] = field(default_factory=dict)
    timetable_by_course: dict[tuple[str, str], dict[int, TimetableEntry]] = field(default_factory=dict)


async def load_session_row_context(
    tenant_id: PydanticObjectId,
    sessions: list[AttendanceSession],
    *,
    year: str,
    semester: str,
    course_keys: set[tuple[str, str]],
) -> SessionRowContext:
    class_ids = [s.class_session_id for s in sessions if s.class_session_id]
    class_by_id: dict[PydanticObjectId, ClassSession] = {}
    if class_ids:
        class_rows = await ClassSession.find({"_id": {"$in": class_ids}}).to_list()
        class_by_id = {c.id: c for c in class_rows}

    faculty_ids = {s.faculty_user_id for s in sessions}
    faculty_labels: dict[PydanticObjectId, str] = {}
    if faculty_ids:
        from app.modules.auth.models import User as AuthUser

        users = await AuthUser.find({"_id": {"$in": list(faculty_ids)}}).to_list()
        faculty_labels = {u.id: u.full_name for u in users}

    timetable_by_course: dict[tuple[str, str], dict[int, TimetableEntry]] = {}
    if course_keys:
        codes = list({k[0] for k in course_keys})
        rows = await TimetableEntry.find(
            {
                "tenant_id": tenant_id,
                "course_code": {"$in": codes},
                "academic_year_label": year,
                "semester_label": semester,
                "status": TimetableEntryStatus.ACTIVE,
            }
        ).to_list()
        for row in rows:
            key = (row.course_code, row.section)
            if key not in course_keys:
                continue
            timetable_by_course.setdefault(key, {})[row.day_of_week] = row

    return SessionRowContext(
        class_by_id=class_by_id,
        faculty_labels=faculty_labels,
        timetable_by_course=timetable_by_course,
    )


def build_session_row(
    sess: AttendanceSession,
    bundle: StudentAttendanceBundle,
    ctx: SessionRowContext,
    *,
    subject_label: str,
) -> AttendanceHistorySessionRowRead:
    rec = bundle.record_by_session.get(sess.id)
    status = effective_status(rec)
    status_label, status_tone = mark_status_label_tone(status)
    cls = ctx.class_by_id.get(sess.class_session_id) if sess.class_session_id else None
    if cls:
        start = cls.scheduled_start.astimezone(_IST).strftime("%H:%M")
        end = cls.scheduled_end.astimezone(_IST).strftime("%H:%M")
        time_label = f"{start} - {end}"
        type_label = session_type_label(cls.session_type)
    else:
        slot = ctx.timetable_by_course.get((sess.course_code, sess.section), {}).get(sess.session_date.weekday())
        if slot:
            time_label = _format_time_range(slot.start_time, slot.end_time)
            type_label = session_type_label(slot.session_type)
        else:
            time_label = "—"
            type_label = "Theory"
    d = sess.session_date
    date_label = f"{d.day:02d} {_MONTH_ABBR[d.month - 1]}"
    return AttendanceHistorySessionRowRead(
        session_id=str(sess.id),
        session_date=d,
        course_code=sess.course_code,
        section=sess.section,
        subject_label=subject_label,
        date_label=date_label,
        time_label=time_label,
        faculty_label=ctx.faculty_labels.get(sess.faculty_user_id, "—"),
        session_type_label=type_label,
        status_label=status_label,
        status_tone=status_tone,
        mark_status=status.value,
    )


def build_session_rows(
    sessions: list[AttendanceSession],
    bundle: StudentAttendanceBundle,
    ctx: SessionRowContext,
    course_names: dict[str, str],
) -> list[AttendanceHistorySessionRowRead]:
    return [
        build_session_row(
            sess,
            bundle,
            ctx,
            subject_label=course_names.get(sess.course_code, sess.course_code),
        )
        for sess in sessions
    ]


def day_tone_from_marks(statuses: list[str]) -> str:
    if not statuses:
        return "muted"
    if any(s == "absent" for s in statuses):
        return "warning"
    if any(s == "excused" for s in statuses):
        return "info"
    if all(s in ("present", "late") for s in statuses):
        return "success"
    return "muted"