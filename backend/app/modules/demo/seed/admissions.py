"""Admission applications mapped to existing students plus extra pending cases."""

from __future__ import annotations

from datetime import date, timedelta

from beanie.odm.operators.find.comparison import Eq

from app.modules.college_admin.student_admin_models import AdmissionStatus, StudentAdmission
from app.modules.demo.constants import DEPARTMENTS
from app.modules.demo.scale import resolve_demo_scale
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.people_bulk import _FIRST_NAMES, _LAST_NAMES
from app.modules.demo.seed.util import chunked_insert
from app.modules.students.models import StudentProfile


async def seed_admissions(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    existing = await StudentAdmission.find(Eq(StudentAdmission.tenant_id, tenant_id)).count()
    profiles = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).to_list()
    if existing >= max(len(profiles) * 0.9, 50):
        return

    users_by_id = {user.id: user for user in ctx.student_users}
    confirmed: list[StudentAdmission] = []
    for profile in profiles:
        if not profile.admission_number:
            continue
        user = users_by_id.get(profile.user_id)
        confirmed.append(
            StudentAdmission(
                tenant_id=tenant_id,
                admission_number=profile.admission_number,
                applicant_name=user.full_name if user else "Demo Applicant",
                applicant_email=user.email if user else f"{profile.student_id}@ghit-demo.edu",
                programme_code=profile.programme_code or "BTECH-CSE",
                department_id=profile.department_id,
                batch_label=profile.batch_label,
                academic_year_code=profile.batch_label or "2025-26",
                status=AdmissionStatus.CONFIRMED,
                confirmed_user_id=profile.user_id,
                metadata={"source": "demo_seed", "converted": True},
            )
        )
    await chunked_insert(StudentAdmission, confirmed)

    scale = ctx.scale or resolve_demo_scale("enterprise")
    extra = max(scale.admission_applications - len(confirmed), 400)
    extra_docs: list[StudentAdmission] = []
    dept_codes = list(DEPARTMENTS)
    statuses = (
        AdmissionStatus.PENDING,
        AdmissionStatus.PENDING,
        AdmissionStatus.REJECTED,
        AdmissionStatus.CANCELLED,
        AdmissionStatus.PENDING,
    )
    today = date.today()
    for i in range(extra):
        dept = dept_codes[i % len(dept_codes)]
        fname = _FIRST_NAMES[i % len(_FIRST_NAMES)]
        lname = _LAST_NAMES[(i // len(_FIRST_NAMES)) % len(_LAST_NAMES)]
        extra_docs.append(
            StudentAdmission(
                tenant_id=tenant_id,
                admission_number=f"APP-{today.year}-GHIT-{i+1:05d}",
                applicant_name=f"{fname} {lname}",
                applicant_email=f"applicant{i+1:05d}@mail-demo.example",
                programme_code=dept[2],
                department_id=ctx.departments[dept[0]].id,
                batch_label=str(today.year),
                academic_year_code=f"{today.year}-{str(today.year + 1)[-2:]}",
                status=statuses[i % len(statuses)],
                metadata={"source": "demo_seed", "converted": False, "applied_on": str(today - timedelta(days=i % 40))},
            )
        )
    await chunked_insert(StudentAdmission, extra_docs)
