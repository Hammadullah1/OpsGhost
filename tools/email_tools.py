"""SendGrid send functions — real outbound email.

In DEMO_MODE (or without a SendGrid key) sends are simulated but still saved as JSON
artifacts and logged, so the chain is observable end-to-end. With a key, real emails go out.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import (
    COMMS_DIR,
    DEMO_MODE,
    FIX_ACTIONS_DIR,
    SENDGRID_API_KEY,
    SENDGRID_FROM_EMAIL,
    SENDGRID_FROM_NAME,
    now_iso,
)


def _send_via_sendgrid(to_email: str, subject: str, body: str) -> dict[str, Any]:
    if DEMO_MODE or not SENDGRID_API_KEY:
        return {"delivered": "simulated", "to": to_email, "subject": subject}

    from sendgrid import SendGridAPIClient  # type: ignore
    from sendgrid.helpers.mail import Content, Email, Mail, To  # type: ignore

    mail = Mail(
        from_email=Email(SENDGRID_FROM_EMAIL, SENDGRID_FROM_NAME),
        to_emails=To(to_email),
        subject=subject,
        plain_text_content=Content("text/plain", body),
    )
    resp = SendGridAPIClient(SENDGRID_API_KEY).send(mail)
    return {"delivered": resp.status_code in (200, 201, 202), "status_code": resp.status_code, "to": to_email}


def _save_artifact(directory: Path, name: str, payload: dict[str, Any]) -> str:
    path = directory / name
    path.write_text(json.dumps(payload, indent=2))
    return str(path.relative_to(directory.parent.parent))


def send_purchase_order(supplier_email: str, product: str, quantity: int) -> dict[str, Any]:
    """Email a restock PO to the supplier and save it to events/fix_actions/."""
    po_number = f"PO-{int(__import__('time').time())}"
    subject = f"[{po_number}] Purchase Order — {quantity} x {product}"
    body = (
        f"Purchase Order {po_number}\n"
        f"Date: {now_iso()}\n\n"
        f"Please dispatch the following restock at your earliest convenience:\n\n"
        f"  Product : {product}\n"
        f"  Quantity: {quantity} units\n\n"
        f"This is an automated, time-sensitive order ({product} is out of stock).\n"
        f"Reply to confirm dispatch, e.g. \"Confirmed. {quantity} units dispatched.\"\n\n"
        f"— OpsGhost, on behalf of the store"
    )
    delivery = _send_via_sendgrid(supplier_email, subject, body)
    payload = {
        "po_number": po_number, "ts": now_iso(), "supplier_email": supplier_email,
        "product": product, "quantity": quantity, "subject": subject, "body": body,
        "delivery": delivery,
    }
    artifact = _save_artifact(FIX_ACTIONS_DIR, f"{po_number}.json", payload)
    return {**payload, "artifact": artifact}


def send_customer_apology(email: str, product: str, discount_code: str) -> dict[str, Any]:
    subject = f"We're sorry about your {product} order"
    body = (
        f"Hi,\n\n"
        f"We noticed your recent order for {product} could not be completed because we "
        f"briefly ran out of stock. We're genuinely sorry for the inconvenience.\n\n"
        f"We've already placed an urgent restock and the product will be available again "
        f"shortly. As an apology, here is {discount_code} for 10% off your next order.\n\n"
        f"Thank you for your patience.\n\n— The team"
    )
    delivery = _send_via_sendgrid(email, subject, body)
    return {"to": email, "subject": subject, "body": body, "discount_code": discount_code, "delivery": delivery}


def send_internal_alert(team_email: str, summary: str) -> dict[str, Any]:
    subject = "[OpsGhost] Incident detected & handled autonomously"
    body = f"OpsGhost incident summary:\n\n{summary}\n\nNo action required — automated response in progress."
    delivery = _send_via_sendgrid(team_email, subject, body)
    return {"to": team_email, "subject": subject, "body": body, "delivery": delivery}


def save_comms_batch(name: str, payload: dict[str, Any]) -> str:
    return _save_artifact(COMMS_DIR, name, payload)
