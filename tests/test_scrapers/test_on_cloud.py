import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))

from unittest.mock import patch, MagicMock
from scrapers.on_cloud import OnCloudScraper

ON_CLOUD_HTML = """
<html><body>
  <div class="product-card">
    <a class="product-card__link" href="/en-us/running/cloudrunner-2">
      <h3 class="product-card__name">Cloudrunner 2</h3>
      <span class="product-card__price-sale">$119.00</span>
      <span class="product-card__price-original">$149.00</span>
      <span class="product-card__sku" data-sku="CR2-001"></span>
      <img src="https://cdn.on-running.com/cr2.jpg">
    </a>
  </div>
</html>"""


def test_scraper_metadata():
    s = OnCloudScraper()
    assert s.store_name == "On Cloud"
    assert s.use_playwright is False
    assert s.use_proxy is False


def test_scrape_category_parses_products():
    scraper = OnCloudScraper()
    with patch("scrapers.on_cloud.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = ON_CLOUD_HTML
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = scraper.scrape_category("https://www.on-running.com/en-us/sale")
    assert len(products) == 1
    p = products[0]
    assert p.name == "Cloudrunner 2"
    assert p.current_price == 119.00
    assert p.original_price == 149.00
    assert p.sku == "CR2-001"


def test_scrape_category_skips_malformed():
    with patch("scrapers.on_cloud.requests.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.text = "<html><body></body></html>"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp
        products = OnCloudScraper().scrape_category("https://www.on-running.com/en-us/sale")
    assert products == []
