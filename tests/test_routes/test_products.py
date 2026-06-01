import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
import uuid
from models.store import Store
from models.product import Product


def make_store(db) -> Store:
    s = Store(name="Test Store", base_url="https://x.com", scraper_module="scrapers.test")
    db.add(s); db.commit(); db.refresh(s)
    return s


def make_product(db, store_id) -> Product:
    p = Product(
        store_id=store_id, name="Test Shoe", url="https://x.com/shoe",
        sku="TEST-001", current_price=99.99, currency="USD",
    )
    db.add(p); db.commit(); db.refresh(p)
    return p


def test_list_products_empty(client):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert resp.json() == []


def test_list_products_returns_data(client, db):
    store = make_store(db)
    make_product(db, store.id)
    resp = client.get("/products")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
    assert resp.json()[0]["sku"] == "TEST-001"


def test_get_product_not_found(client):
    resp = client.get(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404


def test_get_product_by_id(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    resp = client.get(f"/products/{product.id}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Test Shoe"


def test_get_price_history_empty(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    resp = client.get(f"/products/{product.id}/history")
    assert resp.status_code == 200
    assert resp.json() == []
