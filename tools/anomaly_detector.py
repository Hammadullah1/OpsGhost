"""Anomaly detection — pure functions over the business data.

Thresholds (from the plan):
  - Inventory: stock <= reorder threshold => LOW; stock == 0 => CRITICAL
  - Order failure rate > 30% over the recent window
  - >= 5 negative support tickets in the recent window
  - Cashflow: projected zero balance within 14 days
"""

from __future__ import annotations

from typing import Any

from tools.business_tools import (
    get_cashflow,
    get_inventory,
    get_recent_orders,
    get_support_tickets,
)

ORDER_FAILURE_THRESHOLD = 0.30
NEGATIVE_TICKET_THRESHOLD = 5
CASHFLOW_DAYS_THRESHOLD = 14


def check_inventory() -> list[dict[str, Any]]:
    anomalies = []
    for row in get_inventory():
        stock = int(row.get("Stock", 0) or 0)
        threshold = int(row.get("Threshold", 0) or 0)
        if stock <= 0:
            anomalies.append({
                "type": "inventory", "severity": "critical", "product": row["Product"],
                "stock": stock, "threshold": threshold,
                "detail": f"{row['Product']} is OUT OF STOCK (0 units).",
            })
        elif stock <= threshold:
            anomalies.append({
                "type": "inventory", "severity": "warning", "product": row["Product"],
                "stock": stock, "threshold": threshold,
                "detail": f"{row['Product']} at {stock} units, at/below reorder threshold {threshold}.",
            })
    return anomalies


def check_order_failures() -> dict[str, Any] | None:
    orders = get_recent_orders()
    if not orders:
        return None
    failed = [o for o in orders if o.get("status") == "failed"]
    rate = len(failed) / len(orders)
    if rate > ORDER_FAILURE_THRESHOLD:
        by_product: dict[str, int] = {}
        for o in failed:
            by_product[o["product"]] = by_product.get(o["product"], 0) + 1
        return {
            "type": "orders", "severity": "critical",
            "failure_rate": round(rate, 3), "failed_count": len(failed), "total": len(orders),
            "by_product": by_product,
            "affected_emails": [o["email"] for o in failed],
            "detail": f"{len(failed)}/{len(orders)} recent orders failed ({rate:.0%}).",
        }
    return None


def check_support_tickets() -> dict[str, Any] | None:
    tickets = get_support_tickets()
    negative = [t for t in tickets if t.get("sentiment") == "negative"]
    if len(negative) >= NEGATIVE_TICKET_THRESHOLD:
        return {
            "type": "support", "severity": "warning",
            "negative_count": len(negative),
            "detail": f"{len(negative)} negative support tickets in the recent window.",
        }
    return None


def check_cashflow() -> dict[str, Any] | None:
    cf = get_cashflow()
    days = cf.get("days_to_zero")
    if days is not None and days <= CASHFLOW_DAYS_THRESHOLD:
        return {
            "type": "cashflow", "severity": "warning",
            "days_to_zero": days, "balance": cf.get("current_balance"),
            "detail": f"Cashflow projects zero balance in {days} days.",
        }
    return None


def check_all_anomalies() -> list[dict[str, Any]]:
    """Run every check; return a flat list of anomalies (empty == all healthy)."""
    found: list[dict[str, Any]] = []
    found.extend(check_inventory())
    for single in (check_order_failures(), check_support_tickets(), check_cashflow()):
        if single:
            found.append(single)
    return found
