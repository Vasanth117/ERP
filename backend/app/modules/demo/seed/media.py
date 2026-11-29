"""Profile portraits from demo_avatars_500.zip and labelled DEMO documents."""

from __future__ import annotations

import logging
import zipfile

from beanie.odm.operators.find.comparison import Eq

from app.modules.demo.constants import DEMO_AVATAR_BOYS, DEMO_AVATAR_GIRLS, DEMO_AVATAR_POOL
from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.people_bulk import _FIRST_NAMES, _LAST_NAMES
from app.modules.demo.seed.util import (
    avatar_storage_key,
    demo_avatars_zip_path,
    initials_avatar_svg,
    legacy_avatar_storage_key,
)
from app.modules.lms import storage as lms_storage
from app.modules.parents.models import ParentProfile
from app.modules.students.models import StudentProfile

logger = logging.getLogger(__name__)

_FALLBACK_POOL = 160


def _upload_png_pack(ctx: DemoSeedContext) -> list[str]:
    zip_path = demo_avatars_zip_path()
    tenant_key = str(ctx.tenant.id)
    keys: list[str] = []

    if zip_path is None:
        logger.warning("demo_avatars_500.zip not found; falling back to SVG initials avatars")
        for slot in range(_FALLBACK_POOL):
            fname = _FIRST_NAMES[slot % len(_FIRST_NAMES)]
            lname = _LAST_NAMES[(slot // len(_FIRST_NAMES)) % len(_LAST_NAMES)]
            initials = f"{fname[0]}{lname[0]}"
            key = legacy_avatar_storage_key(tenant_key, slot, _FALLBACK_POOL)
            lms_storage.write_bytes(key, initials_avatar_svg(slot, initials))
            keys.append(key)
        return keys

    with zipfile.ZipFile(zip_path, "r") as archive:
        for gender, count in (("boys", DEMO_AVATAR_BOYS), ("girls", DEMO_AVATAR_GIRLS)):
            stem = "boy" if gender == "boys" else "girl"
            for slot in range(1, count + 1):
                member = f"demo_avatars/{gender}/{stem}_{slot:03d}.png"
                try:
                    data = archive.read(member)
                except KeyError:
                    logger.warning("Missing avatar in zip: %s", member)
                    continue
                index = slot - 1 if gender == "boys" else slot - 1
                key = avatar_storage_key(tenant_key, index, gender=gender)
                lms_storage.write_bytes(key, data)
                keys.append(key)

    if len(keys) < DEMO_AVATAR_POOL:
        logger.warning("Uploaded %s/%s avatars from zip", len(keys), DEMO_AVATAR_POOL)
    return keys


async def _backfill_profile_photos(ctx: DemoSeedContext) -> None:
    """Point existing student/parent profiles at the PNG avatar pool (idempotent)."""
    from pymongo import UpdateOne

    tenant_id = ctx.tenant.id
    tenant_key = str(tenant_id)

    students = await StudentProfile.find(Eq(StudentProfile.tenant_id, tenant_id)).sort("+student_id").to_list()
    student_coll = StudentProfile.get_motor_collection()
    student_ops: list[UpdateOne] = []
    for i, profile in enumerate(students):
        ref = avatar_storage_key(tenant_key, i, role="student")
        if profile.profile_photo_ref != ref:
            student_ops.append(UpdateOne({"_id": profile.id}, {"$set": {"profile_photo_ref": ref}}))
        if len(student_ops) >= 400:
            await student_coll.bulk_write(student_ops, ordered=False)
            student_ops = []
    if student_ops:
        await student_coll.bulk_write(student_ops, ordered=False)

    try:
        parents = await ParentProfile.find(Eq(ParentProfile.tenant_id, tenant_id)).sort("+parent_id").to_list()
    except Exception:
        parents = []
    if parents:
        parent_coll = ParentProfile.get_motor_collection()
        parent_ops: list[UpdateOne] = []
        for i, profile in enumerate(parents):
            ref = avatar_storage_key(tenant_key, i, role="parent")
            if profile.profile_photo_ref != ref:
                parent_ops.append(UpdateOne({"_id": profile.id}, {"$set": {"profile_photo_ref": ref}}))
            if len(parent_ops) >= 400:
                await parent_coll.bulk_write(parent_ops, ordered=False)
                parent_ops = []
        if parent_ops:
            await parent_coll.bulk_write(parent_ops, ordered=False)


async def _assign_demo_college_admin_portrait(ctx: DemoSeedContext) -> None:
    """Dr. Anitha Menon — fixed demo portrait from the girls pool."""
    admin = ctx.admin
    if admin is None:
        return
    tenant_key = str(ctx.tenant.id)
    ref = avatar_storage_key(tenant_key, 41, gender="girls")
    if admin.profile_photo_ref != ref:
        admin.profile_photo_ref = ref
        await admin.save()


async def upload_demo_avatars(ctx: DemoSeedContext) -> None:
    ctx.avatar_keys = _upload_png_pack(ctx)

    tenant_key = str(ctx.tenant.id)
    doc_key = f"{tenant_key}/documents/DEMO_student_handbook.txt"
    lms_storage.write_bytes(
        doc_key,
        (
            "DEMO DOCUMENT — Grand Horizon Institute of Technology\n"
            "This file is a fictional placeholder for ERP demonstrations.\n"
            "It is not a government ID, bank statement, or statutory certificate.\n"
        ).encode("utf-8"),
    )
    await _assign_demo_college_admin_portrait(ctx)


async def backfill_demo_profile_photos(ctx: DemoSeedContext) -> None:
    await _backfill_profile_photos(ctx)


async def seed_media(ctx: DemoSeedContext) -> None:
    """Upload avatar pack and align all profile photo refs (full pass)."""
    await upload_demo_avatars(ctx)
    await backfill_demo_profile_photos(ctx)