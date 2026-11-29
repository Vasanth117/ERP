"""College admin — recruitment vacancy & employee onboarding create flows."""

from __future__ import annotations

from datetime import date, datetime, time
from uuid import uuid4
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq, In

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.ids import to_object_id
from app.common.time import utcnow
from app.core.exceptions import AppError
from app.modules.auth.models import User
from app.modules.college_admin.faculty_admin_models import EmployeeRecord
from app.modules.college_admin.hr_admin_schemas import CollegeHrOnboardingStart, CollegeHrVacancyCreate
from app.modules.college_admin.hr_admin_service import start_onboarding
from app.modules.college_admin.identity_models import InstitutionDepartment
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import (
    CollegeHrOnboardingCreatePageRead,
    CollegeHrVacancyCreatePageRead,
    StudentAdminDashboardFilterOption,
    StudentFeeAssignStudentOption,
)
from app.modules.college_admin.security_admin_service import append_institution_audit
from app.modules.hr.enums import HrJobOpeningStatus, HrJobRequisitionStatus
from app.modules.hr.onboarding_models import HrOnboardingProcess
from app.modules.hr.recruitment_models import HrJobOpening, HrJobRequisition

_IST = ZoneInfo("Asia/Kolkata")
_DEFAULT_ONBOARDING_CHECKLIST = [
    {"title": "Document verification", "task_key": "documents", "completed": False},
    {"title": "IT account setup", "task_key": "it_account", "completed": False},
    {"title": "ID card", "task_key": "id_card", "completed": False},
]


async def get_hr_vacancy_create_page(scope: AccessScope) -> CollegeHrVacancyCreatePageRead:
    authorize(scope, Permission.HR_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    now = utcnow()

    departments = await InstitutionDepartment.find(Eq(InstitutionDepartment.tenant_id, tenant_id)).sort("name").to_list()
    department_options = [
        StudentAdminDashboardFilterOption(value=str(d.id), label=d.name)
        for d in departments
        if d.name
    ]
    if not department_options:
        department_options.append(StudentAdminDashboardFilterOption(value="", label="No departments configured"))

    employment_type_options = [
        StudentAdminDashboardFilterOption(value="full_time", label="Full time"),
        StudentAdminDashboardFilterOption(value="part_time", label="Part time"),
        StudentAdminDashboardFilterOption(value="contract", label="Contract"),
        StudentAdminDashboardFilterOption(value="visiting", label="Visiting"),
    ]

    return CollegeHrVacancyCreatePageRead(
        modal_title="New vacancy",
        modal_subtitle="Publish a job opening linked to an approved requisition",
        job_title_label="Position title",
        job_title_placeholder="e.g. Assistant Professor – Computer Science",
        department_label="Department",
        openings_label="Number of openings",
        employment_type_label="Employment type",
        description_label="Job description",
        description_placeholder="Role summary, responsibilities and qualifications",
        closes_label="Application deadline",
        publish_label="Publish vacancy immediately",
        submit_label="Create vacancy",
        department_options=department_options,
        employment_type_options=employment_type_options,
        default_employment_type="full_time",
        default_openings=1,
        default_publish_now=True,
        generated_at=now,
    )


async def create_college_hr_vacancy(scope: AccessScope, payload: CollegeHrVacancyCreate) -> dict:
    authorize(scope, Permission.HR_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    dept_id = to_object_id(payload.department_id, "department_id")
    dept = await InstitutionDepartment.find_one(
        Eq(InstitutionDepartment.tenant_id, tenant_id),
        Eq(InstitutionDepartment.id, dept_id),
    )
    if dept is None:
        raise AppError(code="VALIDATION_ERROR", message="Invalid department", status_code=422)

    title = payload.job_title.strip()
    if not title:
        raise AppError(code="VALIDATION_ERROR", message="Position title is required", status_code=422)

    openings = max(1, payload.vacancies or 1)
    req_code = f"REQ-{uuid4().hex[:8].upper()}"
    opening_code = f"VAC-{uuid4().hex[:8].upper()}"

    description = (payload.job_description or "").strip() or f"Vacancy for {title} in {dept.name}."

    req = HrJobRequisition(
        tenant_id=tenant_id,
        requisition_code=req_code,
        job_title=title,
        department_id=dept_id,
        positions_required=openings,
        employment_type=(payload.employment_type or "full_time").strip(),
        job_description=description,
        reason_for_hiring=(payload.reason_for_hiring or "Institutional hiring requirement").strip()[:2000],
        requested_by=scope.user_id,
        status=HrJobRequisitionStatus.APPROVED,
        actor_id=scope.user_id,
    )
    await req.insert()

    deadline: datetime | None = None
    if payload.application_deadline:
        deadline = datetime.combine(payload.application_deadline, time(23, 59, 59), tzinfo=_IST)

    publish = payload.publish_now
    opening = HrJobOpening(
        tenant_id=tenant_id,
        opening_code=opening_code,
        requisition_id=req.id,
        job_title=title,
        department_id=dept_id,
        vacancies=openings,
        application_deadline=deadline,
        job_description=description,
        qualifications=payload.qualifications or "",
        status=HrJobOpeningStatus.PUBLISHED if publish else HrJobOpeningStatus.DRAFT,
        published_at=utcnow() if publish else None,
        actor_id=scope.user_id,
    )
    await opening.insert()

    await append_institution_audit(
        tenant_id,
        actor_id=scope.user_id,
        action="hr.vacancy.create",
        module="college_admin",
        resource_type="hr_job_opening",
        resource_id=str(opening.id),
    )
    return {"opening_id": str(opening.id), "opening_code": opening.opening_code, "requisition_id": str(req.id)}


async def _employee_options(tenant_id: PydanticObjectId) -> list[StudentFeeAssignStudentOption]:
    records = await EmployeeRecord.find(Eq(EmployeeRecord.tenant_id, tenant_id)).sort("-updated_at").limit(200).to_list()
    user_ids = [r.user_id for r in records if r.user_id]
    users = await User.find(In(User.id, user_ids)).to_list() if user_ids else []
    user_by_id = {u.id: u for u in users}
    options: list[StudentFeeAssignStudentOption] = []
    for record in records:
        user = user_by_id.get(record.user_id) if record.user_id else None
        label = user.full_name if user else record.employee_code or "Employee"
        if record.employee_code and user:
            label = f"{label} ({record.employee_code})"
        options.append(
            StudentFeeAssignStudentOption(
                student_user_id=str(record.user_id),
                label=label,
                register_number=record.employee_code or "",
                programme_code=None,
                batch_label=None,
                section_code=None,
            )
        )
    return options


async def get_hr_onboarding_create_page(scope: AccessScope) -> CollegeHrOnboardingCreatePageRead:
    authorize(scope, Permission.HR_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    now = utcnow()

    in_progress = await HrOnboardingProcess.find(
        Eq(HrOnboardingProcess.tenant_id, tenant_id),
    ).to_list()
    busy_users = {str(p.employee_user_id) for p in in_progress if p.employee_user_id}

    all_options = await _employee_options(tenant_id)
    employee_options = [opt for opt in all_options if opt.student_user_id not in busy_users]

    return CollegeHrOnboardingCreatePageRead(
        modal_title="New employee onboarding",
        modal_subtitle="Start a joining checklist for a new hire",
        employee_label="Employee",
        joining_date_label="Joining date",
        submit_label="Start onboarding",
        employee_options=employee_options,
        generated_at=now,
    )


async def create_college_hr_onboarding(scope: AccessScope, payload: CollegeHrOnboardingStart) -> dict:
    from app.modules.college_admin.hr_admin_schemas import OnboardingCreate

    authorize(scope, Permission.HR_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    user_id = payload.user_id.strip()
    checklist = list(_DEFAULT_ONBOARDING_CHECKLIST)
    if payload.joining_date:
        checklist.append(
            {"title": "Joining", "task_key": "joining", "completed": False, "due_date": payload.joining_date.isoformat()}
        )

    result = await start_onboarding(scope, OnboardingCreate(user_id=user_id, checklist=checklist))

    await append_institution_audit(
        tenant_id,
        actor_id=scope.user_id,
        action="hr.onboarding.start",
        module="college_admin",
        resource_type="employee_onboarding",
        resource_id=result.get("onboarding_id", user_id),
    )
    return result