"""ST 06 student attendance page DTOs (overview + subjects)."""

from __future__ import annotations

import calendar as calendar_mod
import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId

from app.api.deps import AccessScope
from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.time import utcnow
from app.core.exceptions import AppError
from app.common.mongo_time import _parse_time_value
from app.modules.academics.enums import TimetableEntryStatus
from app.modules.academics.models import ClassSession, TimetableEntry
from app.modules.auth.models import User
from app.modules.attendance.enums import AttendanceMarkStatus
from app.modules.students.integrations.attendance_reader import (
    AT_RISK_PERCENTAGE_BAND,
    academic_term,
    classes_needed_to_reach_minimum,
    count_remaining_class_sessions,
    load_student_attendance_bundle,
    monthly_trend_points,
    shortage_display_status,
    shortage_list,
)
from app.modules.students.integrations.attendance_session_rows import (
    build_session_rows,
    day_tone_from_marks,
    load_session_row_context,
)
from app.modules.students.integrations.change_notifications_reader import roster_subject_labels
from app.modules.students.integrations.data_reader import StudentDataReader
from app.modules.students.policy import require_student_scope
from app.modules.attendance.policy_engine import calculate_percentage
from app.modules.students.student_schedule_schemas import (
    AttendanceCalendarDayCellRead,
    AttendanceCalendarPageRead,
    AttendanceFilterOptionRead,
    AttendanceOverviewKpisRead,
    AttendanceOverviewPageRead,
    AttendanceOverallSummaryRead,
    AttendanceSessionHistoryPageRead,
    AttendanceShortageAlertRead,
    AttendanceShortageDetailPageRead,
    AttendanceShortageProjectionRead,
    AttendanceShortageOverviewRowRead,
    AttendanceShortagesOverviewPageRead,
    AttendanceSubjectDetailPageRead,
    AttendanceSubjectRowRead,
    AttendanceSubjectSessionRowRead,
    AttendanceSubjectsPageRead,
    AttendanceTrendPointRead,
)

_IST = ZoneInfo("Asia/Kolkata")
_reader = StudentDataReader()
_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _fmt_anchor(d: date) -> str:
    return f"{d.day:02d} {_MONTH_ABBR[d.month - 1]} {d.year}"


def _snapshot_footer(now: datetime) -> str:
    local = now.astimezone(_IST)
    return local.strftime("Snapshot · %d %b %Y, %H:%M IST")


def _semester_subtitle(semester_label: str, semester_number: int | None, anchor: date) -> str:
    if semester_number is not None:
        head = f"Semester {semester_number}"
    else:
        head = semester_label
    return f"{head} · as on {_fmt_anchor(anchor)}"


def _can_discrepancy(scope: AccessScope) -> bool:
    return Permission.STUDENT_ATTENDANCE_DISCREPANCY in scope.effective_permissions


def _detail_path(course_code: str, section: str) -> str:
    return f"/student/attendance/subjects/{course_code}?section={section}"


def _shortage_detail_path(course_code: str, section: str) -> str:
    return f"/student/attendance/shortages/{course_code}?section={section}"


def _semester_chip(semester_number: int | None, semester_label: str) -> str:
    if semester_number is not None:
        return f"Semester {semester_number}"
    return semester_label


def _history_subject_options(course_names: dict[str, str]) -> list[AttendanceFilterOptionRead]:
    options = [AttendanceFilterOptionRead(value="", label="All subjects")]
    for code in sorted(course_names):
        options.append(AttendanceFilterOptionRead(value=code, label=course_names[code]))
    return options


def _status_filter_options() -> list[AttendanceFilterOptionRead]:
    return [
        AttendanceFilterOptionRead(value="", label="All statuses"),
        AttendanceFilterOptionRead(value="present", label="Present"),
        AttendanceFilterOptionRead(value="absent", label="Absent"),
        AttendanceFilterOptionRead(value="excused", label="Approved leave"),
        AttendanceFilterOptionRead(value="late", label="Late"),
    ]


def _format_time_range(start: str, end: str) -> str:
    try:
        s = _parse_time_value(start)
        e = _parse_time_value(end)
        return f"{s.strftime('%H:%M')} - {e.strftime('%H:%M')}"
    except (TypeError, ValueError):
        return "—"


async def _timetable_by_weekday(
    tenant_id: PydanticObjectId,
    *,
    course_code: str,
    section: str,
    year: str,
    semester: str,
) -> dict[int, TimetableEntry]:
    rows = await TimetableEntry.find(
        {
            "tenant_id": tenant_id,
            "course_code": course_code,
            "section": section,
            "academic_year_label": year,
            "semester_label": semester,
            "status": TimetableEntryStatus.ACTIVE,
        }
    ).to_list()
    by_day: dict[int, TimetableEntry] = {}
    for row in rows:
        by_day.setdefault(row.day_of_week, row)
    return by_day


async def get_attendance_overview_page(
    scope: AccessScope,
    user: User,
    *,
    anchor_date: date | None = None,
) -> AttendanceOverviewPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    anchor = anchor_date or date.today()
    context = await _reader.current_academic_context(tenant_id)
    semester_number = context.semester_number if context else None

    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    shortages = shortage_list(bundle.summary)

    shortage_alert: AttendanceShortageAlertRead | None = None
    if shortages:
        primary = shortages[0]
        course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)
        subject_name = course_names.get(primary.course_code, primary.course_code)
        count_below = len(shortages)
        title = (
            f"{count_below} subject is below {primary.min_required:g}%"
            if count_below == 1
            else f"{count_below} subjects are below {primary.min_required:g}%"
        )
        pct_text = f"{primary.percentage:g}%" if primary.percentage is not None else "—"
        if count_below == 1:
            if primary.sessions_remaining_to_clear is not None:
                description = (
                    f"{subject_name} is at {pct_text}. "
                    f"Attend the next {primary.sessions_remaining_to_clear} classes to reach {primary.min_required:g}%."
                )
            else:
                description = f"{subject_name} is at {pct_text}. See how many classes you need to attend."
        else:
            description = f"{subject_name} and others need attention."
        href = _detail_path(primary.course_code, primary.section)
        shortage_alert = AttendanceShortageAlertRead(title=title, description=description, href=href)

    dashboard_kpis = AttendanceOverviewKpisRead(
        overall_percentage=bundle.summary.overall_percentage,
        sessions_conducted=bundle.sessions_conducted,
        attended_count=bundle.counts.attended,
        absent_count=bundle.counts.missed,
    )
    overall_summary = AttendanceOverallSummaryRead(
        sessions_conducted=bundle.sessions_conducted,
        attended_count=bundle.counts.attended,
        absent_count=bundle.counts.missed,
        approved_leave_count=bundle.counts.excused,
        overall_percentage=bundle.summary.overall_percentage,
        required_percentage=bundle.summary.min_required,
    )
    trend_raw = monthly_trend_points(
        bundle, student_user_id=user.id, min_required=bundle.summary.min_required
    )
    trend_points = [
        AttendanceTrendPointRead(month_label=label, percentage=pct, bar_tone=tone)
        for label, pct, tone in trend_raw
    ]

    return AttendanceOverviewPageRead(
        page_subtitle=_semester_subtitle(semester, semester_number, anchor),
        anchor_date=anchor,
        snapshot_footer=_snapshot_footer(utcnow()),
        academic_year_label=year,
        semester_label=semester,
        data_status=bundle.summary.data_status,
        raise_correction_available=_can_discrepancy(scope),
        shortage_alert=shortage_alert,
        dashboard_kpis=dashboard_kpis,
        overall_summary=overall_summary,
        trend_points=trend_points,
    )


async def get_attendance_subjects_page(scope: AccessScope, user: User) -> AttendanceSubjectsPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    context = await _reader.current_academic_context(tenant_id)
    semester_number = context.semester_number if context else None
    anchor = date.today()

    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)

    rows: list[AttendanceSubjectRowRead] = []
    for subj in bundle.subjects:
        key = (subj.course_code, subj.section)
        counts = bundle.by_course.get(key, None)
        attended = counts.attended if counts else 0
        missed = counts.missed if counts else 0
        status_label = "Shortage" if subj.below_threshold else "Safe"
        status_tone = "warning" if subj.below_threshold else "success"
        rows.append(
            AttendanceSubjectRowRead(
                course_code=subj.course_code,
                section=subj.section,
                subject_label=course_names.get(subj.course_code, subj.course_code),
                attended_count=attended,
                sessions_held=subj.sessions_held,
                missed_count=missed,
                percentage=subj.percentage,
                status_label=status_label,
                status_tone=status_tone,
                detail_path=_detail_path(subj.course_code, subj.section),
            )
        )

    shown = len(rows)
    total = len(bundle.subjects)
    footer = f"{shown} of {total} subjects" if total else "No enrolled subjects"

    return AttendanceSubjectsPageRead(
        page_subtitle=_semester_subtitle(semester, semester_number, anchor),
        academic_year_label=year,
        semester_label=semester,
        data_status=bundle.summary.data_status,
        rows=rows,
        table_footer=footer,
    )


async def get_attendance_subject_detail_page(
    scope: AccessScope,
    user: User,
    *,
    course_code: str,
    section: str,
    page: int = 1,
    page_size: int = 4,
) -> AttendanceSubjectDetailPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    roster = await _reader.roster_entries(tenant_id, user.id, academic_year_label=year, semester_label=semester)
    if not any(r.course_code == course_code and r.section_code == section for r in roster):
        raise AppError(code="NOT_FOUND", message="Subject not found in your enrollment", status_code=404)

    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)
    subject_label = course_names.get(course_code, course_code)

    detail = next(
        (s for s in bundle.subjects if s.course_code == course_code and s.section == section),
        None,
    )
    if detail is None:
        raise AppError(code="NOT_FOUND", message="Attendance not available for this subject", status_code=404)

    key = (course_code, section)
    counts = bundle.by_course.get(key)
    sessions = bundle.sessions_by_course.get(key, [])
    sessions = sorted(sessions, key=lambda s: s.session_date, reverse=True)

    ctx = await load_session_row_context(
        tenant_id,
        sessions,
        year=year,
        semester=semester,
        course_keys={(course_code, section)},
    )
    built = build_session_rows(sessions, bundle, ctx, {course_code: subject_label})
    session_rows_full = [
        AttendanceSubjectSessionRowRead(
            session_id=r.session_id,
            date_label=r.date_label,
            time_label=r.time_label,
            faculty_label=r.faculty_label,
            session_type_label=r.session_type_label,
            status_label=r.status_label,
            status_tone=r.status_tone,
        )
        for r in built
    ]

    page = max(1, page)
    page_size = min(max(1, page_size), 50)
    total = len(session_rows_full)
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    start = (page - 1) * page_size
    session_rows = session_rows_full[start : start + page_size]

    attended = counts.attended if counts else 0
    missed = counts.missed if counts else 0
    excused = counts.excused if counts else 0
    hint = None
    hint_tone = None
    if detail.percentage is not None and detail.percentage < detail.min_required:
        hint = f"Required {detail.min_required:g}%"
        hint_tone = "warning"

    table_footer = f"{len(session_rows)} of {total}" if total else "0 of 0"

    return AttendanceSubjectDetailPageRead(
        page_subtitle=f"{course_code} · {subject_label}",
        course_code=course_code,
        section=section,
        subject_label=subject_label,
        percentage=detail.percentage,
        required_percentage=detail.min_required,
        percentage_hint=hint,
        percentage_hint_tone=hint_tone,
        attended_count=attended,
        sessions_held=detail.sessions_held,
        missed_count=missed,
        approved_leave_count=excused,
        session_rows=session_rows,
        table_footer=table_footer,
        total_sessions=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        report_discrepancy_available=_can_discrepancy(scope),
    )


async def get_attendance_calendar_page(
    scope: AccessScope,
    user: User,
    *,
    anchor_date: date | None = None,
) -> AttendanceCalendarPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    anchor = anchor_date or date.today()
    month_start = anchor.replace(day=1)
    context = await _reader.current_academic_context(tenant_id)
    semester_number = context.semester_number if context else None
    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)

    by_date: dict[date, list[str]] = {}
    for sess in bundle.all_sessions:
        rec = bundle.record_by_session.get(sess.id)
        status = rec.status.value if rec else AttendanceMarkStatus.ABSENT.value
        by_date.setdefault(sess.session_date, []).append(status)

    today = date.today()
    weeks: list[list[AttendanceCalendarDayCellRead]] = []
    month_total = 0
    for week in calendar_mod.Calendar(firstweekday=0).monthdatescalendar(anchor.year, anchor.month):
        row: list[AttendanceCalendarDayCellRead] = []
        for day in week:
            in_month = day.month == anchor.month
            statuses = by_date.get(day, []) if in_month else []
            count = len(statuses) if in_month else 0
            if in_month:
                month_total += count
            row.append(
                AttendanceCalendarDayCellRead(
                    anchor_date=day,
                    in_month=in_month,
                    day_number=day.day if in_month else None,
                    session_count=count,
                    is_today=day == today,
                    day_tone=day_tone_from_marks(statuses) if in_month else "muted",
                )
            )
        weeks.append(row)

    if month_start.month == 12:
        next_month = month_start.replace(year=month_start.year + 1, month=1, day=1)
    else:
        next_month = month_start.replace(month=month_start.month + 1, day=1)
    prev_month = month_start - timedelta(days=1)
    prev_month = prev_month.replace(day=1)

    chip = _semester_chip(semester_number, semester)
    return AttendanceCalendarPageRead(
        page_subtitle=anchor.strftime("%B %Y"),
        semester_chip=chip,
        academic_year_label=year,
        semester_label=semester,
        anchor_date=month_start,
        prev_month=prev_month,
        next_month=next_month,
        weeks=weeks,
        month_footer=f"{month_total} session{'s' if month_total != 1 else ''} in {anchor.strftime('%B')}",
    )


async def get_attendance_session_history_page(
    scope: AccessScope,
    user: User,
    *,
    page: int = 1,
    page_size: int = 4,
    q: str | None = None,
    course_code: str | None = None,
    status: str | None = None,
    session_date: date | None = None,
) -> AttendanceSessionHistoryPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    context = await _reader.current_academic_context(tenant_id)
    semester_number = context.semester_number if context else None
    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)

    sessions = sorted(bundle.all_sessions, key=lambda s: (s.session_date, s.course_code), reverse=True)
    course_keys = {(s.course_code, s.section) for s in sessions}
    ctx = await load_session_row_context(
        tenant_id, sessions, year=year, semester=semester, course_keys=course_keys
    )
    rows_full = build_session_rows(sessions, bundle, ctx, course_names)

    needle = (q or "").strip().lower()
    if needle:
        rows_full = [
            r
            for r in rows_full
            if needle in r.subject_label.lower() or needle in r.course_code.lower()
        ]
    if course_code:
        rows_full = [r for r in rows_full if r.course_code == course_code]
    if status:
        rows_full = [r for r in rows_full if r.mark_status == status]
    if session_date:
        rows_full = [r for r in rows_full if r.session_date == session_date]

    page = max(1, page)
    page_size = min(max(1, page_size), 50)
    total = len(rows_full)
    total_pages = max(1, math.ceil(total / page_size)) if total else 1
    start = (page - 1) * page_size
    rows = rows_full[start : start + page_size]
    chip = _semester_chip(semester_number, semester)
    return AttendanceSessionHistoryPageRead(
        snapshot_footer=_snapshot_footer(utcnow()),
        academic_year_label=year,
        semester_label=semester,
        semester_chip=chip,
        subject_options=_history_subject_options(course_names),
        status_options=_status_filter_options(),
        selected_course_code=course_code or None,
        selected_status=status or None,
        search_query=q or None,
        selected_session_date=session_date,
        rows=rows,
        table_footer=f"{len(rows)} of {total}" if total else "0 of 0",
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def get_attendance_shortages_overview_page(
    scope: AccessScope,
    user: User,
) -> AttendanceShortagesOverviewPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)
    min_req = bundle.summary.min_required

    rows: list[AttendanceShortageOverviewRowRead] = []
    for subj in bundle.subjects:
        if subj.percentage is None or subj.percentage >= min_req:
            continue
        status_label, status_tone = shortage_display_status(subj.percentage, min_req)
        sessions = bundle.sessions_by_course.get((subj.course_code, subj.section), [])
        from app.modules.attendance.models import AttendanceRecord

        eff: list[AttendanceRecord] = []
        for s in sessions:
            if s.id in bundle.record_by_session:
                eff.append(bundle.record_by_session[s.id])
            else:
                eff.append(
                    AttendanceRecord(
                        tenant_id=tenant_id,
                        session_id=s.id,
                        student_user_id=user.id,
                        status=AttendanceMarkStatus.ABSENT,
                    )
                )
        extra = classes_needed_to_reach_minimum(eff, bundle.policy, min_required=min_req)
        rows.append(
            AttendanceShortageOverviewRowRead(
                course_code=subj.course_code,
                section=subj.section,
                subject_label=course_names.get(subj.course_code, subj.course_code),
                current_percentage=subj.percentage,
                required_percentage=min_req,
                extra_classes_needed=extra,
                status_label=status_label,
                status_tone=status_tone,
                detail_path=_shortage_detail_path(subj.course_code, subj.section),
            )
        )

    rows.sort(key=lambda r: (r.current_percentage or 0))
    return AttendanceShortagesOverviewPageRead(
        page_subtitle=f"Subjects below {min_req:g}%",
        required_percentage=min_req,
        rows=rows,
        table_footer=f"{len(rows)} subject{'s' if len(rows) != 1 else ''}",
    )


async def get_attendance_shortage_detail_page(
    scope: AccessScope,
    user: User,
    *,
    course_code: str,
    section: str,
) -> AttendanceShortageDetailPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    roster = await _reader.roster_entries(tenant_id, user.id, academic_year_label=year, semester_label=semester)
    if not any(r.course_code == course_code and r.section_code == section for r in roster):
        raise AppError(code="NOT_FOUND", message="Subject not found in your enrollment", status_code=404)

    bundle = await load_student_attendance_bundle(tenant_id, user.id, year=year, semester=semester)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)
    subject_label = course_names.get(course_code, course_code)
    subj = next((s for s in bundle.subjects if s.course_code == course_code and s.section == section), None)
    if subj is None or subj.percentage is None or subj.percentage >= subj.min_required:
        raise AppError(code="NOT_FOUND", message="No attendance shortage for this subject", status_code=404)

    key = (course_code, section)
    counts = bundle.by_course.get(key)
    sessions = bundle.sessions_by_course.get(key, [])
    from app.modules.attendance.models import AttendanceRecord

    eff: list[AttendanceRecord] = []
    for s in sessions:
        if s.id in bundle.record_by_session:
            eff.append(bundle.record_by_session[s.id])
        else:
            eff.append(
                AttendanceRecord(
                    tenant_id=tenant_id,
                    session_id=s.id,
                    student_user_id=user.id,
                    status=AttendanceMarkStatus.ABSENT,
                )
            )
    classes_needed = classes_needed_to_reach_minimum(eff, bundle.policy, min_required=subj.min_required)
    remaining = await count_remaining_class_sessions(
        tenant_id,
        course_code=course_code,
        section=section,
        year=year,
        semester=semester,
        from_date=date.today(),
    )
    attended = counts.attended if counts else 0
    conducted = subj.sessions_held

    projections: list[AttendanceShortageProjectionRead] = []
    if remaining > 0:
        hypothetic = eff + [
            AttendanceRecord(
                tenant_id=tenant_id,
                session_id=sessions[0].id if sessions else tenant_id,
                student_user_id=user.id,
                status=AttendanceMarkStatus.PRESENT,
            )
            for _ in range(remaining)
        ]
        all_pct = calculate_percentage(hypothetic, bundle.policy.rules)
        new_attended = attended + remaining
        new_total = conducted + remaining
        projections.append(
            AttendanceShortageProjectionRead(
                label=f"If you attend all {remaining}",
                detail=f"{new_attended} / {new_total} → {all_pct:g}%",
                percentage=all_pct,
                bar_tone="success",
            )
        )
    if classes_needed is not None and classes_needed > 0:
        hypothetic_min = eff + [
            AttendanceRecord(
                tenant_id=tenant_id,
                session_id=sessions[0].id if sessions else tenant_id,
                student_user_id=user.id,
                status=AttendanceMarkStatus.PRESENT,
            )
            for _ in range(classes_needed)
        ]
        min_pct = calculate_percentage(hypothetic_min, bundle.policy.rules)
        projections.append(
            AttendanceShortageProjectionRead(
                label=f"Minimum to reach {subj.min_required:g}%",
                detail=f"{classes_needed} more",
                percentage=min_pct,
                bar_tone="warning",
            )
        )

    return AttendanceShortageDetailPageRead(
        page_subtitle=f"{course_code} · {subject_label}",
        course_code=course_code,
        section=section,
        subject_label=subject_label,
        attended_count=attended,
        sessions_conducted=conducted,
        current_percentage=subj.percentage,
        required_percentage=subj.min_required,
        remaining_sessions=remaining,
        classes_needed=classes_needed,
        projections=projections,
        report_discrepancy_available=_can_discrepancy(scope),
    )