"""ST 06 student attendance overview and subjects pages."""

from datetime import date
from uuid import uuid4

import pytest

from app.authorization.permissions import permissions_for_role
from app.common.access import AccessScope
from app.common.roles import Role
from app.core.database import close_mongo, connect_to_mongo, document_models
from app.core.security import hash_password
from app.modules.academics.curriculum_models import EnrollmentRosterEntry
from app.modules.academics.models import AcademicYearContext
from app.modules.attendance.enums import AttendanceMarkStatus, AttendanceSessionStatus
from app.modules.attendance.models import AttendancePolicyReference, AttendanceRecord, AttendanceSession
from app.modules.auth.models import User
from app.modules.students.attendance_discrepancy_page_service import (
    get_attendance_discrepancy_requests_page,
    get_attendance_discrepancy_submit_page,
)
from app.modules.students.attendance_page_service import (
    get_attendance_calendar_page,
    get_attendance_overview_page,
    get_attendance_session_history_page,
    get_attendance_shortage_detail_page,
    get_attendance_shortages_overview_page,
    get_attendance_subject_detail_page,
    get_attendance_subjects_page,
)
from app.modules.tenants.models import Department, Tenant


@pytest.fixture
async def db_ready():
    try:
        await connect_to_mongo()
    except Exception as exc:
        pytest.skip(f"MongoDB not available: {exc}")
    for model in document_models():
        await model.get_motor_collection().delete_many({})
    yield
    await close_mongo()


async def _seed_student(suffix: str) -> tuple[Tenant, User, AccessScope]:
    tenant = Tenant(name="College", code=f"st06_{suffix}")
    await tenant.insert()
    dept = Department(tenant_id=tenant.id, name="CSE", code="CSE")
    await dept.insert()
    user = User(
        email=f"st06+{suffix}@example.com",
        hashed_password=hash_password("password1234567890"),
        full_name="Student",
        role=Role.STUDENT,
        tenant_id=tenant.id,
        department_id=dept.id,
    )
    await user.insert()
    scope = AccessScope(
        role=Role.STUDENT,
        user_id=user.id,
        tenant_id=tenant.id,
        department_id=dept.id,
        effective_permissions=permissions_for_role(Role.STUDENT),
    )
    return tenant, user, scope


@pytest.mark.anyio
async def test_st06_overview_and_subjects_pages(db_ready):
    suffix = uuid4().hex[:8]
    tenant, user, scope = await _seed_student(suffix)
    await AcademicYearContext(
        tenant_id=tenant.id,
        academic_year_label="2025-26",
        semester_label="Odd",
        semester_number=5,
        is_current=True,
    ).insert()
    await AttendancePolicyReference(tenant_id=tenant.id, rules__min_percentage_required=75.0).insert()
    await EnrollmentRosterEntry(
        tenant_id=tenant.id,
        course_id="c1",
        course_code="CS3591",
        section_code="A",
        student_user_id=user.id,
        roll_number="R1",
        display_name="Student",
        academic_year_label="2025-26",
        semester_label="Odd",
    ).insert()
    sess = await AttendanceSession(
        tenant_id=tenant.id,
        faculty_user_id=user.id,
        course_id="c1",
        course_code="CS3591",
        section="A",
        session_date=date(2026, 11, 6),
        academic_year_label="2025-26",
        semester_label="Odd",
        status=AttendanceSessionStatus.SUBMITTED,
    ).insert()
    await AttendanceRecord(
        tenant_id=tenant.id,
        session_id=sess.id,
        student_user_id=user.id,
        status=AttendanceMarkStatus.ABSENT,
    ).insert()

    overview = await get_attendance_overview_page(scope, user)
    assert overview.page_title == "Attendance Dashboard"
    assert overview.dashboard_kpis.sessions_conducted == 1
    assert overview.shortage_alert is not None

    subjects = await get_attendance_subjects_page(scope, user)
    assert len(subjects.rows) == 1
    assert subjects.rows[0].status_label == "Shortage"

    detail = await get_attendance_subject_detail_page(
        scope, user, course_code="CS3591", section="A", page=1, page_size=4
    )
    assert detail.sessions_held == 1
    assert detail.session_rows[0].status_label == "Absent"

    calendar = await get_attendance_calendar_page(scope, user, anchor_date=None)
    assert calendar.weeks
    assert any(
        cell.in_month and cell.session_count >= 1
        for week in calendar.weeks
        for cell in week
    )

    history = await get_attendance_session_history_page(
        scope,
        user,
        page=1,
        page_size=4,
        q=None,
        course_code=None,
        status=None,
        session_date=date(2026, 11, 6),
    )
    assert history.total >= 1
    assert history.rows[0].status_label == "Absent"

    shortages = await get_attendance_shortages_overview_page(scope, user)
    assert len(shortages.rows) == 1
    assert shortages.rows[0].course_code == "CS3591"

    shortage_detail = await get_attendance_shortage_detail_page(
        scope, user, course_code="CS3591", section="A"
    )
    assert shortage_detail.sessions_conducted == 1
    assert shortage_detail.classes_needed is not None

    requests_page = await get_attendance_discrepancy_requests_page(scope, user)
    assert requests_page.page_title == "Request Status and History"
    submit_page = await get_attendance_discrepancy_submit_page(scope, user, session_id=None)
    assert len(submit_page.checklist_items) >= 3