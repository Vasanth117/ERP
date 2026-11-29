"""College-admin dashboard widgets: faculty HR rows, charts, approvals, activity, helpdesk."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.attendance.enums import AttendanceCorrectionStatus, AttendanceMarkStatus, AttendanceSessionStatus
from app.modules.attendance.models import AttendanceCorrectionRequest, AttendanceRecord, AttendanceSession
from app.modules.college_admin.faculty_admin_models import EmployeeRecord, FacultyEmploymentStatus, FacultyRecord
from app.modules.college_admin.helpdesk_admin_models import InstitutionSupportTicket, SupportTicketStatus
from app.modules.demo.constants import DEMO_ACADEMIC_YEAR, DEMO_SEMESTER, DEPARTMENTS
from app.modules.demo.seed.analytics import _backfill_attendance_records
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.institution_departments import sync_institution_departments
from app.modules.finance.finance_enums import PaymentTransactionStatus
from app.modules.finance.finance_models import PaymentTransaction
from app.modules.demo.seed.util import chunked_insert, is_collection_cap_error, safe_insert
from app.modules.faculty.communication_models import FacultyAnnouncement
from app.modules.faculty.enums import FacultyActivityType
from app.modules.auth.models import User
from app.modules.faculty.models import FacultyActivityLog, FacultyProfile, QualificationRecord
from app.modules.hostel.hostel_enums import HostelApplicationStatus
from app.modules.hostel.hostel_models import HostelApplication
from app.modules.hr.attendance_schedule_models import HrEmployeeAttendanceRecord
from app.modules.hr.enums import EmployeeAttendanceDayStatus, LeaveRequestStatus
from app.modules.hr.models import LeaveRequest
from app.modules.integrations.enums import IntegrationOperationalStatus, IntegrationScope
from app.modules.integrations.models import IntegrationConfiguration, IntegrationHealth
from app.modules.students.enums import StudentAcademicRequestStatus, StudentAcademicRequestType, StudentActivityType
from app.modules.students.models import StudentAcademicRequest, StudentActivityLog
from app.modules.students.student_portal_enums import StudentDocumentRequestStatus, StudentServiceCategory, StudentServiceRequestStatus
from app.modules.students.student_portal_models import StudentProfileCorrectionRequest, StudentServiceRequest

_DESIGNATIONS = (
    "Professor",
    "Associate Professor",
    "Assistant Professor",
    "Senior Lecturer",
    "Lecturer",
)


async def seed_dashboard_depth(ctx: DemoSeedContext) -> None:
    """Fill gaps that power main-dashboard graphs, KPIs, feeds, and approval queues."""
    await sync_institution_departments(ctx)
    await _realign_demo_payment_months(ctx)
    await _ensure_recent_attendance_sessions(ctx)
    await _backfill_attendance_records(ctx)
    await _ensure_faculty_and_employee_records(ctx)
    await _ensure_employee_attendance_for_charts(ctx)
    await _ensure_faculty_announcements(ctx)
    await _ensure_helpdesk_open_tickets(ctx)
    await _ensure_recent_activity_feed(ctx)
    await _ensure_pending_workflow_surface(ctx)
    await _ensure_attendance_corrections(ctx)
    await _ensure_integration_health_strip(ctx)
    await _ensure_non_teaching_employee_rows(ctx)
    await _ensure_recent_hires(ctx)


async def _realign_demo_payment_months(ctx: DemoSeedContext) -> None:
    """Finance monthly chart buckets by academic-year month, not payment insert time."""
    tenant_id = ctx.tenant.id
    txs = await PaymentTransaction.find(
        Eq(PaymentTransaction.tenant_id, tenant_id),
        Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
    ).limit(5).to_list()
    if not txs:
        return
    sample = txs[0].created_at.astimezone(ZoneInfo("Asia/Kolkata"))
    if sample.year == 2026 and sample.month in (1, 2, 3, 4, 5, 12):
        return
    slots = [(2025, 12), (2026, 1), (2026, 2), (2026, 3), (2026, 4), (2026, 5), (2026, 6), (2026, 7), (2026, 8), (2026, 9), (2026, 10), (2026, 11)]
    all_txs = await PaymentTransaction.find(
        Eq(PaymentTransaction.tenant_id, tenant_id),
        Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
    ).to_list()
    for i, tx in enumerate(all_txs):
        year, month = slots[i % len(slots)]
        day = min(26, 2 + (i % 25))
        created_at = datetime(year, month, day, 10, 15, tzinfo=ZoneInfo("Asia/Kolkata"))
        await PaymentTransaction.get_motor_collection().update_one(
            {"_id": tx.id},
            {"$set": {"created_at": created_at.replace(tzinfo=timezone.utc)}},
        )


async def _ensure_recent_attendance_sessions(ctx: DemoSeedContext) -> None:
    """Today's and yesterday's sessions so attendance-overview KPIs are not near zero."""
    tenant_id = ctx.tenant.id
    if not ctx.faculty_users or not ctx.student_users:
        return
    today = date.today()
    dept_codes = [d[0] for d in DEPARTMENTS]
    for offset in (0, 1):
        session_date = today - timedelta(days=offset)
        existing = await AttendanceSession.find(
            Eq(AttendanceSession.tenant_id, tenant_id),
            Eq(AttendanceSession.session_date, session_date),
            Eq(AttendanceSession.status, AttendanceSessionStatus.SUBMITTED),
        ).count()
        if existing >= 3:
            continue
        sessions: list[AttendanceSession] = []
        for slot in range(6):
            faculty = ctx.faculty_users[(offset + slot) % len(ctx.faculty_users)]
            dept = dept_codes[slot % len(dept_codes)]
            sessions.append(
                AttendanceSession(
                    tenant_id=tenant_id,
                    faculty_user_id=faculty.id,
                    course_id=f"{dept.lower()}demo{slot}",
                    course_code=f"{dept}401",
                    section="A" if slot % 2 == 0 else "B",
                    session_date=session_date,
                    academic_year_label=DEMO_ACADEMIC_YEAR,
                    semester_label=DEMO_SEMESTER,
                    status=AttendanceSessionStatus.SUBMITTED,
                    submitted_at=utcnow() - timedelta(hours=offset * 24),
                )
            )
        await chunked_insert(AttendanceSession, sessions)
        persisted = await AttendanceSession.find(
            Eq(AttendanceSession.tenant_id, tenant_id),
            Eq(AttendanceSession.session_date, session_date),
        ).to_list()
        records: list[AttendanceRecord] = []
        for sess_idx, sess in enumerate(persisted):
            if sess.id is None:
                continue
            for si, student in enumerate(ctx.student_users):
                status = AttendanceMarkStatus.PRESENT
                if si % 11 == 0:
                    status = AttendanceMarkStatus.ABSENT
                elif si % 17 == 0:
                    status = AttendanceMarkStatus.LATE
                records.append(
                    AttendanceRecord(
                        tenant_id=tenant_id,
                        session_id=sess.id,
                        student_user_id=student.id,
                        status=status,
                    )
                )
                if len(records) >= 8000:
                    break
            if len(records) >= 8000:
                break
        await chunked_insert(AttendanceRecord, records)


async def _ensure_non_teaching_employee_rows(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    staff_users = [
        u
        for u in await User.find(Eq(User.tenant_id, tenant_id)).to_list()
        if u.email and u.email.startswith("staff") and u.email.endswith("@ghit-demo.edu")
    ]
    if not staff_users:
        return
    linked = set(
        await EmployeeRecord.get_motor_collection().distinct("user_id", {"tenant_id": tenant_id, "is_faculty": False})
    )
    docs = []
    admin_dept = next(iter(ctx.institution_departments.values()), None)
    dept_id = admin_dept.id if admin_dept else None
    for i, user in enumerate(staff_users[:200]):
        if user.id in linked:
            continue
        docs.append(
            EmployeeRecord(
                tenant_id=tenant_id,
                user_id=user.id,
                employee_id=f"EMP-NT-DEMO-{i+1:05d}",
                employment_type="non-teaching",
                designation="Administrative Officer" if i % 2 else "Accounts Executive",
                department_id=dept_id,
                campus_id=ctx.main_campus_id,
                employment_status=FacultyEmploymentStatus.ACTIVE,
                is_faculty=False,
            )
        )
    await chunked_insert(EmployeeRecord, docs)


async def _ensure_recent_hires(ctx: DemoSeedContext) -> None:
    """Faculty statistics 'Recently joined' window (last 30 days)."""
    tenant_id = ctx.tenant.id
    if not ctx.faculty_users:
        return
    today = date.today()
    for i, user in enumerate(ctx.faculty_users[:40]):
        emp = await EmployeeRecord.find_one(Eq(EmployeeRecord.tenant_id, tenant_id), Eq(EmployeeRecord.user_id, user.id))
        if emp is None:
            continue
        join_date = today - timedelta(days=3 + (i % 25))
        emp.joining_date = join_date
        await emp.save()


async def _ensure_faculty_and_employee_records(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if not ctx.faculty_users:
        return
    target = len(ctx.faculty_users)
    existing = await FacultyRecord.find(Eq(FacultyRecord.tenant_id, tenant_id)).count()
    if existing >= target * 0.9:
        return

    profiles = await FacultyProfile.find(Eq(FacultyProfile.tenant_id, tenant_id)).to_list()
    profile_by_user = {p.user_id: p for p in profiles}
    linked_faculty = set(
        await FacultyRecord.get_motor_collection().distinct("user_id", {"tenant_id": tenant_id})
    )
    linked_employee = set(
        await EmployeeRecord.get_motor_collection().distinct("user_id", {"tenant_id": tenant_id})
    )

    emp_docs: list[EmployeeRecord] = []
    fac_docs: list[FacultyRecord] = []
    emp_id_map: dict[PydanticObjectId, PydanticObjectId] = {}

    for i, user in enumerate(ctx.faculty_users):
        if user.id in linked_employee:
            continue
        profile = profile_by_user.get(user.id)
        designation = profile.designation if profile else _DESIGNATIONS[i % len(_DESIGNATIONS)]
        emp = EmployeeRecord(
            tenant_id=tenant_id,
            user_id=user.id,
            employee_id=profile.employee_id if profile else f"EMP-FAC-{i+1:05d}",
            employment_type="permanent faculty",
            joining_date=date(2008 + (i % 14), 7, 1),
            designation=designation,
            department_id=user.department_id,
            campus_id=ctx.main_campus_id,
            employment_status=FacultyEmploymentStatus.ACTIVE,
            is_faculty=True,
        )
        emp_docs.append(emp)

    if emp_docs:
        await chunked_insert(EmployeeRecord, emp_docs)
    for row in await EmployeeRecord.find(Eq(EmployeeRecord.tenant_id, tenant_id)).to_list():
        emp_id_map[row.user_id] = row.id

    for i, user in enumerate(ctx.faculty_users):
        if user.id in linked_faculty:
            continue
        profile = profile_by_user.get(user.id)
        fac_docs.append(
            FacultyRecord(
                tenant_id=tenant_id,
                user_id=user.id,
                employee_record_id=emp_id_map.get(user.id),
                faculty_code=profile.faculty_code if profile else f"FAC{i+1:04d}",
                designation=profile.designation if profile else _DESIGNATIONS[i % len(_DESIGNATIONS)],
                department_id=user.department_id or (profile.department_id if profile else None),
                campus_id=ctx.main_campus_id,
                specialization=profile.specialization if profile else "Core teaching",
                qualifications=profile.qualifications if profile else [QualificationRecord(degree="M.E", institution="GHIT (demo)", year=2010)],
                experience_years=8 + (i % 15),
                employment_status=FacultyEmploymentStatus.ACTIVE,
            )
        )
    await chunked_insert(FacultyRecord, fac_docs)


async def _ensure_employee_attendance_for_charts(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await HrEmployeeAttendanceRecord.find(Eq(HrEmployeeAttendanceRecord.tenant_id, tenant_id)).count() > 500:
        return
    if not ctx.faculty_users:
        return

    session_rows = await AttendanceSession.find(Eq(AttendanceSession.tenant_id, tenant_id)).to_list()
    dates = sorted({s.session_date for s in session_rows if s.session_date})
    if len(dates) < 10:
        today = date.today()
        dates = [today - timedelta(days=d) for d in range(1, 71) if (today - timedelta(days=d)).weekday() < 5]

    faculty_sample = ctx.faculty_users[: min(140, len(ctx.faculty_users))]
    docs: list[HrEmployeeAttendanceRecord] = []
    for day in dates[-56:]:
        for fi, user in enumerate(faculty_sample):
            roll = (hash((str(user.id), day.isoformat())) % 100)
            if roll < 8:
                status = EmployeeAttendanceDayStatus.ABSENT
            elif roll < 14:
                status = EmployeeAttendanceDayStatus.LATE
            elif roll < 18:
                status = EmployeeAttendanceDayStatus.WORK_FROM_HOME
            else:
                status = EmployeeAttendanceDayStatus.PRESENT
            docs.append(
                HrEmployeeAttendanceRecord(
                    tenant_id=tenant_id,
                    employee_user_id=user.id,
                    attendance_date=day,
                    status=status,
                    working_minutes=420 if status != EmployeeAttendanceDayStatus.ABSENT else 0,
                )
            )
            if len(docs) >= 3500:
                break
        if len(docs) >= 3500:
            break

    await chunked_insert(HrEmployeeAttendanceRecord, docs)

    approved = await LeaveRequest.find(
        Eq(LeaveRequest.tenant_id, tenant_id),
        Eq(LeaveRequest.status, LeaveRequestStatus.APPROVED),
    ).count()
    if approved < 6 and ctx.faculty_users:
        leave_docs: list[LeaveRequest] = []
        for i in range(8):
            emp = ctx.faculty_users[(i * 7) % len(ctx.faculty_users)]
            start = date.today() - timedelta(days=14 + i * 3)
            leave_docs.append(
                LeaveRequest(
                    tenant_id=tenant_id,
                    employee_user_id=emp.id,
                    leave_type="casual",
                    start_date=start,
                    end_date=start + timedelta(days=1),
                    reason="Approved demo leave (dashboard chart)",
                    status=LeaveRequestStatus.APPROVED,
                )
            )
        await chunked_insert(LeaveRequest, leave_docs)


async def _ensure_faculty_announcements(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await FacultyAnnouncement.find(Eq(FacultyAnnouncement.tenant_id, tenant_id)).count() >= 6:
        return
    if not ctx.faculty_users:
        return
    now = utcnow()
    dept_codes = [d[0] for d in DEPARTMENTS]
    docs = []
    for i in range(12):
        faculty = ctx.faculty_users[i % len(ctx.faculty_users)]
        dept = dept_codes[i % len(dept_codes)]
        docs.append(
            FacultyAnnouncement(
                tenant_id=tenant_id,
                faculty_user_id=faculty.id,
                course_code=f"{dept}301",
                section="A",
                title=f"DEMO: {dept} class update #{i+1}",
                body="Faculty announcement for college-admin notification strip (demo).",
                status="published",
                created_at=now - timedelta(hours=i * 5),
            )
        )
    await chunked_insert(FacultyAnnouncement, docs)


async def _ensure_helpdesk_open_tickets(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await InstitutionSupportTicket.find(Eq(InstitutionSupportTicket.tenant_id, tenant_id)).count() >= 5:
        return
    requester = ctx.admin
    now = utcnow()
    topics = (
        ("Library gate pass renewal", "library", "library"),
        ("Finance receipt reprint", "finance", "finance-administration"),
        ("Hostel maintenance — Block A", "hostel", "hostel"),
        ("Exam hall seating query", "examinations", "examination-administration"),
        ("Network outage in lab 204", "it", "operations"),
    )
    docs = []
    for i, (title, category, module_key) in enumerate(topics):
        tid = f"SUP-DEMO-{i+1:03d}"
        docs.append(
            InstitutionSupportTicket(
                tenant_id=tenant_id,
                ticket_id=tid,
                ticket_number=f"TKT-{i+1:05d}",
                title=f"DEMO: {title}",
                description="Open helpdesk ticket for dashboard support count (demo).",
                category_code=category,
                module_key=module_key,
                issue_type="general",
                requester_user_id=requester.id,
                status=SupportTicketStatus.OPEN if i % 2 == 0 else SupportTicketStatus.IN_PROGRESS,
                created_at=now - timedelta(days=i),
            )
        )
    await chunked_insert(InstitutionSupportTicket, docs)


async def _ensure_recent_activity_feed(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    window_start = utcnow() - timedelta(days=14)
    student_logs = await StudentActivityLog.find(Eq(StudentActivityLog.tenant_id, tenant_id)).count()
    faculty_logs = await FacultyActivityLog.find(Eq(FacultyActivityLog.tenant_id, tenant_id)).count()
    if student_logs < 20 and ctx.student_users:
        docs = []
        for i in range(30):
            user = ctx.student_users[i % min(60, len(ctx.student_users))]
            docs.append(
                StudentActivityLog(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    activity_type=StudentActivityType.DASHBOARD_VIEW,
                    title=f"DEMO: viewed student dashboard — {i+1}",
                    created_at=window_start + timedelta(hours=i * 8),
                )
            )
        await chunked_insert(StudentActivityLog, docs)
    if faculty_logs < 20 and ctx.faculty_users:
        docs = []
        for i in range(25):
            user = ctx.faculty_users[i % min(40, len(ctx.faculty_users))]
            docs.append(
                FacultyActivityLog(
                    tenant_id=tenant_id,
                    user_id=user.id,
                    activity_type=FacultyActivityType.ATTENDANCE_SUBMITTED,
                    title=f"DEMO: attendance submitted — session {i+1}",
                    occurred_at=window_start + timedelta(hours=i * 6 + 1),
                )
            )
        await chunked_insert(FacultyActivityLog, docs)


async def _ensure_pending_workflow_surface(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    now = utcnow()
    if ctx.student_users:
        if await HostelApplication.find(
            Eq(HostelApplication.tenant_id, tenant_id),
            Eq(HostelApplication.status, HostelApplicationStatus.SUBMITTED),
        ).count() < 10:
            apps = []
            for i, student in enumerate(ctx.student_users[200:215]):
                apps.append(
                    HostelApplication(
                        tenant_id=tenant_id,
                        student_user_id=student.id,
                        application_id=f"HAPP-PND-{i+1:04d}",
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                        preferred_hostel_code="VH1",
                        preferred_room_type="triple",
                        status=HostelApplicationStatus.SUBMITTED,
                        submitted_at=now - timedelta(days=i),
                    )
                )
            await chunked_insert(HostelApplication, apps)

        if await StudentAcademicRequest.find(Eq(StudentAcademicRequest.tenant_id, tenant_id)).count() < 8:
            reqs = []
            types = list(StudentAcademicRequestType)
            for i in range(12):
                student = ctx.student_users[50 + i]
                reqs.append(
                    StudentAcademicRequest(
                        tenant_id=tenant_id,
                        user_id=student.id,
                        request_type=types[i % len(types)],
                        academic_year_label=DEMO_ACADEMIC_YEAR,
                        semester_label=DEMO_SEMESTER,
                        title=f"DEMO academic request {i+1}",
                        description="Pending approval item for college admin dashboard.",
                        status=StudentAcademicRequestStatus.SUBMITTED if i % 2 == 0 else StudentAcademicRequestStatus.UNDER_REVIEW,
                        submitted_at=now - timedelta(days=i),
                    )
                )
            await chunked_insert(StudentAcademicRequest, reqs)

        if await StudentProfileCorrectionRequest.find(Eq(StudentProfileCorrectionRequest.tenant_id, tenant_id)).count() < 5:
            corrs = []
            for i in range(8):
                student = ctx.student_users[20 + i]
                corrs.append(
                    StudentProfileCorrectionRequest(
                        tenant_id=tenant_id,
                        user_id=student.id,
                        request_id=f"PCOR-{i+1:05d}",
                        field_name="contact_phone",
                        proposed_value=f"98765{10000 + i}",
                        reason="Demo profile correction pending review",
                        status=StudentDocumentRequestStatus.SUBMITTED,
                    )
                )
            await chunked_insert(StudentProfileCorrectionRequest, corrs)

        if await StudentServiceRequest.find(Eq(StudentServiceRequest.tenant_id, tenant_id)).count() < 8:
            services = []
            categories = list(StudentServiceCategory)
            for i in range(10):
                student = ctx.student_users[80 + i]
                services.append(
                    StudentServiceRequest(
                        tenant_id=tenant_id,
                        user_id=student.id,
                        request_id=f"SVC-{i+1:05d}",
                        category=categories[i % len(categories)],
                        title=f"DEMO service request — {categories[i % len(categories)].value}",
                        description="Support queue item for dashboard.",
                        status=StudentServiceRequestStatus.SUBMITTED if i % 3 else StudentServiceRequestStatus.UNDER_REVIEW,
                    )
                )
            await chunked_insert(StudentServiceRequest, services)


async def _ensure_attendance_corrections(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await AttendanceCorrectionRequest.find(Eq(AttendanceCorrectionRequest.tenant_id, tenant_id)).count() >= 8:
        return
    sessions = await AttendanceSession.find(Eq(AttendanceSession.tenant_id, tenant_id)).limit(12).to_list()
    if not sessions or not ctx.student_users:
        return
    docs = []
    for i, session in enumerate(sessions):
        if session.id is None:
            continue
        faculty = ctx.faculty_users[i % len(ctx.faculty_users)]
        student = ctx.student_users[i % len(ctx.student_users)]
        docs.append(
            AttendanceCorrectionRequest(
                tenant_id=tenant_id,
                faculty_user_id=faculty.id,
                session_id=session.id,
                student_user_id=student.id,
                requested_status=AttendanceMarkStatus.PRESENT,
                reason="Demo attendance correction awaiting college admin review",
                status=AttendanceCorrectionStatus.PENDING,
            )
        )
    await chunked_insert(AttendanceCorrectionRequest, docs)


async def _ensure_integration_health_strip(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    existing = await IntegrationConfiguration.find(
        Eq(IntegrationConfiguration.scope, IntegrationScope.TENANT),
        Eq(IntegrationConfiguration.tenant_id, tenant_id),
    ).count()
    if existing >= 2:
        return
    providers = (
        ("payment_gateway_demo", "Demo payment gateway"),
        ("sms_gateway_demo", "Demo SMS gateway"),
    )
    for code, label in providers:
        cfg = IntegrationConfiguration(
            provider_code=code,
            scope=IntegrationScope.TENANT,
            tenant_id=tenant_id,
            enabled=True,
            connection_url=f"https://demo.example/{code}",
            metadata={"label": label, "demo": True},
        )
        try:
            await cfg.insert()
        except Exception as exc:
            if is_collection_cap_error(exc):
                return
            raise
        await safe_insert(
            IntegrationHealth(
                configuration_id=cfg.id,
                status=IntegrationOperationalStatus.ACTIVE,
                last_check_at=utcnow(),
                last_success_at=utcnow(),
                detail="Synthetic active status for GHIT demo dashboard",
            )
        )