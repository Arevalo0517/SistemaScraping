from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from database import get_db
from models.watchlist import Watchlist
from schemas.watchlist import WatchlistIn, WatchlistOut

router = APIRouter(prefix="/watchlist", tags=["watchlist"])


@router.get("", response_model=List[WatchlistOut])
def list_watchlist(db: Session = Depends(get_db)) -> List[Watchlist]:
    return db.query(Watchlist).filter(Watchlist.active == True).all()


@router.post("", response_model=WatchlistOut, status_code=status.HTTP_201_CREATED)
def add_to_watchlist(body: WatchlistIn, db: Session = Depends(get_db)) -> Watchlist:
    item = Watchlist(**body.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_from_watchlist(item_id: UUID, db: Session = Depends(get_db)) -> None:
    item = db.query(Watchlist).filter(Watchlist.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Watchlist item not found")
    item.active = False
    db.commit()
