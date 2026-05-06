from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.utils import paginate_info
from app.core.database import get_db
from app.schemas.tag import TagCreate, TagListResponse, TagResponse
from app.services import player_service

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=TagListResponse)
def list_tags(
    page: int = Query(1, ge=1),
    size: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db),
):
    tags, total = player_service.get_tags(db, page=page, size=size)
    info = paginate_info(total, page, size)
    return TagListResponse(items=tags, **info)


@router.post("", response_model=TagResponse, status_code=201)
def create_tag(data: TagCreate, db: Session = Depends(get_db)):
    return player_service.create_tag(db, data.name, data.color)


@router.delete("/{tag_id}", status_code=204)
def delete_tag(tag_id: int, db: Session = Depends(get_db)):
    if not player_service.delete_tag(db, tag_id):
        raise HTTPException(status_code=404, detail="Tag not found")
