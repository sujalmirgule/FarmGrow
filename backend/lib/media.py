"""Server-only Cloudinary helpers and entity media projections."""
import os
import time
from collections.abc import Iterable

import cloudinary
import cloudinary.uploader
import cloudinary.utils
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.orm import MediaAsset
from models.schemas import MediaOut

ALLOWED_FORMATS = {"jpg", "jpeg", "png", "webp"}
MAX_BYTES = 5 * 1024 * 1024


def _config() -> tuple[str, str, str]:
    cloud_name = os.environ.get("CLOUDINARY_CLOUD_NAME", "")
    api_key = os.environ.get("CLOUDINARY_API_KEY", "")
    api_secret = os.environ.get("CLOUDINARY_API_SECRET", "")
    if not all((cloud_name, api_key, api_secret)):
        raise HTTPException(503, "Image uploads are not configured")
    cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret, secure=True)
    return cloud_name, api_key, api_secret


def upload_signature(owner_id: str, entity_type: str, entity_id: str) -> dict[str, str | int | list[str]]:
    cloud_name, api_key, secret = _config()
    timestamp = int(time.time())
    folder = f"farmgrow/{owner_id}/{entity_type}/{entity_id}"
    params: dict[str, str | int] = {
        "timestamp": timestamp,
        "folder": folder,
        "allowed_formats": ",".join(sorted(ALLOWED_FORMATS)),
    }
    signature = cloudinary.utils.api_sign_request(params, secret)
    return {"signature": signature, "timestamp": timestamp, "folder": folder, "cloud_name": cloud_name, "api_key": api_key,
            "allowed_formats": sorted(ALLOWED_FORMATS), "max_bytes": MAX_BYTES}


def verify_provider_response(public_id: str, version: int, signature: str) -> None:
    _, _, secret = _config()
    expected = cloudinary.utils.api_sign_request({"public_id": public_id, "version": version}, secret)
    if signature != expected:
        raise HTTPException(422, "Image upload could not be verified")


def delete_provider_asset(public_id: str) -> None:
    _config()
    result = cloudinary.uploader.destroy(public_id, resource_type="image", invalidate=True)
    if result.get("result") not in ("ok", "not found"):
        raise HTTPException(502, "Image provider could not delete this image")


async def media_for(s: AsyncSession, entity_type: str, entity_id: str) -> list[MediaOut]:
    rows = (await s.execute(select(MediaAsset).where(MediaAsset.entity_type == entity_type, MediaAsset.entity_id == entity_id)
                            .order_by(MediaAsset.created_at))).scalars().all()
    return [MediaOut.model_validate(row) for row in rows]


async def media_map(s: AsyncSession, entity_type: str, entity_ids: Iterable[str]) -> dict[str, list[MediaOut]]:
    ids = list(entity_ids)
    if not ids:
        return {}
    rows = (await s.execute(select(MediaAsset).where(MediaAsset.entity_type == entity_type, MediaAsset.entity_id.in_(ids))
                            .order_by(MediaAsset.created_at))).scalars().all()
    out: dict[str, list[MediaOut]] = {entity_id: [] for entity_id in ids}
    for row in rows:
        out.setdefault(row.entity_id, []).append(MediaOut.model_validate(row))
    return out