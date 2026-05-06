from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.redis import cache_delete
from app.models.player import Player, Tag
from app.models.team import Team
from app.schemas.player import PlayerCreate, PlayerUpdate


def get_players(
    db: Session,
    page: int = 1,
    size: int = 20,
    position: str | None = None,
    tracked_only: bool = False,
    search: str | None = None,
) -> tuple[list[Player], int]:
    query = db.query(Player)

    if position:
        query = query.filter(Player.position == position)
    if tracked_only:
        query = query.filter(Player.is_tracked == True)  # noqa: E712
    if search:
        term = f"%{search}%"
        query = query.outerjoin(Team, Player.team_id == Team.id).filter(
            or_(
                Player.name.ilike(term),
                Player.current_club.ilike(term),
                Team.name.ilike(term),
                Player.nationality.ilike(term),
                Player.league.ilike(term),
            )
        )

    total = query.count()
    players = (
        query.order_by(Player.updated_at.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return players, total


def get_player(db: Session, player_id: int) -> Player | None:
    return db.query(Player).filter(Player.id == player_id).first()


def create_player(db: Session, data: PlayerCreate) -> Player:
    tag_ids = data.tag_ids
    player_data = data.model_dump(exclude={"tag_ids"})
    player = Player(**player_data, is_tracked=True)

    if tag_ids:
        tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
        player.tags = tags

    db.add(player)
    db.commit()
    db.refresh(player)
    return player


def update_player(db: Session, player_id: int, data: PlayerUpdate) -> Player | None:
    player = get_player(db, player_id)
    if not player:
        return None

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(player, field, value)

    db.commit()
    db.refresh(player)
    return player


def delete_player(db: Session, player_id: int) -> bool:
    player = get_player(db, player_id)
    if not player:
        return False
    db.delete(player)
    db.commit()
    return True


def track_player(db: Session, player_id: int) -> Player | None:
    player = get_player(db, player_id)
    if not player:
        return None
    player.is_tracked = True
    db.commit()
    db.refresh(player)
    cache_delete("dashboard:stats")
    return player


def untrack_player(db: Session, player_id: int) -> Player | None:
    player = get_player(db, player_id)
    if not player:
        return None
    player.is_tracked = False
    db.commit()
    db.refresh(player)
    cache_delete("dashboard:stats")
    return player


def assign_tags(db: Session, player_id: int, tag_ids: list[int]) -> Player | None:
    player = get_player(db, player_id)
    if not player:
        return None
    tags = db.query(Tag).filter(Tag.id.in_(tag_ids)).all()
    player.tags = tags
    db.commit()
    db.refresh(player)
    return player


def remove_tag(db: Session, player_id: int, tag_id: int) -> Player | None:
    player = get_player(db, player_id)
    if not player:
        return None
    player.tags = [t for t in player.tags if t.id != tag_id]
    db.commit()
    db.refresh(player)
    return player


def search_players(
    db: Session, query: str, page: int = 1, size: int = 20,
) -> tuple[list[Player], int]:
    term = f"%{query}%"
    q = db.query(Player).outerjoin(Team, Player.team_id == Team.id).filter(
        or_(
            Player.name.ilike(term),
            Player.current_club.ilike(term),
            Team.name.ilike(term),
            Player.nationality.ilike(term),
        )
    )
    total = q.count()
    players = q.order_by(Player.name).offset((page - 1) * size).limit(size).all()
    return players, total


# --- Tag CRUD ---

def get_tags(
    db: Session, page: int = 1, size: int = 100,
) -> tuple[list[Tag], int]:
    q = db.query(Tag)
    total = q.count()
    tags = q.order_by(Tag.name).offset((page - 1) * size).limit(size).all()
    return tags, total


def create_tag(db: Session, name: str, color: str = "#3b82f6") -> Tag:
    tag = Tag(name=name, color=color)
    db.add(tag)
    db.commit()
    db.refresh(tag)
    return tag


def delete_tag(db: Session, tag_id: int) -> bool:
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        return False
    db.delete(tag)
    db.commit()
    return True


