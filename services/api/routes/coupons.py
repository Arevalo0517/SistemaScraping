from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone

from database import get_db
from models.coupon import Coupon
from schemas.coupon import CouponOut

router = APIRouter(prefix="/coupons", tags=["coupons"])


@router.get("", response_model=List[CouponOut])
def list_coupons(db: Session = Depends(get_db)) -> List[Coupon]:
    now = datetime.now(timezone.utc)
    return (
        db.query(Coupon)
        .filter((Coupon.expires_at == None) | (Coupon.expires_at > now))
        .order_by(Coupon.discount_value.desc())
        .all()
    )
