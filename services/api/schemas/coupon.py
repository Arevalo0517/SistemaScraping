from pydantic import BaseModel
from typing import Optional
from uuid import UUID
from datetime import datetime


class CouponOut(BaseModel):
    id: UUID
    store_id: UUID
    code: str
    description: Optional[str] = None
    discount_type: str
    discount_value: float
    min_order: Optional[float] = None
    expires_at: Optional[datetime] = None
    verified: bool
    found_at: datetime

    class Config:
        from_attributes = True
