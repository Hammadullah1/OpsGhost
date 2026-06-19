"""Sheet write-back after delivery confirmation.

Thin wrapper over the connector so the Reporter has a single, intention-revealing call.
Writing the Sheet is what makes Shopify go live again (Zapier mirrors Sheet → Shopify).
"""

from __future__ import annotations

from typing import Any

from connectors.google_sheets import write_stock


def update_inventory_after_delivery(product: str, new_stock: int) -> dict[str, Any]:
    """Set a product's stock to the delivered quantity and flip status to OK."""
    return write_stock(product, new_stock, status="OK")
