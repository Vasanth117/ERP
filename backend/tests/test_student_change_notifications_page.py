"""ST 05.10 timetable change notifications page."""

from datetime import datetime, timezone
from uuid import uuid4

import pytest

from app.authorization.permissions import permissions_for_role
from app.common.access import AccessScope
from app.common.roles import Role
from app.common.schemas import Pagination
from app.common.time import utcnow
from app.core.database import close_mongo, connect_to_mongo, document_models
from app.core.security import hash_password
from app.modules.academics.curriculum_models import EnrollmentRosterEntry
from app.modules.academics.models import AcademicYearContext, TimetableChangeLog
from app.modules.auth.models import User
from app.modules.students.student_schedule_models import StudentTimetableView
from app.modules.students.timetable_service import (
    get_timetable_change_notifications_page,
    mark_all_timetable_change_notifications_read,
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


async def _seed() -> tuple[User, AccessScope]:
    tenant = Tenant(name="College", code=f"chg_{uuid4().hex[:6]}")
    await tenant.insert()
    dept = Department(tenant_id=tenant.id, name="CSE", code="CSE")
    await dept.insert()
    user = User(
        email=f"stu+{uuid4().hex[:6]}@example.com",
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
    await AcademicYearContext(
        tenant_id=tenant.id,
        academic_year_label="2025-26",
        semester_label="Odd",
        is_current=True,
    ).insert()
    await EnrollmentRosterEntry(
        tenant_id=tenant.id,
        course_id="CRS1",
        course_code="NET201",
        section_code="A",
        student_user_id=user.id,
        roll_number="R1",
        display_name="Student",
        academic_year_label="2025-26",
        semester_label="Odd",
    ).insert()
    await TimetableChangeLog(
        tenant_id=tenant.id,
        faculty_user_id=user.id,
        change_type="room_change",
        summary="Networks lab moved to Thu 11:10",
        effective_at=datetime(2025, 11, 8, 9, 0, tzinfo=timezone.utc),
        new_values={"course_code": "NET201"},
    ).insert()
    return user, scope


@pytest.mark.anyio
async def test_change_notifications_page_and_mark_read(db_ready) -> None:
    user, scope = await _seed()
    page = await get_timetable_change_notifications_page(
        scope, user, pagination=Pagination(limit=10, offset=0)
    )
    assert page.page_title == "Timetable Change Notifications"
    assert len(page.rows) == 1
    assert page.rows[0].status_label == "New"
    assert "Networks" in page.rows[0].change_summary

    await mark_all_timetable_change_notifications_read(scope, user)
    prefs = await StudentTimetableView.find_one({"tenant_id": user.tenant_id, "user_id": user.id})
    assert prefs is not None
    assert prefs.acknowledged_change_ids

    page2 = await get_timetable_change_notifications_page(
        scope, user, pagination=Pagination(limit=10, offset=0)
    )
    assert page2.rows[0].status_label == "Seen"
    assert page2.unread_count == 0