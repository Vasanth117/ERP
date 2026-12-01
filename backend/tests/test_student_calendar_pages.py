"""Student ST 05.08 / 05.09 calendar page APIs."""

from datetime import date, datetime, time, timezone
from uuid import uuid4

import pytest

from app.authorization.permissions import permissions_for_role
from app.common.access import AccessScope
from app.common.roles import Role
from app.common.schemas import Pagination
from app.core.database import close_mongo, connect_to_mongo, document_models
from app.core.security import hash_password
from app.modules.academics.models import AcademicYearContext
from app.modules.college_admin.academic_config_models import (
    AcademicTerm,
    AcademicYear,
    ConfigPublicationStatus,
)
from app.modules.college_admin.institution_calendar_models import InstitutionHoliday
from app.modules.auth.models import User
from app.modules.students.timetable_service import (
    export_academic_calendar_key_dates,
    get_timetable_academic_calendar_page,
    get_timetable_holiday_event_calendar_page,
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


async def _seed_student() -> tuple[Tenant, User, AccessScope]:
    tenant = Tenant(name="College", code=f"cal_{uuid4().hex[:6]}")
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
    year = AcademicYear(
        tenant_id=tenant.id,
        year_code="2025-26",
        label="2025-26",
        start_date=date(2025, 7, 1),
        end_date=date(2026, 6, 30),
        is_current=True,
        status=ConfigPublicationStatus.PUBLISHED,
    )
    await year.insert()
    term = AcademicTerm(
        tenant_id=tenant.id,
        academic_year_id=year.id,
        term_code="ODD",
        label="Odd",
        start_date=date(2025, 8, 17),
        end_date=date(2025, 12, 23),
        mid_semester_exam_date=date(2025, 9, 21),
        status=ConfigPublicationStatus.PUBLISHED,
        is_current=True,
    )
    await term.insert()
    await InstitutionHoliday(
        tenant_id=tenant.id,
        academic_year_id=year.id,
        holiday_id="H1",
        title="Christmas",
        start_date=date(2026, 12, 25),
        holiday_type="gazetted",
        applies_to="all",
    ).insert()
    return tenant, user, scope


@pytest.mark.anyio
async def test_academic_calendar_page_key_dates(db_ready) -> None:
    _, user, scope = await _seed_student()
    page = await get_timetable_academic_calendar_page(scope, user, pagination=Pagination(limit=20, offset=0))
    assert page.page_title == "Academic Calendar"
    assert "2025-26" in page.page_subtitle
    titles = {row.event_name for row in page.rows}
    assert "Semester starts" in titles
    assert any("Internal examinations" in t for t in titles)


@pytest.mark.anyio
async def test_holiday_calendar_page_upcoming(db_ready) -> None:
    _, user, scope = await _seed_student()
    page = await get_timetable_holiday_event_calendar_page(scope, user, pagination=Pagination(limit=20, offset=0))
    assert page.page_title == "Holiday and Event Calendar"
    assert any(row.name == "Christmas" for row in page.rows)


@pytest.mark.anyio
async def test_academic_calendar_export(db_ready) -> None:
    _, user, scope = await _seed_student()
    export = await export_academic_calendar_key_dates(scope, user)
    assert export.filename.endswith(".csv")
    assert "Semester starts" in export.csv_content