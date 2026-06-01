import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))

from unittest.mock import patch, MagicMock
from scrapers.alo_yoga import AloYogaScraper

SALE_PAGE_HTML = """
<html><body>
  <div class="product-tile">
    <a class="product-tile__link" href="/products/high-waist-airlift-legging">
      <div class="product-tile__name">High-Waist Airlift Legging</div>
      <span class="product-tile__price--sale">$74.00</span>
      <span class="product-tile__price--original">$98.00</span>
      <div data-sku="LEGG-001"></div>
      <img src="https://cdn.aloyoga.com/legging.jpg">
    </a>
  </div>
</html>"""


def test_scraper_metadata():
    s = AloYogaScraper()
    assert s.store_name == "Alo Yoga"
    assert s.use_playwright is False
    assert s.use_proxy is False


def test_scrape_category_parses_products():
    scraper = AloYogaScraper()
    with patch("scrapers.alo_yoga.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = SALE_PAGE_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.aloyoga.com/collections/sale")
    assert len(products) == 1
    p = products[0]
    assert p.name == "High-Waist Airlift Legging"
    assert p.current_price == 74.00
    assert p.original_price == 98.00
    assert p.sku == "LEGG-001"
    assert "aloyoga.com" in p.url


def test_scrape_category_skips_malformed_tiles():
    scraper = AloYogaScraper()
    with patch("scrapers.alo_yoga.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body><div class='product-tile'><a></a></div></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.aloyoga.com/collections/sale")
    assert products == []


def test_scrape_category_uses_random_delay(monkeypatch):
    called = []
    monkeypatch.setattr("scrapers.alo_yoga.random_delay", lambda *a, **kw: called.append(1))
    with patch("scrapers.alo_yoga.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        AloYogaScraper().scrape_category("https://www.aloyoga.com/collections/sale")
    assert len(called) >= 1
