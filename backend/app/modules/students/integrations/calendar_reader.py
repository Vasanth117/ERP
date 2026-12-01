"""Read institutional calendar data for student timetable views (ST 05.08 / 05.09)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq

from app.modules.academics.models import AcademicCalendarEvent
from app.modules.college_admin.academic_config_models import (
    AcademicCalendar,
    AcademicTerm,
    AcademicYear,
    ConfigPublicationStatus,
)
from app.modules.college_admin.institution_calendar_models import InstitutionHoliday
from app.modules.students.integrations.timetable_reader import _semester_label_variants
from app.modules.students.student_schedule_models import AcademicCalendarReference

_STUDENT_AUDIENCES = frozenset({"all", "students", "student"})
_HOLIDAY_TYPE_TOKENS = frozenset({"holiday", "break", "vacation", "closure", "gazetted"})
_EVENT_TYPE_TOKENS = frozenset({"meeting", "event", "annual", "cultural", "sport", "sports"})


@dataclass(frozen=True)
class StudentCalendarRow:
    event_id: str
    title: str
    start: date
    end: date | None
    type_code: str
    source: str


def _format_student_date(d: date) -> str:
    return d.strftime("%d %b %Y")


def _month_short(d: date) -> str:
    return d.strftime("%d %b")


def _format_short_date(d: date) -> str:
    return _month_short(d)


def _embed_end(start: datetime, end_at: datetime | None) -> date | None:
    if end_at is None:
        return None
    end = end_at.date()
    if end == start.date():
        return None
    return end


def _audience_ok(audience: str) -> bool:
    return audience.strip().lower() in _STUDENT_AUDIENCES


def _is_holiday_code(type_code: str) -> bool:
    lowered = type_code.lower()
    return any(token in lowered for token in _HOLIDAY_TYPE_TOKENS)


def _is_campus_event_code(type_code: str) -> bool:
    lowered = type_code.lower()
    if _is_holiday_code(lowered):
        return True
    return any(token in lowered for token in _EVENT_TYPE_TOKENS)


def category_for_key_dates(type_code: str) -> tuple[str, str]:
    """Map to Figma Type column for ST 05.08."""
    lowered = type_code.lower()
    if _is_holiday_code(lowered):
        return "Holiday", "muted"
    if "exam" in lowered or "examination" in lowered:
        return "Exam", "warning"
    if any(token in lowered for token in ("assessment", "internal", "cia", "deadline", "registration")):
        if "exam" not in lowered:
            return "Assessment", "info"
    return "Academic", "primary"


def category_for_holiday_view(type_code: str) -> tuple[str, str]:
    lowered = type_code.lower()
    if _is_holiday_code(lowered):
        return "Holiday", "muted"
    return "Event", "primary"


async def resolve_academic_year(tenant_id: PydanticObjectId, year_label: str) -> AcademicYear | None:
    years = await AcademicYear.find(Eq(AcademicYear.tenant_id, tenant_id)).sort("-start_date").to_list()
    if not years:
        return None
    for year in years:
        if year.label == year_label or year.year_code == year_label:
            return year
    return next((y for y in years if y.is_current), years[0])


def resolve_term_for_semester(terms: list[AcademicTerm], semester_label: str) -> AcademicTerm | None:
    variants = {v.lower() for v in _semester_label_variants(semester_label)}
    for term in terms:
        if term.label.lower() in variants or term.term_code.lower() in variants:
            return term
    return next((t for t in terms if t.is_current), terms[0] if terms else None)


def _row_in_range(row: StudentCalendarRow, start: date | None, end: date | None) -> bool:
    if start is None or end is None:
        return True
    row_end = row.end or row.start
    return row.start <= end and row_end >= start


async def collect_student_calendar_rows(
    tenant_id: PydanticObjectId,
    *,
    year_label: str,
    semester_label: str,
    programme_code: str | None = None,
) -> list[StudentCalendarRow]:
    year = await resolve_academic_year(tenant_id, year_label)
    if year is None:
        return []

    terms = await AcademicTerm.find(
        Eq(AcademicTerm.tenant_id, tenant_id),
        Eq(AcademicTerm.academic_year_id, year.id),
    ).to_list()
    term = resolve_term_for_semester(terms, semester_label)

    def in_config_year(day: date) -> bool:
        if year.start_date and day < year.start_date:
            return False
        if year.end_date and day > year.end_date:
            return False
        return True

    calendars = await AcademicCalendar.find(
        Eq(AcademicCalendar.tenant_id, tenant_id),
        Eq(AcademicCalendar.academic_year_id, year.id),
    ).to_list()
    holidays = await InstitutionHoliday.find(
        Eq(InstitutionHoliday.tenant_id, tenant_id),
        Eq(InstitutionHoliday.academic_year_id, year.id),
    ).to_list()

    rows: list[StudentCalendarRow] = []
    seen: set[tuple[str, date]] = set()

    def add_row(*, event_id: str, title: str, start: date, end: date | None, type_code: str, source: str) -> None:
        key = (title.strip().lower(), start)
        if key in seen:
            return
        seen.add(key)
        rows.append(
            StudentCalendarRow(
                event_id=event_id,
                title=title,
                start=start,
                end=end if end and end != start else None,
                type_code=type_code,
                source=source,
            )
        )

    for calendar in calendars:
        if calendar.status != ConfigPublicationStatus.PUBLISHED:
            continue
        for event in calendar.events:
            status = (event.status or "").lower()
            if status and status != "published" and calendar.status != ConfigPublicationStatus.PUBLISHED:
                continue
            if not _audience_ok(event.audience):
                continue
            start = event.event_at.date()
            end = _embed_end(event.event_at, event.event_end_at)
            add_row(
                event_id=event.event_id,
                title=event.title,
                start=start,
                end=end,
                type_code=event.event_type,
                source="academic_calendar",
            )

    mongo_events = await AcademicCalendarEvent.find(
        {
            "tenant_id": tenant_id,
            "audience": {"$in": list(_STUDENT_AUDIENCES)},
        }
    ).sort("event_at").limit(500).to_list()
    for event in mongo_events:
        start = event.event_at.date()
        if not in_config_year(start):
            continue
        add_row(
            event_id=str(event.id),
            title=event.title,
            start=start,
            end=None,
            type_code=event.event_type,
            source="calendar_event",
        )

    refs = await AcademicCalendarReference.find(
        {
            "tenant_id": tenant_id,
            "academic_year_label": year_label,
            "audience": {"$in": list(_STUDENT_AUDIENCES)},
        }
    ).sort("event_at").to_list()
    if programme_code:
        refs = [r for r in refs if r.programme_code is None or r.programme_code == programme_code]
    for ref in refs:
        start = ref.event_at.date()
        if not in_config_year(start):
            continue
        add_row(
            event_id=str(ref.id),
            title=ref.title,
            start=start,
            end=None,
            type_code=ref.event_type,
            source="calendar_reference",
        )

    term_milestones: list[tuple[str, str, str]] = [
        ("start_date", "Semester starts", "academic"),
        ("end_date", "Semester ends", "academic"),
        ("mid_semester_exam_date", "Internal examinations", "assessment"),
        ("end_semester_exam_date", "End semester examinations", "examination"),
        ("last_instruction_day", "Last instruction day", "academic"),
        ("course_registration_opens", "Course registration opens", "registration"),
        ("add_drop_deadline", "Add/drop deadline", "deadline"),
    ]
    for item in terms:
        if item.status != ConfigPublicationStatus.PUBLISHED and not item.is_current:
            continue
        if term and item.id != term.id:
            if not any(item.label.lower() == v.lower() for v in semester_variants):
                continue
        for field, title, type_code in term_milestones:
            raw: date | None = getattr(item, field, None)
            if raw is None:
                continue
            label = title
            if field in {"mid_semester_exam_date", "end_semester_exam_date"} and item.label:
                label = f"{title} ({item.label})"
            add_row(
                event_id=f"term-{item.id}-{field}",
                title=label,
                start=raw,
                end=None,
                type_code=type_code,
                source="academic_term",
            )

    for holiday in holidays:
        end = holiday.end_date
        add_row(
            event_id=f"holiday-{holiday.holiday_id}",
            title=holiday.title,
            start=holiday.start_date,
            end=end if end and end != holiday.start_date else None,
            type_code=holiday.holiday_type or "holiday",
            source="institution_holiday",
        )

    rows.sort(key=lambda r: (r.start, r.title.lower()))
    return rows


def key_date_rows(
    rows: list[StudentCalendarRow],
    *,
    term: AcademicTerm | None,
    today: date,
) -> list[StudentCalendarRow]:
    window_start = term.start_date if term and term.start_date else None
    window_end = term.end_date if term and term.end_date else None
    out: list[StudentCalendarRow] = []
    for row in rows:
        if _is_holiday_code(row.type_code) and row.source == "institution_holiday":
            continue
        if _is_campus_event_code(row.type_code) and row.source in {"calendar_event", "calendar_reference"}:
            if _is_holiday_code(row.type_code) or any(t in row.type_code.lower() for t in _EVENT_TYPE_TOKENS):
                continue
        if not _row_in_range(row, window_start, window_end):
            continue
        out.append(row)
    if not out:
        out = [r for r in rows if not (_is_holiday_code(r.type_code) and r.source == "institution_holiday")]
    return sorted(out, key=lambda r: (r.start, r.title.lower()))


def holiday_event_rows(rows: list[StudentCalendarRow], *, today: date) -> list[StudentCalendarRow]:
    out: list[StudentCalendarRow] = []
    for row in rows:
        row_end = row.end or row.start
        if row_end < today:
            continue
        if row.source == "institution_holiday" or _is_holiday_code(row.type_code):
            out.append(row)
            continue
        if _is_campus_event_code(row.type_code):
            out.append(row)
    return sorted(out, key=lambda r: (r.start, r.title.lower()))


def export_csv(rows: list[StudentCalendarRow], *, kind: str) -> str:
    headers = ["Event", "Start", "End", "Type"] if kind == "key_dates" else ["Date", "Name", "Type"]
    lines = [",".join(headers)]
    for row in rows:
        if kind == "key_dates":
            type_label, _ = category_for_key_dates(row.type_code)
            end_label = _format_student_date(row.end) if row.end else "—"
            lines.append(
                ",".join(
                    [
                        _csv_cell(row.title),
                        _csv_cell(_format_student_date(row.start)),
                        _csv_cell(end_label),
                        _csv_cell(type_label),
                    ]
                )
            )
        else:
            type_label, _ = category_for_holiday_view(row.type_code)
            if row.end and row.end != row.start:
                date_label = f"{_format_short_date(row.start)} – {_format_short_date(row.end)}"
            else:
                date_label = _format_short_date(row.start)
            lines.append(",".join([_csv_cell(date_label), _csv_cell(row.title), _csv_cell(type_label)]))
    return "\n".join(lines) + "\n"


def _csv_cell(value: str) -> str:
    if any(c in value for c in [",", '"', "\n"]):
        return '"' + value.replace('"', '""') + '"'
    return value