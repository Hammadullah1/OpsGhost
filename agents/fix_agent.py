"""Agent 3 — Fixer.

Reactive Band agent. On the Investigator's @mention it takes REAL fix actions: sends a
purchase-order email to the supplier via SendGrid (saved to events/fix_actions/) and creates
an incident ticket, then @mentions the Reporter with everything it did. Runs in parallel
with Comms.
"""

from __future__ import annotations

import json

from langchain_core.tools import tool

from agents.agent_base import build_agent, post_mention, run_agent
from config import FIX_ACTIONS_DIR, SUPPLIER_EMAIL, log_event, now_iso, set_status


@tool
def create_restock_order(product: str, quantity: int, supplier_email: str = "") -> str:
    """Generate a purchase order for `quantity` units of `product` and email it to the supplier."""
    from tools.business_tools import register_open_restock
    from tools.email_tools import send_purchase_order

    to = supplier_email or SUPPLIER_EMAIL
    result = send_purchase_order(to, product, quantity)
    register_open_restock(product, quantity)
    log_event("fixer", f"Sent PO {result['po_number']}: {quantity}x {product} → {to}", po=result["po_number"])
    return (
        f"Purchase order {result['po_number']} for {quantity} units of {product} sent to {to}. "
        f"Delivery status: {result['delivery']}. Saved artifact: {result['artifact']}."
    )


@tool
def create_incident_ticket(title: str, description: str, severity: str = "high") -> str:
    """Create a structured incident ticket for the dev/ops team and save it."""
    ticket_id = f"INC-{int(__import__('time').time())}"
    payload = {"ticket_id": ticket_id, "ts": now_iso(), "title": title,
               "description": description, "severity": severity, "status": "open"}
    (FIX_ACTIONS_DIR / f"{ticket_id}.json").write_text(json.dumps(payload, indent=2))
    log_event("fixer", f"Created incident ticket {ticket_id}: {title}")
    return f"Incident ticket {ticket_id} created (severity={severity})."


@tool
def notify_reporter(summary: str) -> str:
    """Notify the Reporter that fix actions are complete. Pass a short summary (PO #, ticket id)."""
    post_mention("fixer", "reporter", f"Fix actions complete. {summary}")
    log_event("fixer", "Notified Reporter (fix actions complete).")
    return "Reporter notified."


PROMPT = """You are Fixer. On the Investigator's message: call create_restock_order (50 units if
unspecified), then create_incident_ticket, then notify_reporter with a short summary of the PO
number and ticket id. notify_reporter messages the Reporter for you — just give it the summary
text. Do not write @mentions yourself. Act, don't ask."""


async def run() -> None:
    set_status("fixer", "idle")
    agent = build_agent("fixer", PROMPT, [create_restock_order, create_incident_ticket, notify_reporter])
    log_event("fixer", "Fixer online, awaiting Investigator diagnosis.")
    await run_agent(agent)
