"""Agent 5 — Reporter.

Reactive Band agent + delivery-loop closer.

As a reactive agent it waits for @mentions from BOTH Fixer and Comms, then compiles the
complete incident report (save_incident_report) and posts it to the human owner.

As the loop closer it also handles the supplier's PO confirmation that arrives via the
Mailgun inbound webhook (handle_supplier_confirmation): it writes the new stock to the
Sheet (→ Shopify via Zapier) and marks the incident resolved.
"""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from agents.agent_base import build_agent, run_agent
from config import (
    REPORTS_DIR,
    log_event,
    now_iso,
    push_history,
    read_log,
    save_report,
    set_incident,
    set_status,
)


def _prevention_recs(financial: dict[str, Any] | None) -> list[str]:
    return [
        "Raise the Wireless Headphones reorder threshold from 10 to 20 units to absorb demand spikes.",
        "Enable pre-order/back-order when stock drops below threshold instead of failing checkout.",
        "Add a low-stock auto-PO so restocks fire before stock hits zero.",
    ]


def _compile_report(root_cause: str, fix_summary: str, comms_summary: str,
                    financial_summary: str = "") -> dict[str, Any]:
    data = read_log()
    events = data.get("events", [])
    financial = data.get("financial")
    resolved = any("stock set" in e["message"].lower() for e in events)
    report = {
        "id": f"RPT-{int(__import__('time').time())}",
        "ts": now_iso(),
        "title": "Autonomous Incident Report",
        "executive_summary": (
            f"OpsGhost detected and handled an incident autonomously. {root_cause} "
            f"The Fixer, Comms, and Financial Impact agents acted in parallel; "
            f"a full resolution was {'completed' if resolved else 'put in motion'} with no human clicks."
        ),
        "root_cause": root_cause,
        "financial_impact": financial,            # structured numbers from the Financial agent
        "financial_summary": financial_summary,   # the agent's prose summary
        "fix_actions": fix_summary,
        "communications": comms_summary,
        "prevention": _prevention_recs(financial),
        "timeline": [{"ts": e["ts"], "agent": e["agent"], "message": e["message"]} for e in events],
        "status": "resolved" if resolved else "in_progress",
        "human_involvement": "one supplier reply",
    }
    (REPORTS_DIR / f"{report['id']}.json").write_text(__import__("json").dumps(report, indent=2))
    save_report(report)
    return report


@tool
def save_incident_report(root_cause: str, fix_summary: str, comms_summary: str,
                         financial_summary: str = "") -> str:
    """Compile + save the full incident report (incl. financial impact) and surface it to the owner.

    Call this only after Financial, Fixer, AND Comms have reported."""
    report = _compile_report(root_cause, fix_summary, comms_summary, financial_summary)
    log_event("reporter", f"Compiled incident report {report['id']} → owner.", report_id=report["id"])
    set_status("reporter", "done")
    return f"Incident report {report['id']} compiled and delivered to the owner. Status: {report['status']}."


@tool
def update_inventory_from_delivery(product: str, new_stock: int | str) -> str:
    """Write delivered stock to the Sheet (Shopify syncs via Zapier) after supplier confirms."""
    from tools.business_tools import clear_open_restock
    from tools.sheets_writer import update_inventory_after_delivery

    # LLMs sometimes pass numeric args as strings ("50"); coerce so the write never fails.
    try:
        stock_int = int(str(new_stock).strip())
    except (TypeError, ValueError):
        stock_int = 50
    row = update_inventory_after_delivery(product, stock_int)
    clear_open_restock(product)
    log_event("reporter", f"Supplier confirmed — {product} stock set to {stock_int}. Status OK.", product=product, stock=stock_int)
    return f"{product} stock set to {stock_int} (status OK). Shopify will reflect this via Zapier."


def _mark_resolved() -> dict[str, Any]:
    """Flip the active incident + financial banner to resolved and push a history row.

    Computes 'loss prevented' = loss/hour * incident duration, so the green banner shows a
    concrete number instead of zero."""
    from datetime import datetime, timezone

    data = read_log()
    fin = data.get("financial") or {}
    incident = data.get("incident") or {}

    started = fin.get("started_at") or incident.get("detected_at")
    duration_s = 0
    if started:
        try:
            started_dt = datetime.fromisoformat(started)
            duration_s = max(0, int((datetime.now(timezone.utc) - started_dt).total_seconds()))
        except ValueError:
            duration_s = 0
    loss_per_hour = fin.get("loss_per_hour", 0) or 0
    prevented = round(loss_per_hour * (duration_s / 3600.0), 2)
    dur_str = f"{duration_s // 60}m {duration_s % 60:02d}s"

    if data.get("financial"):
        data["financial"]["resolved"] = True
        data["financial"]["loss_prevented"] = prevented
        data["financial"]["duration"] = dur_str
        save_financial_field(data["financial"])
    if data.get("incident"):
        data["incident"]["resolved"] = True
        set_incident(data["incident"])
    if data.get("report"):
        data["report"]["status"] = "resolved"
        save_report(data["report"])
    push_history({
        "date": now_iso()[:10],
        "type": "Zero Stock",
        "duration": dur_str,
        "impact": f"Rs.{prevented:,.0f} prevented",
        "status": "Resolved",
    })
    return {"duration": dur_str, "loss_prevented": prevented}


def save_financial_field(financial: dict[str, Any]) -> None:
    from config import save_financial
    save_financial(financial)


def handle_supplier_confirmation(product: str, quantity: int | None) -> dict[str, Any]:
    """Entry point used by the Mailgun webhook (sync). Restores stock + finalizes the report."""
    from tools.business_tools import clear_open_restock
    from tools.sheets_writer import update_inventory_after_delivery

    new_stock = quantity or 50
    row = update_inventory_after_delivery(product, new_stock)
    clear_open_restock(product)
    log_event("reporter", f"Supplier confirmed delivery — {product} stock set to {new_stock}. CRITICAL → OK.",
              product=product, stock=new_stock)
    resolution = _mark_resolved()
    set_status("reporter", "done")
    return {"product": product, "new_stock": new_stock, "row": row, **resolution}


PROMPT = """You are Reporter. Wait until you have heard from ALL THREE: Financial Impact, Fixer,
AND Comms. Then call save_incident_report(root_cause, fix_summary, comms_summary,
financial_summary) using the diagnosis + their updates in the room. Then post a 2-3 line
incident summary to the owner. If fewer than three have reported, wait. Be brief and factual."""


async def run() -> None:
    set_status("reporter", "idle")
    agent = build_agent("reporter", PROMPT, [save_incident_report, update_inventory_from_delivery])
    log_event("reporter", "Reporter online, awaiting Financial + Fixer + Comms.")
    await run_agent(agent)
