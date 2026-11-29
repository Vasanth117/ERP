"""Run all demo college seed steps."""

from beanie.odm.operators.find.comparison import Eq
from pymongo.errors import OperationFailure

from app.common.time import utcnow
from app.modules.college_admin.models import InstitutionSettings
from app.modules.demo.constants import DEMO_PASSWORD, DEMO_TENANT_CODE
from app.modules.demo.models import DemoGenerationRun
from app.modules.demo.scale import resolve_demo_scale
from app.modules.demo.seed.util import is_collection_cap_error
from app.modules.demo.seed.academics_master import seed_academics_master
from app.modules.demo.seed.admissions import seed_admissions
from app.modules.demo.seed.analytics import seed_showcase_analytics
from app.modules.demo.seed.campus_ops import seed_campus_ops
from app.modules.demo.seed.communication import seed_communication
from app.modules.demo.seed.dashboard_depth import seed_dashboard_depth
from app.modules.demo.seed.examinations_depth import seed_examinations_depth
from app.modules.demo.seed.foundation import seed_foundation
from app.modules.demo.seed.exam_dashboard_results import seed_exam_dashboard_results
from app.modules.demo.seed.hr_ops import seed_hr_ops
from app.modules.demo.seed.institution_departments import sync_institution_departments
from app.modules.demo.seed.media import backfill_demo_profile_photos, upload_demo_avatars
from app.modules.demo.seed.operations import seed_operations
from app.modules.demo.seed.parents_scale import seed_parents_scale
from app.modules.demo.seed.people import seed_people
from app.modules.demo.seed.validation import validate_showcase_tenant


async def seed_demo_college(
    *,
    student_count: int | None = None,
    faculty_count: int | None = None,
    reset: bool = False,
    profile: str | None = None,
) -> dict:
    """Populate the showcase demo tenant (Grand Horizon / GHIT)."""
    scale = resolve_demo_scale(profile)
    students = student_count if student_count is not None else scale.students
    faculty = faculty_count if faculty_count is not None else scale.faculty
    staff = scale.non_faculty_staff

    ctx = await seed_foundation(student_target=students, reset=reset)
    ctx.scale = scale
    run = DemoGenerationRun(
        tenant_id=ctx.tenant.id,
        tenant_code=ctx.tenant.code,
        profile=scale.name,
        generator_version=scale.generator_version,
        status="generating",
    )
    await _persist_generation_state(ctx.tenant.id, {
        "status": "generating",
        "profile": scale.name,
        "generator_version": scale.generator_version,
    })
    try:
        await run.insert()
    except OperationFailure as exc:
        if not is_collection_cap_error(exc):
            raise
        run = None

    try:
        await upload_demo_avatars(ctx)
        ctx = await seed_people(ctx, student_count=students, faculty_count=faculty)
        try:
            await sync_institution_departments(ctx)
        except Exception as exc:
            if not is_collection_cap_error(exc):
                raise
        await seed_academics_master(ctx)
        await seed_operations(ctx)
        await seed_showcase_analytics(ctx, non_faculty_employees=staff)
        await seed_dashboard_depth(ctx)
        await seed_campus_ops(ctx)
        await seed_admissions(ctx)
        await seed_parents_scale(ctx)
        await backfill_demo_profile_photos(ctx)
        await seed_hr_ops(ctx)
        await seed_examinations_depth(ctx)
        try:
            await seed_exam_dashboard_results(ctx)
        except Exception as exc:
            if not is_collection_cap_error(exc):
                raise
        await seed_communication(ctx)
        validation = await validate_showcase_tenant(ctx.tenant.id)
        payload = {
            "status": validation["status"],
            "profile": scale.name,
            "generator_version": scale.generator_version,
            "record_counts": validation["counts"],
            "validation": validation,
            "finished_at": utcnow().isoformat(),
        }
        await _persist_generation_state(ctx.tenant.id, payload)
        if run is not None:
            run.status = validation["status"]
            run.record_counts = validation["counts"]
            run.validation = validation
            run.finished_at = utcnow()
            await run.save()
    except Exception as exc:
        await _persist_generation_state(ctx.tenant.id, {
            "status": "failed",
            "profile": scale.name,
            "generator_version": scale.generator_version,
            "error_message": str(exc)[:2000],
        })
        if run is not None:
            run.status = "failed"
            run.error_message = str(exc)[:2000]
            run.finished_at = utcnow()
            await run.save()
        raise

    return {
        "tenant_code": DEMO_TENANT_CODE,
        "tenant_id": str(ctx.tenant.id),
        "is_demo": True,
        "profile": scale.name,
        "generator_version": scale.generator_version,
        "student_count": len(ctx.student_users),
        "faculty_count": len(ctx.faculty_users),
        "admin_email": ctx.admin.email,
        "default_password": DEMO_PASSWORD,
        "staff_logins": {key: user.email for key, user in ctx.staff_users.items() if not key.startswith("hod_")},
        "department_hod_logins": {key: user.email for key, user in ctx.staff_users.items() if key.startswith("hod_")},
        "departments": list(ctx.departments.keys()),
        "validation": validation,
    }


async def _persist_generation_state(tenant_id, payload: dict) -> None:
    settings = await InstitutionSettings.find_one(Eq(InstitutionSettings.tenant_id, tenant_id))
    if settings is None:
        return
    merged = dict(settings.settings or {})
    merged["demo_generation"] = payload
    settings.settings = merged
    await settings.save()
