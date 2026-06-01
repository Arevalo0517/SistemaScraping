import logging
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
from .base import BaseScraper, ScrapedProduct, ScrapedCoupon
from .utils import random_user_agent, random_delay, with_retry

logger = logging.getLogger(__name__)

# RetailMeNot brand pages to scrape for each store
BRAND_PAGES: dict[str, str] = {
    "nike": "https://www.retailmenot.com/view/nike.com",
    "adidas": "https://www.retailmenot.com/view/adidas.com",
    "lululemon": "https://www.retailmenot.com/view/lululemon.com",
    "alo_yoga": "https://www.retailmenot.com/view/aloyoga.com",
    "on_cloud": "https://www.retailmenot.com/view/on-running.com",
    "new_balance": "https://www.retailmenot.com/view/newbalance.com",
    "under_armour": "https://www.retailmenot.com/view/underarmour.com",
}


class RetailMeNotScraper(BaseScraper):
    store_name = "RetailMeNot"
    use_playwright = False
    use_proxy = False
    default_category_urls: list[str] = []  # coupon-only: no category URLs

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        # Coupon-only source: no products
        return []

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        # Coupon-only source: no products
        return None

    def scrape_coupons(self) -> list[ScrapedCoupon]:
        all_coupons: list[ScrapedCoupon] = []
        for brand, url in BRAND_PAGES.items():
            random_delay(1.0, 3.0)
            try:
                coupons = self._scrape_brand_coupons(url, brand)
                all_coupons.extend(coupons)
            except Exception as e:
                logger.warning("Failed to scrape coupons for %s from %s: %s", brand, url, e)
                continue
        return all_coupons

    def _scrape_brand_coupons(self, url: str, brand: str) -> list[ScrapedCoupon]:
        def _fetch() -> BeautifulSoup:
            resp = requests.get(
                url,
                headers={"User-Agent": random_user_agent()},
                timeout=15,
            )
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")

        soup = with_retry(_fetch)
        coupons: list[ScrapedCoupon] = []

        # RetailMeNot coupon selectors — inspect live HTML for exact classes
        for card in soup.select(".coupon-card, [data-component='offer-card'], .css-1t8ojbe"):
            try:
                code_el = card.get("data-code") or card.select_one("[data-code]")
                title_el = card.select_one(".coupon-title, [data-testid='title'], h3")
                discount_el = card.select_one(".coupon-discount, [data-testid='discount']")
                expiry_el = card.select_one(".coupon-expiry, [data-testid='expiry']")

                if isinstance(code_el, str):
                    code = code_el
                elif code_el:
                    code = code_el.get("data-code", "")
                else:
                    code = ""

                description = title_el.get_text(strip=True) if title_el else ""
                if not code and not description:
                    continue

                discount_text = discount_el.get_text(strip=True) if discount_el else ""
                if "%" in discount_text:
                    discount_type = "percent"
                    discount_value = float(discount_text.replace("%", "").replace("Off", "").strip().split()[0])
                elif "$" in discount_text:
                    discount_type = "fixed"
                    discount_value = float(discount_text.replace("$", "").replace("Off", "").strip().split()[0])
                else:
                    discount_type = "percent"
                    discount_value = 0.0

                expires_at: Optional[datetime] = None
                if expiry_el:
                    expiry_text = expiry_el.get_text(strip=True)
                    for fmt in ["%b %d, %Y", "%B %d, %Y", "%m/%d/%Y"]:
                        try:
                            clean = expiry_text.replace("Expires:", "").replace("Exp:", "").strip()
                            expires_at = datetime.strptime(clean, fmt)
                            break
                        except ValueError:
                            continue

                coupons.append(ScrapedCoupon(
                    code=code or f"RMNSALE_{brand.upper()}",
                    description=description,
                    discount_type=discount_type,
                    discount_value=discount_value,
                    expires_at=expires_at,
                ))
            except (ValueError, TypeError, AttributeError):
                continue

        return coupons
