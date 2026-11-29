"""Historical payroll periods, employee calculations, and published payslips."""

from __future__ import annotations

from datetime import date, timedelta

from beanie.odm.operators.find.comparison import Eq

from app.common.roles import Role
from app.common.time import utcnow
from app.modules.auth.models import User
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert
from app.modules.hr.enums import HrPayrollEmployeeStatus, HrPayrollRunStatus, HrPayslipStatus
from app.modules.hr.models import PayslipReference
from app.modules.hr.payroll_models import (
    HrEmployeePayrollRecord,
    HrEmployeePayslip,
    HrPayrollPaymentRecord,
    HrPayrollPeriod,
    HrPayrollRun,
)


async def seed_hr_ops(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await HrPayrollPeriod.find(Eq(HrPayrollPeriod.tenant_id, tenant_id)).count() >= 6:
        return

    employees = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.FACULTY)).to_list()
    staff = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.HR_STAFF)).to_list()
    pool = (employees + staff)[:120]
    if not pool:
        return

    today = date.today()
    periods: list[HrPayrollPeriod] = []
    for offset in range(6, 0, -1):
        month_index = today.month - offset
        year = today.year
        while month_index <= 0:
            month_index += 12
            year -= 1
        start = date(year, month_index, 1)
        if month_index == 12:
            end = date(year, 12, 31)
        else:
            end = date(year, month_index + 1, 1) - timedelta(days=1)
        periods.append(
            HrPayrollPeriod(
                tenant_id=tenant_id,
                period_code=f"{year}-{month_index:02d}",
                period_year=year,
                period_month=month_index,
                start_date=start,
                end_date=end,
                attendance_cutoff=end,
                processing_date=end + timedelta(days=2),
                expected_payment_date=end + timedelta(days=5),
                is_closed=True,
                actor_id=ctx.admin.id,
            )
        )
    await chunked_insert(HrPayrollPeriod, periods)
    saved_periods = await HrPayrollPeriod.find(Eq(HrPayrollPeriod.tenant_id, tenant_id)).to_list()

    runs: list[HrPayrollRun] = []
    for period in saved_periods:
        runs.append(
            HrPayrollRun(
                tenant_id=tenant_id,
                payroll_period_id=period.id,
                run_code=f"PR-{period.period_code}",
                status=HrPayrollRunStatus.PAID,
                calculation_version="v1",
                summary={"employees": str(len(pool)), "status": "paid", "simulated": "true"},
                approved_by=ctx.admin.id,
                approved_at=utcnow(),
                payment_submitted_at=utcnow(),
                actor_id=ctx.admin.id,
            )
        )
    await chunked_insert(HrPayrollRun, runs)
    saved_runs = await HrPayrollRun.find(Eq(HrPayrollRun.tenant_id, tenant_id)).to_list()
    run_by_period = {row.payroll_period_id: row for row in saved_runs}

    records: list[HrEmployeePayrollRecord] = []
    payments: list[HrPayrollPaymentRecord] = []
    slips: list[HrEmployeePayslip] = []
    now = utcnow()
    for period in saved_periods:
        run = run_by_period.get(period.id)
        if run is None:
            continue
        for i, emp in enumerate(pool):
            basic = 45000 + (i % 25) * 2500
            hra = round(basic * 0.4)
            da = round(basic * 0.12)
            pf = round(basic * 0.12)
            net = basic + hra + da - pf
            rec = HrEmployeePayrollRecord(
                tenant_id=tenant_id,
                payroll_run_id=run.id,
                employee_user_id=emp.id,
                status=HrPayrollEmployeeStatus.PAID,
                earnings={"basic": str(basic), "hra": str(hra), "da": str(da)},
                deductions={"pf": str(pf)},
                employer_contributions={"epf": str(pf)},
                gross_salary=str(basic + hra + da),
                total_employee_deductions=str(pf),
                net_payable=str(net),
                employer_cost=str(basic + hra + da + pf),
                payment_status="paid",
                payment_reference=f"DEMO-PAY-{period.period_code}-{i+1:04d}",
                paid_at=now,
            )
            records.append(rec)

    await chunked_insert(HrEmployeePayrollRecord, records)
    saved_records = await HrEmployeePayrollRecord.find(Eq(HrEmployeePayrollRecord.tenant_id, tenant_id)).to_list()
    for rec in saved_records:
        run = next((r for r in saved_runs if r.id == rec.payroll_run_id), None)
        period = next((p for p in saved_periods if run and p.id == run.payroll_period_id), None)
        label = period.period_code if period else "payroll"
        payments.append(
            HrPayrollPaymentRecord(
                tenant_id=tenant_id,
                payroll_run_id=rec.payroll_run_id,
                employee_user_id=rec.employee_user_id,
                employee_payroll_record_id=rec.id,
                amount=rec.net_payable,
                payment_reference=rec.payment_reference,
                finance_batch_id=f"DEMO-BATCH-{label}",
                status="paid",
                idempotency_key=f"demo-payroll-{rec.payroll_run_id}-{rec.employee_user_id}",
                reconciled_at=now,
            )
        )
        slips.append(
            HrEmployeePayslip(
                tenant_id=tenant_id,
                employee_user_id=rec.employee_user_id,
                payroll_run_id=rec.payroll_run_id,
                employee_payroll_record_id=rec.id,
                period_label=label,
                payslip_code=f"PS-{label}-{rec.employee_user_id}",
                status=HrPayslipStatus.PUBLISHED,
                document_payload={
                    "demo": True,
                    "label": "DEMO payslip — not a statutory document",
                    "net_payable": rec.net_payable,
                    "earnings": rec.earnings,
                    "deductions": rec.deductions,
                },
                published_at=now,
                actor_id=ctx.admin.id,
            )
        )
    await chunked_insert(HrPayrollPaymentRecord, payments)
    await chunked_insert(HrEmployeePayslip, slips)
    refs: list[PayslipReference] = []
    source_slips = slips
    if not source_slips:
        today = date.today()
        for month_back in range(1, 4):
            month_index = today.month - month_back
            year = today.year
            while month_index <= 0:
                month_index += 12
                year -= 1
            label = f"{year}-{month_index:02d}"
            for emp in pool:
                source_slips.append(
                    HrEmployeePayslip(
                        tenant_id=tenant_id,
                        employee_user_id=emp.id,
                        payroll_run_id=emp.id,
                        employee_payroll_record_id=emp.id,
                        period_label=label,
                        payslip_code=f"PS-{label}-{emp.id}",
                    )
                )
    existing_refs = await PayslipReference.find(Eq(PayslipReference.tenant_id, tenant_id)).count()
    if existing_refs < 10:
        for slip in source_slips:
            refs.append(
                PayslipReference(
                    tenant_id=tenant_id,
                    employee_user_id=slip.employee_user_id,
                    period_label=slip.period_label,
                    storage_key=f"demo/payslips/{slip.payslip_code}.json",
                    payroll_provider="DEMO-SIMULATED",
                    published_at=now,
                )
            )
        await chunked_insert(PayslipReference, refs)
