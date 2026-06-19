"""Business data access — the read layer the agents share.

Wraps the Sheet connector for inventory and provides the orders / support-tickets /
cashflow datasets the Watchdog scans and the Investigator drills into. In DEMO_MODE the
non-inventory datasets are baked-in fixtures consistent with the planted anomaly
(Wireless Headphones at 0 stock → failed orders + complaints about it).

Also tracks open restock orders in-process so the inbound email handler can map a free-text
supplier reply back to the product that was ordered.
"""

from __future__ import annotations

import threading
from typing import Any

from connectors.google_sheets import read_sheet, write_stock

# ─── Open restock orders (product -> qty), set by Fixer, read by email receiver/Reporter ───
_open_restocks: dict[str, int] = {}
_restock_lock = threading.Lock()


def register_open_restock(product: str, quantity: int) -> None:
    with _restock_lock:
        _open_restocks[product.lower()] = quantity


def find_open_restock_product(text: str) -> str | None:
    """Best-effort match of a supplier reply to an open restock product name."""
    low = text.lower()
    with _restock_lock:
        for product_lower in _open_restocks:
            # match on the full name or its most distinctive word
            words = product_lower.split()
            if product_lower in low or any(w in low for w in words if len(w) > 4):
                # return canonical (title-ish) form by reading the sheet
                for row in read_sheet():
                    if row["Product"].lower() == product_lower:
                        return row["Product"]
        # fall back to any product name appearing in the text
    for row in read_sheet():
        if row["Product"].lower() in low:
            return row["Product"]
    return None


def clear_open_restock(product: str) -> None:
    with _restock_lock:
        _open_restocks.pop(product.lower(), None)


# ─── Inventory ───
def get_inventory() -> list[dict[str, Any]]:
    return read_sheet()


def set_stock(product: str, new_stock: int, status: str = "OK") -> dict[str, Any]:
    return write_stock(product, new_stock, status)


# ─── Demo fixtures for orders / tickets / cashflow ───
# Scenario: Wireless Headphones hit 0 stock, so recent orders for it fail at checkout and
# customers complain. 18 affected customers, matching the demo script.
_AFFECTED_EMAILS = [f"customer{i:02d}@example.com" for i in range(1, 19)]

_RECENT_ORDERS = (
    [
        {"order_id": f"#10{i:03d}", "product": "Wireless Headphones", "email": _AFFECTED_EMAILS[i - 1],
         "amount": 3000, "status": "failed", "reason": "out_of_stock"}
        for i in range(1, 19)
    ]
    + [
        {"order_id": f"#11{i:03d}", "product": "USB-C Cable", "email": f"buyer{i}@example.com",
         "amount": 800, "status": "fulfilled", "reason": ""}
        for i in range(1, 3)
    ]
)

_SUPPORT_TICKETS = [
    {"ticket_id": f"T-{200 + i}", "email": _AFFECTED_EMAILS[i], "sentiment": "negative",
     "subject": "Can't complete checkout for Wireless Headphones",
     "body": "I keep getting an error when I try to buy the headphones."}
    for i in range(7)
]

_CASHFLOW = {"current_balance": 480000, "daily_burn": 22000, "days_to_zero": 22}


def get_recent_orders(hours: int = 4) -> list[dict[str, Any]]:
    return [dict(o) for o in _RECENT_ORDERS]


def get_support_tickets(hours: int = 3) -> list[dict[str, Any]]:
    return [dict(t) for t in _SUPPORT_TICKETS]


def get_cashflow() -> dict[str, Any]:
    return dict(_CASHFLOW)


def get_affected_customers(product: str) -> list[str]:
    """Emails of customers whose orders failed for a given product."""
    return [o["email"] for o in _RECENT_ORDERS if o["product"].lower() == product.lower() and o["status"] == "failed"]
