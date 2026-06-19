"""Financial impact calculations — turns an anomaly into money figures.

Drives the dashboard's revenue-at-risk banner and the report's financial section. Uses the
business order data (live in DEMO_MODE) to derive a defensible loss estimate rather than a
made-up number.
"""

from __future__ import annotations

from typing import Any

from tools.business_tools import get_recent_orders


def calculate_impact(window_hours: int = 4) -> dict[str, Any]:
    """Compute revenue at risk + projected loss from current failed orders.

    - avg order value: mean amount across recent orders
    - failure rate: failed / total
    - orders/hour: total recent orders / window
    - loss/hour = orders/hour * failure_rate * avg_order_value
    - revenue at risk (now): sum of failed order amounts
    - projected 24h loss: loss/hour * 24
    """
    orders = get_recent_orders()
    total = len(orders) or 1
    failed = [o for o in orders if o.get("status") == "failed"]
    amounts = [o.get("amount", 0) for o in orders] or [0]

    avg_order_value = round(sum(amounts) / len(amounts), 2)
    failure_rate = round(len(failed) / total, 3)
    orders_per_hour = round(total / max(window_hours, 1), 2)
    revenue_at_risk = sum(o.get("amount", 0) for o in failed)
    loss_per_hour = round(orders_per_hour * failure_rate * avg_order_value, 2)
    projected_24h = round(loss_per_hour * 24, 2)

    return {
        "currency": "Rs.",
        "avg_order_value": avg_order_value,
        "failure_rate": failure_rate,
        "orders_per_hour": orders_per_hour,
        "failed_orders": len(failed),
        "revenue_at_risk": revenue_at_risk,
        "loss_per_hour": loss_per_hour,
        "projected_24h_loss": projected_24h,
    }


def format_summary(impact: dict[str, Any]) -> str:
    c = impact["currency"]
    return (
        f"Revenue at risk: {c}{impact['revenue_at_risk']:,} now; "
        f"bleeding {c}{impact['loss_per_hour']:,}/hour "
        f"({impact['failed_orders']} failed orders, {impact['failure_rate']:.0%} failure rate, "
        f"avg order {c}{impact['avg_order_value']:,}). "
        f"Projected 24h loss if unresolved: {c}{impact['projected_24h_loss']:,}."
    )
