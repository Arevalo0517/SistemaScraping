from pydantic import BaseModel
from typing import Optional


class AlertOut(BaseModel):
    id: str
    type: str
    product_id: Optional[str] = None
    coupon_id: Optional[str] = None
    message: str
    sent_via: str
    sent_at: Optional[str] = None
