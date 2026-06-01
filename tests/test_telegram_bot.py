import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))

from unittest.mock import patch, MagicMock, AsyncMock
from datetime import datetime

from alert_engine import AlertEvent
from telegram_bot import format_alert_message, format_coupon_message, send_message


# ── format_alert_message ──────────────────────────────────────────────────────

def test_format_price_drop_message():
    event = AlertEvent(
        type="price_drop",
        product_id="x",
        product_name="Nike Air Max 270",
        product_url="https://nike.com/x",
        current_price=89.0,
        previous_price=120.0,
        drop_pct=25.8,
    )
    msg = format_alert_message(event)
    assert "Nike Air Max 270" in msg
    assert "89" in msg
    assert "120" in msg
    assert "25.8" in msg
    assert "nike.com" in msg


def test_format_historic_low_message():
    event = AlertEvent(
        type="historic_low",
        product_id="x",
        product_name="Lululemon Short",
        product_url="https://lululemon.com/x",
        current_price=49.0,
        previous_price=68.0,
        drop_pct=27.9,
    )
    msg = format_alert_message(event)
    assert "Lululemon Short" in msg
    assert "49" in msg
    # Historic low messages should mention "mínimo" or similar
    assert any(word in msg.lower() for word in ["mínimo", "historico", "record", "lowest"])


def test_format_coupon_message_percent():
    coupon = MagicMock()
    coupon.code = "NIKE20"
    coupon.description = "20% off entire order"
    coupon.discount_type = "percent"
    coupon.discount_value = 20.0
    coupon.min_order = None
    coupon.expires_at = None
    msg = format_coupon_message(coupon, store_name="Nike")
    assert "NIKE20" in msg
    assert "Nike" in msg
    assert "20" in msg


def test_format_coupon_message_with_expiry():
    coupon = MagicMock()
    coupon.code = "LULU25"
    coupon.description = "25% off sale"
    coupon.discount_type = "percent"
    coupon.discount_value = 25.0
    coupon.min_order = 100.0
    coupon.expires_at = datetime(2026, 6, 30)
    msg = format_coupon_message(coupon, store_name="Lululemon")
    assert "LULU25" in msg
    assert "Lululemon" in msg
    # Check for date in message
    assert "Jun" in msg or "jun" in msg or "30" in msg or "2026" in msg


# ── send_message ──────────────────────────────────────────────────────────────

def test_send_message_no_op_when_not_configured(monkeypatch, capsys):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    # Should not raise, should print to stdout
    send_message("Test alert")
    captured = capsys.readouterr()
    assert "Test alert" in captured.out


def test_send_message_calls_telegram_api(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "fake-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123456")

    mock_bot = MagicMock()
    mock_bot.send_message = AsyncMock()

    with patch("telegram_bot.telegram.Bot", return_value=mock_bot):
        send_message("Hello from PriceIntel")

    mock_bot.send_message.assert_called_once()
    call_kwargs = mock_bot.send_message.call_args
    assert "Hello from PriceIntel" in str(call_kwargs)
