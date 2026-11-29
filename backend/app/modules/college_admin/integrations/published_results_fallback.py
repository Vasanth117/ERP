"""Use semester_result_* marks when exam cell collections are unavailable (demo / Atlas M0)."""

from __future__ import annotations

from beanie import PydanticObjectId
from beanie.odm.operators.find.comparison import Eq, In

from app.modules.examinations.examination_registration_enums import SemesterResultPublicationStatus
from app.modules.examinations.result_publication_models import SemesterResultPublication, SemesterResultSubjectMark


async def load_published_semester_marks(
    tenant_id: PydanticObjectId,
    *,
    academic_year_label: str | None,
    semester_label: str | None,
    student_user_ids: set[PydanticObjectId] | None = None,
) -> list[SemesterResultSubjectMark]:
    pubs = await SemesterResultPublication.find(
        Eq(SemesterResultPublication.tenant_id, tenant_id),
        Eq(SemesterResultPublication.status, SemesterResultPublicationStatus.PUBLISHED),
    ).to_list()
    if academic_year_label:
        pubs = [p for p in pubs if p.academic_year_label == academic_year_label]
    if semester_label:
        pubs = [p for p in pubs if p.semester_label == semester_label]
    if not pubs:
        return []
    pub_users = {p.student_user_id for p in pubs}
    if student_user_ids is not None:
        pub_users &= student_user_ids
    if not pub_users:
        return []
    return await SemesterResultSubjectMark.find(
        Eq(SemesterResultSubjectMark.tenant_id, tenant_id),
        Eq(SemesterResultSubjectMark.published, True),
        In(SemesterResultSubjectMark.student_user_id, list(pub_users)),
    ).to_list()


def pass_rate_from_marks(marks: list[SemesterResultSubjectMark]) -> float | None:
    if not marks:
        return None
    passed = sum(1 for m in marks if (m.pass_fail or "").lower() == "pass")
    return round((passed / len(marks)) * 100, 1)