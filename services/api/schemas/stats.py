from pydantic import BaseModel


class StatsOut(BaseModel):
    total_products: int
    watchlist_count: int
    active_coupons: int
    drops_today: int
