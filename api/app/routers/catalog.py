from fastapi import APIRouter, HTTPException, status

from app import storage
from app.schemas import Club, ClubCreate, ErrorResponse, Room

router = APIRouter(prefix="/api", tags=["Справочники"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Клуб не найден"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Нарушено правило работы с клубами"}}
INVALID = {422: {"model": ErrorResponse, "description": "Название должно содержать от 2 до 100 символов"}}


def name_is_taken(name: str, excluding_id: int | None = None) -> bool:
    """Уникальность названия без учёта регистра (и с учётом Unicode)."""
    return any(
        club_id != excluding_id and club["name"].casefold() == name.casefold()
        for club_id, club in storage.CLUBS.items()
    )


@router.get("/clubs", response_model=list[Club], summary="Список клубов", description="Возвращает все зарегистрированные клубы.")
def list_clubs():
    return list(storage.CLUBS.values())


@router.get(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**NOT_FOUND, **INVALID},
    summary="Получить клуб",
    description="Возвращает клуб по числовому идентификатору.",
)
def get_club(club_id: int):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    return club


@router.post(
    "/clubs",
    response_model=Club,
    status_code=status.HTTP_201_CREATED,
    responses={**CONFLICT, **INVALID},
    summary="Создать клуб",
    description="Создаёт клуб с уникальным названием длиной от 2 до 100 символов. Пробелы по краям удаляются, регистр при сравнении не учитывается.",
)
def create_club(payload: ClubCreate):
    if name_is_taken(payload.name):
        raise HTTPException(status.HTTP_409_CONFLICT, "Клуб с таким названием уже существует")
    club = {"id": storage.next_club_id(), "name": payload.name}
    storage.CLUBS[club["id"]] = club
    return club


@router.patch(
    "/clubs/{club_id}",
    response_model=Club,
    responses={**NOT_FOUND, **CONFLICT, **INVALID},
    summary="Переименовать клуб",
    description="Меняет название существующего клуба. Повторное использование собственного названия разрешено; название другого клуба — нет.",
)
def rename_club(club_id: int, payload: ClubCreate):
    club = storage.CLUBS.get(club_id)
    if club is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    if name_is_taken(payload.name, excluding_id=club_id):
        raise HTTPException(status.HTTP_409_CONFLICT, "Клуб с таким названием уже существует")
    club["name"] = payload.name
    return club


@router.delete(
    "/clubs/{club_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**NOT_FOUND, **CONFLICT, **INVALID},
    summary="Удалить клуб",
    description="Удаляет клуб только если за ним не закреплено ни одного мероприятия. При конфликте возвращает количество мероприятий.",
)
def delete_club(club_id: int):
    if club_id not in storage.CLUBS:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Клуб не найден")
    event_count = sum(event["club_id"] == club_id for event in storage.EVENTS.values())
    if event_count:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Нельзя удалить клуб: у него {event_count} мероприятий")
    del storage.CLUBS[club_id]


@router.get("/rooms", response_model=list[Room], summary="Список аудиторий", description="Возвращает все доступные аудитории.")
def list_rooms():
    return list(storage.ROOMS.values())
