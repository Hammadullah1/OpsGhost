"""Agent 1 — Watchdog.

The always-on silent monitor. Unlike the other agents it is *proactive*: it runs a 60s
loop, scans the business via the anomaly detector, and the moment something crosses a
threshold it posts a message into the shared Band room @mentioning the Investigator with
full context (numbers, affected products, affected customer emails) so the Investigator
never has to re-scan.

It also watches for trigger_scan.flag (created by the dashboard "Inject Anomaly" button)
to fire an immediate scan during the live demo.
"""

from __future__ import annotations

import asyncio

from agents.agent_base import agent_name
from config import (
    BAND_ROOM_ID,
    DEMO_MODE,
    TRIGGER_FLAG,
    load_agent_config,
    log_event,
    set_status,
)
from tools.anomaly_detector import check_all_anomalies

SCAN_INTERVAL = 60  # seconds
_already_fired = False  # avoid spamming the same incident every cycle


def _format_anomaly_report(anomalies: list[dict]) -> str:
    """Build the @mention message body the Investigator receives. Kept short on purpose —
    every token here is re-read by each downstream agent, so we summarize rather than dump."""
    lines = [f"@{agent_name('investigator')} ANOMALY DETECTED — find root cause.", ""]
    for a in anomalies:
        lines.append(f"• [{a['severity'].upper()}] {a['detail']}")
        if a["type"] == "orders":
            lines.append(f"    {a['failed_count']}/{a['total']} orders failed ({a['failure_rate']:.0%}); by product: {a.get('by_product')}")
    lines.append("\nInvestigate and route to Fixer + Comms.")
    return "\n".join(lines)


async def _send_to_room(text: str) -> None:
    """Proactively post the anomaly alert into the shared room, @mentioning Investigator.

    Band's high-level chat tools are turn-scoped (they fire during a reaction). The Watchdog
    is a proactive monitor, so it posts directly through the REST client the SDK uses under
    the hood: rest.agent_api_messages.create_agent_chat_message(chat_id, message). The mention
    targets the Investigator by its configured agent_id (mentions require an id)."""
    from band.client.rest import (  # type: ignore
        AsyncRestClient,
        ChatMessageRequest,
        ChatMessageRequestMentionsItem,
    )

    agents = load_agent_config()["agents"]
    wd, inv = agents["watchdog"], agents["investigator"]
    if not BAND_ROOM_ID:
        log_event("watchdog", "BAND_ROOM_ID not set; cannot post to Band room.", level="warn")
        return
    try:
        rest = AsyncRestClient(api_key=wd["api_key"], base_url="https://app.band.ai")
        await rest.agent_api_messages.create_agent_chat_message(
            chat_id=BAND_ROOM_ID,
            message=ChatMessageRequest(
                content=text,
                mentions=[ChatMessageRequestMentionsItem(id=inv["agent_id"], handle=inv["handle"], name=inv["name"])],
            ),
        )
    except Exception as exc:  # noqa: BLE001 — demo resilience: never let the loop die
        log_event("watchdog", f"(send fallback) could not post to Band room: {exc}", level="warn")


def _scan_once() -> list[dict]:
    log_event("watchdog", "Scanning business metrics (inventory, orders, tickets, cashflow)…")
    anomalies = check_all_anomalies()
    if anomalies:
        critical = [a for a in anomalies if a["severity"] == "critical"]
        summary = f"{len(anomalies)} anomalies ({len(critical)} critical)"
        log_event("watchdog", f"ANOMALY DETECTED — {summary}", level="alert", anomalies=anomalies)
    else:
        log_event("watchdog", "All metrics healthy. No action needed.")
        set_status("watchdog", "idle")
    return anomalies


async def run() -> None:
    """Loop forever scanning + firing on anomalies.

    The Watchdog is proactive, not reactive: it doesn't need an LLM adapter or a live websocket.
    It posts its anomaly alert into the room through the REST client (see _send_to_room), which
    is exactly how a monitor should behave — and it sidesteps the multi-agent signal-handler
    issue entirely by not holding an Agent runtime."""
    global _already_fired
    log_event("watchdog", "Watchdog online. Monitoring metrics; posts alerts to Band via REST.")

    # The loop polls the inject flag every 2s so the dashboard button is responsive, but it
    # only SCANS + FIRES on (a) a manual inject, or (b) the slow heartbeat. Once it has fired
    # for an active incident it stays quiet until /clear resets the log — this is what keeps
    # us comfortably under Groq's per-minute token budget during a live demo.
    elapsed = 0
    while True:
        fire = False
        if TRIGGER_FLAG.exists():
            TRIGGER_FLAG.unlink(missing_ok=True)
            _already_fired = False  # manual injection starts a fresh incident
            fire = True
            log_event("watchdog", "Manual scan triggered (Inject Anomaly).")
        elif elapsed >= SCAN_INTERVAL:
            elapsed = 0
            fire = not _already_fired  # heartbeat scan, but don't re-fire an open incident

        if fire:
            anomalies = _scan_once()
            if anomalies and not _already_fired:
                _already_fired = True
                # Buzz the owner's phone FIRST — "we caught it, we're fixing it" — then start
                # the agent chain. This is the 2AM WhatsApp moment.
                _fire_whatsapp(anomalies)
                message = _format_anomaly_report(anomalies)
                await _send_to_room(message)
                log_event("watchdog", f"@{agent_name('investigator')} notified with full anomaly context.")

        await asyncio.sleep(2)
        elapsed += 2


def _fire_whatsapp(anomalies: list[dict]) -> None:
    """Send the owner the anomaly WhatsApp (simulate-mode safe). Uses the first active business."""
    try:
        from connectors.whatsapp_sender import send_anomaly_alert
        from config import load_businesses

        businesses = [b for b in load_businesses() if b.get("active")]
        business = businesses[0] if businesses else {"name": "Your business", "whatsapp": ""}
        send_anomaly_alert(business, anomalies)
    except Exception as exc:  # noqa: BLE001 — alert must never break the loop
        log_event("watchdog", f"(whatsapp fallback) {exc}", level="warn")
