"""FarmGrow AI Assistant: streaming chat, history persisted per user. The model is instructed never to
invent prices, expiry dates or guarantees — those come only from the verified data shown in the app."""

import json
import logging
import os

from emergentintegrations.llm.chat import LlmChat, StreamDone, TextDelta, UserMessage
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from lib.authz import current_member
from lib.db import SessionLocal, get_session
from models.orm import AssistantMessage, User
from models.schemas import AssistantIn, AssistantMessageOut

router = APIRouter()
log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the FarmGrow Assistant for farmers, traders and cold-storage managers in Maharashtra, India.
Help with general agricultural practice (harvest handling, grading, sorting, curing, packing, cold-chain basics)
and with how to use the FarmGrow platform (harvest plans, listings, buyer requirements, collective supply,
offers and counter-offers, cold-storage booking requests that a manager must approve, the Sell vs Store calculator).
Strict rules:
- Never state or predict a specific market price, future price, guaranteed sale price or profit. Tell the user to
  check the source-labelled prices on the FarmGrow Market Prices page or their local APMC.
- Never state a specific shelf life, expiry date or maturity date as fact. Say it varies with variety, condition and
  storage, and point to the verified storage reference shown in the app (if any) or a local agriculture officer / KVK.
- Never give guaranteed outcomes. Be practical, short, and use bullet points.
- Reply in the user's language: Marathi (Devanagari) if they write Marathi, otherwise English.
- Politely decline topics unrelated to agriculture or the platform."""
HISTORY_LIMIT = 20


@router.get("/assistant/messages", response_model=list[AssistantMessageOut])
async def history(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    rows = (await s.execute(select(AssistantMessage).where(AssistantMessage.user_id == m.id)
                            .order_by(AssistantMessage.created_at.desc()).limit(50))).scalars().all()
    return list(reversed(rows))


@router.delete("/assistant/messages", status_code=204)
async def clear(m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    await s.execute(delete(AssistantMessage).where(AssistantMessage.user_id == m.id))
    await s.commit()


@router.post("/assistant/chat")
async def chat(body: AssistantIn, m: User = Depends(current_member), s: AsyncSession = Depends(get_session)):
    prev = (await s.execute(select(AssistantMessage).where(AssistantMessage.user_id == m.id)
                            .order_by(AssistantMessage.created_at.desc()).limit(HISTORY_LIMIT))).scalars().all()
    history = [{"role": x.role, "content": x.content} for x in reversed(prev)]
    s.add(AssistantMessage(user_id=m.id, role="user", content=body.message))
    await s.commit()
    uid, role = m.id, m.role
    llm = LlmChat(api_key=os.environ["EMERGENT_LLM_KEY"], session_id=f"fg-{uid}",
                  system_message=SYSTEM_PROMPT + f"\nThe current user is a {role}.",
                  initial_messages=[{"role": "system", "content": SYSTEM_PROMPT + f"\nThe current user is a {role}."}, *history],
                  ).with_model("openai", "gpt-5.4")

    async def events():
        reply: list[str] = []
        try:
            async for ev in llm.stream_message(UserMessage(text=body.message)):
                if isinstance(ev, TextDelta):
                    reply.append(ev.content)
                    yield f"data: {json.dumps({'delta': ev.content})}\n\n"
                elif isinstance(ev, StreamDone):
                    break
            async with SessionLocal() as s2:
                s2.add(AssistantMessage(user_id=uid, role="assistant", content="".join(reply)))
                await s2.commit()
            yield f"data: {json.dumps({'done': True})}\n\n"
        except Exception as e:  # surface to UI rather than ending silently
            log.exception("assistant failed")
            yield f"data: {json.dumps({'error': 'The assistant is unavailable right now. Please try again.' if '402' not in str(e) else 'AI budget exhausted.'})}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
