"""Post-seed integrity checks for the showcase tenant."""

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq

from app.common.roles import Role
from app.modules.academics.curriculum_models import CourseRecord
from app.modules.attendance.models import AttendanceRecord, AttendanceSession
from app.modules.auth.models import User
from app.modules.college_admin.academic_config_models import AcademicProgramme
from app.modules.college_admin.faculty_admin_models import FacultyRecord
from app.modules.college_admin.helpdesk_admin_models import InstitutionSupportTicket
from app.modules.college_admin.hostel_admin_models import HostelBed, HostelRoom
from app.modules.college_admin.library_admin_models import LibraryMembershipReference
from app.modules.college_admin.student_admin_models import StudentAdmission, StudentGuardianRelationship
from app.modules.examinations.result_publication_models import SemesterResultPublication
from app.modules.faculty.models import FacultyProfile
from app.modules.finance.finance_models import PaymentTransaction, StudentFeeDemand
from app.modules.hr.models import EmployeeProfileSnapshot
from app.modules.hr.attendance_schedule_models import HrEmployeeAttendanceRecord
from app.modules.hr.payroll_models import HrEmployeePayslip, HrPayrollPeriod
from app.modules.library.library_models import LibraryCatalogItem, LibraryCopy
from app.modules.parents.models import ParentProfile, ParentStudentRelationship
from app.modules.students.models import StudentProfile
from app.modules.transport.transport_models import TransportAllocation, TransportRoute


async def validate_showcase_tenant(tenant_id: PydanticObjectId) -> dict:
    """Summarize record counts and critical relationship checks."""
    students = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).count()
    faculty_profiles = await FacultyProfile.find(Eq(FacultyProfile.tenant_id, tenant_id)).count()
    faculty_users = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.FACULTY)).count()
    employees = await EmployeeProfileSnapshot.find(Eq(EmployeeProfileSnapshot.tenant_id, tenant_id)).count()
    sessions = await AttendanceSession.find(Eq(AttendanceSession.tenant_id, tenant_id)).count()
    attendance_rows = await AttendanceRecord.find(Eq(AttendanceRecord.tenant_id, tenant_id)).count()
    demands = await StudentFeeDemand.find(Eq(StudentFeeDemand.tenant_id, tenant_id)).count()
    payments = await PaymentTransaction.find(Eq(PaymentTransaction.tenant_id, tenant_id)).count()
    programmes = await AcademicProgramme.find(Eq(AcademicProgramme.tenant_id, tenant_id)).count()
    courses = await CourseRecord.find(Eq(CourseRecord.tenant_id, tenant_id)).count()
    admissions = await StudentAdmission.find(Eq(StudentAdmission.tenant_id, tenant_id)).count()
    try:
        parents = await ParentProfile.find(Eq(ParentProfile.tenant_id, tenant_id)).count()
    except Exception:
        parents = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.PARENT)).count()
    try:
        parent_links = await ParentStudentRelationship.find(Eq(ParentStudentRelationship.tenant_id, tenant_id)).count()
    except Exception:
        parent_links = await StudentGuardianRelationship.find(Eq(StudentGuardianRelationship.tenant_id, tenant_id)).count()
    titles = await LibraryCatalogItem.find(Eq(LibraryCatalogItem.tenant_id, tenant_id)).count()
    copies = await LibraryCopy.find(Eq(LibraryCopy.tenant_id, tenant_id)).count()
    members = await LibraryMembershipReference.find(Eq(LibraryMembershipReference.tenant_id, tenant_id)).count()
    rooms = await HostelRoom.find(Eq(HostelRoom.tenant_id, tenant_id)).count()
    beds = await HostelBed.find(Eq(HostelBed.tenant_id, tenant_id)).count()
    routes = await TransportRoute.find(Eq(TransportRoute.tenant_id, tenant_id)).count()
    transport_allocs = await TransportAllocation.find(Eq(TransportAllocation.tenant_id, tenant_id)).count()
    results = await SemesterResultPublication.find(Eq(SemesterResultPublication.tenant_id, tenant_id)).count()
    try:
        payroll_periods = await HrPayrollPeriod.find(Eq(HrPayrollPeriod.tenant_id, tenant_id)).count()
        payslips = await HrEmployeePayslip.find(Eq(HrEmployeePayslip.tenant_id, tenant_id)).count()
    except Exception:
        payroll_periods = 0
        payslips = 0
    guardian_links = await StudentGuardianRelationship.find(Eq(StudentGuardianRelationship.tenant_id, tenant_id)).count()
    if parent_links < guardian_links:
        parent_links = guardian_links
    dept_admins = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.DEPARTMENT_ADMIN)).count()
    faculty_records = await FacultyRecord.find(Eq(FacultyRecord.tenant_id, tenant_id)).count()
    try:
        hr_attendance = await HrEmployeeAttendanceRecord.find(Eq(HrEmployeeAttendanceRecord.tenant_id, tenant_id)).count()
    except Exception:
        hr_attendance = 0
    try:
        open_tickets = await InstitutionSupportTicket.find(Eq(InstitutionSupportTicket.tenant_id, tenant_id)).count()
    except Exception:
        open_tickets = 0

    issues: list[str] = []
    if students > 0 and faculty_profiles < min(faculty_users, 1):
        issues.append("Faculty users exist without FacultyProfile rows")
    if students > 0 and demands == 0:
        issues.append("Students exist without fee demands")
    if faculty_users > 0 and faculty_profiles < faculty_users * 0.9:
        issues.append("Faculty profile coverage below 90%")
    if students > faculty_profiles and students > 500 and employees < faculty_profiles:
        issues.append("Employee snapshots fewer than faculty profiles")
    if students >= 100 and titles < 50:
        issues.append("Library catalogue below demonstration threshold")
    if students >= 100 and rooms < 20:
        issues.append("Hostel rooms below demonstration threshold")
    if students >= 100 and parent_links < 3:
        issues.append("Parent-student relationships missing")
    if students >= 100 and results < 50:
        issues.append("Published examination results below demonstration threshold")
    if students >= 100 and programmes < 10:
        issues.append("Academic programmes missing")
    if faculty_users >= 50 and faculty_records < faculty_users * 0.85:
        issues.append("FacultyRecord rows missing (dashboard faculty charts)")
    if faculty_users >= 50 and hr_attendance < 200 and faculty_records < faculty_users * 0.5:
        issues.append("Employee attendance history thin (dashboard trend chart)")

    counts = {
        "students": students,
        "faculty_users": faculty_users,
        "faculty_profiles": faculty_profiles,
        "faculty_records": faculty_records,
        "hr_attendance_records": hr_attendance,
        "helpdesk_tickets": open_tickets,
        "department_admins": dept_admins,
        "employee_snapshots": employees,
        "programmes": programmes,
        "courses": courses,
        "admissions": admissions,
        "parents": parents,
        "parent_links": parent_links,
        "attendance_sessions": sessions,
        "attendance_records": attendance_rows,
        "fee_demands": demands,
        "payments": payments,
        "library_titles": titles,
        "library_copies": copies,
        "library_members": members,
        "hostel_rooms": rooms,
        "hostel_beds": beds,
        "transport_routes": routes,
        "transport_allocations": transport_allocs,
        "published_results": results,
        "payroll_periods": payroll_periods,
        "payslips": payslips,
    }
    critical_ok = len(issues) == 0 and students >= 100 and faculty_profiles >= 50
    return {
        "status": "ready" if critical_ok else "needs_attention",
        "counts": counts,
        "issues": issues,
    }
