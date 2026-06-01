import requests
from bs4 import BeautifulSoup
from typing import Optional

from .base import BaseScraper, ScrapedProduct
from .utils import random_user_agent, random_delay, with_retry


class OnCloudScraper(BaseScraper):
    store_name = "On Cloud"
    use_playwright = False
    use_proxy = False
    default_category_urls: list[str] = [
        "https://www.on-running.com/en-us/sale",
    ]
    _base_url = "https://www.on-running.com"

    def _fetch(self, url: str) -> BeautifulSoup:
        def _get() -> BeautifulSoup:
            resp = requests.get(
                url,
                headers={"User-Agent": random_user_agent()},
                timeout=15,
            )
            resp.raise_for_status()
            return BeautifulSoup(resp.text, "html.parser")

        return with_retry(_get)

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        random_delay(1.0, 4.0)
        soup = self._fetch(url)
        products: list[ScrapedProduct] = []

        for card in soup.select(".product-card"):
            try:
                link = card.select_one(".product-card__link")
                name_el = card.select_one(".product-card__name")
                sale_el = card.select_one(".product-card__price-sale")
                orig_el = card.select_one(".product-card__price-original")
                sku_el = card.select_one("[data-sku]")
                img_el = card.select_one("img")

                if not (link and name_el and sale_el and sku_el):
                    continue

                products.append(
                    ScrapedProduct(
                        name=name_el.get_text(strip=True),
                        url=self._base_url + link["href"],
                        sku=sku_el["data-sku"],
                        current_price=float(
                            sale_el.get_text(strip=True)
                            .replace("$", "")
                            .replace(",", "")
                        ),
                        original_price=float(
                            orig_el.get_text(strip=True)
                            .replace("$", "")
                            .replace(",", "")
                        )
                        if orig_el
                        else None,
                        category="sale",
                        image_url=img_el.get("src") if img_el else None,
                    )
                )
            except (ValueError, KeyError, TypeError):
                continue

        return products

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        return None
