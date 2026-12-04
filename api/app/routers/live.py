"""SSE endpoints for seats and concurrent viewers."""
import asyncio
from collections.abc import AsyncIterable

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.sse import EventSourceResponse, ServerSentEvent
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from app.db import SessionLocal
from app.live import hub, seats_snapshot, viewers_hub
from app.models import Event

router = APIRouter(prefix="/api/live", tags=["Реальное время"])


def load_snapshot() -> list[dict]:
    with SessionLocal() as session:
        return seats_snapshot(session)


def event_exists(event_id: int) -> bool:
    with SessionLocal() as session:
        return session.scalar(select(Event.id).where(Event.id == event_id)) is not None


@router.get("/seats", response_class=EventSourceResponse, summary="Поток свободных мест")
async def seats_stream() -> AsyncIterable[ServerSentEvent]:
    subscription = hub.subscribe()
    try:
        yield ServerSentEvent(event="snapshot", data=await run_in_threadpool(load_snapshot), retry=3000)
        while not subscription.dropped:
            payload = await subscription.queue.get()
            yield ServerSentEvent(event="seats", raw_data=payload)
    finally:
        hub.unsubscribe(subscription)


@router.post("/events/{event_id}/viewers/heartbeat", status_code=204,
             summary="Подтвердить активную вкладку")
async def viewers_heartbeat(event_id: int, client_id: str) -> Response:
    viewers_hub.heartbeat(event_id, client_id)
    return Response(status_code=204)


@router.post("/events/{event_id}/viewers/leave", status_code=204,
             summary="Закрыть вкладку зрителя")
async def viewers_leave(event_id: int, client_id: str) -> Response:
    viewers_hub.unsubscribe(event_id, client_id)
    return Response(status_code=204)


@router.get("/events/{event_id}/viewers", response_class=EventSourceResponse,
            summary="Число зрителей мероприятия")
async def viewers_stream(event_id: int, client_id: str,
                         request: Request) -> AsyncIterable[ServerSentEvent]:
    if not await run_in_threadpool(event_exists, event_id):
        raise HTTPException(404, "Мероприятие не найдено")
    subscription = viewers_hub.subscribe(event_id, client_id)
    try:
        while not subscription.dropped:
            if await request.is_disconnected():
                break
            viewers_hub.prune(event_id)
            if subscription.dropped:
                break
            try:
                payload = await asyncio.wait_for(subscription.queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            yield ServerSentEvent(event="viewers", raw_data=payload, retry=3000)
    finally:
        viewers_hub.unsubscribe(event_id, client_id, subscription)
