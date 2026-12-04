"""PostgreSQL NOTIFY + SSE: number of seats and published status."""
import asyncio
import json
import logging
from dataclasses import dataclass, field

import psycopg
from sqlalchemy import event as sa_event, func, inspect, select, make_url
from sqlalchemy.orm import Session

from app.db import DATABASE_URL
from app.models import FREE_SEATS, Event

CHANNEL = "seats"
logger = logging.getLogger("app.live")
LISTEN_DSN = make_url(DATABASE_URL).set(drivername="postgresql").render_as_string(hide_password=False)


def notify_seats(session: Session, event_id: int) -> None:
    """Inside the caller's transaction; NOTIFY becomes visible on COMMIT."""
    row = session.execute(select(Event.status, FREE_SEATS).where(Event.id == event_id)).first()
    if row is None:
        return
    status, free = row
    payload = json.dumps({"event_id": event_id, "free_seats": max(0, free) if status == "published" else 0,
                          "status": status})
    session.execute(select(func.pg_notify(CHANNEL, payload)))


def seats_snapshot(session: Session) -> list[dict]:
    rows = session.execute(select(Event.id, FREE_SEATS, Event.status).where(
        Event.status == "published", Event.starts_at > func.now())).all()
    return [{"event_id": event_id, "free_seats": max(0, free), "status": status}
            for event_id, free, status in rows]


@sa_event.listens_for(Session, "before_flush")
def detect_event_changes(session: Session, flush_context, instances) -> None:
    """Capture changes made via FastAPI *or* SQLAdmin within the same transaction."""
    affected = session.info.setdefault("notify_events", set())
    for obj in session.dirty:
        if isinstance(obj, Event):
            state = inspect(obj)
            if state.attrs.capacity.history.has_changes() or state.attrs.status.history.has_changes():
                affected.add(obj.id)


@sa_event.listens_for(Session, "after_flush_postexec")
def notify_changed_events(session: Session, flush_context) -> None:
    for event_id in session.info.pop("notify_events", set()):
        notify_seats(session, event_id)


@dataclass(eq=False)
class Subscription:
    queue: asyncio.Queue[str] = field(default_factory=lambda: asyncio.Queue(maxsize=100))
    dropped: bool = False


class SeatsHub:
    def __init__(self) -> None:
        self._subscriptions: set[Subscription] = set()

    def subscribe(self) -> Subscription:
        subscription = Subscription()
        self._subscriptions.add(subscription)
        return subscription

    def unsubscribe(self, subscription: Subscription) -> None:
        self._subscriptions.discard(subscription)

    def publish(self, payload: str) -> None:
        for subscription in list(self._subscriptions):
            try:
                subscription.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscription.dropped = True
                self._subscriptions.discard(subscription)

    async def listen(self) -> None:
        while True:
            try:
                async with await psycopg.AsyncConnection.connect(LISTEN_DSN, autocommit=True) as conn:
                    await conn.execute(f"LISTEN {CHANNEL}")
                    logger.info("live: слушаю канал %s", CHANNEL)
                    async for notification in conn.notifies():
                        self.publish(notification.payload)
            except (psycopg.OperationalError, OSError) as exc:
                logger.warning("live: соединение потеряно (%s), повтор через 2 секунды", exc)
                await asyncio.sleep(2)


hub = SeatsHub()


class ViewersHub:
    """Per-process live viewers. Counts are not shared across worker processes."""
    def __init__(self) -> None:
        self._channels: dict[int, set[Subscription]] = {}

    def subscribe(self, event_id: int) -> Subscription:
        subscription = Subscription()
        self._channels.setdefault(event_id, set()).add(subscription)
        self._broadcast(event_id)
        return subscription

    def unsubscribe(self, event_id: int, subscription: Subscription) -> None:
        subscribers = self._channels.get(event_id)
        if subscribers is None:
            return
        subscribers.discard(subscription)
        if not subscribers:
            del self._channels[event_id]
        else:
            self._broadcast(event_id)

    def _broadcast(self, event_id: int) -> None:
        subscribers = self._channels.get(event_id, set())
        payload = json.dumps({"event_id": event_id, "viewers": len(subscribers)})
        for subscriber in list(subscribers):
            try:
                subscriber.queue.put_nowait(payload)
            except asyncio.QueueFull:
                subscriber.dropped = True
                subscribers.discard(subscriber)
        if not subscribers:
            self._channels.pop(event_id, None)


viewers_hub = ViewersHub()
