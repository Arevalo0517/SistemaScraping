from playwright.sync_api import sync_playwright
from typing import Optional
from .base import BaseScraper, ScrapedProduct
from .proxy import proxy_manager
from .utils import random_user_agent, random_delay, with_retry


class AdidasScraper(BaseScraper):
    store_name = "Adidas"
    use_playwright = True
    use_proxy = True
    default_category_urls: list[str] = [
        "https://www.adidas.com/us/sale",
        "https://www.adidas.com/us/men-sale",
        "https://www.adidas.com/us/women-sale",
    ]

    def scrape_category(self, url: str) -> list[ScrapedProduct]:
        def run() -> list[ScrapedProduct]:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])
                try:
                    context_args: dict = {
                        "user_agent": random_user_agent(),
                        "viewport": {"width": 1280, "height": 800},
                    }
                    if proxy_manager.enabled:
                        context_args["proxy"] = proxy_manager.get_playwright_proxy()
                    ctx = browser.new_context(**context_args)
                    page = ctx.new_page()
                    page.add_init_script(
                        "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
                    )
                    page.goto(url, wait_until="networkidle", timeout=30000)
                    random_delay(2.0, 5.0)
                    products: list[ScrapedProduct] = []
                    # Adidas renders products in [data-auto-id="product-card"] elements
                    cards = page.query_selector_all("[data-auto-id='product-card']")
                    for card in cards:
                        try:
                            name_el = card.query_selector("[data-auto-id='product-card-description']")
                            price_el = card.query_selector("[data-auto-id='product-card-price'] span")
                            link_el = card.query_selector("a")
                            img_el = card.query_selector("img")
                            if not (name_el and price_el and link_el):
                                continue
                            price_text = price_el.inner_text().replace("$", "").replace(",", "").strip()
                            href = link_el.get_attribute("href") or ""
                            sku = href.rstrip("/").split("/")[-1]
                            products.append(ScrapedProduct(
                                name=name_el.inner_text(),
                                url="https://www.adidas.com" + href if href.startswith("/") else href,
                                sku=sku,
                                current_price=float(price_text.split()[0]),
                                image_url=img_el.get_attribute("src") if img_el else None,
                                category="sale",
                            ))
                        except (ValueError, TypeError, AttributeError):
                            continue
                    return products
                finally:
                    browser.close()
        return with_retry(run, retries=3, backoff_base=5.0)

    def scrape_product(self, url: str) -> Optional[ScrapedProduct]:
        return None
