import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from scrapers.base import BaseScraper, ScrapedProduct, ScrapedCoupon

def test_scraped_product_requires_sku():
    p = ScrapedProduct(name="Nike Air Max", url="https://nike.com/x", sku="AM270-001",
                       current_price=89.00, currency="USD")
    assert p.sku == "AM270-001"
    assert p.in_stock is True  # default

def test_scraped_product_discount_pct_calculated():
    p = ScrapedProduct(name="Test", url="https://x.com", sku="X-001",
                       current_price=80.0, original_price=100.0, currency="USD")
    assert p.discount_pct == 20.0

def test_scraped_product_discount_pct_none_when_no_original():
    p = ScrapedProduct(name="Test", url="https://x.com", sku="X-001",
                       current_price=80.0, currency="USD")
    assert p.discount_pct is None

def test_scraped_coupon_fields():
    c = ScrapedCoupon(code="NIKE20", description="20% off", discount_type="percent",
                      discount_value=20.0)
    assert c.code == "NIKE20"
    assert c.discount_type == "percent"

def test_base_scraper_returns_empty_by_default():
    class Concrete(BaseScraper):
        store_name = "Test"
    s = Concrete()
    assert s.scrape_category("https://example.com") == []
    assert s.scrape_product("https://example.com") is None
    assert s.scrape_coupons() == []

def test_base_scraper_defaults():
    class Concrete(BaseScraper):
        store_name = "Test"
    s = Concrete()
    assert s.use_playwright is False
    assert s.use_proxy is False
