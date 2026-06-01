"""
Seed initial store configurations into the database.

Usage (inside Docker):
    docker compose exec api python -m scripts.seed_stores

Usage (local, from project root):
    DATABASE_URL=postgresql://priceintel:priceintel@localhost:5432/priceintel \
        python -c "import sys; sys.path.insert(0,'services/api'); exec(open('scripts/seed_stores.py').read())"
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))

from database import SessionLocal
from models.store import Store

STORES = [
    {"name": "Nike",          "base_url": "https://www.nike.com",           "scraper_module": "scrapers.nike",          "use_proxy": True,  "scrape_interval_min": 240},
    {"name": "Adidas",        "base_url": "https://www.adidas.com",         "scraper_module": "scrapers.adidas",        "use_proxy": True,  "scrape_interval_min": 240},
    {"name": "Alo Yoga",      "base_url": "https://www.aloyoga.com",        "scraper_module": "scrapers.alo_yoga",      "use_proxy": False, "scrape_interval_min": 240},
    {"name": "Lululemon",     "base_url": "https://www.lululemon.com",      "scraper_module": "scrapers.lululemon",     "use_proxy": True,  "scrape_interval_min": 240},
    {"name": "On Cloud",      "base_url": "https://www.on-running.com",     "scraper_module": "scrapers.on_cloud",      "use_proxy": False, "scrape_interval_min": 240},
    {"name": "New Balance",   "base_url": "https://www.newbalance.com",     "scraper_module": "scrapers.new_balance",   "use_proxy": False, "scrape_interval_min": 240},
    {"name": "Under Armour",  "base_url": "https://www.underarmour.com",    "scraper_module": "scrapers.under_armour",  "use_proxy": False, "scrape_interval_min": 240},
    {"name": "RetailMeNot",   "base_url": "https://www.retailmenot.com",    "scraper_module": "scrapers.retailmenot",   "use_proxy": False, "scrape_interval_min": 360},
]


def seed() -> None:
    db = SessionLocal()
    try:
        added = 0
        for s in STORES:
            existing = db.query(Store).filter_by(scraper_module=s["scraper_module"]).first()
            if not existing:
                db.add(Store(**s))
                print(f"  + Added: {s['name']}")
                added += 1
            else:
                print(f"  ~ Skipped (exists): {s['name']}")
        db.commit()
        print(f"\nDone. {added} stores added.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
