"""Shared helpers for deterministic demo seeding."""

from __future__ import annotations

import logging
from pathlib import Path

from pymongo.errors import BulkWriteError, OperationFailure

from app.modules.demo.constants import DEMO_AVATAR_BOYS, DEMO_AVATAR_GIRLS

logger = logging.getLogger(__name__)

_CHUNK = 400

_PALETTE = (
    "#1E3A8A",
    "#0F766E",
    "#9A3412",
    "#6D28D9",
    "#BE185D",
    "#0369A1",
    "#15803D",
    "#B45309",
    "#334155",
    "#7C3AED",
    "#0E7490",
    "#C2410C",
)


def is_collection_cap_error(exc: BaseException) -> bool:
    if isinstance(exc, OperationFailure):
        message = str(exc)
        return exc.code == 8000 or "cannot create a new collection" in message
    return False


async def chunked_insert(model, docs: list) -> None:
    if not docs:
        return
    name = getattr(getattr(model, "Settings", None), "name", getattr(model, "__name__", "collection"))
    try:
        for offset in range(0, len(docs), _CHUNK):
            batch = docs[offset : offset + _CHUNK]
            if batch:
                try:
                    await model.insert_many(batch, ordered=False)
                except BulkWriteError as exc:
                    errors = (exc.details or {}).get("writeErrors") or []
                    if errors and all(err.get("code") == 11000 for err in errors):
                        logger.info("Demo seed ignored duplicate keys in %s", name)
                        continue
                    if is_collection_cap_error(exc) or any(
                        "cannot create a new collection" in str(err.get("errmsg", "")) for err in errors
                    ):
                        logger.warning("Demo seed skipped %s (%s docs): MongoDB collection cap", name, len(docs))
                        return
                    raise
    except OperationFailure as exc:
        if is_collection_cap_error(exc):
            logger.warning("Demo seed skipped %s (%s docs): MongoDB collection cap", name, len(docs))
            return
        raise


async def safe_insert(document) -> bool:
    try:
        await document.insert()
        return True
    except OperationFailure as exc:
        if is_collection_cap_error(exc):
            name = getattr(getattr(type(document), "Settings", None), "name", type(document).__name__)
            logger.warning("Demo seed skipped insert into %s: MongoDB collection cap", name)
            return False
        raise


def demo_avatars_zip_path() -> Path | None:
    """Locate demo_avatars_500.zip at the repository root."""
    repo_root = Path(__file__).resolve().parents[5]
    candidate = repo_root / "demo_avatars_500.zip"
    return candidate if candidate.is_file() else None


def avatar_gender_for_index(index: int, *, role: str = "student") -> str:
    if role == "parent":
        return "girls" if index % 3 == 1 else "boys"
    if role == "faculty":
        return "boys" if index % 5 else "girls"
    return "girls" if index % 2 else "boys"


def avatar_storage_key(
    tenant_id: str,
    index: int,
    *,
    gender: str | None = None,
    role: str = "student",
) -> str:
    pool = DEMO_AVATAR_BOYS if (gender or avatar_gender_for_index(index, role=role)) == "boys" else DEMO_AVATAR_GIRLS
    g = gender or avatar_gender_for_index(index, role=role)
    slot = (index % pool) + 1
    return f"{tenant_id}/avatars/demo_{g}_{slot:03d}.png"


def legacy_avatar_storage_key(tenant_id: str, slot: int, pool_size: int = 160) -> str:
    return f"{tenant_id}/avatars/demo_{slot % pool_size:03d}.svg"


def initials_avatar_svg(seed: int, initials: str) -> bytes:
    color = _PALETTE[seed % len(_PALETTE)]
    label = (initials or "GH")[:2].upper()
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256">'
        f'<rect width="256" height="256" rx="28" fill="{color}"/>'
        f'<text x="128" y="158" text-anchor="middle" fill="#F8FAFC" '
        f'font-family="Segoe UI, Arial, sans-serif" font-size="96" font-weight="700">{label}</text>'
        f"</svg>"
    ).encode("utf-8")


def fake_phone(index: int) -> str:
    return f"+91-9{(index * 17 + 4123) % 100000000:08d}"


def fake_isbn13(index: int) -> str:
    body = f"97893{index:08d}"[:12]
    total = 0
    for i, ch in enumerate(body):
        total += int(ch) * (1 if i % 2 == 0 else 3)
    check = (10 - (total % 10)) % 10
    return f"{body}{check}"