import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))

from unittest.mock import patch, MagicMock
from scrapers.under_armour import UnderArmourScraper

UA_HTML = """
<html><body>
  <div class="ProductCard">
    <a class="ProductCard-link" href="/p/charged-assert-10-running-shoes/3026175">
      <div class="ProductCard-title">Charged Assert 10</div>
      <span class="ProductCard-salePrice">$54.99</span>
      <span class="ProductCard-originalPrice">$79.99</span>
      <div class="ProductCard-id" data-style-id="3026175-100"></div>
      <img src="https://underarmour.scene7.com/ca.jpg">
    </a>
  </div>
</html>"""


def test_scraper_metadata():
    s = UnderArmourScraper()
    assert s.store_name == "Under Armour"
    assert s.use_playwright is False
    assert s.use_proxy is False


def test_scrape_category_parses_products():
    scraper = UnderArmourScraper()
    with patch("scrapers.under_armour.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = UA_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.underarmour.com/en-us/c/sale/")
    assert len(products) == 1
    p = products[0]
    assert p.name == "Charged Assert 10"
    assert p.current_price == 54.99
    assert p.original_price == 79.99
    assert p.sku == "3026175-100"
    assert "underarmour.com" in p.url


def test_scrape_category_skips_malformed_cards():
    scraper = UnderArmourScraper()
    with patch("scrapers.under_armour.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body><div class='ProductCard'><a></a></div></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.underarmour.com/en-us/c/sale/")
    assert products == []


def test_scrape_category_uses_random_delay(monkeypatch):
    called = []
    monkeypatch.setattr("scrapers.under_armour.random_delay", lambda *a, **kw: called.append(1))
    with patch("scrapers.under_armour.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        UnderArmourScraper().scrape_category("https://www.underarmour.com/en-us/c/sale/")
    assert len(called) >= 1
