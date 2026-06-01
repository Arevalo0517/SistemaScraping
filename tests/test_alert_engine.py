import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))
import pytest
from alert_engine import AlertEvent, check_price_alerts


# ── Helpers ──────────────────────────────────────────────────────────────────

def make_product(current_price: float = 80.0, name: str = "Nike Air Max"):
    from unittest.mock import MagicMock
    p = MagicMock()
    p.id = "prod-uuid-001"
    p.name = name
    p.url = "https://nike.com/x"
    p.current_price = current_price
    return p


def make_watchlist(target_price=None, drop_pct=None, historic_low=True):
    from unittest.mock import MagicMock
    w = MagicMock()
    w.target_price = target_price
    w.alert_on_drop_pct = drop_pct
    w.alert_on_historic_low = historic_low
    w.active = True
    return w


# ── No alert when price hasn't dropped ──────────────────────────────────────

def test_no_alert_when_price_unchanged():
    events = check_price_alerts(
        product=make_product(current_price=100.0),
        previous_price=100.0,
        watchlist=make_watchlist(drop_pct=15.0),
        all_time_low=90.0,
    )
    assert events == []


def test_no_alert_when_price_rises():
    events = check_price_alerts(
        product=make_product(current_price=110.0),
        previous_price=100.0,
        watchlist=make_watchlist(drop_pct=15.0),
        all_time_low=90.0,
    )
    assert events == []


# ── target_price condition ────────────────────────────────────────────────────

def test_target_price_triggers_alert():
    events = check_price_alerts(
        product=make_product(current_price=80.0),
        previous_price=100.0,
        watchlist=make_watchlist(target_price=85.0),
        all_time_low=90.0,
    )
    assert any(e.type == "price_drop" for e in events)


def test_target_price_no_alert_when_above():
    events = check_price_alerts(
        product=make_product(current_price=90.0),
        previous_price=100.0,
        watchlist=make_watchlist(target_price=85.0, historic_low=False),
        all_time_low=95.0,
    )
    assert events == []


# ── drop_pct condition ────────────────────────────────────────────────────────

def test_drop_pct_triggers_alert():
    events = check_price_alerts(
        product=make_product(current_price=80.0),
        previous_price=100.0,
        watchlist=make_watchlist(drop_pct=15.0),
        all_time_low=90.0,
    )
    assert any(e.type == "price_drop" for e in events)


def test_drop_pct_no_alert_when_drop_too_small():
    events = check_price_alerts(
        product=make_product(current_price=95.0),
        previous_price=100.0,
        watchlist=make_watchlist(drop_pct=15.0),
        all_time_low=90.0,
    )
    assert events == []


# ── historic_low condition ────────────────────────────────────────────────────

def test_historic_low_triggers_alert():
    events = check_price_alerts(
        product=make_product(current_price=70.0),
        previous_price=100.0,
        watchlist=make_watchlist(historic_low=True),
        all_time_low=80.0,
    )
    assert any(e.type == "historic_low" for e in events)


def test_historic_low_no_alert_when_not_lowest():
    events = check_price_alerts(
        product=make_product(current_price=80.0),
        previous_price=100.0,
        watchlist=make_watchlist(historic_low=True),
        all_time_low=75.0,
    )
    # price dropped but not below historic low — no historic_low alert
    assert not any(e.type == "historic_low" for e in events)


# ── both conditions active simultaneously ────────────────────────────────────

def test_multiple_conditions_can_fire_independently():
    events = check_price_alerts(
        product=make_product(current_price=65.0),
        previous_price=100.0,
        watchlist=make_watchlist(target_price=70.0, drop_pct=30.0, historic_low=True),
        all_time_low=70.0,
    )
    types = {e.type for e in events}
    # price_drop fires (target_price or drop_pct) + historic_low fires
    assert "price_drop" in types
    assert "historic_low" in types


# ── AlertEvent fields ────────────────────────────────────────────────────────

def test_alert_event_has_required_fields():
    events = check_price_alerts(
        product=make_product(current_price=80.0),
        previous_price=100.0,
        watchlist=make_watchlist(drop_pct=15.0),
        all_time_low=90.0,
    )
    assert len(events) >= 1
    e = events[0]
    assert isinstance(e, AlertEvent)
    assert e.product_id == "prod-uuid-001"
    assert e.product_name == "Nike Air Max"
    assert e.current_price == 80.0
    assert e.previous_price == 100.0
    assert abs(e.drop_pct - 20.0) < 0.1
