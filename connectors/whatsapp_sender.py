"""Twilio WhatsApp alerts — the 2AM phone buzz.

When Watchdog detects an anomaly it fires a WhatsApp to the owner *before* the agent chain
even starts, so the owner sees "we caught it, we're fixing it" on their phone.

Simulate-mode fallback: with no Twilio creds (or DEMO_MODE), the message is logged + saved
but not actually sent — so the whole flow runs without a Twilio account. The moment
TWILIO_ACCOUNT_SID/AUTH_TOKEN are set in .env, real WhatsApp messages go out.
"""

from __future__ import annotations

from typing import Any

from config import (
    DEMO_MODE,
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_WHATSAPP_FROM,
    log_event,
)


def _twilio_configured() -> bool:
    return bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN)


def send_whatsapp(to_number: str, body: str) -> dict[str, Any]:
    """Send a WhatsApp message via Twilio. Returns a status dict; never raises (demo-safe)."""
    to = to_number if to_number.startswith("whatsapp:") else f"whatsapp:{to_number}"

    if DEMO_MODE or not _twilio_configured() or not to_number:
        return {"delivered": "simulated", "to": to_number, "body": body}

    try:
        from twilio.rest import Client  # type: ignore

        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        msg = client.messages.create(from_=TWILIO_WHATSAPP_FROM, to=to, body=body)
        return {"delivered": True, "sid": msg.sid, "to": to_number}
    except Exception as exc:  # noqa: BLE001 — never let an alert failure break the chain
        return {"delivered": False, "error": str(exc), "to": to_number}


def send_anomaly_alert(business: dict[str, Any], anomalies: list[dict]) -> dict[str, Any]:
    """Compose + send the 'we caught it' WhatsApp for a detected incident."""
    critical = [a for a in anomalies if a.get("severity") == "critical"]
    headline = critical[0]["detail"] if critical else (anomalies[0]["detail"] if anomalies else "Anomaly detected")
    body = (
        f"🚨 OpsGhost Alert — {business.get('name', 'Your business')}\n"
        f"{headline}\n"
        f"{len(anomalies)} issue(s) detected ({len(critical)} critical).\n"
        f"OpsGhost is investigating and resolving now. "
        f"You'll get a full report when done."
    )
    result = send_whatsapp(business.get("whatsapp", ""), body)
    log_event("watchdog", f"WhatsApp alert → {business.get('whatsapp', 'owner')} ({result.get('delivered')})", channel="whatsapp")
    return {"body": body, "result": result}
