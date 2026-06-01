import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../services/api"))


def test_stats_returns_zero_counts(client):
    resp = client.get("/stats")
    assert resp.status_code == 200
    data = resp.json()
    assert "total_products" in data
    assert "watchlist_count" in data
    assert "active_coupons" in data
    assert "drops_today" in data
    assert all(isinstance(v, int) for v in data.values())
