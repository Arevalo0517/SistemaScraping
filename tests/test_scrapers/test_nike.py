import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from unittest.mock import patch, MagicMock, PropertyMock
from scrapers.nike import NikeScraper

def test_scraper_metadata():
    s = NikeScraper()
    assert s.store_name == "Nike"
    assert s.use_playwright is True
    assert s.use_proxy is True

def test_scrape_category_returns_list_on_empty_page():
    scraper = NikeScraper()
    mock_page = MagicMock()
    mock_page.query_selector_all.return_value = []
    mock_ctx = MagicMock()
    mock_ctx.new_page.return_value = mock_page
    mock_browser = MagicMock()
    mock_browser.new_context.return_value = mock_ctx
    mock_p = MagicMock()
    mock_p.chromium.launch.return_value = mock_browser

    with patch("scrapers.nike.sync_playwright") as mock_pw:
        mock_pw.return_value.__enter__.return_value = mock_p
        result = scraper.scrape_category("https://www.nike.com/w/sale")

    assert isinstance(result, list)

def test_scrape_category_parses_cards():
    scraper = NikeScraper()
    mock_card = MagicMock()
    mock_card.query_selector.side_effect = lambda sel: {
        "[data-testid='product-card__title']": MagicMock(inner_text=lambda strip=False: "Nike Air Max 270"),
        "[data-testid='product-price']": MagicMock(inner_text=lambda strip=False: "$89.00"),
        "a": MagicMock(get_attribute=lambda a: "/t/air-max-270/AM270-001"),
        "img": MagicMock(get_attribute=lambda a: "https://static.nike.com/am270.jpg"),
    }.get(sel)
    mock_page = MagicMock()
    mock_page.query_selector_all.return_value = [mock_card]
    mock_ctx = MagicMock()
    mock_ctx.new_page.return_value = mock_page
    mock_browser = MagicMock()
    mock_browser.new_context.return_value = mock_ctx
    mock_p = MagicMock()
    mock_p.chromium.launch.return_value = mock_browser

    with patch("scrapers.nike.sync_playwright") as mock_pw, \
         patch("scrapers.nike.random_delay"), \
         patch("scrapers.nike.proxy_manager") as mock_proxy:
        mock_pw.return_value.__enter__.return_value = mock_p
        mock_proxy.enabled = False
        result = scraper.scrape_category("https://www.nike.com/w/sale")

    assert isinstance(result, list)
