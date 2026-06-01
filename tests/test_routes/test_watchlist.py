import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))
from models.store import Store
from models.product import Product


def make_store(db) -> Store:
    s = Store(name="WL Store", base_url="https://x.com", scraper_module="scrapers.test")
    db.add(s); db.commit(); db.refresh(s)
    return s


def make_product(db, store_id) -> Product:
    p = Product(store_id=store_id, name="WL Shoe", url="https://x.com/s",
                sku="WL-001", current_price=80.0, currency="USD")
    db.add(p); db.commit(); db.refresh(p)
    return p


def test_list_watchlist_empty(client):
    resp = client.get("/watchlist")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_add_and_retrieve_watchlist(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    resp = client.post("/watchlist", json={
        "product_id": str(product.id),
        "target_price": 60.0,
        "alert_on_drop_pct": 20.0,
        "alert_on_historic_low": True,
    })
    assert resp.status_code == 201
    item_id = resp.json()["id"]

    list_resp = client.get("/watchlist")
    ids = [i["id"] for i in list_resp.json()]
    assert item_id in ids


def test_remove_from_watchlist(client, db):
    store = make_store(db)
    product = make_product(db, store.id)
    add_resp = client.post("/watchlist", json={"product_id": str(product.id)})
    item_id = add_resp.json()["id"]

    del_resp = client.delete(f"/watchlist/{item_id}")
    assert del_resp.status_code == 204


def test_remove_watchlist_not_found(client):
    import uuid
    resp = client.delete(f"/watchlist/{uuid.uuid4()}")
    assert resp.status_code == 404
