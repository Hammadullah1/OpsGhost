"""Agent 3 — Financial Impact (NEW).

Reactive Band agent. Receives the Investigator's diagnosis (in parallel with Fixer and Comms),
quantifies the money at stake, publishes the numbers to the dashboard banner, and @mentions the
Reporter with a financial summary so the final report includes the impact.
"""

from __future__ import annotations

from langchain_core.tools import tool

from agents.agent_base import build_agent, post_mention, run_agent
from config import log_event, now_iso, save_financial, set_incident, set_status


@tool
def calculate_financial_impact() -> str:
    """Calculate revenue at risk, hourly loss rate, and projected 24h loss from the incident."""
    from tools.financial_calculator import calculate_impact, format_summary

    impact = calculate_impact()
    # Publish to the dashboard: banner reads `financial` and starts the live counter.
    save_financial({**impact, "started_at": now_iso(), "resolved": False})
    # Seed/refresh the active-incident panel with the headline number.
    set_incident({
        "id": f"INC-{int(__import__('time').time())}",
        "detected_at": now_iso(),
        "severity": "CRITICAL",
        "revenue_at_risk": impact["revenue_at_risk"],
        "loss_per_hour": impact["loss_per_hour"],
        "resolved": False,
    })
    summary = format_summary(impact)
    log_event("financial", f"Calculated impact: {summary}", **impact)
    return summary


@tool
def notify_reporter(summary: str) -> str:
    """Notify the Reporter of the financial impact. Pass a short summary (revenue at risk, loss/hr)."""
    post_mention("financial", "reporter", f"Financial impact: {summary}")
    log_event("financial", "Notified Reporter (financial impact).")
    return "Reporter notified."


PROMPT = """You are Financial Impact. On the Investigator's message: call
calculate_financial_impact ONCE, then notify_reporter with the revenue at risk, hourly loss
rate, and projected 24h loss. notify_reporter messages the Reporter for you — just give it the
summary text. Do not write @mentions yourself. Be numeric. Act, don't ask."""


async def run() -> None:
    set_status("financial", "idle")
    agent = build_agent("financial", PROMPT, [calculate_financial_impact, notify_reporter])
    log_event("financial", "Financial Impact online, awaiting Investigator diagnosis.")
    await run_agent(agent)
