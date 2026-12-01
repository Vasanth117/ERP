"""ST 06.09 / ST 06.11 discrepancy request pages."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId

from app.api.deps import AccessScope
from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.time import utcnow
from app.core.exceptions import AppError
from app.modules.attendance.enums import AttendanceMarkStatus, AttendanceSessionStatus
from app.modules.attendance.models import AttendanceRecord, AttendanceSession
from app.modules.auth.models import User
from app.modules.students.integrations.attendance_reader import (
    academic_term,
    effective_status,
    load_student_attendance_bundle,
    mark_status_label_tone,
)
from app.modules.students.integrations.change_notifications_reader import roster_subject_labels
from app.modules.students.integrations.student_discrepancy_integration import correction_decision_time_label
from app.modules.students.policy import require_student_scope
from app.modules.students.student_schedule_enums import DiscrepancyRequestStatus
from app.modules.students.student_schedule_models import StudentAttendanceDiscrepancyRequest
from app.modules.students.student_schedule_schemas import (
    AttendanceDiscrepancyRequestsPageRead,
    AttendanceDiscrepancySubmitPageRead,
    DiscrepancyEligibleSessionRead,
    DiscrepancyRequestHistoryRowRead,
    DiscrepancyRequestTimelineStepRead,
    DiscrepancyStatusOptionRead,
)

_IST = ZoneInfo("Asia/Kolkata")
_MONTH_ABBR = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")

def _build_checklist_items(
    *,
    subject: str | None,
    session_date: date | None,
    recorded_label: str | None,
) -> list[str]:
    items = ["I am raising a correction only for my own attendance mark."]
    if subject and session_date and recorded_label:
        items.append(
            f"I checked {subject} on {_fmt_long_date(session_date)} — college record shows {recorded_label}."
        )
    else:
        items.append("I will select the session that needs correction from my published attendance.")
    items.extend(
        [
            "My written explanation will be truthful and complete.",
            "I understand repeated or false claims may be rejected under college policy.",
        ]
    )
    return items

_EXPECTED_STATUS_OPTIONS = (
    AttendanceMarkStatus.PRESENT,
    AttendanceMarkStatus.LATE,
    AttendanceMarkStatus.EXCUSED,
)


def _fmt_short_date(d: date) -> str:
    return f"{d.day:02d} {_MONTH_ABBR[d.month - 1]}"


def _fmt_long_date(d: date) -> str:
    return f"{d.day:02d} {_MONTH_ABBR[d.month - 1]} {d.year}"


def _snapshot_footer(now: datetime) -> str:
    return now.astimezone(_IST).strftime("Snapshot · %d %b %Y, %H:%M IST")


def _request_display_id(doc: StudentAttendanceDiscrepancyRequest) -> str:
    local = doc.submitted_at.astimezone(_IST)
    suffix = int(str(doc.id)[-6:], 16) % 1000
    return f"ADR-{local.strftime('%y%m')}-{suffix:03d}"


def _status_label_tone(status: DiscrepancyRequestStatus) -> tuple[str, str]:
    if status == DiscrepancyRequestStatus.APPROVED:
        return "Approved", "success"
    if status == DiscrepancyRequestStatus.REJECTED:
        return "Rejected", "danger"
    if status == DiscrepancyRequestStatus.CANCELLED:
        return "Cancelled", "muted"
    return "Under review", "warning"


def _claimed_label(status: AttendanceMarkStatus) -> str:
    label, _ = mark_status_label_tone(status)
    return label


def _timeline_for(doc: StudentAttendanceDiscrepancyRequest) -> list[DiscrepancyRequestTimelineStepRead]:
    submitted = doc.submitted_at.astimezone(_IST)
    steps: list[DiscrepancyRequestTimelineStepRead] = [
        DiscrepancyRequestTimelineStepRead(
            label="Submitted",
            detail=submitted.strftime("%d %b"),
            step_tone="success",
            reached=True,
        )
    ]
    in_review = doc.status in (
        DiscrepancyRequestStatus.PENDING,
        DiscrepancyRequestStatus.UNDER_REVIEW,
    )
    decided = doc.status in (
        DiscrepancyRequestStatus.APPROVED,
        DiscrepancyRequestStatus.REJECTED,
    )
    review_detail = "In progress" if in_review else ("Complete" if decided else "Pending")
    review_tone = "warning" if in_review else ("success" if decided else "muted")
    steps.append(
        DiscrepancyRequestTimelineStepRead(
            label="Faculty review",
            detail=review_detail,
            step_tone=review_tone,
            reached=True,
        )
    )
    if doc.status == DiscrepancyRequestStatus.APPROVED:
        decision_detail = doc.resolved_at.astimezone(_IST).strftime("%d %b") if doc.resolved_at else "Approved"
        decision_tone = "success"
        reached = True
    elif doc.status == DiscrepancyRequestStatus.REJECTED:
        decision_detail = doc.resolved_at.astimezone(_IST).strftime("%d %b") if doc.resolved_at else "Rejected"
        decision_tone = "danger"
        reached = True
    else:
        decision_detail = "Pending"
        decision_tone = "muted"
        reached = False
    steps.append(
        DiscrepancyRequestTimelineStepRead(
            label="Decision",
            detail=decision_detail,
            step_tone=decision_tone,
            reached=reached,
        )
    )
    return steps


async def _faculty_display_name(session: AttendanceSession) -> str:
    user = await User.get(session.faculty_user_id)
    if user is None:
        return "Faculty reviewer"
    return user.full_name or "Faculty reviewer"


def _can_discrepancy(scope: AccessScope) -> bool:
    return Permission.STUDENT_ATTENDANCE_DISCREPANCY in scope.effective_permissions


async def get_attendance_discrepancy_requests_page(
    scope: AccessScope,
    user: User,
    *,
    selected_request_id: str | None = None,
) -> AttendanceDiscrepancyRequestsPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_READ)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)

    docs = (
        await StudentAttendanceDiscrepancyRequest.find({"tenant_id": tenant_id, "user_id": user.id})
        .sort("-submitted_at")
        .to_list()
    )
    rows: list[DiscrepancyRequestHistoryRowRead] = []
    for doc in docs:
        status_label, status_tone = _status_label_tone(doc.status)
        rows.append(
            DiscrepancyRequestHistoryRowRead(
                request_id=str(doc.id),
                display_request_id=_request_display_id(doc),
                subject_label=course_names.get(doc.course_code, doc.course_code),
                session_date_label=_fmt_short_date(doc.session_date),
                expected_status_label=_claimed_label(doc.claimed_status),
                status_label=status_label,
                status_tone=status_tone,
                timeline=_timeline_for(doc),
            )
        )

    selected = selected_request_id
    if not selected and rows:
        selected = rows[0].request_id
    selected_row = next((r for r in rows if r.request_id == selected), None)

    return AttendanceDiscrepancyRequestsPageRead(
        new_request_available=_can_discrepancy(scope),
        snapshot_footer=_snapshot_footer(utcnow()),
        rows=rows,
        table_footer=f"{len(rows)} request{'s' if len(rows) != 1 else ''}",
        selected_request_id=selected,
        selected_timeline=selected_row.timeline if selected_row else [],
        selected_display_request_id=selected_row.display_request_id if selected_row else None,
    )


async def _eligible_sessions(
    tenant_id: PydanticObjectId,
    user_id: PydanticObjectId,
    *,
    year: str,
    semester: str,
    course_names: dict[str, str],
) -> list[DiscrepancyEligibleSessionRead]:
    bundle = await load_student_attendance_bundle(tenant_id, user_id, year=year, semester=semester)
    pending_sessions: set[str] = {
        str(d.session_id)
        for d in await StudentAttendanceDiscrepancyRequest.find(
            {
                "tenant_id": tenant_id,
                "user_id": user_id,
                "status": {"$in": [DiscrepancyRequestStatus.PENDING, DiscrepancyRequestStatus.UNDER_REVIEW]},
            }
        ).to_list()
    }
    out: list[DiscrepancyEligibleSessionRead] = []
    for sess in bundle.all_sessions:
        if sess.status != AttendanceSessionStatus.SUBMITTED:
            continue
        sid = str(sess.id)
        if sid in pending_sessions:
            continue
        rec = bundle.record_by_session.get(sess.id)
        eff = effective_status(rec)
        recorded_label, _ = mark_status_label_tone(eff)
        out.append(
            DiscrepancyEligibleSessionRead(
                session_id=sid,
                subject_label=course_names.get(sess.course_code, sess.course_code),
                date_label=_fmt_long_date(sess.session_date),
                short_date_label=_fmt_short_date(sess.session_date),
                recorded_status_label=recorded_label,
            )
        )
    out.sort(key=lambda r: r.date_label, reverse=True)
    if out:
        return out

    records = await AttendanceRecord.find(
        {"tenant_id": tenant_id, "student_user_id": user_id}
    ).to_list()
    if not records:
        return []
    session_ids = list({r.session_id for r in records})
    sessions = await AttendanceSession.find(
        {
            "_id": {"$in": session_ids},
            "tenant_id": tenant_id,
            "academic_year_label": year,
            "status": AttendanceSessionStatus.SUBMITTED,
        }
    ).to_list()
    for sess in sessions:
        sid = str(sess.id)
        if sid in pending_sessions:
            continue
        rec = next((r for r in records if r.session_id == sess.id), None)
        eff = effective_status(rec)
        recorded_label, _ = mark_status_label_tone(eff)
        out.append(
            DiscrepancyEligibleSessionRead(
                session_id=sid,
                subject_label=course_names.get(sess.course_code, sess.course_code),
                date_label=_fmt_long_date(sess.session_date),
                short_date_label=_fmt_short_date(sess.session_date),
                recorded_status_label=recorded_label,
            )
        )
    out.sort(key=lambda r: r.date_label, reverse=True)
    return out


async def get_attendance_discrepancy_submit_page(
    scope: AccessScope,
    user: User,
    *,
    session_id: str | None = None,
) -> AttendanceDiscrepancySubmitPageRead:
    authorize(scope, Permission.STUDENT_ATTENDANCE_DISCREPANCY)
    tenant_id = require_student_scope(scope)
    year, semester = await academic_term(tenant_id)
    course_names = await roster_subject_labels(tenant_id, user.id, year=year, semester=semester)
    eligible = await _eligible_sessions(tenant_id, user.id, year=year, semester=semester, course_names=course_names)
    decision_label = await correction_decision_time_label(tenant_id)

    options = [
        DiscrepancyStatusOptionRead(value=s.value, label=mark_status_label_tone(s)[0])
        for s in _EXPECTED_STATUS_OPTIONS
    ]

    if not session_id:
        hint = (
            "No published sessions in your roster yet. After faculty submits attendance, sessions appear here. "
            "You can also start from Calendar & history once sessions are recorded."
            if not eligible
            else None
        )
        return AttendanceDiscrepancySubmitPageRead(
            checklist_items=_build_checklist_items(subject=None, session_date=None, recorded_label=None),
            eligible_sessions=eligible,
            eligible_sessions_hint=hint,
            expected_status_options=options,
            supporting_file_available=False,
            supporting_file_label="File upload is not enabled for your institution",
            decision_time_label=decision_label,
        )

    sid = PydanticObjectId(session_id)
    session = await AttendanceSession.get(sid)
    if session is None or str(session.tenant_id) != str(tenant_id):
        raise AppError(code="NOT_FOUND", message="Attendance session not found", status_code=404)
    if session.status != AttendanceSessionStatus.SUBMITTED:
        raise AppError(code="INVALID", message="This session is not open for correction requests", status_code=400)

    record = await AttendanceRecord.find_one({"session_id": sid, "student_user_id": user.id})
    eff = effective_status(record)
    recorded_label, _ = mark_status_label_tone(eff)
    subject = course_names.get(session.course_code, session.course_code)
    reviewer = await _faculty_display_name(session)

    return AttendanceDiscrepancySubmitPageRead(
        checklist_items=_build_checklist_items(
            subject=subject,
            session_date=session.session_date,
            recorded_label=recorded_label,
        ),
        session_id=session_id,
        subject_label=subject,
        session_date_label=_fmt_long_date(session.session_date),
        context_subtitle=f"{subject} · {_fmt_short_date(session.session_date)}",
        recorded_status_label=recorded_label,
        expected_status_options=options,
        default_expected_status=AttendanceMarkStatus.PRESENT.value,
        reviewer_name=reviewer,
        decision_time_label=decision_label,
        supporting_file_available=False,
        supporting_file_label="File upload is not enabled for your institution",
        eligible_sessions=eligible,
    )