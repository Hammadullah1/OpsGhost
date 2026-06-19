"""Google Sheets connector — the live business data source.

Columns: Product | Stock | Threshold | Supplier Email | Status | Last Updated

In DEMO_MODE this reads/writes an in-memory sheet seeded with the demo scenario
(Wireless Headphones at 0 stock) so the whole agent chain runs without credentials.
With real creds it uses the Google Sheets API via a service account.
"""

from __future__ import annotations

from typing import Any

from config import (
    DEMO_MODE,
    GOOGLE_SERVICE_ACCOUNT_JSON,
    GOOGLE_SHEET_ID,
    GOOGLE_SHEET_TAB,
    now_iso,
)

HEADERS = ["Product", "Stock", "Threshold", "Supplier Email", "Status", "Last Updated"]

# ─── Demo data (15 products, mixed stock; Wireless Headphones is the planted anomaly) ───
_DEMO_ROWS: list[dict[str, Any]] = [
    {"Product": "Wireless Headphones", "Stock": 0, "Threshold": 10, "Supplier Email": "supplier-demo@example.com", "Status": "CRITICAL", "Last Updated": ""},
    {"Product": "USB-C Cable", "Stock": 240, "Threshold": 50, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Bluetooth Speaker", "Stock": 18, "Threshold": 15, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Laptop Stand", "Stock": 7, "Threshold": 10, "Supplier Email": "supplier-demo@example.com", "Status": "LOW", "Last Updated": ""},
    {"Product": "Phone Case", "Stock": 320, "Threshold": 40, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Wireless Mouse", "Stock": 55, "Threshold": 20, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Mechanical Keyboard", "Stock": 12, "Threshold": 10, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Webcam 1080p", "Stock": 30, "Threshold": 15, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Power Bank 20000mAh", "Stock": 44, "Threshold": 20, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "HDMI Adapter", "Stock": 90, "Threshold": 30, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Screen Cleaner Kit", "Stock": 110, "Threshold": 25, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Desk Lamp LED", "Stock": 22, "Threshold": 10, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Cable Organizer", "Stock": 200, "Threshold": 40, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Earbuds Pro", "Stock": 16, "Threshold": 15, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
    {"Product": "Smart Watch", "Stock": 9, "Threshold": 8, "Supplier Email": "supplier-demo@example.com", "Status": "OK", "Last Updated": ""},
]

_demo_state: list[dict[str, Any]] | None = None


def _demo() -> list[dict[str, Any]]:
    global _demo_state
    if _demo_state is None:
        _demo_state = [dict(r) for r in _DEMO_ROWS]
    return _demo_state


# ─── Real Sheets client (lazy so DEMO_MODE needs no google deps installed) ───
_service = None


def _sheets_service():
    global _service
    if _service is None:
        from google.oauth2.service_account import Credentials  # type: ignore
        from googleapiclient.discovery import build  # type: ignore

        creds = Credentials.from_service_account_file(
            GOOGLE_SERVICE_ACCOUNT_JSON,
            scopes=["https://www.googleapis.com/auth/spreadsheets"],
        )
        _service = build("sheets", "v4", credentials=creds, cache_discovery=False)
    return _service


def read_sheet() -> list[dict[str, Any]]:
    """Return every product row as a dict keyed by the column headers."""
    if DEMO_MODE:
        return [dict(r) for r in _demo()]

    resp = (
        _sheets_service()
        .spreadsheets()
        .values()
        .get(spreadsheetId=GOOGLE_SHEET_ID, range=f"{GOOGLE_SHEET_TAB}!A1:F1000")
        .execute()
    )
    values = resp.get("values", [])
    if not values:
        return []
    headers = values[0]
    rows: list[dict[str, Any]] = []
    for raw in values[1:]:
        row = {h: (raw[i] if i < len(raw) else "") for i, h in enumerate(headers)}
        if str(row.get("Stock", "")).strip().lstrip("-").isdigit():
            row["Stock"] = int(row["Stock"])
        if str(row.get("Threshold", "")).strip().lstrip("-").isdigit():
            row["Threshold"] = int(row["Threshold"])
        rows.append(row)
    return rows


def write_stock(product: str, new_stock: int, status: str = "OK") -> dict[str, Any]:
    """Update one product's Stock + Status + Last Updated. Zapier syncs Sheet→Shopify."""
    ts = now_iso()
    if DEMO_MODE:
        for row in _demo():
            if row["Product"].lower() == product.lower():
                row["Stock"] = new_stock
                row["Status"] = status
                row["Last Updated"] = ts
                return dict(row)
        raise ValueError(f"Product not found in demo sheet: {product}")

    rows = read_sheet()
    for idx, row in enumerate(rows):
        if row["Product"].lower() == product.lower():
            sheet_row = idx + 2  # +1 header, +1 to 1-based
            _sheets_service().spreadsheets().values().update(
                spreadsheetId=GOOGLE_SHEET_ID,
                range=f"{GOOGLE_SHEET_TAB}!B{sheet_row}:F{sheet_row}",
                valueInputOption="USER_ENTERED",
                body={"values": [[new_stock, row["Threshold"], row["Supplier Email"], status, ts]]},
            ).execute()
            return {**row, "Stock": new_stock, "Status": status, "Last Updated": ts}
    raise ValueError(f"Product not found in sheet: {product}")
