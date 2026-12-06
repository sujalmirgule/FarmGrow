from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import ENV, ROLES, current_member, require_role
from lib.db import get_session
from lib.helpers import not_found, now_utc
from lib.notify import audit, flush_email_queue, notify
from models.orm import (
    BuyerRequirement, CropReference, Deal, HarvestListing, Notification, StorageFacility, TraderProfile, User,
)
from models.schemas import (
    AdminOverviewOut, AdminUserOut, DecisionIn, FacilityOut, NotificationListOut, NotificationOut, OkOut, RoleIn,
    UserStatusIn,
)
from routers.storage import facility_out

router = APIRouter()
admin = require_role("admin")


# ---------------------------------------------------------------- notifications (own)
@router.get("/notifications", response_model=NotificationListOut)
async def list_notifications(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(Notification).where(Notification.user_id == m.id)
                            .order_by(Notification.created_at.desc()).limit(100))).scalars()
    unread = (await s.execute(select(func.count()).select_from(Notification).where(
        Notification.user_id == m.id, Notification.read_at.is_(None)))).scalar_one()
    return NotificationListOut(items=[NotificationOut.model_validate(n) for n in rows], unread=unread)


@router.post("/notifications/{nid}/read", response_model=OkOut)
async def read_notification(nid: str, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    n = (await s.execute(select(Notification).where(Notification.id == nid, Notification.user_id == m.id))).scalar_one_or_none()
    if not n:
        raise not_found()
    n.read_at = n.read_at or now_utc()
    await s.commit()
    return OkOut()


@router.post("/notifications/read-all", response_model=OkOut)
async def read_all(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    for n in (await s.execute(select(Notification).where(Notification.user_id == m.id, Notification.read_at.is_(None)))).scalars():
        n.read_at = now_utc()
    await s.commit()
    return OkOut()


# ---------------------------------------------------------------- admin
def _in_env():
    return (User.env == ENV) | (User.env.is_(None))


@router.get("/admin/overview", response_model=AdminOverviewOut)
async def overview(_: User = Depends(admin), s: AsyncSession = Depends(get_session)):
    by_role = {r or "not_onboarded": n for r, n in (await s.execute(
        select(User.role, func.count()).where(_in_env()).group_by(User.role))).all()}
    cnt = lambda stmt: s.execute(stmt)  # noqa: E731
    return AdminOverviewOut(
        users_by_role=by_role,
        pending_traders=(await cnt(select(func.count()).select_from(TraderProfile).where(TraderProfile.verification_status == "pending"))).scalar_one(),
        pending_facilities=(await cnt(select(func.count()).select_from(StorageFacility).where(StorageFacility.status == "pending"))).scalar_one(),
        open_requirements=(await cnt(select(func.count()).select_from(BuyerRequirement).where(BuyerRequirement.status == "open"))).scalar_one(),
        active_listings=(await cnt(select(func.count()).select_from(HarvestListing).where(HarvestListing.status == "active"))).scalar_one(),
        deals=(await cnt(select(func.count()).select_from(Deal))).scalar_one(),
        draft_references=(await cnt(select(func.count()).select_from(CropReference).where(CropReference.status == "draft"))).scalar_one(),
    )


@router.get("/admin/users", response_model=list[AdminUserOut])
async def list_users(role: str | None = None, verification: str | None = None, _: User = Depends(admin),
                     s: AsyncSession = Depends(get_session)):
    q = select(User, TraderProfile).outerjoin(TraderProfile, TraderProfile.user_id == User.id).where(_in_env())
    if role:
        q = q.where(User.role == role)
    if verification:
        q = q.where(TraderProfile.verification_status == verification)
    out = []
    for u, tp in (await s.execute(q.order_by(User.created_at.desc()).limit(500))).all():
        o = AdminUserOut.model_validate(u)
        if tp:
            o.trader_verification, o.business_name, o.gstin, o.apmc_license_no = tp.verification_status, tp.business_name, tp.gstin, tp.apmc_license_no
            o.trader_gstin_format_valid, o.trader_verification_provider, o.trader_verification_checked_at = tp.gstin_format_valid, tp.verification_provider, tp.verification_checked_at
        out.append(o)
    return out


@router.patch("/admin/users/{uid}/role", response_model=AdminUserOut)
async def set_role(uid: str, body: RoleIn, a: User = Depends(admin), s: AsyncSession = Depends(get_session)):
    if body.role not in ROLES:
        raise HTTPException(403, "Not allowed")
    u = (await s.execute(select(User).where(User.id == uid, _in_env()))).scalar_one_or_none()
    if not u:
        raise not_found()
    if u.role == "admin" and body.role != "admin":
        admins = (await s.execute(select(func.count()).select_from(User).where(User.role == "admin", _in_env()))).scalar_one()
        if admins <= 1:
            raise HTTPException(409, "Keep at least one admin")
    if body.role == "trader" and not await s.get(TraderProfile, u.id):
        raise HTTPException(409, "User has no trader profile; they must onboard as a trader")
    u.role = body.role
    u.onboarded_at = u.onboarded_at or now_utc()
    audit(s, a.id, "user.role", "user", u.id, role=body.role)
    await s.commit()
    return AdminUserOut.model_validate(u)


@router.patch("/admin/users/{uid}/status", response_model=AdminUserOut)
async def set_status(uid: str, body: UserStatusIn, a: User = Depends(admin), s: AsyncSession = Depends(get_session)):
    u = (await s.execute(select(User).where(User.id == uid, _in_env()))).scalar_one_or_none()
    if not u:
        raise not_found()
    if u.id == a.id:
        raise HTTPException(409, "You cannot change your own status")
    u.status = body.status
    audit(s, a.id, "user.status", "user", u.id, status=body.status)
    await s.commit()
    return AdminUserOut.model_validate(u)


@router.post("/admin/traders/{uid}/{decision}", response_model=AdminUserOut)
async def decide_trader(uid: str, decision: str, body: DecisionIn, bg: BackgroundTasks, a: User = Depends(admin),
                        s: AsyncSession = Depends(get_session)):
    if decision not in ("verify", "reject"):
        raise not_found()
    tp = await s.get(TraderProfile, uid)
    u = await s.get(User, uid)
    if not tp or not u:
        raise not_found()
    tp.verification_status = "verified" if decision == "verify" else "rejected"
    tp.verification_note, tp.verified_by, tp.verified_at = body.note, a.id, now_utc()
    audit(s, a.id, f"trader.{decision}", "user", uid, note=body.note)
    await notify(s, uid, "trader_verified" if decision == "verify" else "trader_rejected", {"note": body.note or ""},
                 link="/app", email=decision == "verify")
    await s.commit()
    bg.add_task(flush_email_queue)
    o = AdminUserOut.model_validate(u)
    o.trader_verification, o.business_name = tp.verification_status, tp.business_name
    return o


@router.get("/admin/facilities", response_model=list[FacilityOut])
async def admin_facilities(status: str | None = None, _: User = Depends(admin), s: AsyncSession = Depends(get_session)):
    q = select(StorageFacility)
    if status:
        q = q.where(StorageFacility.status == status)
    rows = (await s.execute(q.order_by(StorageFacility.created_at.desc()))).scalars().all()
    out = []
    for f in rows:
        o = await facility_out(s, f)
        mgr = await s.get(User, f.manager_id)
        o.manager_name = mgr.full_name if mgr else None
        out.append(o)
    return out


@router.post("/admin/facilities/{fid}/{decision}", response_model=FacilityOut)
async def decide_facility(fid: str, decision: str, body: DecisionIn, a: User = Depends(admin),
                          s: AsyncSession = Depends(get_session)):
    status = {"approve": "approved", "reject": "rejected", "suspend": "suspended"}.get(decision)
    if not status:
        raise not_found()
    f = await s.get(StorageFacility, fid)
    if not f:
        raise not_found()
    f.status, f.review_note = status, body.note
    audit(s, a.id, f"facility.{decision}", "storage_facility", f.id, note=body.note)
    await notify(s, f.manager_id, "facility_reviewed", {"name": f.name, "status": status, "note": body.note or ""},
                 link="/app/storage/facilities")
    await s.commit()
    return await facility_out(s, f)
