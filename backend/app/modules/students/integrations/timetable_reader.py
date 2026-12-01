"""Student timetable reads from central academics collections."""

from datetime import date, datetime, time, timedelta, timezone

from beanie import PydanticObjectId

from app.modules.academics.enums import SessionType, TimetableEntryStatus
from app.modules.academics.curriculum_models import EnrollmentRosterEntry
from app.modules.academics.models import (
    AcademicCalendarEvent,
    ClassSession,
    ExaminationSchedule,
    TimetableChangeLog,
    TimetableEntry,
)
from app.modules.faculty.enums import AssignmentStatus
from app.modules.faculty.models import FacultyAssignment
from app.modules.students.integrations.data_reader import StudentDataReader

_reader = StudentDataReader()


def _slot_key(course_code: str, section: str) -> tuple[str, str]:
    return course_code, section


def _semester_label_variants(label: str) -> list[str]:
    base = label.strip()
    if not base:
        return [label]
    variants = {base, base.upper(), base.lower(), base.title()}
    upper = base.upper()
    if upper == "ODD":
        variants.update({"Odd", "ODD", "odd"})
    elif upper == "EVEN":
        variants.update({"Even", "EVEN", "even"})
    return list(variants)


def _entry_sort_key(entry: TimetableEntry) -> tuple:
    ts = entry.updated_at or entry.created_at
    return ts or datetime.min.replace(tzinfo=timezone.utc)


def _dedupe_timetable_entries(entries: list[TimetableEntry]) -> list[TimetableEntry]:
    """Keep the newest row per course/section/day/start (handles republication inserts)."""
    newest: dict[tuple[str, str, int, str], TimetableEntry] = {}
    for entry in sorted(entries, key=_entry_sort_key, reverse=True):
        key = (entry.course_code, entry.section, entry.day_of_week, entry.start_time)
        if key not in newest:
            newest[key] = entry
    return sorted(newest.values(), key=lambda e: (e.day_of_week, e.start_time))


def _is_laboratory_entry(entry: TimetableEntry) -> bool:
    if entry.session_type == SessionType.LABORATORY:
        return True
    lab = entry.laboratory
    return bool(lab and str(lab).strip())


async def student_section_keys(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
) -> list[tuple[str, str, str]]:
    """Returns list of (course_id, course_code, section_code)."""
    semester_variants = _semester_label_variants(semester)
    roster = await EnrollmentRosterEntry.find(
        {
            "tenant_id": tenant_id,
            "student_user_id": student_user_id,
            "academic_year_label": year,
            "semester_label": {"$in": semester_variants},
        }
    ).sort("course_code").to_list()
    return [(r.course_id, r.course_code, r.section_code) for r in roster]


async def timetable_entries_for_student(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    day_of_week: int | None = None,
    course_code: str | None = None,
    session_type: SessionType | None = None,
    include_cancelled: bool = False,
) -> list[TimetableEntry]:
    sections = await student_section_keys(tenant_id, student_user_id, year=year, semester=semester)
    if not sections:
        return []
    or_clauses = [{"course_code": code, "section": sec} for _, code, sec in sections]
    semester_variants = _semester_label_variants(semester)
    filters: dict = {
        "tenant_id": tenant_id,
        "academic_year_label": year,
        "semester_label": {"$in": semester_variants},
        "$or": or_clauses,
    }
    if day_of_week is not None:
        filters["day_of_week"] = day_of_week
    if course_code is not None:
        filters["course_code"] = course_code
    if session_type is not None and session_type != SessionType.LABORATORY:
        filters["session_type"] = session_type
    if not include_cancelled:
        filters["status"] = TimetableEntryStatus.ACTIVE
    rows = await TimetableEntry.find(filters).sort([("day_of_week", 1), ("start_time", 1)]).to_list()
    if session_type == SessionType.LABORATORY:
        rows = [row for row in rows if _is_laboratory_entry(row)]
    return _dedupe_timetable_entries(rows)


async def faculty_for_course_section(
    tenant_id: PydanticObjectId,
    *,
    course_code: str,
    section: str,
    year: str,
    semester: str,
) -> list[FacultyAssignment]:
    return await FacultyAssignment.find(
        {
            "tenant_id": tenant_id,
            "course_code": course_code,
            "section": section,
            "academic_year_label": year,
            "semester_label": semester,
            "status": AssignmentStatus.ACTIVE,
        }
    ).to_list()


async def class_sessions_for_student(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    from_date: date | None = None,
    to_date: date | None = None,
    statuses: list[str] | None = None,
) -> list[ClassSession]:
    sections = await student_section_keys(tenant_id, student_user_id, year=year, semester=semester)
    if not sections:
        return []
    course_codes = {code for _, code, _ in sections}
    from_dt = datetime.combine(from_date or date.today(), time.min, tzinfo=timezone.utc)
    to_dt = datetime.combine(to_date or (from_date or date.today()) + timedelta(days=1), time.max, tzinfo=timezone.utc)
    filters: dict = {
        "tenant_id": tenant_id,
        "course_code": {"$in": list(course_codes)},
        "academic_year_label": year,
        "semester_label": semester,
        "scheduled_start": {"$gte": from_dt, "$lte": to_dt},
    }
    if statuses:
        filters["status"] = {"$in": statuses}
    sessions = await ClassSession.find(filters).sort("scheduled_start").to_list()
    section_map = _slot_key
    allowed = {section_map(code, sec) for _, code, sec in sections}
    return [s for s in sessions if section_map(s.course_code, s.section) in allowed]


async def examination_schedules_for_student(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
) -> list[ExaminationSchedule]:
    return await _reader.examination_schedule(
        tenant_id, student_user_id, academic_year_label=year, semester_label=semester, limit=50
    )


async def calendar_events_for_student(
    tenant_id: PydanticObjectId,
    *,
    year: str,
    from_time: datetime | None = None,
    limit: int = 50,
    department_id: PydanticObjectId | None = None,
) -> list[AcademicCalendarEvent]:
    filters: dict = {
        "tenant_id": tenant_id,
        "audience": {"$in": ["students", "all", "student"]},
    }
    if from_time is not None:
        filters["event_at"] = {"$gte": from_time}
    if department_id is not None:
        filters["$or"] = [{"department_id": department_id}, {"department_id": None}]
    return await AcademicCalendarEvent.find(filters).sort("event_at").limit(limit).to_list()


def _change_applies_to_enrollment(row: TimetableChangeLog, course_codes: set[str]) -> bool:
    if not course_codes:
        return False
    lowered = {code.lower() for code in course_codes}
    for payload in (row.new_values, row.previous_values):
        if not payload:
            continue
        raw_code = payload.get("course_code")
        if isinstance(raw_code, str) and raw_code.lower() in lowered:
            return True
    summary = row.summary.lower()
    for code in lowered:
        if code in summary:
            return True
        if f"{code}/" in summary or f"/{code}" in summary:
            return True
    return False


async def timetable_changes_for_student(
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    limit: int = 30,
) -> list[TimetableChangeLog]:
    sections = await student_section_keys(tenant_id, student_user_id, year=year, semester=semester)
    course_codes = {code for _, code, _ in sections}
    if not course_codes:
        return []

    entries = await timetable_entries_for_student(
        tenant_id, student_user_id, year=year, semester=semester, include_cancelled=True
    )
    faculty_ids = {e.faculty_user_id for e in entries}
    if faculty_ids:
        assignments = await FacultyAssignment.find(
            {
                "tenant_id": tenant_id,
                "course_code": {"$in": list(course_codes)},
                "academic_year_label": year,
                "semester_label": {"$in": _semester_label_variants(semester)},
                "status": AssignmentStatus.ACTIVE,
            }
        ).to_list()
        faculty_ids |= {a.faculty_user_id for a in assignments}

    query: dict = {"tenant_id": tenant_id}
    if faculty_ids:
        query["faculty_user_id"] = {"$in": list(faculty_ids)}
    rows = await TimetableChangeLog.find(query).sort("-effective_at").limit(limit * 6).to_list()
    filtered: list[TimetableChangeLog] = []
    for row in rows:
        if _change_applies_to_enrollment(row, course_codes):
            filtered.append(row)
        if len(filtered) >= limit:
            break
    return filtered
