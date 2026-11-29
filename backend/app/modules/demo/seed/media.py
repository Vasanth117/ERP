"""Synthetic profile portraits and labelled DEMO documents."""

from __future__ import annotations

from app.modules.demo.seed.context import DemoSeedContext
from app.modules.demo.seed.people_bulk import _FIRST_NAMES, _LAST_NAMES
from app.modules.demo.seed.util import avatar_storage_key, initials_avatar_svg
from app.modules.lms import storage as lms_storage

AVATAR_POOL = 160


async def seed_media(ctx: DemoSeedContext) -> None:
    tenant_key = str(ctx.tenant.id)
    keys: list[str] = []
    for slot in range(AVATAR_POOL):
        fname = _FIRST_NAMES[slot % len(_FIRST_NAMES)]
        lname = _LAST_NAMES[(slot // len(_FIRST_NAMES)) % len(_LAST_NAMES)]
        initials = f"{fname[0]}{lname[0]}"
        key = avatar_storage_key(tenant_key, slot, AVATAR_POOL)
        lms_storage.write_bytes(key, initials_avatar_svg(slot, initials))
        keys.append(key)

    doc_key = f"{tenant_key}/documents/DEMO_student_handbook.txt"
    lms_storage.write_bytes(
        doc_key,
        (
            "DEMO DOCUMENT — Grand Horizon Institute of Technology\n"
            "This file is a fictional placeholder for ERP demonstrations.\n"
            "It is not a government ID, bank statement, or statutory certificate.\n"
        ).encode("utf-8"),
    )
    ctx.avatar_keys = keys
