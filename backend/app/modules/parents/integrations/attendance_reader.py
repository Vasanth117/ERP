"""Read authoritative attendance for a student (parent portal)."""

from datetime import date

from beanie import PydanticObjectId

from app.modules.students.integrations.attendance_reader import (
    academic_term,
    active_policy,
    course_attendance_detail,
    load_student_attendance_bundle,
    semester_attendance_summary,
    shortage_list,
)

__all__ = [
    "academic_term",
    "active_policy",
    "attendance_history_marks",
    "course_attendance_detail",
    "daily_marks",
    "load_student_attendance_bundle",
    "semester_attendance_summary",
    "shortage_list",
]
from app.modules.students.integrations.data_reader import StudentDataReader
from app.modules.attendance.enums import AttendanceSessionStatus
from app.modules.attendance.models import AttendanceSession
from app.modules.students.student_schedule_schemas import AttendanceMarkRead

_reader = StudentDataReader()


async def daily_marks(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    session_date: date,
    year: str,
    semester: str,
) -> list[AttendanceMarkRead]:
    sessions = await AttendanceSession.find(
        {
            "tenant_id": tenant_id,
            "session_date": session_date,
            "academic_year_label": year,
            "semester_label": semester,
            "status": {"$in": [AttendanceSessionStatus.SUBMITTED, AttendanceSessionStatus.LOCKED]},
        }
    ).to_list()
    roster = await _reader.roster_entries(tenant_id, student_user_id, academic_year_label=year, semester_label=semester)
    allowed = {(r.course_code, r.section_code) for r in roster}
    sessions = [s for s in sessions if (s.course_code, s.section) in allowed]
    bundle = await load_student_attendance_bundle(tenant_id, student_user_id, year=year, semester=semester)
    results: list[AttendanceMarkRead] = []
    for sess in sessions:
        rec = bundle.record_by_session.get(sess.id)
        verified = rec is not None
        results.append(
            AttendanceMarkRead(
                session_id=str(sess.id),
                session_date=sess.session_date,
                course_code=sess.course_code,
                section=sess.section,
                status=rec.status if rec else None,
                verified=verified,
            )
        )
    return results


async def attendance_history_marks(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    offset: int,
    limit: int,
) -> tuple[list[AttendanceMarkRead], int]:
    bundle = await load_student_attendance_bundle(tenant_id, student_user_id, year=year, semester=semester)
    sessions = sorted(bundle.all_sessions, key=lambda s: s.session_date, reverse=True)
    items: list[AttendanceMarkRead] = []
    for sess in sessions:
        rec = bundle.record_by_session.get(sess.id)
        items.append(
            AttendanceMarkRead(
                session_id=str(sess.id),
                session_date=sess.session_date,
                course_code=sess.course_code,
                section=sess.section,
                status=rec.status if rec else None,
                verified=rec is not None,
            )
        )
    chunk = items[offset : offset + limit]
    return chunk, len(items)