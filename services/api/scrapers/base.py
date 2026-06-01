from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class ScrapedProduct:
    name: str
    url: str
    sku: str
    current_price: float
    currency: str = "USD"
    original_price: Optional[float] = None
    category: Optional[str] = None
    image_url: Optional[str] = None
    in_stock: bool = True

    @property
    def discount_pct(self) -> Optional[float]:
        if self.original_price and self.original_price > 0:
            return round((1 - self.current_price / self.original_price) * 100, 2)
        return None


@dataclass
class ScrapedCoupon:
    code: str
    description: str
    discount_type: str  # 'percent' or 'fixed'
    discount_value: float
    min_order: Optional[float] = None
    expires_at: Optional[datetime] = None


class BaseScraper:
    store_name: str = ""
    use_playwright: bool = False
    use_proxy: bool = False
    default_category_urls: list[str] = []

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        return []

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        return None

    def scrape_coupons(self) -> list[ScrapedCoupon]:
        return []
