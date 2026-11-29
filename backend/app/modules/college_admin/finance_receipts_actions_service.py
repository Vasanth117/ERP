"""Receipt bulk issue and outstanding-dues reminder actions (college admin)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date

from beanie.odm.operators.find.comparison import Eq, In

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.time import utcnow
from app.modules.accounts_finance.finance_notification_dispatch import enqueue_finance_notification
from app.modules.accounts_finance.money import round_money
from app.modules.accounts_finance.receipt_service import issue_receipt_from_payment
from app.modules.college_admin.finance_overview_service import _verified_payment
from app.modules.college_admin.finance_receipts_page_shared import format_inr, format_inr_compact
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import DuesRemindersConfirmPageRead, ReceiptBulkGeneratePageRead
from app.modules.finance.finance_enums import FeeDemandStatus, PaymentTransactionStatus
from app.modules.finance.finance_models import (
    PaymentReceipt,
    PaymentTransaction,
    StudentFeeDemand,
    StudentFinancialLedgerEntry,
)


async def _eligible_transactions_missing_receipts(tenant_id) -> list[PaymentTransaction]:
    txs = await PaymentTransaction.find(
        Eq(PaymentTransaction.tenant_id, tenant_id),
        Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
    ).to_list()
    verified = [t for t in txs if _verified_payment(t)]
    if not verified:
        return []
    receipts = await PaymentReceipt.find(Eq(PaymentReceipt.tenant_id, tenant_id)).to_list()
    with_receipt = {r.transaction_id for r in receipts}
    missing = [t for t in verified if t.transaction_id not in with_receipt]
    if not missing:
        return []
    tx_ids = [t.transaction_id for t in missing]
    ledgers_by_payment = await StudentFinancialLedgerEntry.find(
        Eq(StudentFinancialLedgerEntry.tenant_id, tenant_id),
        In(StudentFinancialLedgerEntry.payment_transaction_id, tx_ids),
    ).to_list()
    ledgers_by_ref = await StudentFinancialLedgerEntry.find(
        Eq(StudentFinancialLedgerEntry.tenant_id, tenant_id),
        In(StudentFinancialLedgerEntry.reference_id, tx_ids),
    ).to_list()
    ledger_tx = {
        row.payment_transaction_id or row.reference_id
        for row in (*ledgers_by_payment, *ledgers_by_ref)
        if row.entry_type == "verified_payment"
    }
    return [t for t in missing if t.transaction_id in ledger_tx]


async def get_receipt_bulk_generate_page(scope: AccessScope) -> ReceiptBulkGeneratePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    eligible = await _eligible_transactions_missing_receipts(tenant_id)
    total_amount = sum(t.amount for t in eligible)
    return ReceiptBulkGeneratePageRead(
        modal_title="Bulk generate receipts",
        modal_subtitle="Issue official receipts for verified payments that are missing a receipt",
        eligible_count=len(eligible),
        eligible_amount_label=format_inr_compact(total_amount),
        empty_message="All verified payments already have receipts, or ledger posting is still pending.",
        submit_label="Generate receipts",
        generated_at=utcnow(),
    )


async def bulk_generate_missing_receipts(scope: AccessScope) -> dict:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    eligible = await _eligible_transactions_missing_receipts(tenant_id)
    issued = 0
    skipped = 0
    failed: list[dict[str, str]] = []
    for tx in eligible:
        try:
            row = await issue_receipt_from_payment(tx, issuer_user_id=scope.user_id)
            if row is None:
                skipped += 1
            else:
                issued += 1
        except Exception as exc:  # noqa: BLE001
            failed.append({"transaction_id": tx.transaction_id, "message": str(exc)})
    return {
        "attempted": len(eligible),
        "issued": issued,
        "skipped": skipped,
        "failed": failed,
    }


def _demand_balance(demand: StudentFeeDemand, paid: float) -> float:
    due = round_money(demand.amount + demand.late_fee)
    return max(0.0, round_money(due - paid))


async def _outstanding_demand_targets(tenant_id) -> list[tuple[StudentFeeDemand, float, int]]:
    today = utcnow().date()
    demands = await StudentFeeDemand.find(Eq(StudentFeeDemand.tenant_id, tenant_id)).to_list()
    txs = await PaymentTransaction.find(
        Eq(PaymentTransaction.tenant_id, tenant_id),
        Eq(PaymentTransaction.status, PaymentTransactionStatus.SUCCESS),
    ).to_list()
    paid_by_demand: dict[str, float] = defaultdict(float)
    for tx in txs:
        if _verified_payment(tx) and tx.demand_id:
            paid_by_demand[tx.demand_id] += tx.amount
    targets: list[tuple[StudentFeeDemand, float, int]] = []
    for demand in demands:
        if demand.status in (FeeDemandStatus.PAID, FeeDemandStatus.WAIVED):
            continue
        paid = paid_by_demand.get(demand.demand_id, 0.0)
        balance = _demand_balance(demand, paid)
        if balance <= 0:
            continue
        days_overdue = max(0, (today - demand.due_date).days)
        if days_overdue <= 0:
            continue
        targets.append((demand, balance, days_overdue))
    return targets


async def get_dues_reminders_confirm_page(scope: AccessScope) -> DuesRemindersConfirmPageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    targets = await _outstanding_demand_targets(tenant_id)
    students = {d.student_user_id for d, _, _ in targets}
    total_balance = sum(b for _, b, _ in targets)
    return DuesRemindersConfirmPageRead(
        modal_title="Send fee reminders",
        modal_subtitle="Queue in-app reminders for students with overdue or past-due balances",
        eligible_demands=len(targets),
        eligible_students=len(students),
        total_balance_label=format_inr_compact(total_balance),
        empty_message="No overdue balances need reminders right now.",
        submit_label="Send reminders",
        generated_at=utcnow(),
    )


async def send_outstanding_dues_reminders(scope: AccessScope) -> dict:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    today: date = utcnow().date()
    targets = await _outstanding_demand_targets(tenant_id)
    queued = 0
    for demand, balance, days_overdue in targets:
        category = "fee_overdue" if days_overdue > 0 or demand.status == FeeDemandStatus.OVERDUE else "fee_due"
        title = "Overdue fee reminder" if category == "fee_overdue" else "Fee payment reminder"
        body = (
            f"You have an outstanding balance of {format_inr(balance)} "
            f"for {demand.description or 'fees'} (due {demand.due_date.isoformat()})."
        )
        dedupe = f"ca_fee_reminder:{demand.demand_id}:{today.isoformat()}"
        await enqueue_finance_notification(
            tenant_id,
            category=category,
            recipient_user_id=demand.student_user_id,
            title=title,
            body=body,
            reference_type="student_fee_demand",
            reference_id=demand.demand_id,
            dedupe_key=dedupe,
            channel="in_app",
            metadata={"balance": balance, "days_overdue": days_overdue, "due_date": demand.due_date.isoformat()},
        )
        queued += 1
    return {"queued": queued, "students": len({d.student_user_id for d, _, _ in targets})}