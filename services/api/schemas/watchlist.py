from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class WatchlistIn(BaseModel):
    product_id: UUID
    target_price: Optional[float] = None
    alert_on_drop_pct: Optional[float] = None
    alert_on_historic_low: bool = True


class WatchlistOut(BaseModel):
    id: UUID
    product_id: UUID
    target_price: Optional[float] = None
    alert_on_drop_pct: Optional[float] = None
    alert_on_historic_low: bool
    active: bool
    created_at: datetime

    class Config:
        from_attributes = True
