"""Concession and refund create modals (college admin)."""

from __future__ import annotations

from beanie.odm.operators.find.comparison import Eq, In

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.time import utcnow
from app.modules.auth.models import User
from app.modules.college_admin.all_students_list_page_service import _register_number
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import (
    ConcessionCreatePageRead,
    FinanceRefundTransactionOption,
    RefundCreatePageRead,
    StudentFeeAssignStudentOption,
)
from app.modules.college_admin.student_admin_models import StudentRecord
from app.modules.college_admin.student_statistics_overview_service import _ENROLLED_LIFECYCLE
from app.modules.finance.finance_enums import PaymentTransactionStatus
from app.modules.finance.finance_models import PaymentTransaction
from app.modules.students.models import StudentProfile

_MAX_STUDENTS = 300


async def _student_options(scope: AccessScope, tenant_id) -> list[StudentFeeAssignStudentOption]:
    records = await StudentRecord.find(Eq(StudentRecord.tenant_id, tenant_id)).to_list()
    enrolled = [r for r in records if r.lifecycle_status.value in _ENROLLED_LIFECYCLE]
    profiles = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).to_list()
    profile_by_user = {p.user_id: p for p in profiles}
    user_ids = {r.user_id for r in enrolled[:_MAX_STUDENTS]}
    users = await User.find(In(User.id, list(user_ids))).to_list() if user_ids else []
    user_by_id = {u.id: u for u in users}
    options: list[StudentFeeAssignStudentOption] = []
    for record in enrolled[:_MAX_STUDENTS]:
        user = user_by_id.get(record.user_id)
        profile = profile_by_user.get(record.user_id)
        if not user:
            continue
        name = (user.full_name or "Student").strip()
        register = _register_number(record, profile)
        options.append(
            StudentFeeAssignStudentOption(
                student_user_id=str(record.user_id),
                label=f"{name} · {register}",
                register_number=register,
                programme_code=(record.programme_code or (profile.programme_code if profile else None) or None),
                batch_label=record.batch_label,
                section_code=record.section_code,
            )
        )
    options.sort(key=lambda row: row.label.lower())
    return options


async def get_concession_create_page(scope: AccessScope) -> ConcessionCreatePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_APPROVE)
    tenant_id = require_college_tenant_scope(scope)
    return ConcessionCreatePageRead(
        modal_title="New concession request",
        modal_subtitle="Record a fee concession for approval",
        student_label="Student",
        title_label="Title / reason",
        title_placeholder="e.g. Sibling concession",
        amount_label="Amount (₹)",
        percent_label="Percent (optional)",
        submit_label="Submit request",
        student_options=await _student_options(scope, tenant_id),
        generated_at=utcnow(),
    )


async def get_refund_create_page(scope: AccessScope) -> RefundCreatePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    txs = await PaymentTransaction.find(
        Eq(PaymentTransaction.tenant_id, tenant_id),
        Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
    ).sort("-created_at").limit(500).to_list()
    from app.modules.college_admin.finance_payment_page_shared import format_inr

    transaction_options = [
        FinanceRefundTransactionOption(
            transaction_id=tx.transaction_id,
            student_user_id=str(tx.student_user_id),
            label=f"{tx.transaction_id} · {format_inr(tx.amount)}",
            amount=tx.amount,
        )
        for tx in txs
    ]
    return RefundCreatePageRead(
        modal_title="New refund request",
        modal_subtitle="Link to a successful payment transaction",
        student_label="Student",
        transaction_label="Payment transaction",
        amount_label="Refund amount (₹)",
        submit_label="Submit refund request",
        student_options=await _student_options(scope, tenant_id),
        transaction_options=transaction_options,
        generated_at=utcnow(),
    )