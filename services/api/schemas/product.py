from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class ProductOut(BaseModel):
    id: UUID
    store_id: UUID
    name: str
    url: str
    sku: str
    category: Optional[str] = None
    image_url: Optional[str] = None
    current_price: Optional[float] = None
    original_price: Optional[float] = None
    currency: str
    in_stock: bool
    last_scraped_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class PriceHistoryOut(BaseModel):
    id: UUID
    product_id: UUID
    price: float
    original_price: Optional[float] = None
    discount_pct: Optional[float] = None
    in_stock: bool
    scraped_at: datetime

    class Config:
        from_attributes = True
