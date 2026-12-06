"""In-app notifications (+ optional email). Rows are added to the caller's session and
committed with the business change; emails are flushed afterwards by flush_email_queue()."""

import logging
from html import escape

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from emailer import EMAIL_FROM_NAME, send_email
from lib.db import SessionLocal
from models.orm import AuditLog, Notification, User

logger = logging.getLogger(__name__)

# Email copy per notification type (server-side templates only; nothing comes from the request).
EMAIL_TEMPLATES: dict[str, dict[str, tuple[str, str]]] = {
    "harvest_reminder": {
        "en": ("Your expected harvest is approaching", "Your declared {crop} harvest is expected from {date} ({days} days). Update the declaration or create a listing in FarmGrow."),
        "mr": ("तुमची अपेक्षित काढणी जवळ आली आहे", "तुमची नोंदवलेली {crop} काढणी {date} पासून अपेक्षित आहे ({days} दिवस). FarmGrow मध्ये नोंद अपडेट करा किंवा विक्रीसाठी यादी तयार करा."),
    },
    "offer_received": {
        "en": ("New offer on FarmGrow", "{name} sent you an offer for {crop}: {qty} kg at ₹{price}/quintal. Open FarmGrow to respond."),
        "mr": ("FarmGrow वर नवीन ऑफर", "{name} यांनी {crop} साठी ऑफर पाठवली आहे: {qty} किलो, ₹{price}/क्विंटल. उत्तर देण्यासाठी FarmGrow उघडा."),
    },
    "offer_accepted": {
        "en": ("Offer accepted — deal recorded", "Your offer for {crop} ({qty} kg at ₹{price}/quintal) was accepted. FarmGrow records the agreement; payment and delivery are arranged between the parties."),
        "mr": ("ऑफर स्वीकारली — व्यवहार नोंदवला", "{crop} साठीची तुमची ऑफर ({qty} किलो, ₹{price}/क्विंटल) स्वीकारली गेली. FarmGrow फक्त कराराची नोंद ठेवते; पैसे व वितरण दोन्ही पक्षांमध्ये ठरते."),
    },
    "booking_decided": {
        "en": ("Storage booking {status}", "Your booking at {facility} for {qty} kg ({start} to {end}) was {status}."),
        "mr": ("साठवणूक बुकिंग {status}", "{facility} येथे {qty} किलोसाठी ({start} ते {end}) तुमचे बुकिंग {status}."),
    },
    "trader_verified": {
        "en": ("Your trader account is verified", "You can now post buyer requirements and send offers on FarmGrow."),
        "mr": ("तुमचे व्यापारी खाते पडताळले गेले", "आता तुम्ही FarmGrow वर खरेदी मागणी नोंदवू शकता आणि ऑफर पाठवू शकता."),
    },
    "pool_confirmed": {
        "en": ("Collective supply confirmed", "The buyer confirmed the collective order for {crop}. Your committed {qty} kg at ₹{price}/quintal is now a recorded deal."),
        "mr": ("सामूहिक पुरवठा निश्चित", "खरेदीदाराने {crop} साठी सामूहिक ऑर्डर निश्चित केली. तुमचे वचनबद्ध {qty} किलो (₹{price}/क्विंटल) आता नोंदवलेला व्यवहार आहे."),
    },
}


async def notify(
    s: AsyncSession, user_id: str, type_: str, params: dict | None = None,
    link: str | None = None, dedupe_key: str | None = None, email: bool = False,
) -> Notification | None:
    if dedupe_key and (await s.execute(select(Notification.id).where(Notification.dedupe_key == dedupe_key))).first():
        return None
    n = Notification(
        user_id=user_id, type=type_, params=params or {}, link_path=link, dedupe_key=dedupe_key,
        email_status="queued" if email and type_ in EMAIL_TEMPLATES else "not_applicable",
    )
    s.add(n)
    return n


def audit(s: AsyncSession, actor_id: str | None, action: str, entity_type: str, entity_id: str, **details) -> None:
    s.add(AuditLog(actor_id=actor_id, action=action, entity_type=entity_type, entity_id=entity_id,
                   details={k: (str(v) if not isinstance(v, (int, float, str, bool, type(None))) else v)
                            for k, v in details.items()}))


def _render(type_: str, lang: str, params: dict) -> tuple[str, str]:
    subject, body = EMAIL_TEMPLATES[type_].get(lang) or EMAIL_TEMPLATES[type_]["en"]
    safe = {k: escape(str(v)) for k, v in params.items()}
    try:
        subject, body = subject.format(**safe), body.format(**safe)
    except KeyError:
        pass
    html = (
        '<table role="presentation" width="100%" style="background:#F8FAF6"><tr><td style="padding:24px;font-family:Arial,sans-serif;color:#1C2D1F">'
        f'<p style="font-size:18px;font-weight:bold;color:#1E6B38;margin:0 0 12px">{escape(EMAIL_FROM_NAME)}</p>'
        f'<p style="font-size:15px;line-height:1.5">{body}</p>'
        f'<p style="font-size:12px;color:#4B5B4E;margin-top:24px">Sent by {escape(EMAIL_FROM_NAME)}. '
        'FarmGrow coordinates connections and does not guarantee payments or deliveries. '
        'We never ask for your password or bank details by email.</p></td></tr></table>'
    )
    return subject, html


async def flush_email_queue(limit: int = 8) -> None:
    """Send queued notification emails (own session; never raises)."""
    try:
        async with SessionLocal() as s:
            rows = (await s.execute(
                select(Notification, User).join(User, User.id == Notification.user_id)
                .where(Notification.email_status == "queued").order_by(Notification.created_at).limit(limit)
            )).all()
            for n, u in rows:
                if not u.email:
                    n.email_status = "skipped"
                    continue
                subject, html = _render(n.type, u.language, n.params)
                try:
                    await send_email(to=[u.email], subject=subject, html=html, idempotency_key=f"notif-{n.id}")
                    n.email_status = "sent"
                except Exception as exc:  # billing/rate limits: keep the in-app notification, mark email failed
                    logger.warning("email for notification %s failed: %s", n.id, exc)
                    n.email_status = "failed"
            await s.commit()
    except Exception:
        logger.exception("flush_email_queue failed")
