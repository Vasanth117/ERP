"""Offline payment record modal (college admin finance)."""

from __future__ import annotations

from collections import defaultdict

from beanie.odm.operators.find.comparison import Eq, In

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.time import utcnow
from app.modules.auth.models import User
from app.modules.college_admin.all_students_list_page_service import _programme_label, _register_number
from app.modules.college_admin.academic_config_models import AcademicProgramme
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import (
    OfflinePaymentRecordDemandOption,
    OfflinePaymentRecordPageRead,
    StudentAdminDashboardFilterOption,
    StudentFeeAssignStudentOption,
)
from app.modules.college_admin.student_admin_models import StudentRecord
from app.modules.college_admin.student_statistics_overview_service import _ENROLLED_LIFECYCLE
from app.modules.finance.finance_enums import FeeDemandStatus, PaymentTransactionStatus
from app.modules.finance.finance_models import PaymentTransaction, StudentFeeDemand
from app.modules.students.models import StudentProfile

_MAX_STUDENTS = 500
_PAYABLE_STATUSES = (FeeDemandStatus.OPEN, FeeDemandStatus.PARTIALLY_PAID, FeeDemandStatus.OVERDUE)


def _format_inr(amount: float) -> str:
    rupees = int(round(amount))
    return f"₹{rupees:,}"


async def get_offline_payment_record_page(scope: AccessScope) -> OfflinePaymentRecordPageRead:
    authorize(scope, Permission.FINANCE_ADMIN_TRANSACTIONS)
    tenant_id = require_college_tenant_scope(scope)
    now = utcnow()

    records = await StudentRecord.find(Eq(StudentRecord.tenant_id, tenant_id)).to_list()
    enrolled = [r for r in records if r.lifecycle_status.value in _ENROLLED_LIFECYCLE]
    profiles = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).to_list()
    profile_by_user = {p.user_id: p for p in profiles}
    programmes = await AcademicProgramme.find(Eq(AcademicProgramme.tenant_id, tenant_id)).to_list()
    prog_by_code = {p.programme_code.upper(): p for p in programmes}

    user_ids = {r.user_id for r in enrolled[:_MAX_STUDENTS]}
    users = await User.find(In(User.id, list(user_ids))).to_list() if user_ids else []
    user_by_id = {u.id: u for u in users}

    student_options: list[StudentFeeAssignStudentOption] = []
    for record in enrolled[:_MAX_STUDENTS]:
        profile = profile_by_user.get(record.user_id)
        user = user_by_id.get(record.user_id)
        if not user:
            continue
        name = (user.full_name or "Student").strip()
        register = _register_number(record, profile)
        code = (record.programme_code or profile.programme_code if profile else None) or ""
        programme_label = _programme_label(code.upper() if code else None, profile, prog_by_code)
        student_options.append(
            StudentFeeAssignStudentOption(
                student_user_id=str(record.user_id),
                label=f"{name} · {register} · {programme_label}",
                register_number=register,
                programme_code=code.upper() if code else None,
                batch_label=record.batch_label or (profile.batch_label if profile else None),
                section_code=record.section_code or (profile.section_code if profile else None),
            )
        )
    student_options.sort(key=lambda row: row.label.lower())

    demands = await StudentFeeDemand.find(Eq(StudentFeeDemand.tenant_id, tenant_id)).to_list()
    payable = [d for d in demands if d.status in _PAYABLE_STATUSES]
    paid_by_demand: dict[str, float] = defaultdict(float)
    if payable:
        txs = await PaymentTransaction.find(
            Eq(PaymentTransaction.tenant_id, tenant_id),
            Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
        ).to_list()
        for tx in txs:
            if tx.demand_id:
                paid_by_demand[tx.demand_id] += tx.amount

    demand_options: list[OfflinePaymentRecordDemandOption] = []
    for demand in payable:
        balance = max(demand.amount + demand.late_fee - paid_by_demand.get(demand.demand_id, 0.0), 0.0)
        if balance <= 0:
            continue
        demand_options.append(
            OfflinePaymentRecordDemandOption(
                demand_id=demand.demand_id,
                student_user_id=str(demand.student_user_id),
                label=f"{demand.description} · {demand.semester_label} · due {_format_inr(balance)}",
                balance_amount=balance,
                balance_label=_format_inr(balance),
            )
        )
    demand_options.sort(key=lambda row: row.label.lower())

    method_options = [
        StudentAdminDashboardFilterOption(value="cash", label="Cash at counter"),
        StudentAdminDashboardFilterOption(value="cheque", label="Cheque"),
        StudentAdminDashboardFilterOption(value="demand_draft", label="Demand draft"),
        StudentAdminDashboardFilterOption(value="bank_transfer", label="Bank transfer (NEFT/RTGS)"),
        StudentAdminDashboardFilterOption(value="upi", label="UPI at counter"),
    ]
    counter_options = [
        StudentAdminDashboardFilterOption(value="counter_1", label="Counter 1"),
        StudentAdminDashboardFilterOption(value="counter_2", label="Counter 2"),
        StudentAdminDashboardFilterOption(value="counter_3", label="Counter 3"),
    ]

    return OfflinePaymentRecordPageRead(
        page_title="Record offline payment",
        page_subtitle="Counter, cheque, or bank transfer linked to a fee demand",
        student_label="Student",
        demand_label="Fee demand",
        method_label="Payment method",
        counter_label="Counter",
        amount_label="Amount received",
        reference_label="Reference / instrument no.",
        reference_placeholder="e.g. CHQ-1024, UTR, or counter slip no.",
        submit_label="Save payment",
        default_payment_method="cash",
        default_counter_code="counter_1",
        method_options=method_options,
        counter_options=counter_options,
        student_options=student_options,
        demand_options=demand_options,
        generated_at=now,
    )