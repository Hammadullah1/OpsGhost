"""Agent 4 — Comms.

Reactive Band agent, runs in parallel with Fixer. On the Investigator's @mention it sends
REAL apology emails (with a discount code) to every affected customer and a single internal
team alert, saves the batch to events/communications/, then @mentions the Reporter.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agents.agent_base import build_agent, post_mention, run_agent
from config import TEAM_ALERT_EMAIL, log_event, now_iso, set_status

DISCOUNT_CODE = "SORRY10"


@tool
def draft_customer_apology(product: str) -> str:
    """Send a personalized apology + 10% discount code to every customer affected by `product`."""
    from tools.business_tools import get_affected_customers
    from tools.email_tools import save_comms_batch, send_customer_apology

    emails = get_affected_customers(product)
    sent = [send_customer_apology(e, product, DISCOUNT_CODE) for e in emails]
    artifact = save_comms_batch(
        f"apologies-{int(__import__('time').time())}.json",
        {"ts": now_iso(), "product": product, "discount_code": DISCOUNT_CODE, "count": len(sent), "messages": sent},
    )
    log_event("comms", f"Sent {len(sent)} apology emails for {product} (code {DISCOUNT_CODE}).", count=len(sent))
    return f"Sent {len(sent)} apology emails to affected customers for {product}, each with code {DISCOUNT_CODE}. Saved {artifact}."


@tool
def draft_internal_alert(summary: str) -> str:
    """Send one internal team alert summarizing the incident and the automated response."""
    from tools.email_tools import save_comms_batch, send_internal_alert

    result = send_internal_alert(TEAM_ALERT_EMAIL, summary)
    save_comms_batch(f"internal-alert-{int(__import__('time').time())}.json", {"ts": now_iso(), **result})
    log_event("comms", f"Sent internal team alert → {TEAM_ALERT_EMAIL}.")
    return f"Internal team alert sent to {TEAM_ALERT_EMAIL}. Delivery: {result['delivery']}."


@tool
def notify_reporter(summary: str) -> str:
    """Notify the Reporter that communications are complete. Pass a short summary (apology count)."""
    post_mention("comms", "reporter", f"Communications complete. {summary}")
    log_event("comms", "Notified Reporter (communications complete).")
    return "Reporter notified."


PROMPT = """You are Comms. On the Investigator's message: call draft_customer_apology (for the
affected product), then draft_internal_alert, then notify_reporter with the apology count.
notify_reporter messages the Reporter for you — just give it the summary text. Do not write
@mentions yourself. Act, don't ask."""


async def run() -> None:
    set_status("comms", "idle")
    agent = build_agent("comms", PROMPT, [draft_customer_apology, draft_internal_alert, notify_reporter])
    log_event("comms", "Comms online, awaiting Investigator diagnosis.")
    await run_agent(agent)
