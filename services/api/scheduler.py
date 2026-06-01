import importlib
import logging
from datetime import datetime, timezone, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.executors.pool import ThreadPoolExecutor as APSThreadPool
from sqlalchemy.orm import Session

from database import SessionLocal
from models.store import Store
from models.watchlist import Watchlist
from models.product import Product
from models.price_history import PriceHistory
from repository import upsert_product, record_price_if_changed
from alert_engine import check_price_alerts
from telegram_bot import send_message, format_alert_message

logger = logging.getLogger(__name__)

# Module-level scheduler instance
_scheduler = BackgroundScheduler(
    executors={"default": APSThreadPool(max_workers=3)}
)

# Explicit class name registry — avoids string manipulation bugs
_SCRAPER_CLASS_NAMES: dict[str, str] = {
    "scrapers.nike": "NikeScraper",
    "scrapers.adidas": "AdidasScraper",
    "scrapers.alo_yoga": "AloYogaScraper",
    "scrapers.lululemon": "LululemonScraper",
    "scrapers.on_cloud": "OnCloudScraper",
    "scrapers.new_balance": "NewBalanceScraper",
    "scrapers.under_armour": "UnderArmourScraper",
    "scrapers.retailmenot": "RetailMeNotScraper",
}


def _get_scraper(module_path: str):
    class_name = _SCRAPER_CLASS_NAMES.get(module_path)
    if not class_name:
        raise ValueError(f"No scraper registered for '{module_path}'. Add it to _SCRAPER_CLASS_NAMES.")
    mod = importlib.import_module(module_path)
    return getattr(mod, class_name)()


# ── Job: scrape category pages for a store ───────────────────────────────────

def _run_category_scrape(store_id: str, scraper_module: str, category_urls: list[str]) -> None:
    db: Session = SessionLocal()
    try:
        scraper = _get_scraper(scraper_module)
        for url in category_urls:
            try:
                products = scraper.scrape_category(url)
                for scraped in products:
                    product = upsert_product(db, store_id=store_id, scraped=scraped)
                    record_price_if_changed(db, product, scraped)
            except Exception as e:
                logger.error("Category scrape failed for %s url=%s: %s", scraper_module, url, e)
    except Exception as e:
        logger.error("Scraper init failed for %s: %s", scraper_module, e)
    finally:
        db.close()


# ── Job: scrape watchlisted products every hour ──────────────────────────────

def _run_watchlist_scrape() -> None:
    db: Session = SessionLocal()
    try:
        items = db.query(Watchlist).filter(Watchlist.active == True).all()
        for item in items:
            try:
                product = db.query(Product).filter(Product.id == item.product_id).first()
                if not product:
                    continue
                store = db.query(Store).filter(Store.id == product.store_id).first()
                if not store:
                    continue
                scraper = _get_scraper(store.scraper_module)
                scraped = scraper.scrape_product(product.url)
                if not scraped:
                    continue
                previous_price = float(product.current_price) if product.current_price else 0.0
                upsert_product(db, store_id=str(store.id), scraped=scraped)
                changed = record_price_if_changed(db, product, scraped)
                if changed and previous_price > 0:
                    all_time_row = (
                        db.query(PriceHistory.price)
                        .filter(PriceHistory.product_id == product.id)
                        .order_by(PriceHistory.price.asc())
                        .first()
                    )
                    all_time_low = float(all_time_row[0]) if all_time_row else float(scraped.current_price)
                    events = check_price_alerts(
                        product=product,
                        previous_price=previous_price,
                        watchlist=item,
                        all_time_low=all_time_low,
                    )
                    for event in events:
                        send_message(format_alert_message(event))
            except Exception as e:
                logger.error("Watchlist scrape failed for product %s: %s", item.product_id, e)
    except Exception as e:
        logger.error("Watchlist scrape job failed: %s", e)
    finally:
        db.close()


# ── Job: delete price_history rows older than 90 days ───────────────────────

def _run_data_retention() -> None:
    db: Session = SessionLocal()
    try:
        cutoff = datetime.now(timezone.utc) - timedelta(days=90)
        deleted = db.query(PriceHistory).filter(PriceHistory.scraped_at < cutoff).delete()
        db.commit()
        logger.info("Data retention: deleted %d price_history rows older than 90 days", deleted)
    except Exception as e:
        logger.error("Data retention job failed: %s", e)
    finally:
        db.close()


# ── Scheduler start/stop ─────────────────────────────────────────────────────

def start_scheduler(db: Session) -> None:
    """Register all jobs and start the scheduler. Called from FastAPI lifespan."""
    stores = db.query(Store).filter(Store.active == True).all()
    for store in stores:
        try:
            scraper = _get_scraper(store.scraper_module)
            urls = scraper.default_category_urls
        except Exception:
            urls = []

        if urls:  # Only schedule if there are URLs to scrape
            _scheduler.add_job(
                _run_category_scrape,
                "interval",
                minutes=store.scrape_interval_min,
                args=[str(store.id), store.scraper_module, urls],
                id=f"category_{store.id}",
                replace_existing=True,
            )
            logger.info(
                "Scheduled category scrape for %s every %d min (%d URLs)",
                store.name, store.scrape_interval_min, len(urls)
            )
        else:
            logger.info("Skipped category schedule for %s (no URLs)", store.name)

    _scheduler.add_job(
        _run_watchlist_scrape,
        "interval",
        minutes=60,
        id="watchlist_scrape",
        replace_existing=True,
    )
    _scheduler.add_job(
        _run_data_retention,
        "cron",
        hour=3,
        id="data_retention",
        replace_existing=True,
    )
    _scheduler.start()
    logger.info("Scheduler started with %d store jobs + watchlist + retention", len(stores))


def stop_scheduler() -> None:
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
