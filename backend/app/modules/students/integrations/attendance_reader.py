"""Authoritative student attendance reads (shared with parent portal)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date

from beanie import PydanticObjectId

from app.core.exceptions import AppError
from app.modules.academics.enums import SessionType
from app.modules.attendance.enums import AttendanceMarkStatus, AttendanceSessionStatus
from app.modules.attendance.models import AttendancePolicyReference, AttendanceRecord, AttendanceSession
from app.modules.attendance.policy_engine import calculate_percentage
from app.modules.students.integrations.data_reader import StudentDataReader
from app.modules.students.student_schedule_enums import AttendanceDataStatus
from app.modules.students.student_schedule_schemas import (
    AttendanceSemesterSummaryRead,
    AttendanceShortageRead,
    SubjectAttendanceDetailRead,
)

_reader = StudentDataReader()

_MONTH_LABELS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


async def academic_term(
    tenant_id: PydanticObjectId, *, year: str | None = None, semester: str | None = None
) -> tuple[str, str]:
    if year and semester:
        return year, semester
    context = await _reader.current_academic_context(tenant_id)
    if context is None:
        raise AppError(code="ACADEMIC_CONTEXT_MISSING", message="Academic year not configured", status_code=503)
    return context.academic_year_label, context.semester_label


async def active_policy(tenant_id: PydanticObjectId) -> AttendancePolicyReference:
    doc = await AttendancePolicyReference.find_one({"tenant_id": tenant_id, "is_active": True})
    if doc is None:
        return AttendancePolicyReference(tenant_id=tenant_id, policy_code="default")
    return doc


def data_status(sessions_held: int, sessions_recorded: int) -> AttendanceDataStatus:
    if sessions_held == 0:
        return AttendanceDataStatus.NOT_AVAILABLE
    if sessions_recorded >= sessions_held:
        return AttendanceDataStatus.AVAILABLE
    return AttendanceDataStatus.PARTIAL


def effective_status(record: AttendanceRecord | None) -> AttendanceMarkStatus:
    if record is None:
        return AttendanceMarkStatus.ABSENT
    return record.status


def mark_status_label_tone(status: AttendanceMarkStatus) -> tuple[str, str]:
    if status == AttendanceMarkStatus.PRESENT:
        return "Present", "success"
    if status == AttendanceMarkStatus.LATE:
        return "Present", "success"
    if status == AttendanceMarkStatus.EXCUSED:
        return "Approved leave", "info"
    return "Absent", "warning"


def session_type_label(session_type: SessionType | str) -> str:
    raw = session_type.value if hasattr(session_type, "value") else str(session_type)
    lowered = raw.lower()
    if lowered == "lecture":
        return "Theory"
    if lowered == "laboratory":
        return "Lab"
    return raw.replace("_", " ").title()


@dataclass
class AttendanceMarkCounts:
    present: int = 0
    late: int = 0
    absent: int = 0
    excused: int = 0

    @property
    def attended(self) -> int:
        return self.present + self.late

    @property
    def missed(self) -> int:
        return self.absent


def _count_marks(records: list[AttendanceRecord]) -> AttendanceMarkCounts:
    counts = AttendanceMarkCounts()
    for r in records:
        if r.status == AttendanceMarkStatus.PRESENT:
            counts.present += 1
        elif r.status == AttendanceMarkStatus.LATE:
            counts.late += 1
        elif r.status == AttendanceMarkStatus.EXCUSED:
            counts.excused += 1
        else:
            counts.absent += 1
    return counts


def _records_for_sessions(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    session_ids: list[PydanticObjectId],
    record_by_session: dict[PydanticObjectId, AttendanceRecord],
) -> list[AttendanceRecord]:
    records: list[AttendanceRecord] = []
    for sid in session_ids:
        if sid in record_by_session:
            records.append(record_by_session[sid])
        else:
            records.append(
                AttendanceRecord(
                    tenant_id=tenant_id,
                    session_id=sid,
                    student_user_id=student_user_id,
                    status=AttendanceMarkStatus.ABSENT,
                )
            )
    return records


async def course_attendance_detail(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    course_code: str,
    section: str,
    year: str,
    semester: str,
    policy: AttendancePolicyReference,
) -> SubjectAttendanceDetailRead:
    sessions = await AttendanceSession.find(
        {
            "tenant_id": tenant_id,
            "course_code": course_code,
            "section": section,
            "academic_year_label": year,
            "semester_label": semester,
            "status": {"$in": [AttendanceSessionStatus.SUBMITTED, AttendanceSessionStatus.LOCKED]},
        }
    ).to_list()
    session_ids = [s.id for s in sessions]
    found: list[AttendanceRecord] = []
    records: list[AttendanceRecord] = []
    if session_ids:
        found = await AttendanceRecord.find(
            {"tenant_id": tenant_id, "student_user_id": student_user_id, "session_id": {"$in": session_ids}}
        ).to_list()
        by_session = {r.session_id: r for r in found}
        records = _records_for_sessions(tenant_id, student_user_id, session_ids, by_session)
    pct = calculate_percentage(records, policy.rules) if sessions else None
    min_req = policy.rules.min_percentage_required
    below = pct is not None and pct < min_req
    return SubjectAttendanceDetailRead(
        course_code=course_code,
        section=section,
        percentage=pct,
        sessions_held=len(sessions),
        sessions_recorded=len(found) if session_ids else 0,
        min_required=min_req,
        below_threshold=below,
        data_status=data_status(len(sessions), len(found) if session_ids else 0),
        subject_id=None,
    )


@dataclass
class StudentAttendanceBundle:
    policy: AttendancePolicyReference
    year: str
    semester: str
    subjects: list[SubjectAttendanceDetailRead]
    summary: AttendanceSemesterSummaryRead
    counts: AttendanceMarkCounts
    sessions_conducted: int
    by_course: dict[tuple[str, str], AttendanceMarkCounts]
    sessions_by_course: dict[tuple[str, str], list[AttendanceSession]]
    all_sessions: list[AttendanceSession]
    record_by_session: dict[PydanticObjectId, AttendanceRecord]


async def load_student_attendance_bundle(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
) -> StudentAttendanceBundle:
    policy = await active_policy(tenant_id)
    roster = await _reader.roster_entries(
        tenant_id, student_user_id, academic_year_label=year, semester_label=semester
    )
    allowed = {(r.course_code, r.section_code) for r in roster}

    all_sessions = await AttendanceSession.find(
        {
            "tenant_id": tenant_id,
            "academic_year_label": year,
            "semester_label": semester,
            "status": {"$in": [AttendanceSessionStatus.SUBMITTED, AttendanceSessionStatus.LOCKED]},
        }
    ).to_list()
    all_sessions = [s for s in all_sessions if (s.course_code, s.section) in allowed]
    session_ids = [s.id for s in all_sessions]
    record_by_session: dict[PydanticObjectId, AttendanceRecord] = {}
    if session_ids:
        found = await AttendanceRecord.find(
            {"tenant_id": tenant_id, "student_user_id": student_user_id, "session_id": {"$in": session_ids}}
        ).to_list()
        record_by_session = {r.session_id: r for r in found}

    sessions_by_course: dict[tuple[str, str], list[AttendanceSession]] = defaultdict(list)
    for s in all_sessions:
        sessions_by_course[(s.course_code, s.section)].append(s)

    subjects: list[SubjectAttendanceDetailRead] = []
    by_course: dict[tuple[str, str], AttendanceMarkCounts] = {}
    weighted_sum = 0.0
    weighted_sessions = 0
    warnings: list[str] = []
    any_data = False
    total_counts = AttendanceMarkCounts()

    for entry in roster:
        key = (entry.course_code, entry.section_code)
        course_sessions = sessions_by_course.get(key, [])
        sids = [s.id for s in course_sessions]
        records = _records_for_sessions(tenant_id, student_user_id, sids, record_by_session)
        found_n = sum(1 for sid in sids if sid in record_by_session)
        pct = calculate_percentage(records, policy.rules) if course_sessions else None
        min_req = policy.rules.min_percentage_required
        below = pct is not None and pct < min_req
        ds = data_status(len(course_sessions), found_n)
        detail = SubjectAttendanceDetailRead(
            course_code=entry.course_code,
            section=entry.section_code,
            percentage=pct,
            sessions_held=len(course_sessions),
            sessions_recorded=found_n,
            min_required=min_req,
            below_threshold=below,
            data_status=ds,
            subject_id=None,
        )
        subjects.append(detail)
        course_counts = _count_marks([record_by_session[sid] for sid in sids if sid in record_by_session])
        for sid in sids:
            if sid not in record_by_session:
                course_counts.absent += 1
        by_course[key] = course_counts
        total_counts.present += course_counts.present
        total_counts.late += course_counts.late
        total_counts.absent += course_counts.absent
        total_counts.excused += course_counts.excused

        if ds != AttendanceDataStatus.NOT_AVAILABLE:
            any_data = True
        if below and pct is not None:
            warnings.append(f"{detail.course_code}: {detail.percentage}% (min {detail.min_required}%)")
        if pct is not None and detail.sessions_held > 0:
            weighted_sum += detail.percentage * detail.sessions_held
            weighted_sessions += detail.sessions_held

    overall = round(weighted_sum / weighted_sessions, 2) if weighted_sessions else None
    ds = (
        AttendanceDataStatus.AVAILABLE
        if any_data and all(s.data_status == AttendanceDataStatus.AVAILABLE for s in subjects if s.sessions_held)
        else (AttendanceDataStatus.PARTIAL if any_data else AttendanceDataStatus.NOT_AVAILABLE)
    )
    summary = AttendanceSemesterSummaryRead(
        academic_year_label=year,
        semester_label=semester,
        overall_percentage=overall,
        min_required=policy.rules.min_percentage_required,
        data_status=ds,
        subjects=subjects,
        shortage_warnings=warnings,
    )
    return StudentAttendanceBundle(
        policy=policy,
        year=year,
        semester=semester,
        subjects=subjects,
        summary=summary,
        counts=total_counts,
        sessions_conducted=weighted_sessions,
        by_course=by_course,
        sessions_by_course=sessions_by_course,
        all_sessions=all_sessions,
        record_by_session=record_by_session,
    )


async def semester_attendance_summary(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
) -> tuple[AttendanceSemesterSummaryRead, dict[str, int]]:
    bundle = await load_student_attendance_bundle(tenant_id, student_user_id, year=year, semester=semester)
    counts = {
        "working_sessions": bundle.sessions_conducted,
        "present_marks": bundle.counts.attended,
        "absent_marks": bundle.counts.missed,
        "excused_marks": bundle.counts.excused,
    }
    return bundle.summary, counts


def shortage_list(summary: AttendanceSemesterSummaryRead) -> list[AttendanceShortageRead]:
    shortages: list[AttendanceShortageRead] = []
    for s in summary.subjects:
        if not s.below_threshold:
            continue
        remaining = None
        if s.percentage is not None and s.sessions_held > 0:
            need = (s.min_required / 100) * (s.sessions_held + 10) - (s.percentage / 100) * s.sessions_held
            remaining = max(0, int(need * 10))
        shortages.append(
            AttendanceShortageRead(
                course_code=s.course_code,
                section=s.section,
                percentage=s.percentage,
                min_required=s.min_required,
                sessions_remaining_to_clear=remaining,
            )
        )
    return shortages


def monthly_trend_points(
    bundle: StudentAttendanceBundle,
    *,
    student_user_id: PydanticObjectId,
    min_required: float,
) -> list[tuple[str, float | None, str]]:
    """Return (month_label, percentage, bar_tone) sorted by month number."""
    by_month: dict[int, list[AttendanceSession]] = defaultdict(list)
    for sess in bundle.all_sessions:
        by_month[sess.session_date.month].append(sess)

    points: list[tuple[str, float | None, str]] = []
    for month in sorted(by_month.keys()):
        month_sessions = by_month[month]
        raw_recs: list[AttendanceRecord] = []
        for sess in month_sessions:
            rec = bundle.record_by_session.get(sess.id)
            if rec:
                raw_recs.append(rec)
            else:
                raw_recs.append(
                    AttendanceRecord(
                        tenant_id=sess.tenant_id,
                        session_id=sess.id,
                        student_user_id=student_user_id,
                        status=AttendanceMarkStatus.ABSENT,
                    )
                )
        pct = calculate_percentage(raw_recs, bundle.policy.rules) if raw_recs else None
        tone = "info"
        if pct is not None:
            if pct >= min_required:
                tone = "success"
            elif pct >= min_required - 5:
                tone = "warning"
            else:
                tone = "warning"
        points.append((_MONTH_LABELS[month - 1], pct, tone))
    return points


AT_RISK_PERCENTAGE_BAND = 3.0


def shortage_display_status(
    percentage: float | None, min_required: float
) -> tuple[str, str]:
    if percentage is None:
        return "—", "muted"
    if percentage >= min_required:
        return "Safe", "success"
    if percentage >= min_required - AT_RISK_PERCENTAGE_BAND:
        return "At risk", "warning"
    return "Shortage", "warning"


def classes_needed_to_reach_minimum(
    records: list[AttendanceRecord],
    policy: AttendancePolicyReference,
    *,
    min_required: float,
    max_extra: int = 100,
) -> int | None:
    if not records:
        return None
    pct = calculate_percentage(records, policy.rules)
    if pct >= min_required:
        return 0
    if not records:
        return None
    tenant_id = records[0].tenant_id
    student_user_id = records[0].student_user_id
    for extra in range(1, max_extra + 1):
        hypothetic = list(records)
        for i in range(extra):
            hypothetic.append(
                AttendanceRecord(
                    tenant_id=tenant_id,
                    session_id=records[0].session_id,
                    student_user_id=student_user_id,
                    status=AttendanceMarkStatus.PRESENT,
                )
            )
        if calculate_percentage(hypothetic, policy.rules) >= min_required:
            return extra
    return None


async def count_remaining_class_sessions(
    tenant_id: PydanticObjectId,
    *,
    course_code: str,
    section: str,
    year: str,
    semester: str,
    from_date: date,
) -> int:
    from datetime import datetime, timezone

    from app.modules.academics.models import ClassSession

    start = datetime.combine(from_date, datetime.min.time(), tzinfo=timezone.utc)
    return await ClassSession.find(
        {
            "tenant_id": tenant_id,
            "course_code": course_code,
            "section": section,
            "academic_year_label": year,
            "semester_label": semester,
            "scheduled_start": {"$gte": start},
        }
    ).count()