import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))
import pytest
import uuid
from repository import upsert_product, record_price_if_changed
from scrapers.base import ScrapedProduct
from models.store import Store
from models.product import Product
from models.price_history import PriceHistory

# ── Helpers ──────────────────────────────────────────────────────────────────

def make_store(db) -> Store:
    s = Store(
        name="Test Store",
        base_url="https://example.com",
        scraper_module="scrapers.test",
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return s

def make_scraped(price: float = 100.0, in_stock: bool = True, sku: str = "TEST-001") -> ScrapedProduct:
    return ScrapedProduct(
        name="Test Shoe",
        url="https://example.com/shoe",
        sku=sku,
        current_price=price,
        original_price=130.0,
        in_stock=in_stock,
    )

# ── upsert_product ────────────────────────────────────────────────────────────

def test_upsert_creates_new_product(db):
    store = make_store(db)
    scraped = make_scraped()
    product = upsert_product(db, store_id=str(store.id), scraped=scraped)
    assert product.id is not None
    assert product.sku == "TEST-001"
    assert float(product.current_price) == 100.0

def test_upsert_updates_existing_product(db):
    store = make_store(db)
    upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0))
    updated = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=80.0))
    assert float(updated.current_price) == 80.0
    # Should not create a duplicate
    count = db.query(Product).filter_by(store_id=store.id, sku="TEST-001").count()
    assert count == 1

def test_upsert_sets_last_scraped_at(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped())
    assert product.last_scraped_at is not None

# ── record_price_if_changed ──────────────────────────────────────────────────

def test_price_recorded_on_first_scrape(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0))
    changed = record_price_if_changed(db, product, make_scraped(price=100.0))
    assert changed is True
    assert db.query(PriceHistory).filter_by(product_id=product.id).count() == 1

def test_price_not_recorded_when_unchanged(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0))
    record_price_if_changed(db, product, make_scraped(price=100.0))
    changed = record_price_if_changed(db, product, make_scraped(price=100.0))
    assert changed is False
    assert db.query(PriceHistory).filter_by(product_id=product.id).count() == 1

def test_price_recorded_when_price_drops(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0))
    record_price_if_changed(db, product, make_scraped(price=100.0))
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=80.0))
    changed = record_price_if_changed(db, product, make_scraped(price=80.0))
    assert changed is True
    assert db.query(PriceHistory).filter_by(product_id=product.id).count() == 2

def test_price_recorded_when_stock_changes(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0, in_stock=True))
    record_price_if_changed(db, product, make_scraped(price=100.0, in_stock=True))
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0, in_stock=False))
    changed = record_price_if_changed(db, product, make_scraped(price=100.0, in_stock=False))
    assert changed is True

def test_discount_pct_stored_correctly(db):
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=80.0))
    record_price_if_changed(db, product, make_scraped(price=80.0))
    history = db.query(PriceHistory).filter_by(product_id=product.id).first()
    assert history.discount_pct is not None
    assert float(history.discount_pct) > 0

def test_price_history_written_when_only_stock_changes_no_prior_row(db):
    """First scrape with in_stock=False should still write a history row."""
    store = make_store(db)
    product = upsert_product(db, store_id=str(store.id), scraped=make_scraped(price=100.0, in_stock=False))
    # No prior row — stock_changed should not block the write
    changed = record_price_if_changed(db, product, make_scraped(price=100.0, in_stock=False))
    assert changed is True
    assert db.query(PriceHistory).filter_by(product_id=product.id).count() == 1
