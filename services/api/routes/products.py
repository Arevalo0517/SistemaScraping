from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timezone, timedelta

from database import get_db
from models.product import Product
from models.price_history import PriceHistory
from schemas.product import ProductOut, PriceHistoryOut

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=List[ProductOut])
def list_products(
    store_id: Optional[UUID] = None,
    in_stock: Optional[bool] = None,
    db: Session = Depends(get_db),
) -> List[Product]:
    q = db.query(Product)
    if store_id:
        q = q.filter(Product.store_id == store_id)
    if in_stock is not None:
        q = q.filter(Product.in_stock == in_stock)
    return q.order_by(Product.name).all()


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: UUID, db: Session = Depends(get_db)) -> Product:
    p = db.query(Product).filter(Product.id == product_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Product not found")
    return p


@router.get("/{product_id}/history", response_model=List[PriceHistoryOut])
def get_price_history(
    product_id: UUID,
    days: int = 30,
    db: Session = Depends(get_db),
) -> List[PriceHistory]:
    since = datetime.now(timezone.utc) - timedelta(days=days)
    return (
        db.query(PriceHistory)
        .filter(
            PriceHistory.product_id == product_id,
            PriceHistory.scraped_at >= since,
        )
        .order_by(PriceHistory.scraped_at.asc())
        .all()
    )
