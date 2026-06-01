import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from unittest.mock import patch, MagicMock
from scrapers.lululemon import LululemonScraper

def test_scraper_metadata():
    s = LululemonScraper()
    assert s.store_name == "Lululemon"
    assert s.use_playwright is True
    assert s.use_proxy is True

def test_scrape_category_returns_list_on_empty_page():
    scraper = LululemonScraper()
    mock_page = MagicMock()
    mock_page.query_selector_all.return_value = []
    mock_ctx = MagicMock()
    mock_ctx.new_page.return_value = mock_page
    mock_browser = MagicMock()
    mock_browser.new_context.return_value = mock_ctx
    mock_p = MagicMock()
    mock_p.chromium.launch.return_value = mock_browser
    with patch("scrapers.lululemon.sync_playwright") as mock_pw, \
         patch("scrapers.lululemon.random_delay"):
        mock_pw.return_value.__enter__.return_value = mock_p
        result = scraper.scrape_category("https://www.lululemon.com/en-us/c/sale")
    assert isinstance(result, list)
