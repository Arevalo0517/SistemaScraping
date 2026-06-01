import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))

from unittest.mock import patch, MagicMock
from scrapers.new_balance import NewBalanceScraper

NB_HTML = """
<html><body>
  <div class="product-card">
    <a class="product-card-link" href="/en-us/shoes/fresh-foam-x-1080v13">
      <span class="product-card-name">Fresh Foam X 1080v13</span>
      <span class="product-card-price-sale">$134.99</span>
      <span class="product-card-price-regular">$179.99</span>
      <meta data-product-id="M1080Y13" content="M1080Y13">
      <img src="https://nb.scene7.com/1080.jpg">
    </a>
  </div>
</html>"""


def test_scraper_metadata():
    s = NewBalanceScraper()
    assert s.store_name == "New Balance"
    assert s.use_playwright is False
    assert s.use_proxy is False


def test_scrape_category_parses_products():
    scraper = NewBalanceScraper()
    with patch("scrapers.new_balance.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = NB_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.newbalance.com/sale/")
    assert len(products) == 1
    p = products[0]
    assert p.name == "Fresh Foam X 1080v13"
    assert p.current_price == 134.99
    assert p.original_price == 179.99
    assert p.sku == "M1080Y13"
    assert "newbalance.com" in p.url


def test_scrape_category_skips_malformed_cards():
    scraper = NewBalanceScraper()
    with patch("scrapers.new_balance.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body><div class='product-card'><a></a></div></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.newbalance.com/sale/")
    assert products == []


def test_scrape_category_uses_random_delay(monkeypatch):
    called = []
    monkeypatch.setattr("scrapers.new_balance.random_delay", lambda *a, **kw: called.append(1))
    with patch("scrapers.new_balance.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        NewBalanceScraper().scrape_category("https://www.newbalance.com/sale/")
    assert len(called) >= 1
