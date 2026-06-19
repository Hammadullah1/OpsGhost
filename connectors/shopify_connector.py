"""Shopify inventory bridge.

In the real architecture, Shopify is the source of truth and Zapier syncs it to the
Google Sheet (Shopify → Sheet) and back (Sheet → Shopify). The agents never call
Shopify directly — they read/write the Sheet, and Zapier mirrors it. This module is a
thin helper for the optional direct-webhook path (faster back-sync than Zapier free tier)
and for the demo's "Shopify is live again" confirmation.
"""

from __future__ import annotations

import os

import httpx

from config import DEMO_MODE

SHOPIFY_STORE = os.getenv("SHOPIFY_STORE", "")  # e.g. my-demo-store.myshopify.com
SHOPIFY_ADMIN_TOKEN = os.getenv("SHOPIFY_ADMIN_TOKEN", "")


def is_configured() -> bool:
    return bool(SHOPIFY_STORE and SHOPIFY_ADMIN_TOKEN)


def update_inventory(inventory_item_id: str, available: int, location_id: str) -> dict:
    """Direct Shopify inventory write (alternative to the Sheet→Zapier→Shopify path).

    Returns a simulated payload in DEMO_MODE or when Shopify isn't configured, so the
    chain never breaks; the Sheet write remains the canonical update.
    """
    if DEMO_MODE or not is_configured():
        return {"simulated": True, "inventory_item_id": inventory_item_id, "available": available}

    url = f"https://{SHOPIFY_STORE}/admin/api/2024-10/inventory_levels/set.json"
    resp = httpx.post(
        url,
        headers={"X-Shopify-Access-Token": SHOPIFY_ADMIN_TOKEN, "Content-Type": "application/json"},
        json={"location_id": location_id, "inventory_item_id": inventory_item_id, "available": available},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()
