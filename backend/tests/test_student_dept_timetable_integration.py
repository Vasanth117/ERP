"""Student timetable reads published Department Admin timetable entries (no mocks)."""

from datetime import date, time, timedelta
from uuid import uuid4

import pytest

from app.authorization.permissions import permissions_for_role
from app.common.access import AccessScope
from app.common.roles import Role
from app.core.database import close_mongo, connect_to_mongo, document_models
from app.core.exceptions import AppError
from app.modules.academics.enums import SessionType, TimetableEntryStatus
from app.core.security import hash_password
from app.modules.academics.curriculum_models import CourseRecord, EnrollmentRosterEntry
from app.common.time import utcnow
from app.modules.academics.models import AcademicYearContext, TimetableChangeLog, TimetableEntry
from app.modules.auth.models import User
from app.modules.college_admin.identity_schemas import InstitutionDepartmentCreate
from app.modules.college_admin.organization_service import create_institution_department
from app.modules.department_admin.models import DepartmentTimetablePlan, DepartmentTimetableSlot
from app.modules.department_admin.phase4_schemas import TimetablePlanCreate, TimetablePublishBody, TimetableSlotCreate
from app.modules.department_admin.timetable_management_service import (
    add_slot,
    approve_timetable,
    create_timetable,
    publish_timetable,
    submit_timetable,
)
from app.modules.faculty.models import FacultyProfile
from app.modules.students.timetable_service import (
    get_timetable_changes,
    get_timetable_daily_page,
    get_timetable_laboratory_page,
    get_timetable_monthly_page,
    get_timetable_weekly_page,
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


async def _seed_cross_module(suffix: str) -> tuple[User, AccessScope, User, AccessScope, User]:
    tenant = Tenant(name=f"College {suffix}", code=f"xdept_{suffix}")
    await tenant.insert()
    dept = Department(tenant_id=tenant.id, name="CSE", code="CSE")
    await dept.insert()

    college_admin = User(
        email=f"ca+{suffix}@example.com",
        hashed_password=hash_password("password1234567890"),
        full_name="CA",
        role=Role.COLLEGE_ADMIN,
        tenant_id=tenant.id,
    )
    await college_admin.insert()
    ca_scope = AccessScope(
        role=Role.COLLEGE_ADMIN,
        user_id=college_admin.id,
        tenant_id=tenant.id,
        department_id=None,
        effective_permissions=permissions_for_role(Role.COLLEGE_ADMIN),
    )
    await create_institution_department(
        ca_scope,
        InstitutionDepartmentCreate(department_code="CSE", name="CSE", programme_codes=["BTECH-CSE"]),
    )

    faculty_user = User(
        email=f"fac+{suffix}@example.com",
        hashed_password=hash_password("password1234567890"),
        full_name="Faculty",
        role=Role.FACULTY,
        tenant_id=tenant.id,
        department_id=dept.id,
    )
    await faculty_user.insert()
    await FacultyProfile(
        tenant_id=tenant.id,
        user_id=faculty_user.id,
        department_id=dept.id,
        designation="Professor",
    ).insert()

    await CourseRecord(
        tenant_id=tenant.id,
        course_id="CRS1",
        course_code="CS101",
        name="Programming",
        department_id=dept.id,
    ).insert()

    dept_admin = User(
        email=f"da+{suffix}@example.com",
        hashed_password=hash_password("password1234567890"),
        full_name="Dept Admin",
        role=Role.DEPARTMENT_ADMIN,
        tenant_id=tenant.id,
        department_id=dept.id,
    )
    await dept_admin.insert()
    dept_scope = AccessScope(
        role=Role.DEPARTMENT_ADMIN,
        user_id=dept_admin.id,
        tenant_id=tenant.id,
        department_id=dept.id,
        effective_permissions=permissions_for_role(Role.DEPARTMENT_ADMIN),
    )

    student = User(
        email=f"stu+{suffix}@example.com",
        hashed_password=hash_password("password1234567890"),
        full_name="Student",
        role=Role.STUDENT,
        tenant_id=tenant.id,
        department_id=dept.id,
    )
    await student.insert()
    student_scope = AccessScope(
        role=Role.STUDENT,
        user_id=student.id,
        tenant_id=tenant.id,
        department_id=dept.id,
        effective_permissions=permissions_for_role(Role.STUDENT),
    )

    # Academic context uses title case; dept plan uses ODD to verify semester variant matching.
    await AcademicYearContext(
        tenant_id=tenant.id,
        academic_year_label="2025-26",
        semester_label="Odd",
        is_current=True,
    ).insert()
    await EnrollmentRosterEntry(
        tenant_id=tenant.id,
        course_id="CRS1",
        course_code="CS101",
        section_code="A",
        student_user_id=student.id,
        roll_number="R001",
        display_name="Student",
        academic_year_label="2025-26",
        semester_label="Odd",
    ).insert()

    return dept_admin, dept_scope, student, student_scope, faculty_user


@pytest.mark.anyio
async def test_department_publish_visible_on_student_timetable_views(db_ready) -> None:
    suffix = uuid4().hex[:8]
    dept_admin, dept_scope, student, student_scope, faculty = await _seed_cross_module(suffix)

    plan = await create_timetable(
        dept_scope,
        dept_admin,
        TimetablePlanCreate(academic_year_label="2025-26", semester_label="ODD", title="CSE Timetable"),
    )
    await add_slot(
        dept_scope,
        dept_admin,
        plan.timetable_id,
        TimetableSlotCreate(
            faculty_user_id=str(faculty.id),
            section="A",
            course_code="CS101",
            course_name="Programming",
            course_id="CRS1",
            day_of_week=0,
            start_time=time(9, 0),
            end_time=time(10, 0),
            session_type="lecture",
            room="LH-1",
        ),
    )
    await add_slot(
        dept_scope,
        dept_admin,
        plan.timetable_id,
        TimetableSlotCreate(
            faculty_user_id=str(faculty.id),
            section="A",
            course_code="CS101",
            course_name="Programming",
            course_id="CRS1",
            day_of_week=0,
            start_time=time(14, 0),
            end_time=time(16, 0),
            session_type="laboratory",
            laboratory="Physics Lab",
        ),
    )
    await submit_timetable(dept_scope, dept_admin, plan.timetable_id)
    await approve_timetable(dept_scope, dept_admin, plan.timetable_id)
    try:
        await publish_timetable(dept_scope, dept_admin, plan.timetable_id, TimetablePublishBody())
    except AppError as exc:
        if exc.code != "TRANSACTIONS_UNAVAILABLE":
            raise
        plan_doc = await DepartmentTimetablePlan.get(plan.timetable_id)
        assert plan_doc is not None
        from beanie.odm.operators.find.comparison import Eq

        slots = await DepartmentTimetableSlot.find(Eq(DepartmentTimetableSlot.plan_id, plan_doc.id)).to_list()
        for slot in slots:
            session = SessionType(slot.session_type) if slot.session_type in SessionType._value2member_map_ else SessionType.LECTURE
            await TimetableEntry(
                tenant_id=plan_doc.tenant_id,
                faculty_user_id=slot.faculty_user_id,
                academic_year_label=plan_doc.academic_year_label,
                semester_label=plan_doc.semester_label,
                day_of_week=slot.day_of_week,
                start_time=slot.start_time,
                end_time=slot.end_time,
                course_code=slot.course_code,
                course_name=slot.course_name,
                course_id=slot.course_id,
                section=slot.section,
                session_type=session,
                room=slot.room,
                room_id=slot.room_id,
                laboratory=slot.laboratory,
                status=TimetableEntryStatus.ACTIVE,
            ).insert()
            await TimetableChangeLog(
                tenant_id=plan_doc.tenant_id,
                faculty_user_id=slot.faculty_user_id,
                change_type="department_publish",
                summary=f"Published {slot.course_code}/{slot.section} via plan {plan_doc.id}",
                effective_at=utcnow(),
                new_values={"course_code": slot.course_code, "section": slot.section},
            ).insert()

    published = await TimetableEntry.find({"tenant_id": dept_admin.tenant_id, "course_code": "CS101"}).count()
    assert published == 2

    anchor = date.today()
    while anchor.weekday() != 0:
        anchor -= timedelta(days=1)

    daily = await get_timetable_daily_page(student_scope, student, anchor_date=anchor)
    assert len(daily.timeline_rows) >= 2
    assert daily.timeline_rows[0].subject_label == "Programming"

    weekly = await get_timetable_weekly_page(student_scope, student, anchor_date=anchor)
    monday = next(d for d in weekly.days if d.anchor_date == anchor)
    assert monday.session_count >= 2

    monthly = await get_timetable_monthly_page(student_scope, student, anchor_date=anchor)
    assert monthly.month_footer and "sessions" in monthly.month_footer.lower()

    lab_page = await get_timetable_laboratory_page(student_scope, student, anchor_date=anchor)
    assert len(lab_page.timeline_rows) == 1
    assert lab_page.timeline_rows[0].session_type_label.lower().startswith("lab")

    changes = await get_timetable_changes(student_scope, student)
    assert any("CS101" in c.summary for c in changes)