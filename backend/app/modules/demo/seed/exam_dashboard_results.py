"""Exam cell subject + semester results for college-admin academic / department dashboards."""

from __future__ import annotations

from datetime import timedelta

from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.demo.constants import DEMO_ACADEMIC_YEAR, DEMO_SEMESTER, DEPARTMENTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert, safe_insert
from app.modules.examinations.exam_cell_enums import ExamSessionStatus, ExamSessionType
from app.modules.examinations.exam_cell_grading_enums import ExamSubjectResultOutcome, ExamSubjectResultStatus
from app.modules.examinations.exam_cell_grading_models import ExamSemesterResult, ExamStudentSubjectResult
from app.modules.examinations.exam_cell_models import ExamSession
from app.modules.students.arrear_backlog_enums import BacklogStatus
from app.modules.students.arrear_backlog_models import StudentArrearReference
from app.modules.students.models import StudentProfile

_SUBJECTS = (
    ("301", "Core Theory", 3.0),
    ("302", "Laboratory", 2.0),
    ("303", "Professional Elective", 3.0),
    ("304", "Engineering Mathematics", 4.0),
    ("305", "Design Project", 2.0),
    ("306", "Open Elective", 3.0),
)
POLICY_ID = "DEMO-GRADING-POLICY"
PASS_FRACTION = 0.88


async def seed_exam_dashboard_results(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if not ctx.student_users:
        return

    session = await ExamSession.find_one(
        Eq(ExamSession.tenant_id, tenant_id),
        Eq(ExamSession.academic_year_label, DEMO_ACADEMIC_YEAR),
        Eq(ExamSession.semester_label, DEMO_SEMESTER),
    )
    if session is None:
        now = utcnow()
        session = ExamSession(
            tenant_id=tenant_id,
            session_id="DEMO-NOV-2025",
            session_code="NOV-2025",
            name="November 2025 University Examinations (demo)",
            examination_type=ExamSessionType.REGULAR,
            academic_year_label=DEMO_ACADEMIC_YEAR,
            semester_label=DEMO_SEMESTER,
            season_id="nov_2025",
            registration_start_at=now - timedelta(days=60),
            registration_end_at=now - timedelta(days=30),
            examination_start_at=now - timedelta(days=20),
            examination_end_at=now - timedelta(days=10),
            result_processing_deadline_at=now - timedelta(days=3),
            status=ExamSessionStatus.PUBLISHED,
        )
        if not await safe_insert(session):
            session = await ExamSession.find_one(
                Eq(ExamSession.tenant_id, tenant_id),
                Eq(ExamSession.session_code, "NOV-2025"),
            )
            if session is None:
                return
    if session.id is None:
        return

    existing = await ExamStudentSubjectResult.find(
        Eq(ExamStudentSubjectResult.tenant_id, tenant_id),
        Eq(ExamStudentSubjectResult.exam_session_id, session.id),
    ).count()
    if existing >= len(ctx.student_users) * 4:
        await _ensure_arrears_sample(ctx)
        return

    dept_codes = [d[0] for d in DEPARTMENTS]
    profiles = {
        p.user_id: p
        for p in await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).to_list()
    }
    now = utcnow()
    subject_rows: list[ExamStudentSubjectResult] = []
    semester_rows: list[ExamSemesterResult] = []

    for i, student in enumerate(ctx.student_users):
        profile = profiles.get(student.id)
        dept_code = dept_codes[i % len(dept_codes)]
        prog = (profile.programme_code if profile else dept_code).upper()
        weighted = 0.0
        credits_reg = 0.0
        credits_earned = 0.0
        failed = False
        for seq, (suffix, _title, credits) in enumerate(_SUBJECTS):
            course_code = f"{dept_code}{suffix}"
            pct = 52.0 + ((i * 7 + seq * 11) % 45)
            if i % 19 == 0 and seq == 1:
                pct = 28.0
            passed = pct >= 40.0
            failed = failed or not passed
            gp = round(min(10.0, pct / 10.0), 1)
            letter = "O" if pct >= 90 else "A+" if pct >= 80 else "A" if pct >= 70 else "B" if pct >= 60 else "P" if passed else "F"
            subject_rows.append(
                ExamStudentSubjectResult(
                    tenant_id=tenant_id,
                    result_id=f"XR-{session.session_code}-{i+1:06d}-{seq}",
                    exam_session_id=session.id,
                    student_user_id=student.id,
                    course_code=course_code,
                    policy_id=POLICY_ID,
                    policy_version=1,
                    marks_obtained=pct,
                    max_marks=100.0,
                    percentage=pct,
                    grade_letter=letter,
                    grade_point=gp,
                    credit_units=credits,
                    credits_earned=credits if passed else 0.0,
                    outcome=ExamSubjectResultOutcome.PASS if passed else ExamSubjectResultOutcome.FAIL,
                    status=ExamSubjectResultStatus.APPROVED,
                    calculated_at=now,
                )
            )
            weighted += gp * credits
            credits_reg += credits
            credits_earned += credits if passed else 0.0

        gpa = round(weighted / credits_reg, 2) if credits_reg else None
        semester_rows.append(
            ExamSemesterResult(
                tenant_id=tenant_id,
                semester_result_id=f"SEM-{session.session_code}-{i+1:06d}",
                exam_session_id=session.id,
                student_user_id=student.id,
                academic_year_label=DEMO_ACADEMIC_YEAR,
                semester_label=DEMO_SEMESTER,
                programme_code=prog,
                credits_registered=credits_reg,
                credits_earned=credits_earned,
                gpa=gpa,
                cgpa=round((gpa or 6.5) + (i % 10) * 0.05, 2),
                overall_outcome=ExamSubjectResultOutcome.PASS if not failed else ExamSubjectResultOutcome.FAIL,
                status=ExamSubjectResultStatus.APPROVED,
                calculated_at=now,
            )
        )

    await chunked_insert(ExamStudentSubjectResult, subject_rows)
    await chunked_insert(ExamSemesterResult, semester_rows)
    await _ensure_arrears_sample(ctx)


async def _ensure_arrears_sample(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await StudentArrearReference.find(Eq(StudentArrearReference.tenant_id, tenant_id)).count() >= 50:
        return
    dept_codes = [d[0] for d in DEPARTMENTS]
    docs = []
    for i in range(120):
        student = ctx.student_users[(i * 13) % len(ctx.student_users)]
        dept = dept_codes[i % len(dept_codes)]
        docs.append(
            StudentArrearReference(
                tenant_id=tenant_id,
                user_id=student.id,
                course_code=f"{dept}30{1 + (i % 6)}",
                backlog_status=BacklogStatus.PENDING if i % 3 else BacklogStatus.CLEARED,
                last_attempt_season_id="nov_2025",
                last_outcome="fail" if i % 3 == 0 else "pass",
            )
        )
    await chunked_insert(StudentArrearReference, docs)