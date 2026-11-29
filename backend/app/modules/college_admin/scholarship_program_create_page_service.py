"""Scholarship programme create modal (college admin)."""

from __future__ import annotations

from beanie.odm.operators.find.comparison import Eq

from app.authorization.permissions import Permission
from app.authorization.policy import authorize
from app.common.access import AccessScope
from app.common.time import utcnow
from app.modules.college_admin.academic_config_models import AcademicProgramme
from app.modules.college_admin.finance_admin_models import InstitutionFeeStructure
from app.modules.college_admin.policy import require_college_tenant_scope
from app.modules.college_admin.schemas import ScholarshipProgramCreatePageRead, StudentAdminDashboardFilterOption


async def get_scholarship_program_create_page(scope: AccessScope) -> ScholarshipProgramCreatePageRead:
    authorize(scope, Permission.FINANCE_ADMIN_MANAGE)
    tenant_id = require_college_tenant_scope(scope)
    now = utcnow()

    programmes = await AcademicProgramme.find(Eq(AcademicProgramme.tenant_id, tenant_id)).to_list()
    programme_options = [
        StudentAdminDashboardFilterOption(value="", label="All programmes (optional)"),
        *[
            StudentAdminDashboardFilterOption(value=p.programme_code.upper(), label=p.name or p.programme_code)
            for p in sorted(programmes, key=lambda row: (row.name or row.programme_code).lower())
        ],
    ]

    structures = await InstitutionFeeStructure.find(Eq(InstitutionFeeStructure.tenant_id, tenant_id)).to_list()
    years = sorted({s.academic_year_label for s in structures if s.academic_year_label}, reverse=True)
    if not years:
        years = [str(now.year)]
    year_options = [
        StudentAdminDashboardFilterOption(value=y, label=y) for y in years
    ]
    if not year_options:
        year_options.append(StudentAdminDashboardFilterOption(value=str(now.year), label=str(now.year)))

    scholarship_type_options = [
        StudentAdminDashboardFilterOption(value="merit", label="Merit"),
        StudentAdminDashboardFilterOption(value="need_based", label="Need based"),
        StudentAdminDashboardFilterOption(value="sports", label="Sports"),
        StudentAdminDashboardFilterOption(value="government", label="Government"),
        StudentAdminDashboardFilterOption(value="institutional", label="Institutional"),
    ]
    funding_source_options = [
        StudentAdminDashboardFilterOption(value="institutional", label="Institutional fund"),
        StudentAdminDashboardFilterOption(value="government", label="Government grant"),
        StudentAdminDashboardFilterOption(value="donor", label="Donor / CSR"),
    ]
    status_options = [
        StudentAdminDashboardFilterOption(value="draft", label="Draft"),
        StudentAdminDashboardFilterOption(value="open", label="Open for applications"),
    ]
    category_options = [
        StudentAdminDashboardFilterOption(value="general", label="General"),
        StudentAdminDashboardFilterOption(value="sc", label="SC"),
        StudentAdminDashboardFilterOption(value="st", label="ST"),
        StudentAdminDashboardFilterOption(value="obc", label="OBC"),
        StudentAdminDashboardFilterOption(value="pwd", label="PwD"),
    ]

    return ScholarshipProgramCreatePageRead(
        modal_title="New scholarship programme",
        modal_subtitle="Define scheme name, eligibility, award limits and application window",
        title_label="Programme name",
        title_placeholder="e.g. Merit Scholarship 2026",
        code_label="Scheme code",
        code_placeholder="e.g. MERIT-2026",
        description_label="Description",
        description_placeholder="Short summary for students and approvers",
        academic_year_label="Academic year",
        programme_filter_label="Applicable programmes",
        scholarship_type_label="Scholarship type",
        funding_source_label="Funding source",
        student_category_label="Eligible categories",
        max_award_label="Max award (₹)",
        max_awards_label="Max awards",
        application_start_label="Applications open",
        application_deadline_label="Application deadline",
        status_label="Initial status",
        applications_open_label="Open applications now",
        submit_label="Create programme",
        academic_year_options=year_options,
        programme_options=programme_options,
        scholarship_type_options=scholarship_type_options,
        funding_source_options=funding_source_options,
        student_category_options=category_options,
        status_options=status_options,
        default_academic_year=year_options[0].value,
        default_scholarship_type="merit",
        default_funding_source="institutional",
        default_status="draft",
        generated_at=now,
    )