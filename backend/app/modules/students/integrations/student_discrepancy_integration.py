"""Bridge student portal discrepancies with institutional correction workflow."""

from __future__ import annotations

from beanie import PydanticObjectId

from app.common.time import utcnow
from app.modules.attendance.enums import AttendanceCorrectionStatus, AttendanceMarkStatus
from app.modules.attendance.models import AttendanceCorrectionRequest, AttendanceSession
from app.modules.college_admin.attendance_admin_models import InstitutionAttendanceMarkingConfig
from app.modules.students.student_schedule_enums import DiscrepancyRequestStatus
from app.modules.students.student_schedule_models import StudentAttendanceDiscrepancyRequest

_CORRECTION_WINDOW_LABELS: dict[str, str] = {
    "2_working_days": "Up to 2 working days",
    "3_working_days": "Up to 3 working days",
    "5_working_days": "Up to 5 working days",
    "7_calendar_days": "Up to 7 calendar days",
}


async def correction_decision_time_label(tenant_id: PydanticObjectId) -> str:
    cfg = await InstitutionAttendanceMarkingConfig.find_one({"tenant_id": tenant_id})
    key = cfg.correction_window_key if cfg else "3_working_days"
    return _CORRECTION_WINDOW_LABELS.get(key, "Up to 3 working days")


async def create_institutional_correction_for_student_discrepancy(
    *,
    tenant_id: PydanticObjectId,
    student_user_id: PydanticObjectId,
    session: AttendanceSession,
    claimed_status: AttendanceMarkStatus,
    reason: str,
) -> AttendanceCorrectionRequest:
    correction = AttendanceCorrectionRequest(
        tenant_id=tenant_id,
        faculty_user_id=session.faculty_user_id,
        session_id=session.id,
        student_user_id=student_user_id,
        requested_status=claimed_status,
        reason=reason[:1000],
        status=AttendanceCorrectionStatus.PENDING,
    )
    await correction.insert()
    return correction


async def sync_student_discrepancy_from_correction(correction: AttendanceCorrectionRequest) -> None:
    if correction.student_user_id is None:
        return
    doc = await StudentAttendanceDiscrepancyRequest.find_one(
        {
            "tenant_id": correction.tenant_id,
            "user_id": correction.student_user_id,
            "correction_request_id": correction.id,
        }
    )
    if doc is None:
        doc = await StudentAttendanceDiscrepancyRequest.find_one(
            {
                "tenant_id": correction.tenant_id,
                "user_id": correction.student_user_id,
                "session_id": correction.session_id,
                "status": {
                    "$in": [
                        DiscrepancyRequestStatus.PENDING,
                        DiscrepancyRequestStatus.UNDER_REVIEW,
                    ]
                },
            }
        )
    if doc is None:
        return
    if correction.status == AttendanceCorrectionStatus.APPROVED:
        doc.status = DiscrepancyRequestStatus.APPROVED
    elif correction.status == AttendanceCorrectionStatus.REJECTED:
        doc.status = DiscrepancyRequestStatus.REJECTED
    elif correction.department_endorsed_at is not None:
        doc.status = DiscrepancyRequestStatus.UNDER_REVIEW
    doc.reviewer_note = correction.reviewer_note
    doc.resolved_at = correction.resolved_at or doc.resolved_at
    if doc.correction_request_id is None:
        doc.correction_request_id = correction.id
    await doc.save()