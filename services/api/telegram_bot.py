import asyncio
import logging
import os
from typing import Optional

import telegram

from alert_engine import AlertEvent

logger = logging.getLogger(__name__)

_BOT_TOKEN: Optional[str] = None
_CHAT_ID: Optional[str] = None


def _get_credentials() -> tuple[Optional[str], Optional[str]]:
    return os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")


def format_alert_message(event: AlertEvent) -> str:
    """Format an AlertEvent as a Telegram-ready message string."""
    if event.type == "historic_low":
        drop_str = f" (-{event.drop_pct:.1f}%)" if event.drop_pct else ""
        prev_str = f" (antes ${event.previous_price:.2f})" if event.previous_price else ""
        return (
            f"🏆 *Mínimo histórico detectado!*\n"
            f"*{event.product_name}*\n"
            f"💰 Precio: *${event.current_price:.2f}*{prev_str}{drop_str}\n"
            f"🔗 {event.product_url}"
        )

    drop_str = f" (-{event.drop_pct:.1f}%)" if event.drop_pct else ""
    prev_str = f"${event.previous_price:.2f}" if event.previous_price else "?"
    return (
        f"📉 *Bajada de precio!*\n"
        f"*{event.product_name}*\n"
        f"💰 Antes: {prev_str} → Ahora: *${event.current_price:.2f}*{drop_str}\n"
        f"🔗 {event.product_url}"
    )


def format_coupon_message(coupon, store_name: str) -> str:
    """Format a Coupon model/object as a Telegram-ready message string."""
    if coupon.discount_type == "percent":
        discount_str = f"{coupon.discount_value:.0f}% off"
    else:
        discount_str = f"${coupon.discount_value:.0f} off"

    expiry_str = ""
    if coupon.expires_at:
        expiry_str = f" · hasta {coupon.expires_at.strftime('%d %b %Y')}"

    min_order_str = ""
    if coupon.min_order:
        min_order_str = f" · mínimo ${coupon.min_order:.0f}"

    description_part = (
        f"\n_{coupon.description}_" if coupon.description else ""
    )

    return (
        f"🏷️ *Nuevo cupón de {store_name}*\n"
        f"Código: `{coupon.code}`\n"
        f"{discount_str}{min_order_str}{expiry_str}{description_part}"
    )


async def _send_async(text: str) -> None:
    token, chat_id = _get_credentials()
    if not (token and chat_id):
        print(f"[Telegram disabled] {text}")
        return
    bot = telegram.Bot(token=token)
    await bot.send_message(chat_id=chat_id, text=text, parse_mode="Markdown")


def send_message(text: str) -> None:
    """Send a Telegram message synchronously.

    Safe to call from APScheduler ThreadPoolExecutor threads — creates a
    fresh event loop each call to avoid conflicts with FastAPI's async loop.
    """
    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_send_async(text))
    except Exception as e:
        logger.error("Failed to send Telegram message: %s", e)
    finally:
        loop.close()
