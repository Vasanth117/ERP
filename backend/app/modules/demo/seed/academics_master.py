"""Academic years, programmes, courses, sections, and faculty allocations."""

from __future__ import annotations

from datetime import date, timedelta

from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.academics.curriculum_models import CourseRecord, CurriculumRecord, SectionOffering, SubjectRecord
from app.modules.college_admin.academic_config_models import (
    AcademicProgramme,
    AcademicRegulationCatalog,
    AcademicTerm,
    AcademicYear,
    ConfigPublicationStatus,
)
from app.modules.demo.constants import COURSE_STEMS, DEMO_ACADEMIC_YEAR, DEMO_SEMESTER, DEPARTMENTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert
from app.modules.examinations.grading import get_grading_policy
from app.modules.examinations.models import GradingPolicy
from app.modules.faculty.enums import AssignmentRole, AssignmentStatus
from app.modules.faculty.models import FacultyAssignment, FacultyWorkload

_YEARS = ("2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26")


def _programme_level(prog_code: str) -> str:
    if prog_code.startswith("PHD"):
        return "doctoral"
    if prog_code.startswith(("MBA", "MCA")):
        return "postgraduate"
    return "undergraduate"


async def seed_academics_master(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await AcademicProgramme.find(Eq(AcademicProgramme.tenant_id, tenant_id)).count() >= len(DEPARTMENTS):
        await _ensure_grading_policy(tenant_id)
        return

    year_docs: list[AcademicYear] = []
    for i, year_code in enumerate(_YEARS):
        start_year = 2020 + i
        year_docs.append(
            AcademicYear(
                tenant_id=tenant_id,
                year_code=year_code,
                label=year_code,
                start_date=date(start_year, 6, 15),
                end_date=date(start_year + 1, 5, 31),
                is_current=year_code == DEMO_ACADEMIC_YEAR,
                status=ConfigPublicationStatus.PUBLISHED,
            )
        )
    await chunked_insert(AcademicYear, year_docs)
    years = await AcademicYear.find(Eq(AcademicYear.tenant_id, tenant_id)).to_list()
    year_by_code = {row.year_code: row for row in years}

    term_docs: list[AcademicTerm] = []
    for year in years:
        for term_code, label, is_current in (("ODD", "Odd", year.is_current), ("EVEN", "Even", False)):
            start = year.start_date or date.today()
            offset = 0 if term_code == "ODD" else 180
            term_docs.append(
                AcademicTerm(
                    tenant_id=tenant_id,
                    academic_year_id=year.id,
                    term_code=f"{year.year_code}-{term_code}",
                    label=label,
                    start_date=start + timedelta(days=offset),
                    end_date=start + timedelta(days=offset + 150),
                    is_current=is_current and label == DEMO_SEMESTER,
                    status=ConfigPublicationStatus.PUBLISHED,
                )
            )
    await chunked_insert(AcademicTerm, term_docs)

    programmes: list[AcademicProgramme] = []
    for code, name, prog_code, prog_label in DEPARTMENTS:
        dept = ctx.departments[code]
        level = _programme_level(prog_code)
        duration = 6 if level == "postgraduate" else 10 if level == "doctoral" else 8
        programmes.append(
            AcademicProgramme(
                tenant_id=tenant_id,
                programme_code=prog_code,
                name=prog_label,
                short_name=code,
                description=f"Demo {prog_label} offered by {name}.",
                department_id=dept.id,
                programme_level=level,
                regulation_code="R2023",
                approved_intake=180 if level == "undergraduate" else 60,
                duration_semesters=duration,
                credits_required=160 if duration == 8 else 90,
                is_active=True,
                status=ConfigPublicationStatus.PUBLISHED,
            )
        )
    await chunked_insert(AcademicProgramme, programmes)

    if await AcademicRegulationCatalog.find(Eq(AcademicRegulationCatalog.tenant_id, tenant_id)).count() == 0:
        await chunked_insert(
            AcademicRegulationCatalog,
            [
                AcademicRegulationCatalog(
                    tenant_id=tenant_id,
                    regulation_code=code,
                    display_label=label,
                    effective_from_label=effective,
                    status_code="active" if code == "R2023" else "phasing_out",
                    status_label="Active" if code == "R2023" else "Phasing out",
                    batch_start_year=start,
                    batch_end_year=end,
                    sort_order=order,
                )
                for code, label, effective, start, end, order in (
                    ("R2018", "Regulation 2018", "2018-19", 2018, 2022, 2),
                    ("R2021", "Regulation 2021", "2021-22", 2021, 2025, 1),
                    ("R2023", "Regulation 2023", "2023-24", 2023, 2028, 0),
                )
            ],
        )

    courses: list[CourseRecord] = []
    subjects: list[SubjectRecord] = []
    sections: list[SectionOffering] = []
    curricula: list[CurriculumRecord] = []
    for dept_code, dept_name, _prog, _label in DEPARTMENTS:
        dept = ctx.departments[dept_code]
        for sem in range(1, 9):
            for seq in range(1, 7):
                course_code = f"{dept_code}{sem}{seq:02d}"
                stem = COURSE_STEMS[(sem + seq) % len(COURSE_STEMS)]
                name = f"{dept_name} {stem} {sem}.{seq}"
                courses.append(
                    CourseRecord(
                        tenant_id=tenant_id,
                        course_id=course_code.lower(),
                        course_code=course_code,
                        name=name,
                        department_id=dept.id,
                        credit_units=3 if seq % 3 else 4,
                        course_type="core" if seq < 5 else "elective",
                        semester_number=sem,
                        regulation_label="R2023",
                        lecture_hours=3,
                        practical_hours=2 if seq % 2 == 0 else 0,
                        configuration_status="published",
                        is_active=True,
                    )
                )
                subjects.append(
                    SubjectRecord(
                        tenant_id=tenant_id,
                        subject_id=f"sub-{course_code.lower()}",
                        subject_code=course_code,
                        name=name,
                    )
                )
                for section in ("A", "B", "C"):
                    sections.append(
                        SectionOffering(
                            tenant_id=tenant_id,
                            section_id=f"{course_code}-{section}",
                            course_id=course_code.lower(),
                            course_code=course_code,
                            section_code=section,
                            batch_label=str(2018 + ((sem + seq) % 7)),
                            academic_year_label=DEMO_ACADEMIC_YEAR,
                            semester_label=DEMO_SEMESTER,
                        )
                    )
                curricula.append(
                    CurriculumRecord(
                        tenant_id=tenant_id,
                        course_id=course_code.lower(),
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                        version="R2023-v1",
                        approved=True,
                        approved_at=utcnow(),
                        summary=f"Demo curriculum for {name}",
                    )
                )
    await chunked_insert(CourseRecord, courses)
    await chunked_insert(SubjectRecord, subjects)
    await chunked_insert(SectionOffering, sections)
    await chunked_insert(CurriculumRecord, curricula)

    if ctx.faculty_users and await FacultyAssignment.find(Eq(FacultyAssignment.tenant_id, tenant_id)).count() < 20:
        assignments: list[FacultyAssignment] = []
        workloads: list[FacultyWorkload] = []
        dept_codes = [d[0] for d in DEPARTMENTS]
        for i, faculty in enumerate(ctx.faculty_users):
            dept_code = dept_codes[i % len(dept_codes)]
            for extra in range(2):
                sem = 1 + ((i + extra) % 8)
                seq = 1 + extra
                course_code = f"{dept_code}{sem}{seq:02d}"
                assignments.append(
                    FacultyAssignment(
                        tenant_id=tenant_id,
                        user_id=faculty.id,
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                        course_id=course_code.lower(),
                        course_code=course_code,
                        course_name=f"{dept_code} course {sem}.{seq}",
                        section="A" if extra == 0 else "B",
                        assignment_role=AssignmentRole.PRIMARY,
                        status=AssignmentStatus.ACTIVE,
                    )
                )
            workloads.append(
                FacultyWorkload(
                    tenant_id=tenant_id,
                    user_id=faculty.id,
                    academic_year_label=DEMO_ACADEMIC_YEAR,
                    semester_label=DEMO_SEMESTER,
                    lecture_hours=12 + (i % 6),
                    lab_hours=4 + (i % 4),
                )
            )
        await chunked_insert(FacultyAssignment, assignments)
        await chunked_insert(FacultyWorkload, workloads)

    await _ensure_grading_policy(tenant_id)
    _ = year_by_code


async def _ensure_grading_policy(tenant_id) -> GradingPolicy:
    policy = await get_grading_policy(tenant_id)
    if not policy.grade_bands or len(policy.grade_bands) < 5:
        policy.grade_bands = [
            {"min": 90, "grade": "O", "points": 10},
            {"min": 85, "grade": "A+", "points": 9.5},
            {"min": 80, "grade": "A", "points": 9},
            {"min": 75, "grade": "B+", "points": 8.5},
            {"min": 70, "grade": "B", "points": 8},
            {"min": 60, "grade": "C", "points": 7},
            {"min": 50, "grade": "D", "points": 6},
            {"min": 40, "grade": "E", "points": 5},
            {"min": 0, "grade": "F", "points": 0},
        ]
        policy.pass_percentage = 40
        await policy.save()
    return policy
