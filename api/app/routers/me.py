from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Event, Registration, Room
from app.schemas import MyRegistrationRead

router = APIRouter(prefix="/api/me", tags=["Мои записи"])


@router.get("/registrations", response_model=list[MyRegistrationRead],
            responses={401: {"description": "Нужно войти в систему"}},
            summary="Мои активные записи")
def list_my_registrations(user: CurrentUser, session: SessionDep):
    rows = session.execute(
        select(Event.id, Event.title, Event.starts_at, Room.name)
        .join(Registration, Registration.event_id == Event.id)
        .join(Room, Room.id == Event.room_id)
        .where(Registration.user_id == user.id, Registration.status == "active")
        .order_by(Event.starts_at, Event.id)
    ).all()
    return [dict(event_id=id, title=title, starts_at=starts_at, room=room)
            for id, title, starts_at, room in rows]
