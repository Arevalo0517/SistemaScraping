"""Alo Yoga scraper using Shopify JSON API (no HTML parsing needed)."""
import logging
import requests
from typing import Optional

from .base import BaseScraper, ScrapedProduct
from .utils import random_user_agent, random_delay, with_retry

logger = logging.getLogger(__name__)

_BASE = "https://www.aloyoga.com"


class AloYogaScraper(BaseScraper):
    store_name = "Alo Yoga"
    use_playwright = False
    use_proxy = False
    # Shopify collection handles to monitor
    default_category_urls: list[str] = [
        f"{_BASE}/collections/womens-leggings/products.json",
        f"{_BASE}/collections/womens-sale/products.json",
        f"{_BASE}/collections/mens-sale/products.json",
        f"{_BASE}/collections/new-arrivals/products.json",
        f"{_BASE}/collections/all/products.json",
    ]

    def _fetch_json(self, url: str) -> dict:
        def _get() -> dict:
            resp = requests.get(
                url,
                headers={"User-Agent": random_user_agent()},
                timeout=15,
            )
            resp.raise_for_status()
            return resp.json()

        return with_retry(_get)

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        """Scrape a Shopify collection via JSON API with pagination."""
        # Convert HTML collection URL to JSON API URL if needed
        if not url.endswith(".json"):
            url = url.rstrip("/") + "/products.json"

        products: list[ScrapedProduct] = []
        page = 1

        while True:
            random_delay(0.5, 1.5)
            try:
                data = self._fetch_json(f"{url}?limit=250&page={page}")
            except Exception as e:
                logger.warning("Alo Yoga fetch failed page=%d url=%s: %s", page, url, e)
                break

            page_products = data.get("products", [])
            if not page_products:
                break

            for item in page_products:
                try:
                    variant = item["variants"][0]
                    current_price = float(variant["price"])
                    compare_at = variant.get("compare_at_price")
                    original_price = float(compare_at) if compare_at else None
                    image_url = None
                    if item.get("images"):
                        image_url = item["images"][0].get("src")

                    products.append(ScrapedProduct(
                        name=item["title"],
                        url=f"{_BASE}/products/{item['handle']}",
                        sku=variant.get("sku") or str(variant["id"]),
                        current_price=current_price,
                        original_price=original_price,
                        category=item.get("product_type", ""),
                        image_url=image_url,
                        in_stock=variant.get("available", True),
                    ))
                except (KeyError, ValueError, TypeError):
                    continue

            # Shopify returns fewer than limit when on last page
            if len(page_products) < 250:
                break
            page += 1

        logger.info("Alo Yoga scraped %d products from %s", len(products), url)
        return products

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        """Scrape a single product via Shopify JSON API."""
        try:
            handle = url.rstrip("/").split("/products/")[-1]
            data = self._fetch_json(f"{_BASE}/products/{handle}.json")
            item = data.get("product", {})
            if not item:
                return None
            variant = item["variants"][0]
            current_price = float(variant["price"])
            compare_at = variant.get("compare_at_price")
            image_url = item["images"][0]["src"] if item.get("images") else None
            return ScrapedProduct(
                name=item["title"],
                url=url,
                sku=variant.get("sku") or str(variant["id"]),
                current_price=current_price,
                original_price=float(compare_at) if compare_at else None,
                category=item.get("product_type", ""),
                image_url=image_url,
                in_stock=variant.get("available", True),
            )
        except Exception as e:
            logger.warning("Alo Yoga scrape_product failed for %s: %s", url, e)
            return None
