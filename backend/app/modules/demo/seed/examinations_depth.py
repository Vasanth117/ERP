"""Published semester results, GPA/CGPA lines, and extra course enrollments."""

from __future__ import annotations

from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.academics.curriculum_models import EnrollmentRosterEntry
from app.modules.demo.constants import DEMO_ACADEMIC_YEAR, DEMO_SEMESTER, DEPARTMENTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert
from app.modules.examinations.examination_registration_enums import SemesterResultPublicationStatus
from app.modules.examinations.grading_gpa import grade_point_from_percentage
from app.modules.examinations.models import GradingPolicy
from app.modules.examinations.result_publication_models import SemesterResultPublication, SemesterResultSubjectMark
from app.modules.students.models import StudentEnrollment, StudentProfile
from app.modules.students.enums import StudentEnrollmentStatus

_SUBJECTS = (
    ("Engineering Mathematics", 4),
    ("Core Theory", 3),
    ("Laboratory", 2),
    ("Professional Elective", 3),
    ("Open Elective", 3),
    ("Project / Seminar", 2),
)
SEASON_ID = "nov_2025"


def _letter_and_points(percentage: float, policy: GradingPolicy) -> tuple[str, float]:
    return grade_point_from_percentage(percentage, policy)


async def seed_examinations_depth(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await SemesterResultPublication.find(Eq(SemesterResultPublication.tenant_id, tenant_id)).count() >= 80:
        return
    if not ctx.student_users:
        return

    policy = await GradingPolicy.find_one(Eq(GradingPolicy.tenant_id, tenant_id))
    if policy is None:
        from app.modules.demo.seed.academics_master import _ensure_grading_policy

        policy = await _ensure_grading_policy(tenant_id)

    dept_codes = [d[0] for d in DEPARTMENTS]
    profiles = {
        row.user_id: row
        for row in await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).to_list()
    }
    now = utcnow()
    for offset in range(0, len(ctx.student_users), 400):
        cohort = ctx.student_users[offset : offset + 400]
        publications: list[SemesterResultPublication] = []
        marks: list[SemesterResultSubjectMark] = []
        enrollments: list[StudentEnrollment] = []
        extra_roster: list[EnrollmentRosterEntry] = []
        for i, student in enumerate(cohort):
            global_i = offset + i
            dept_code = dept_codes[global_i % len(dept_codes)]
            profile = profiles.get(student.id)
            section = profile.section_code if profile and profile.section_code else "A"
            weighted = 0.0
            credits = 0.0
            failed = False
            for seq, (label, credit) in enumerate(_SUBJECTS, start=1):
                course_code = f"{dept_code}{3}{seq:02d}"
                internal = 12 + (global_i + seq) % 28
                external = 28 + (global_i * 3 + seq * 7) % 70
                if global_i % 23 == 0 and seq == 2:
                    external = 12
                total = internal + external
                percentage = round((total / 140.0) * 100.0, 2)
                letter, points = _letter_and_points(percentage, policy)
                passed = letter != "F"
                failed = failed or not passed
                weighted += points * credit
                credits += credit
                marks.append(
                    SemesterResultSubjectMark(
                        tenant_id=tenant_id,
                        student_user_id=student.id,
                        season_id=SEASON_ID,
                        course_code=course_code,
                        course_name=f"{dept_code} {label}",
                        attempt_number=1,
                        is_arrear=not passed,
                        theory_obtained=float(external),
                        theory_max=100,
                        internal_obtained=float(internal),
                        internal_max=40,
                        external_obtained=float(external),
                        external_max=100,
                        total_obtained=float(total),
                        total_max=140,
                        pass_fail="pass" if passed else "fail",
                        grade_letter=letter,
                        credit_units=float(credit),
                        grade_points=points,
                        grading_policy_version="demo-r2023",
                        published=True,
                        published_at=now,
                    )
                )
                enrollments.append(
                    StudentEnrollment(
                        tenant_id=tenant_id,
                        user_id=student.id,
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                        course_id=course_code.lower(),
                        course_code=course_code,
                        course_name=f"{dept_code} {label}",
                        section_code=section,
                        department_id=student.department_id,
                        status=StudentEnrollmentStatus.ACTIVE,
                        approved_at=now,
                    )
                )
                extra_roster.append(
                    EnrollmentRosterEntry(
                        tenant_id=tenant_id,
                        course_id=course_code.lower(),
                        course_code=course_code,
                        section_code=section,
                        student_user_id=student.id,
                        roll_number=profile.roll_number if profile else f"R{global_i+1:05d}",
                        display_name=student.full_name,
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                    )
                )
            gpa = round(weighted / credits, 2) if credits else None
            publications.append(
                SemesterResultPublication(
                    tenant_id=tenant_id,
                    student_user_id=student.id,
                    season_id=SEASON_ID,
                    academic_year_label=DEMO_ACADEMIC_YEAR,
                    semester_label=DEMO_SEMESTER,
                    status=SemesterResultPublicationStatus.WITHHELD if global_i % 61 == 0 else SemesterResultPublicationStatus.PUBLISHED,
                    overall_pass=not failed,
                    gpa=gpa,
                    grading_policy_version="demo-r2023",
                    published_at=now,
                )
            )
        await chunked_insert(SemesterResultSubjectMark, marks)
        await chunked_insert(SemesterResultPublication, publications)
        await chunked_insert(StudentEnrollment, enrollments)
        await chunked_insert(EnrollmentRosterEntry, extra_roster)
