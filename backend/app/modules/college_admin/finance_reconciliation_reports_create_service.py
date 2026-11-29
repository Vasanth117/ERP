"""Create modals for payment reconciliation batches and financial reports."""

from __future__ import annotations

import uuid
from calendar import monthrange
from datetime import date

from beanie.odm.operators.find.comparison import Eq

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.time import utcnow
from app.core.exceptions import AppError
from app.modules.accounts_finance.finance_report_service import save_report
from app.modules.accounts_finance.phase7_models import PaymentReconciliationPeriod
from app.modules.accounts_finance.phase8_models import FinanceScheduledReport
from app.modules.accounts_finance.reconciliation_service import create_batch, create_reconciliation_period
from app.modules.college_admin.finance_admin_schemas import FinancialReportCreate, ReconciliationBatchCreate
from app.modules.college_admin.finance_reconciliation_reports_pages_service import _financial_year_label
from app.modules.college_admin.finance_reconciliation_reports_shared import period_range_label
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import (
    FinancialReportCreatePageRead,
    ReconciliationBatchCreatePageRead,
    StudentAdminDashboardFilterOption,
)
from app.modules.college_admin.security_admin_service import append_institution_audit

_NEW_PERIOD = "__new__"

_TEMPLATE_TO_CATEGORY: dict[str, str] = {
    "fee_collection": "fee_collections",
    "outstanding_dues": "outstanding",
    "daily_collection": "payments",
    "refunds_reversals": "refund_reconciliation",
    "scholarship_concession": "scholarship_concession",
    "invoice_summary": "invoice_summary",
}

_SCHEDULE_CRON: dict[str, str | None] = {
    "manual": None,
    "daily": "0 6 * * *",
    "weekly": "0 6 * * 1",
    "monthly": "0 6 1 * *",
}


def _month_bounds(when: date) -> tuple[date, date]:
    last = monthrange(when.year, when.month)[1]
    return date(when.year, when.month, 1), date(when.year, when.month, last)


async def get_reconciliation_batch_create_page(scope: AccessScope) -> ReconciliationBatchCreatePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    now = utcnow()
    today = now.date()

    periods = (
        await PaymentReconciliationPeriod.find(Eq(PaymentReconciliationPeriod.tenant_id, tenant_id))
        .sort("-period_start")
        .limit(30)
        .to_list()
    )
    period_options: list[StudentAdminDashboardFilterOption] = [
        StudentAdminDashboardFilterOption(value=_NEW_PERIOD, label="Create new period"),
    ]
    for period in periods:
        span = period_range_label(period.period_start, period.period_end)
        label = f"{period.label} ({span})" if span != "—" else period.label
        period_options.append(StudentAdminDashboardFilterOption(value=period.period_id, label=label))

    source_type_options = [
        StudentAdminDashboardFilterOption(value="bank", label="Bank statement (CSV)"),
        StudentAdminDashboardFilterOption(value="gateway", label="Payment gateway export"),
        StudentAdminDashboardFilterOption(value="razorpay", label="Razorpay settlement"),
        StudentAdminDashboardFilterOption(value="hdfc", label="HDFC bank file"),
        StudentAdminDashboardFilterOption(value="payu", label="PayU reconciliation"),
    ]

    default_start, default_end = _month_bounds(today)
    default_period_id = period_options[1].value if len(period_options) > 1 else _NEW_PERIOD
    default_label = f"{today.strftime('%b %Y')} reconciliation"

    return ReconciliationBatchCreatePageRead(
        modal_title="New reconciliation batch",
        modal_subtitle="Choose a period and statement source to import and match ERP payments",
        period_select_label="Reconciliation period",
        period_name_label="Period name",
        period_name_placeholder="e.g. November gateway settlements",
        period_start_label="Period start",
        period_end_label="Period end",
        source_type_label="Statement source",
        submit_label="Create batch",
        period_options=period_options,
        source_type_options=source_type_options,
        default_period_id=default_period_id,
        default_period_label=default_label,
        default_period_start=default_start,
        default_period_end=default_end,
        default_source_type="bank",
        new_period_option_value=_NEW_PERIOD,
        generated_at=now,
    )


async def create_reconciliation_batch_college(scope: AccessScope, payload: ReconciliationBatchCreate) -> dict:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)

    period_id = (payload.period_id or "").strip()
    use_new = not period_id or period_id == _NEW_PERIOD
    if use_new:
        if not payload.period_label or not payload.period_start or not payload.period_end:
            raise AppError(
                code="VALIDATION_ERROR",
                message="Period name, start date and end date are required for a new period",
                status_code=422,
            )
        if payload.period_end < payload.period_start:
            raise AppError(code="VALIDATION_ERROR", message="Period end must be on or after start", status_code=422)
        period_row = await create_reconciliation_period(
            scope,
            {
                "label": payload.period_label.strip(),
                "period_start": payload.period_start,
                "period_end": payload.period_end,
            },
        )
        period_id = period_row["period_id"]
    else:
        period = await PaymentReconciliationPeriod.find_one(
            Eq(PaymentReconciliationPeriod.tenant_id, tenant_id),
            Eq(PaymentReconciliationPeriod.period_id, period_id),
        )
        if period is None:
            raise AppError(code="NOT_FOUND", message="Reconciliation period not found", status_code=404)

    batch = await create_batch(scope, period_id, payload.source_type.strip() or "bank")
    await append_institution_audit(
        tenant_id,
        actor_id=scope.user_id,
        action="finance.reconciliation.batch.create",
        module="college_admin",
        resource_type="payment_reconciliation_batch",
        resource_id=batch.get("batch_id"),
    )
    return batch


async def get_financial_report_create_page(scope: AccessScope) -> FinancialReportCreatePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    now = utcnow()
    today = now.date()
    fy = _financial_year_label(today)
    month = today.strftime("%b %Y")

    template_options = [
        StudentAdminDashboardFilterOption(value="fee_collection", label="Fee collection"),
        StudentAdminDashboardFilterOption(value="outstanding_dues", label="Outstanding dues"),
        StudentAdminDashboardFilterOption(value="daily_collection", label="Daily collection"),
        StudentAdminDashboardFilterOption(value="refunds_reversals", label="Refunds and reversals"),
        StudentAdminDashboardFilterOption(value="scholarship_concession", label="Scholarship and concession"),
        StudentAdminDashboardFilterOption(value="invoice_summary", label="Invoice and demand summary"),
    ]
    format_options = [
        StudentAdminDashboardFilterOption(value="PDF", label="PDF"),
        StudentAdminDashboardFilterOption(value="Excel", label="Excel"),
        StudentAdminDashboardFilterOption(value="CSV", label="CSV"),
    ]
    schedule_options = [
        StudentAdminDashboardFilterOption(value="manual", label="Manual (on demand)"),
        StudentAdminDashboardFilterOption(value="daily", label="Daily"),
        StudentAdminDashboardFilterOption(value="weekly", label="Weekly"),
        StudentAdminDashboardFilterOption(value="monthly", label="Monthly"),
    ]

    return FinancialReportCreatePageRead(
        modal_title="Create financial report",
        modal_subtitle="Save a report definition with output formats and optional schedule",
        name_label="Report name",
        name_placeholder="e.g. Fee collection — FY summary",
        template_label="Report template",
        period_label="Period label",
        period_placeholder="e.g. FY 2025-26 or Nov 2025",
        format_label="Export formats",
        schedule_label="Schedule",
        shared_label="Share with finance team",
        submit_label="Create report",
        template_options=template_options,
        format_options=format_options,
        schedule_options=schedule_options,
        default_template_key="fee_collection",
        default_period_label=fy,
        default_schedule_key="manual",
        generated_at=now,
    )


def _default_period_for_template(template_key: str, today: date) -> str:
    if template_key == "daily_collection":
        return today.strftime("%b %Y")
    if template_key == "outstanding_dues":
        return f"As on {today.strftime('%d %b %Y')}"
    return _financial_year_label(today)


async def create_financial_report_college(scope: AccessScope, payload: FinancialReportCreate) -> dict:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)

    category = _TEMPLATE_TO_CATEGORY.get(payload.template_key)
    if category is None:
        raise AppError(code="VALIDATION_ERROR", message="Unknown report template", status_code=422)
    formats = [f.strip() for f in payload.formats if f and str(f).strip()]
    if not formats:
        formats = ["PDF"]
    period_label = (payload.period_label or "").strip() or _default_period_for_template(
        payload.template_key,
        utcnow().date(),
    )
    schedule_key = (payload.schedule_key or "manual").lower()
    cron_hint = _SCHEDULE_CRON.get(schedule_key, _SCHEDULE_CRON["manual"])

    saved = await save_report(
        scope,
        {
            "name": payload.name.strip(),
            "category": category,
            "config": {
                "template_key": payload.template_key,
                "period_label": period_label,
                "formats": formats,
                "schedule_key": schedule_key,
            },
            "shared": payload.shared,
        },
    )

    if cron_hint:
        await FinanceScheduledReport(
            tenant_id=tenant_id,
            schedule_id=f"fsch_{uuid.uuid4().hex[:10]}",
            report_id=saved.report_id,
            cron_hint=cron_hint,
            active=True,
        ).insert()

    await append_institution_audit(
        tenant_id,
        actor_id=scope.user_id,
        action="finance.report.create",
        module="college_admin",
        resource_type="saved_report",
        resource_id=saved.report_id,
    )
    return {"report_id": saved.report_id, "name": saved.name, "category": saved.category}