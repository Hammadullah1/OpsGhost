"""Mailgun inbound webhook handler — closes the loop.

When the supplier replies to the PO email ("Confirmed. 50 units dispatched."), Mailgun
POSTs the parsed message here. We extract the confirmed quantity + product and hand it to
the Reporter's delivery handler, which writes the new stock to the Sheet (→ Shopify via
Zapier) and finalizes the incident.

Mounted by api_server.py as a router at /webhooks. Point your Mailgun inbound route at
  https://<ngrok-id>.ngrok-free.app/webhooks/mailgun-inbound
"""

from __future__ import annotations

import re

from fastapi import APIRouter, Request

from config import SUPPLIER_EMAIL, log_event

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

_QTY_RE = re.compile(r"(\d+)\s*(?:units?|pcs?|pieces?)", re.IGNORECASE)


def parse_supplier_reply(subject: str, body: str) -> dict:
    """Pull (product, quantity, confirmed) out of a free-text supplier reply.

    Product is matched from the PO subject/body against the open restock orders so the
    supplier doesn't have to phrase it precisely.
    """
    from tools.business_tools import find_open_restock_product  # local import avoids cycle

    text = f"{subject}\n{body}"
    qty_match = _QTY_RE.search(text)
    quantity = int(qty_match.group(1)) if qty_match else None
    confirmed = bool(re.search(r"\b(confirm|dispatch|ship|accepted|approved)", text, re.IGNORECASE))
    product = find_open_restock_product(text)
    return {"product": product, "quantity": quantity, "confirmed": confirmed}


@router.post("/mailgun-inbound")
async def mailgun_inbound(request: Request):
    """Mailgun posts urlencoded/multipart form fields: sender, subject, body-plain, stripped-text…

    We read the raw form so we can accept Mailgun's variable field set (and a plain JSON body
    for local testing) without declaring every field.
    """
    form = await request.form()
    if not form:
        try:
            form = await request.json()
        except Exception:  # noqa: BLE001
            form = {}
    sender = str(form.get("sender", ""))
    subject = str(form.get("subject", ""))
    body = str(form.get("body-plain") or form.get("stripped-text") or form.get("body-html") or "")
    log_event("reporter", f"Inbound email from {sender or 'supplier'}", level="info", subject=subject)

    parsed = parse_supplier_reply(subject, body)
    if not parsed["confirmed"] or not parsed["product"]:
        log_event("reporter", "Inbound email was not a recognizable PO confirmation; ignored.")
        return {"ok": True, "handled": False, "parsed": parsed}

    # Defer to the Reporter delivery handler (writes Sheet, finalizes report).
    from agents.report_agent import handle_supplier_confirmation

    result = handle_supplier_confirmation(parsed["product"], parsed["quantity"])
    return {"ok": True, "handled": True, "result": result}


def expected_supplier() -> str:
    return SUPPLIER_EMAIL
