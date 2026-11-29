"""Institutional announcements and simulated module notifications."""

from __future__ import annotations

from datetime import timedelta

from beanie.odm.operators.find.comparison import Eq

from app.common.time import utcnow
from app.modules.college_admin.communication_admin_models import AnnouncementAudience, InstitutionAnnouncement
from app.modules.demo.constants import DEPARTMENTS
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.util import chunked_insert, safe_insert
from app.modules.department_admin.models import DepartmentAnnouncement, DepartmentAnnouncementStatus
from app.modules.hostel.hostel_models import HostelNotice
from app.modules.library.notification_models import LibraryAnnouncement
from app.modules.transport.transport_models import TransportNotification


_ANNOUNCEMENTS = (
    ("Odd semester instruction begins", "Classes for 2025-26 Odd semester are in session. DEMO notice.", AnnouncementAudience.ALL),
    ("Fee payment window", "Semester fee collection is open. Payments in demo mode are simulated.", AnnouncementAudience.STUDENTS),
    ("Faculty council", "Department heads meeting scheduled in the admin block.", AnnouncementAudience.FACULTY),
    ("Parent briefing", "Published results and attendance summaries are available in the parent portal (demo).", AnnouncementAudience.PARENTS),
    ("Library hours", "Central library remains open until 21:00 on working days. DEMO notice.", AnnouncementAudience.ALL),
    ("Hostel mess menu", "Veg and non-veg mess plans are active for allocated residents.", AnnouncementAudience.STUDENTS),
    ("Examination form", "November 2025 university examinations are in progress (demo session).", AnnouncementAudience.STUDENTS),
    ("Transport routes", "City routes operate on all working days. Simulated allocation only.", AnnouncementAudience.STUDENTS),
)


async def seed_communication(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    if await InstitutionAnnouncement.find(Eq(InstitutionAnnouncement.tenant_id, tenant_id)).count() >= 8:
        return
    now = utcnow()
    docs = []
    for i, (title, body, audience) in enumerate(_ANNOUNCEMENTS):
        docs.append(
            InstitutionAnnouncement(
                tenant_id=tenant_id,
                announcement_id=f"ANN-{i+1:03d}",
                title=f"DEMO: {title}",
                body=body,
                audience=audience,
                status="published",
                published_at=now - timedelta(days=i),
                channels=["in_app"],
                pin_to_dashboard=i < 2,
                actor_id=ctx.admin.id,
            )
        )
    await chunked_insert(InstitutionAnnouncement, docs)

    dept_docs: list[DepartmentAnnouncement] = []
    author = ctx.staff_users.get("dept_admin") or ctx.admin
    for i, (code, name, _p, _l) in enumerate(DEPARTMENTS):
        dept = ctx.departments[code]
        dept_docs.append(
            DepartmentAnnouncement(
                tenant_id=tenant_id,
                central_department_id=dept.id,
                title=f"DEMO: {name} internal briefing",
                body=f"Department-level notice for {name}. Simulated in-app delivery only.",
                category="academic",
                priority="normal",
                audience_type="department",
                status=DepartmentAnnouncementStatus.PUBLISHED,
                author_user_id=author.id,
                publish_at=now - timedelta(hours=i),
                approved_by=ctx.admin.id,
                approved_at=now,
                idempotency_key=f"demo-dept-ann-{code}",
            )
        )
    await chunked_insert(DepartmentAnnouncement, dept_docs)

    if await HostelNotice.find(Eq(HostelNotice.tenant_id, tenant_id)).count() == 0:
        await safe_insert(
            HostelNotice(
                tenant_id=tenant_id,
                notice_id="HN-001",
                title="DEMO: Hostel quiet hours",
                body="Quiet hours from 22:00. This is a simulated hostel notice.",
            )
        )
    if await LibraryAnnouncement.find(Eq(LibraryAnnouncement.tenant_id, tenant_id)).count() == 0:
        await safe_insert(
            LibraryAnnouncement(
                tenant_id=tenant_id,
                announcement_id="LIB-ANN-001",
                title="DEMO: New arrivals",
                body="Fictional catalogue titles were added for the showcase tenant.",
                status="published",
                published_at=utcnow(),
                created_by=ctx.admin.id,
            )
        )
    if await TransportNotification.find(Eq(TransportNotification.tenant_id, tenant_id)).count() < 2:
        await safe_insert(
            TransportNotification(
                tenant_id=tenant_id,
                notification_id="TNOTE-002",
                title="DEMO: Route delay simulation",
                body="No live GPS or SMS. Demo transport alert only.",
            )
        )
