"""Finance administration API schemas."""

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.modules.college_admin.finance_admin_models import FinancialPeriodStatus, InstitutionFeeStructure
from app.modules.finance.finance_enums import RefundStatus


class FeeStructureUpsert(BaseModel):
    structure_id: str
    programme_code: str
    academic_year_label: str
    semester_label: str
    line_items: list[dict[str, Any]] = Field(default_factory=list)
    total_amount: float = Field(ge=0)


class FeeStructureRead(BaseModel):
    structure_id: str
    programme_code: str
    total_amount: float
    published: bool
    version: int

    @classmethod
    def from_document(cls, doc: InstitutionFeeStructure) -> "FeeStructureRead":
        return cls(
            structure_id=doc.structure_id,
            programme_code=doc.programme_code,
            total_amount=doc.total_amount,
            published=doc.published,
            version=doc.version,
        )


class FeeAssessmentCreate(BaseModel):
    student_user_id: str
    structure_id: str
    academic_year_label: str
    semester_label: str
    concession_amount: float = 0


class FeeAssessmentBulkRow(BaseModel):
    register_number: str = Field(min_length=1, max_length=64)
    structure_id: str | None = None
    concession_amount: float = Field(default=0, ge=0)


class FeeAssessmentBulkAssign(BaseModel):
    default_structure_id: str | None = None
    rows: list[FeeAssessmentBulkRow] = Field(min_length=1, max_length=5000)


class FeeAssessmentGroupAssign(BaseModel):
    structure_id: str
    programme_code: str
    batch_label: str | None = None
    section_code: str | None = None


class OfflineCollectionMethod(str, Enum):
    CASH = "cash"
    CHEQUE = "cheque"
    DEMAND_DRAFT = "demand_draft"
    BANK_TRANSFER = "bank_transfer"
    UPI = "upi"


def offline_gateway_for_method(method: OfflineCollectionMethod, counter_code: str | None = None) -> str:
    if method == OfflineCollectionMethod.CASH:
        code = (counter_code or "counter_1").strip().lower()
        if code.startswith("counter"):
            return code
        if code.startswith("counter_"):
            return code
        return f"counter_{code}" if code.isdigit() else code
    return {
        OfflineCollectionMethod.CHEQUE: "cheque",
        OfflineCollectionMethod.DEMAND_DRAFT: "demand_draft",
        OfflineCollectionMethod.BANK_TRANSFER: "neft",
        OfflineCollectionMethod.UPI: "upi",
    }[method]


class OfflineCollectionCreate(BaseModel):
    student_user_id: str
    demand_id: str
    amount: float = Field(ge=0)
    idempotency_key: str
    offline_reference: str
    payment_method: OfflineCollectionMethod = OfflineCollectionMethod.CASH
    counter_code: str | None = Field(default=None, max_length=32)


class RefundDecision(BaseModel):
    refund_id: str
    decision: RefundStatus
    note: str | None = None


class ConcessionCreate(BaseModel):
    student_user_id: str
    title: str
    amount: float = Field(ge=0)
    percent: float | None = Field(default=None, ge=0, le=100)


class ScholarshipProgramUpsert(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    scholarship_code: str | None = Field(default=None, max_length=64)
    description: str | None = None
    funding_source: str | None = None
    scholarship_type: str | None = None
    academic_year_label: str | None = None
    applicable_programmes: list[str] = Field(default_factory=list)
    eligible_student_categories: list[str] = Field(default_factory=list)
    max_award_amount: float | None = Field(default=None, ge=0)
    max_awards: int | None = Field(default=None, ge=0)
    application_start: date | None = None
    application_deadline: date | None = None
    program_status: str = "draft"
    applications_open: bool = False


class FinancialPeriodUpsert(BaseModel):
    period_code: str
    label: str
    start_date: date
    end_date: date


class ReconciliationConfirm(BaseModel):
    transaction_id: str
    gateway_reference: str | None = None
    discrepancy_note: str | None = None


class ReconciliationBatchCreate(BaseModel):
    period_id: str | None = None
    period_label: str | None = Field(default=None, max_length=120)
    period_start: date | None = None
    period_end: date | None = None
    source_type: str = Field(default="bank", min_length=1, max_length=64)


class FinancialReportCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    template_key: str = Field(min_length=1, max_length=64)
    period_label: str | None = Field(default=None, max_length=120)
    formats: list[str] = Field(default_factory=lambda: ["PDF"])
    schedule_key: str = Field(default="manual", max_length=32)
    shared: bool = False
