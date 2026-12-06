"""Role-scoped Cloudinary signing, registration and deletion endpoints."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from lib.authz import current_member, require_role
from lib.db import get_session
from lib.media import ALLOWED_FORMATS, MAX_BYTES, delete_provider_asset, upload_signature, verify_provider_response
from models.orm import HarvestDeclaration, HarvestListing, MediaAsset, StorageFacility, User
from models.schemas import MediaOut

router = APIRouter()
EntityType = Literal["declaration", "listing", "facility"]


class UploadSignatureIn(BaseModel):
    entity_type: EntityType
    entity_id: str


class MediaRegisterIn(UploadSignatureIn):
    public_id: str = Field(min_length=1, max_length=400)
    secure_url: str = Field(min_length=12, max_length=1000)
    format: str = Field(min_length=2, max_length=12)
    bytes: int = Field(gt=0, le=MAX_BYTES)
    width: int | None = Field(default=None, gt=0)
    height: int | None = Field(default=None, gt=0)
    version: int = Field(gt=0)
    signature: str = Field(min_length=16, max_length=200)


async def _owned_entity(body: UploadSignatureIn, m: User, s: AsyncSession) -> None:
    if body.entity_type in ("declaration", "listing"):
        if m.role != "farmer":
            raise HTTPException(403, "Only farmers can manage harvest images")
        model = HarvestDeclaration if body.entity_type == "declaration" else HarvestListing
        item = (await s.execute(select(model).where(model.id == body.entity_id, model.farmer_id == m.id))).scalar_one_or_none()
    else:
        if m.role != "storage_manager":
            raise HTTPException(403, "Only storage managers can manage facility images")
        item = (await s.execute(select(StorageFacility).where(StorageFacility.id == body.entity_id, StorageFacility.manager_id == m.id))).scalar_one_or_none()
    if not item or bool(item.is_demo) != bool(m.is_demo):
        raise HTTPException(404, "Record not found")


@router.post("/media/upload-signature")
async def media_upload_signature(body: UploadSignatureIn, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    await _owned_entity(body, m, s)
    return upload_signature(m.id, body.entity_type, body.entity_id)


@router.post("/media", response_model=MediaOut)
async def register_media(body: MediaRegisterIn, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    await _owned_entity(body, m, s)
    if body.format.lower() not in ALLOWED_FORMATS:
        raise HTTPException(422, "Unsupported image format")
    expected_prefix = f"farmgrow/{m.id}/{body.entity_type}/{body.entity_id}/"
    if not body.public_id.startswith(expected_prefix):
        raise HTTPException(422, "Image upload path is invalid")
    if not body.secure_url.startswith("https://res.cloudinary.com/"):
        raise HTTPException(422, "Image URL is invalid")
    await run_in_threadpool(verify_provider_response, body.public_id, body.version, body.signature)
    existing = (await s.execute(select(MediaAsset).where(MediaAsset.public_id == body.public_id))).scalar_one_or_none()
    if existing:
        return MediaOut.model_validate(existing)
    asset = MediaAsset(owner_id=m.id, entity_type=body.entity_type, entity_id=body.entity_id, public_id=body.public_id,
                       secure_url=body.secure_url, format=body.format.lower(), bytes=body.bytes, width=body.width,
                       height=body.height, is_demo=m.is_demo)
    s.add(asset)
    await s.commit()
    return MediaOut.model_validate(asset)


@router.delete("/media/{asset_id}", response_model=dict)
async def delete_media(asset_id: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    asset = (await s.execute(select(MediaAsset).where(MediaAsset.id == asset_id, MediaAsset.owner_id == m.id))).scalar_one_or_none()
    if not asset:
        raise HTTPException(404, "Image not found")
    await run_in_threadpool(delete_provider_asset, asset.public_id)
    await s.delete(asset)
    await s.commit()
    return {"ok": True}