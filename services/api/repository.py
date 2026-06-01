from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.orm import Session
from models.product import Product
from models.price_history import PriceHistory
from scrapers.base import ScrapedProduct


def upsert_product(db: Session, store_id: str, scraped: ScrapedProduct) -> Product:
    """Insert or update a product by (store_id, sku). Returns the persisted product."""
    existing = (
        db.query(Product)
        .filter_by(store_id=store_id, sku=scraped.sku)
        .first()
    )
    now = datetime.now(timezone.utc)

    if existing:
        existing.name = scraped.name
        existing.url = scraped.url
        existing.current_price = scraped.current_price
        existing.original_price = scraped.original_price
        existing.in_stock = scraped.in_stock
        existing.image_url = scraped.image_url
        existing.category = scraped.category
        existing.last_scraped_at = now
        db.commit()
        db.refresh(existing)
        return existing

    product = Product(
        store_id=store_id,
        name=scraped.name,
        url=scraped.url,
        sku=scraped.sku,
        category=scraped.category,
        image_url=scraped.image_url,
        current_price=scraped.current_price,
        original_price=scraped.original_price,
        currency=scraped.currency,
        in_stock=scraped.in_stock,
        last_scraped_at=now,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def record_price_if_changed(
    db: Session, product: Product, scraped: ScrapedProduct
) -> bool:
    """Write a price_history row only if price or in_stock changed since last record.

    Returns True if a new row was written, False if nothing changed.
    """
    last = (
        db.query(PriceHistory)
        .filter_by(product_id=product.id)
        .order_by(PriceHistory.scraped_at.desc())
        .first()
    )

    price_changed = last is None or float(last.price) != float(scraped.current_price)
    stock_changed = last is not None and last.in_stock != scraped.in_stock

    if not (price_changed or stock_changed):
        return False

    entry = PriceHistory(
        product_id=product.id,
        price=scraped.current_price,
        original_price=scraped.original_price,
        discount_pct=scraped.discount_pct,
        in_stock=scraped.in_stock,
    )
    db.add(entry)
    db.commit()
    return True
