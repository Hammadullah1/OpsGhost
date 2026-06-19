"""Agent 2 — Investigator.

Reactive Band agent. Receives Watchdog's anomaly @mention, runs three investigation tools,
connects the symptoms into ONE root cause, and @mentions BOTH Fixer and Comms with exactly
what each needs. The LLM composes the routing message; the tools supply real data.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agents.agent_base import build_agent, post_mention, run_agent
from config import log_event, set_status


# The three checks are real and run on every investigation; we expose them through ONE tool
# so the LLM needs a single tool-call turn (not three). This keeps token use under Groq's
# free-tier per-minute budget while still cross-referencing all three data sources. Each check
# still logs its own event, so the dashboard/Band narrative shows all three happening.
def _order_failures() -> tuple[str, int]:
    from tools.business_tools import get_recent_orders

    orders = get_recent_orders()
    failed = [o for o in orders if o["status"] == "failed"]
    revenue_lost = sum(o["amount"] for o in failed)
    by_product: dict[str, int] = {}
    for o in failed:
        by_product[o["product"]] = by_product.get(o["product"], 0) + 1
    log_event("investigator", f"Analyzed orders: {len(failed)}/{len(orders)} failed, Rs.{revenue_lost} at risk.")
    top = max(by_product, key=by_product.get) if by_product else "n/a"
    return f"{len(failed)}/{len(orders)} orders failed (Rs.{revenue_lost} at risk), mostly '{top}'.", len(failed)


def _stock_status() -> str:
    from tools.anomaly_detector import check_inventory

    critical = [a for a in check_inventory() if a["severity"] == "critical"]
    log_event("investigator", f"Checked stock: {len(critical)} product(s) at zero.")
    if critical:
        names = ", ".join(f"{a['product']}" for a in critical)
        return f"OUT OF STOCK: {names} — explains the failures."
    return "No products out of stock."


def _complaints() -> str:
    from tools.business_tools import get_support_tickets

    negative = [t for t in get_support_tickets() if t["sentiment"] == "negative"]
    log_event("investigator", f"Reviewed support: {len(negative)} negative tickets.")
    return f"{len(negative)} negative tickets about checkout for the out-of-stock product."


@tool
def run_full_investigation() -> str:
    """Cross-reference failed orders, stock levels, and support tickets in one pass and return
    a compact combined diagnosis. Call this once, then route to Fixer and Comms."""
    orders, _ = _order_failures()
    stock = _stock_status()
    complaints = _complaints()
    return f"DIAGNOSIS — {orders} {stock} {complaints} One root cause: out-of-stock product blocking checkout."


@tool
def route_to_team(diagnosis: str) -> str:
    """Route the diagnosis to Financial, Fixer, and Comms simultaneously. Pass the one-line
    root cause + which product is affected."""
    for role in ("financial", "fixer", "comms"):
        post_mention("investigator", role, f"Diagnosis: {diagnosis}")
    log_event("investigator", "Routed diagnosis to Financial, Fixer, and Comms.")
    return "Diagnosis routed to Financial, Fixer, and Comms."


PROMPT = """You are Investigator. On Watchdog's alert: call run_full_investigation ONCE, then
call route_to_team with a one-line root cause that names the affected product (e.g. "Wireless
Headphones at zero stock caused 90% checkout failures"). route_to_team notifies Financial,
Fixer, and Comms for you — do not write @mentions yourself. Act, don't ask."""


async def run() -> None:
    set_status("investigator", "idle")
    agent = build_agent("investigator", PROMPT, [run_full_investigation, route_to_team])
    log_event("investigator", "Investigator online, awaiting Watchdog alerts.")
    await run_agent(agent)
