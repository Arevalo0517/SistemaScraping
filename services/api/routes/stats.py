from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timezone, timedelta

from database import get_db
from models.product import Product
from models.watchlist import Watchlist
from models.coupon import Coupon
from models.price_history import PriceHistory
from schemas.stats import StatsOut

router = APIRouter(prefix="/stats", tags=["stats"])


@router.get("", response_model=StatsOut)
def get_stats(db: Session = Depends(get_db)) -> StatsOut:
    now = datetime.now(timezone.utc)
    since_24h = now - timedelta(hours=24)

    total_products = db.query(func.count(Product.id)).scalar() or 0
    watchlist_count = (
        db.query(func.count(Watchlist.id))
        .filter(Watchlist.active == True)
        .scalar() or 0
    )
    active_coupons = (
        db.query(func.count(Coupon.id))
        .filter((Coupon.expires_at == None) | (Coupon.expires_at > now))
        .scalar() or 0
    )
    drops_today = (
        db.query(func.count(func.distinct(PriceHistory.product_id)))
        .filter(PriceHistory.scraped_at >= since_24h)
        .scalar() or 0
    )

    return StatsOut(
        total_products=total_products,
        watchlist_count=watchlist_count,
        active_coupons=active_coupons,
        drops_today=drops_today,
    )
