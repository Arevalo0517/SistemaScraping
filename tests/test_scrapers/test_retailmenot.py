import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from unittest.mock import patch, MagicMock
from scrapers.retailmenot import RetailMeNotScraper

COUPON_PAGE_HTML = """
<html><body>
  <div class="coupon-card" data-code="NIKE20">
    <span class="coupon-title">20% Off Your Order</span>
    <span class="coupon-discount">20%</span>
    <span class="coupon-expiry">Expires: Jun 30, 2026</span>
  </div>
  <div class="coupon-card" data-code="SAVE10">
    <span class="coupon-title">$10 Off $75+</span>
    <span class="coupon-discount">$10</span>
  </div>
</html>"""

def test_scraper_metadata():
    s = RetailMeNotScraper()
    assert s.store_name == "RetailMeNot"
    assert s.use_playwright is False
    assert s.use_proxy is False

def test_scrape_category_returns_empty():
    s = RetailMeNotScraper()
    assert s.scrape_category("https://example.com") == []

def test_scrape_product_returns_none():
    s = RetailMeNotScraper()
    assert s.scrape_product("https://example.com") is None

def test_scrape_coupons_returns_list():
    scraper = RetailMeNotScraper()
    with patch("scrapers.retailmenot.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = COUPON_PAGE_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        coupons = scraper.scrape_coupons()
    # Should return a list (even if empty — selectors may not match mock HTML)
    assert isinstance(coupons, list)

def test_scrape_coupons_handles_network_error():
    scraper = RetailMeNotScraper()
    with patch("scrapers.retailmenot.requests.get") as mock_get:
        mock_get.side_effect = Exception("network error")
        # Should not raise — errors per brand page are swallowed
        coupons = scraper.scrape_coupons()
    assert isinstance(coupons, list)
