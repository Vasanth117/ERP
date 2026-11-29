"""Mirror tenant departments into InstitutionDepartment and remap FK ids for dashboards."""

from __future__ import annotations

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq

from app.modules.auth.models import User
from app.modules.college_admin.faculty_admin_models import EmployeeRecord, FacultyRecord
from app.modules.college_admin.identity_models import DepartmentKind, DepartmentStaffAssociation, DepartmentStatus, InstitutionDepartment
from app.modules.college_admin.student_admin_models import StudentRecord
from app.modules.demo.constants import DEPARTMENTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert, safe_insert
from app.modules.faculty.models import FacultyProfile
from app.modules.students.models import StudentProfile


async def sync_institution_departments(ctx: DemoSeedContext) -> None:
    """College-admin dashboards read institution_departments, not tenants.departments."""
    tenant_id = ctx.tenant.id
    if len(ctx.departments) < len(DEPARTMENTS):
        return

    campus_ids = [ctx.main_campus_id] if ctx.main_campus_id else []
    inst_by_code: dict[str, InstitutionDepartment] = {}
    central_to_inst: dict[PydanticObjectId, PydanticObjectId] = {}

    for code, name, prog_code, _prog_label in DEPARTMENTS:
        central = ctx.departments[code]
        existing = await InstitutionDepartment.find_one(
            Eq(InstitutionDepartment.tenant_id, tenant_id),
            Eq(InstitutionDepartment.department_code, code),
        )
        hod = ctx.staff_users.get(f"hod_{code}")
        if existing is None:
            doc = InstitutionDepartment(
                tenant_id=tenant_id,
                department_code=code,
                name=name,
                description=f"GHIT demo academic department — {name}.",
                department_kind=DepartmentKind.ACADEMIC,
                establishment_year=1990,
                contact_email=f"hod.{code.lower()}@ghit-demo.edu",
                central_department_id=central.id,
                campus_ids=campus_ids,
                programme_codes=[prog_code],
                status=DepartmentStatus.ACTIVE,
                head_user_id=hod.id if hod else None,
            )
            if not await safe_insert(doc):
                continue
            inst_by_code[code] = doc
        else:
            existing.name = name
            existing.central_department_id = central.id
            existing.campus_ids = campus_ids
            existing.programme_codes = [prog_code]
            existing.status = DepartmentStatus.ACTIVE
            if hod:
                existing.head_user_id = hod.id
            await existing.save()
            inst_by_code[code] = existing
        central_to_inst[central.id] = inst_by_code[code].id

    ctx.institution_departments = inst_by_code
    if central_to_inst:
        await _remap_department_foreign_keys(tenant_id, central_to_inst)
    await _ensure_department_head_associations(ctx, inst_by_code)


async def _remap_department_foreign_keys(
    tenant_id: PydanticObjectId,
    central_to_inst: dict[PydanticObjectId, PydanticObjectId],
) -> None:
    for central_id, inst_id in central_to_inst.items():
        filt = {"tenant_id": tenant_id, "department_id": central_id}
        upd = {"$set": {"department_id": inst_id}}
        await StudentProfile.get_motor_collection().update_many(filt, upd)
        await StudentRecord.get_motor_collection().update_many(filt, upd)
        await User.get_motor_collection().update_many(filt, upd)
        await FacultyProfile.get_motor_collection().update_many(filt, upd)
        await FacultyRecord.get_motor_collection().update_many(filt, upd)
        await EmployeeRecord.get_motor_collection().update_many(filt, upd)


async def _ensure_department_head_associations(
    ctx: DemoSeedContext,
    inst_by_code: dict[str, InstitutionDepartment],
) -> None:
    tenant_id = ctx.tenant.id
    existing = await DepartmentStaffAssociation.find(Eq(DepartmentStaffAssociation.tenant_id, tenant_id)).count()
    if existing >= len(DEPARTMENTS):
        return
    docs = []
    for code, inst in inst_by_code.items():
        hod = ctx.staff_users.get(f"hod_{code}")
        if hod is None:
            continue
        docs.append(
            DepartmentStaffAssociation(
                tenant_id=tenant_id,
                department_id=inst.id,
                user_id=hod.id,
                association_role="head_of_department",
                is_primary=True,
            )
        )
    await chunked_insert(DepartmentStaffAssociation, docs)