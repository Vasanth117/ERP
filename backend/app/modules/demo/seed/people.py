"""Students, faculty, and role-based staff accounts."""

from beanie.odm.operators.find.comparison import Eq

from app.common.roles import Role
from app.common.time import utcnow
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.demo.constants import DEMO_EMAIL_DOMAIN, DEMO_PASSWORD, DEPARTMENTS, ROLE_ACCOUNTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.college_admin.student_admin_models import StudentGuardianRelationship
from app.modules.demo.seed.people_bulk import bulk_seed_faculty, bulk_seed_students
from app.modules.demo.seed.util import chunked_insert, fake_phone, safe_insert
from app.modules.parents.enums import ParentRelationshipStatus, ParentRelationshipType
from app.modules.parents.models import ParentStudentRelationship
from app.modules.students.models import StudentProfile

_HOD_NAMES = ("Anitha", "Karthik", "Meera", "Suresh", "Priya", "Ramesh", "Lakshmi", "Vijay")


def _role_from_key(key: str) -> Role:
    return Role(key)


async def _ensure_named_staff(ctx: DemoSeedContext, password_hash: str) -> None:
    tenant_id = ctx.tenant.id
    dept_codes = [d[0] for d in DEPARTMENTS]
    for idx, dept_code in enumerate(dept_codes):
        dept = ctx.departments[dept_code]
        hod_email = f"hod.{dept_code.lower()}@{DEMO_EMAIL_DOMAIN}"
        hod = await User.find_one(Eq(User.email, hod_email.lower()), Eq(User.tenant_id, tenant_id))
        if hod is None:
            hod = User(
                email=hod_email.lower(),
                hashed_password=password_hash,
                full_name=f"Prof. {_HOD_NAMES[idx % len(_HOD_NAMES)]} {dept_code} (HOD)",
                role=Role.DEPARTMENT_ADMIN,
                tenant_id=tenant_id,
                department_id=dept.id,
                is_active=True,
            )
            await hod.insert()
        ctx.staff_users[f"hod_{dept_code}"] = hod

    for key, email, full_name, role_key in ROLE_ACCOUNTS:
        if key == "college_admin":
            continue
        role = _role_from_key(role_key)
        first_dept_code = dept_codes[0]
        dept_id = ctx.departments[first_dept_code].id if role == Role.DEPARTMENT_ADMIN else None
        user = await User.find_one(Eq(User.email, email.lower()), Eq(User.tenant_id, tenant_id))
        if user is None:
            user = User(
                email=email.lower(),
                hashed_password=password_hash,
                full_name=full_name,
                role=role,
                tenant_id=tenant_id,
                department_id=dept_id,
                is_active=True,
            )
            await user.insert()
        ctx.staff_users[key] = user
    ctx.staff_users["college_admin"] = ctx.admin


async def seed_people(ctx: DemoSeedContext, *, student_count: int, faculty_count: int) -> DemoSeedContext:
    tenant_id = ctx.tenant.id
    password_hash = hash_password(DEMO_PASSWORD)
    await _ensure_named_staff(ctx, password_hash)

    existing_students = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).count()
    existing_faculty_users = await User.find(
        Eq(User.tenant_id, tenant_id),
        Eq(User.role, Role.FACULTY),
    ).count()

    if existing_faculty_users < faculty_count:
        faculty_users = await bulk_seed_faculty(
            ctx,
            faculty_count=faculty_count,
            password_hash=password_hash,
            start_index=existing_faculty_users,
        )
    else:
        faculty_users = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.FACULTY)).to_list()

    if existing_students < student_count:
        student_users = await bulk_seed_students(
            ctx,
            student_count=student_count,
            password_hash=password_hash,
            start_index=existing_students,
        )
    else:
        student_users = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.STUDENT)).to_list()

    parent_user = ctx.staff_users.get("parent")
    if parent_user and student_users:
        for student in student_users[:3]:
            exists = await ParentStudentRelationship.find_one(
                Eq(ParentStudentRelationship.tenant_id, tenant_id),
                Eq(ParentStudentRelationship.parent_user_id, parent_user.id),
                Eq(ParentStudentRelationship.student_user_id, student.id),
            )
            if exists is None:
                await safe_insert(
                    ParentStudentRelationship(
                        tenant_id=tenant_id,
                        parent_user_id=parent_user.id,
                        student_user_id=student.id,
                        relationship_type=ParentRelationshipType.FATHER,
                        status=ParentRelationshipStatus.ACTIVE,
                        verified_at=utcnow(),
                        verified_by=ctx.admin.id,
                    )
                )
        guardians = [
            StudentGuardianRelationship(
                tenant_id=tenant_id,
                user_id=student.id,
                guardian_name=parent_user.full_name,
                relationship="Father",
                phone=fake_phone(1),
                email=parent_user.email,
                portal_access_allowed=True,
            )
            for student in student_users[:3]
        ]
        await chunked_insert(StudentGuardianRelationship, guardians)

    ctx.faculty_users = faculty_users
    ctx.student_users = student_users
    return ctx
