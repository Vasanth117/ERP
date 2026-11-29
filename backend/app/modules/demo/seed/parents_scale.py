"""Parent / guardian accounts linked to demo students."""

from __future__ import annotations

from beanie.odm.operators.find.comparison import Eq

from app.common.roles import Role
from app.common.time import utcnow
from app.core.security import hash_password
from app.modules.auth.models import User
from app.modules.demo.constants import DEMO_EMAIL_DOMAIN, DEMO_PASSWORD, STREETS, TN_CITIES
from app.modules.demo.scale import resolve_demo_scale
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.college_admin.student_admin_models import StudentGuardianRelationship
from app.modules.demo.seed.people_bulk import _FIRST_NAMES, _LAST_NAMES
from app.modules.demo.seed.util import avatar_storage_key, chunked_insert, fake_phone
from app.modules.parents.enums import ParentAccountStatus, ParentRelationshipStatus, ParentRelationshipType
from app.modules.parents.models import (
    ParentAddress,
    ParentProfile,
    ParentRelationshipPermissions,
    ParentStudentRelationship,
)


_DEFAULT_GRANTS = {
    "attendance": True,
    "results": True,
    "fees": True,
    "notifications": True,
    "meetings": True,
}


async def seed_parents_scale(ctx: DemoSeedContext) -> None:
    tenant_id = ctx.tenant.id
    scale = ctx.scale or resolve_demo_scale("enterprise")
    existing = await ParentProfile.find(Eq(ParentProfile.tenant_id, tenant_id)).count()
    target = min(scale.parent_accounts, max(len(ctx.student_users) - 3, 0))
    if existing >= max(target * 0.9, 10) or target <= 0:
        return

    password_hash = hash_password(DEMO_PASSWORD)
    start = existing
    users: list[User] = []
    for i in range(start, target):
        fname = _FIRST_NAMES[(i + 3) % len(_FIRST_NAMES)]
        lname = _LAST_NAMES[(i // 2) % len(_LAST_NAMES)]
        users.append(
            User(
                email=f"parent{i+1:05d}@{DEMO_EMAIL_DOMAIN}",
                hashed_password=password_hash,
                full_name=f"{fname} {lname}",
                role=Role.PARENT,
                tenant_id=tenant_id,
                is_active=True,
            )
        )
    await chunked_insert(User, users)
    persisted = await User.find(Eq(User.tenant_id, tenant_id), Eq(User.role, Role.PARENT)).to_list()
    bulk_parents = [u for u in persisted if u.email.startswith("parent") and u.email[6:11].isdigit()]

    profiles: list[ParentProfile] = []
    tenant_key = str(tenant_id)
    for i, user in enumerate(bulk_parents):
        if i < start:
            continue
        city = TN_CITIES[i % len(TN_CITIES)]
        profiles.append(
            ParentProfile(
                tenant_id=tenant_id,
                user_id=user.id,
                parent_id=f"PAR-{i+1:06d}",
                display_name=user.full_name,
                contact_phone=fake_phone(20000 + i),
                address=ParentAddress(
                    line1=f"No. {20 + (i % 180)}, {STREETS[i % len(STREETS)]}",
                    city=city,
                    state="Tamil Nadu",
                    postal_code=str(641001 + (i % 80)),
                    country="India",
                ),
                profile_photo_ref=avatar_storage_key(tenant_key, i, role="parent"),
                account_status=ParentAccountStatus.ACTIVE,
                email_verified=True,
                mobile_verified=True,
                identity_verified=True,
                activated_at=utcnow(),
            )
        )
    await chunked_insert(ParentProfile, profiles)

    relationships: list[ParentStudentRelationship] = []
    permissions: list[ParentRelationshipPermissions] = []
    students = ctx.student_users[3:]
    for i, parent in enumerate(bulk_parents[start:]):
        student = students[i % len(students)] if students else None
        if student is None:
            continue
        rel_type = ParentRelationshipType.FATHER if i % 3 else ParentRelationshipType.MOTHER
        if i % 11 == 0:
            rel_type = ParentRelationshipType.LEGAL_GUARDIAN
        rel = ParentStudentRelationship(
            tenant_id=tenant_id,
            parent_user_id=parent.id,
            student_user_id=student.id,
            relationship_type=rel_type,
            status=ParentRelationshipStatus.ACTIVE,
            verified_at=utcnow(),
            verified_by=ctx.admin.id,
        )
        relationships.append(rel)

    await chunked_insert(ParentStudentRelationship, relationships)
    saved = await ParentStudentRelationship.find(Eq(ParentStudentRelationship.tenant_id, tenant_id)).to_list()
    existing_perm = await ParentRelationshipPermissions.find(Eq(ParentRelationshipPermissions.tenant_id, tenant_id)).count()
    if existing_perm < len(saved):
        for rel in saved:
            permissions.append(
                ParentRelationshipPermissions(
                    tenant_id=tenant_id,
                    relationship_id=rel.id,
                    parent_user_id=rel.parent_user_id,
                    student_user_id=rel.student_user_id,
                    grants=dict(_DEFAULT_GRANTS),
                    updated_by=ctx.admin.id,
                )
            )
        await chunked_insert(ParentRelationshipPermissions, permissions)

    sibling_parents = bulk_parents[start : start + max(0, len(bulk_parents[start:]) // 8)]
    extra_links: list[ParentStudentRelationship] = []
    for i, parent in enumerate(sibling_parents):
        other = students[(i * 7 + 11) % len(students)] if students else None
        if other is None:
            continue
        extra_links.append(
            ParentStudentRelationship(
                tenant_id=tenant_id,
                parent_user_id=parent.id,
                student_user_id=other.id,
                relationship_type=ParentRelationshipType.FATHER,
                status=ParentRelationshipStatus.ACTIVE,
                verified_at=utcnow(),
                verified_by=ctx.admin.id,
                metadata={"sibling_link": True},
            )
        )
    if extra_links:
        try:
            await chunked_insert(ParentStudentRelationship, extra_links)
        except Exception:
            pass

    guardians: list[StudentGuardianRelationship] = []
    for i, parent in enumerate(bulk_parents[start:]):
        student = students[i % len(students)] if students else None
        if student is None:
            continue
        guardians.append(
            StudentGuardianRelationship(
                tenant_id=tenant_id,
                user_id=student.id,
                guardian_name=parent.full_name,
                relationship="Father" if i % 2 == 0 else "Mother",
                phone=fake_phone(20000 + i),
                email=parent.email,
                portal_access_allowed=True,
            )
        )
    await chunked_insert(StudentGuardianRelationship, guardians)
