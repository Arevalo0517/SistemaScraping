from dataclasses import dataclass
from typing import Optional


@dataclass
class AlertEvent:
    type: str          # 'price_drop' | 'historic_low'
    product_id: str
    product_name: str
    product_url: str
    current_price: float
    previous_price: Optional[float] = None
    drop_pct: Optional[float] = None


def check_price_alerts(
    product,
    previous_price: float,
    watchlist,
    all_time_low: float,
) -> list[AlertEvent]:
    """Return alert events based on price change and watchlist configuration.

    Rules (all independent — any can fire):
    - price_drop: fires if current_price <= target_price OR drop >= alert_on_drop_pct
    - historic_low: fires if current_price < all_time_low AND alert_on_historic_low is True

    Returns empty list if price did not drop.
    """
    current = float(product.current_price)

    if current >= previous_price:
        return []  # price didn't drop — no alerts

    drop_pct = round((1 - current / previous_price) * 100, 2) if previous_price > 0 else 0.0
    events: list[AlertEvent] = []

    def _make_event(alert_type: str) -> AlertEvent:
        """Create alert event with common product metadata."""
        return AlertEvent(
            type=alert_type,
            product_id=str(product.id),
            product_name=product.name,
            product_url=product.url,
            current_price=current,
            previous_price=previous_price,
            drop_pct=drop_pct,
        )

    # Condition 1: target_price
    target_price_hit = (
        watchlist.target_price is not None
        and current <= float(watchlist.target_price)
    )
    # Condition 2: drop percentage
    drop_pct_hit = (
        watchlist.alert_on_drop_pct is not None
        and drop_pct >= float(watchlist.alert_on_drop_pct)
    )

    if target_price_hit or drop_pct_hit:
        events.append(_make_event("price_drop"))

    # Condition 3: historic low (independent from conditions 1 & 2)
    if watchlist.alert_on_historic_low and current < all_time_low:
        events.append(_make_event("historic_low"))

    return events
