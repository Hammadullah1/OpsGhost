"""FastAPI server for the React frontend + Mailgun inbound webhook.

    uv run uvicorn api_server:app --host 0.0.0.0 --port 8000

Dashboard / demo:
  GET  /events                         -> {events, status, financial, report, incident, history}
  GET  /status                         -> per-agent status only
  POST /inject-anomaly                 -> creates trigger_scan.flag so Watchdog fires immediately
  POST /clear                          -> reset the incident log (history preserved)
  GET  /inventory                      -> current sheet snapshot
  GET  /stats                          -> landing-page live stats
Multi-tenant MVP:
  POST /onboard                        -> register a business, start monitoring
  GET  /validate-sheet?url=...         -> validate a Google Sheet link + columns
  GET  /businesses                     -> list businesses
  GET  /businesses/{id}/dashboard      -> full dashboard payload for a business
  GET  /businesses/{id}/report/{rid}   -> a specific saved incident report
Webhook:
  POST /webhooks/mailgun-inbound       -> supplier reply closes the loop
"""

from __future__ import annotations

import json
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config import (
    REPORTS_DIR,
    TRIGGER_FLAG,
    get_business,
    load_businesses,
    next_business_id,
    now_iso,
    read_log,
    reset_log,
    save_business,
)
from connectors.email_receiver import router as webhook_router

app = FastAPI(title="OpsGhost API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(webhook_router)


# ─── Health / demo ───
@app.get("/health")
def health() -> dict:
    return {"ok": True, "ts": now_iso()}


@app.get("/events")
def events() -> dict:
    return read_log()


@app.get("/status")
def status() -> dict:
    return read_log().get("status", {})


@app.post("/inject-anomaly")
def inject_anomaly() -> dict:
    TRIGGER_FLAG.write_text(now_iso())
    return {"ok": True, "message": "Anomaly injected — Watchdog will fire on its next tick."}


@app.post("/clear")
def clear() -> dict:
    reset_log()
    TRIGGER_FLAG.unlink(missing_ok=True)
    return {"ok": True, "message": "Incident log cleared; agents reset to idle (history kept)."}


@app.get("/inventory")
def inventory() -> dict:
    from connectors.google_sheets import read_sheet

    return {"rows": read_sheet()}


# ─── Business health metrics (computed live from the data layer) ───
def _health_metrics() -> dict:
    from connectors.google_sheets import read_sheet
    from tools.business_tools import get_cashflow, get_recent_orders, get_support_tickets

    rows = read_sheet()
    orders = get_recent_orders()
    total = len(orders) or 1
    ok = len([o for o in orders if o.get("status") == "fulfilled"])
    order_success = round(ok / total * 100)

    above = len([r for r in rows if int(r.get("Stock", 0) or 0) > int(r.get("Threshold", 0) or 0)])
    stock_health = round(above / (len(rows) or 1) * 100)

    cf = get_cashflow()
    negative = len([t for t in get_support_tickets() if t.get("sentiment") == "negative"])

    return {
        "order_success_pct": order_success,
        "stock_health_pct": stock_health,
        "cash_balance": cf.get("current_balance"),
        "cash_days_to_zero": cf.get("days_to_zero"),
        "negative_tickets": negative,
    }


@app.get("/stats")
def stats() -> dict:
    """Landing-page live counters."""
    log = read_log()
    history = log.get("history", [])
    protected = 0
    for h in history:
        m = re.search(r"([\d,]+)", h.get("impact", ""))
        if m:
            protected += int(m.group(1).replace(",", ""))
    return {
        "businesses_monitored": len([b for b in load_businesses() if b.get("active")]),
        "protected_this_week": protected,
        "incidents_resolved": len(history),
    }


# ─── Multi-tenant onboarding ───
SHEET_ID_RE = re.compile(r"/spreadsheets/d/([a-zA-Z0-9-_]+)")


def _extract_sheet_id(url_or_id: str) -> str:
    m = SHEET_ID_RE.search(url_or_id or "")
    return m.group(1) if m else (url_or_id or "").strip()


@app.get("/validate-sheet")
def validate_sheet(url: str = "") -> dict:
    """Validate a Google Sheet link is readable and has the required columns.

    In DEMO_MODE we accept any non-empty link and report the demo product count, so onboarding
    works without real Google credentials."""
    from config import DEMO_MODE
    from connectors.google_sheets import HEADERS, read_sheet

    sheet_id = _extract_sheet_id(url)
    if not sheet_id:
        return {"ok": False, "error": "Paste a valid Google Sheet link."}

    if DEMO_MODE:
        rows = read_sheet()
        return {"ok": True, "sheet_id": sheet_id, "product_count": len(rows),
                "message": f"Sheet connected successfully. Found {len(rows)} products."}

    try:
        rows = read_sheet()  # uses configured sheet; real per-tenant read is future work
        missing = [h for h in HEADERS if rows and h not in rows[0]]
        if missing:
            return {"ok": False, "error": f"Sheet is missing columns: {', '.join(missing)}"}
        return {"ok": True, "sheet_id": sheet_id, "product_count": len(rows),
                "message": f"Sheet connected successfully. Found {len(rows)} products."}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": f"Can't access your Sheet. Share it with our service account. ({exc})"}


class OnboardRequest(BaseModel):
    name: str
    owner_name: str = ""
    whatsapp: str = ""
    email: str = ""
    business_type: str = "Online Store"
    sheet_url: str = ""
    monitors: list[str] = ["stock", "orders", "tickets", "cashflow"]
    alert_channels: list[str] = ["whatsapp", "email"]
    scan_seconds: int = 60


@app.post("/onboard")
def onboard(req: OnboardRequest) -> dict:
    """Register a business and start monitoring it. Returns its id + dashboard URL."""
    business = {
        "id": next_business_id(),
        "name": req.name,
        "owner_name": req.owner_name,
        "whatsapp": req.whatsapp,
        "email": req.email,
        "business_type": req.business_type,
        "sheet_id": _extract_sheet_id(req.sheet_url),
        "monitors": req.monitors,
        "alert_channels": req.alert_channels,
        "scan_seconds": req.scan_seconds,
        "active": True,
        "created_at": now_iso(),
    }
    save_business(business)
    # The running Watchdog already monitors the configured Sheet; in the multi-tenant build
    # each business would get its own loop. For the MVP it maps onto the live demo Sheet.
    return {"ok": True, "business_id": business["id"], "dashboard_url": f"/dashboard/{business['id']}"}


@app.get("/businesses")
def businesses() -> dict:
    return {"businesses": load_businesses()}


@app.get("/businesses/{business_id}/dashboard")
def business_dashboard(business_id: str) -> dict:
    biz = get_business(business_id)
    log = read_log()
    return {
        "business": biz,
        "status": log.get("status", {}),
        "events": log.get("events", []),
        "financial": log.get("financial"),
        "incident": log.get("incident"),
        "report": log.get("report"),
        "history": log.get("history", []),
        "health": _health_metrics(),
    }


@app.get("/businesses/{business_id}/report/{report_id}")
def business_report(business_id: str, report_id: str) -> dict:
    path = REPORTS_DIR / f"{report_id}.json"
    if path.exists():
        return json.loads(path.read_text())
    # fall back to the current in-memory report
    rep = read_log().get("report")
    if rep and rep.get("id") == report_id:
        return rep
    return {"error": "report not found", "report_id": report_id}
