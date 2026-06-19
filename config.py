"""Shared configuration + event-log helpers for OpsGhost.

Every agent and the API server import from here so there is one source of truth for
paths, the agent roster, and the incident log that the React dashboard polls.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

# ─── Paths ───
EVENTS_DIR = ROOT / "events"
INCIDENT_LOG = EVENTS_DIR / "incident_log.json"
FIX_ACTIONS_DIR = EVENTS_DIR / "fix_actions"
COMMS_DIR = EVENTS_DIR / "communications"
REPORTS_DIR = EVENTS_DIR / "reports"
TRIGGER_FLAG = ROOT / "trigger_scan.flag"

for _d in (EVENTS_DIR, FIX_ACTIONS_DIR, COMMS_DIR, REPORTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ─── Env ───
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
BAND_ROOM_ID = os.getenv("BAND_ROOM_ID", "")
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "opsghost@example.com")
SENDGRID_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", "OpsGhost")
GOOGLE_SERVICE_ACCOUNT_JSON = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "google_service_account.json")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_SHEET_TAB = os.getenv("GOOGLE_SHEET_TAB", "Inventory")
SUPPLIER_EMAIL = os.getenv("SUPPLIER_EMAIL", "supplier-demo@example.com")
TEAM_ALERT_EMAIL = os.getenv("TEAM_ALERT_EMAIL", "team-demo@example.com")
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# Twilio WhatsApp (simulate-mode fallback when unset — alerts are still logged).
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")  # Twilio sandbox
OWNER_WHATSAPP = os.getenv("OWNER_WHATSAPP", "")  # default demo owner number

# When True, connectors return baked-in demo data and emails/sheet-writes are simulated
# (still logged + saved as artifacts). Lets the full agent chain run end-to-end before any
# real account is wired up. Set OPSGHOST_DEMO_MODE=false once real keys are in place.
DEMO_MODE = os.getenv("OPSGHOST_DEMO_MODE", "true").lower() in ("1", "true", "yes")

AGENT_KEYS = ("watchdog", "investigator", "financial", "fixer", "comms", "reporter")

# ─── Multi-tenant business store ───
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(exist_ok=True)
BUSINESSES_FILE = DATA_DIR / "businesses.json"


def load_agent_config() -> dict[str, Any]:
    """Load agent_config.yaml (falls back to the example so the chain can dry-run)."""
    path = ROOT / "agent_config.yaml"
    if not path.exists():
        path = ROOT / "agent_config.example.yaml"
    with open(path) as f:
        return yaml.safe_load(f) or {}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ─── Incident log (the dashboard's data source) ───
_log_lock = threading.Lock()


def _read_log() -> dict[str, Any]:
    if not INCIDENT_LOG.exists():
        return _empty_log()
    try:
        data = json.loads(INCIDENT_LOG.read_text())
        # backfill new keys for older logs
        data.setdefault("financial", None)
        data.setdefault("report", None)
        data.setdefault("incident", None)
        data.setdefault("history", _seed_history())
        return data
    except (json.JSONDecodeError, OSError):
        return _empty_log()


def _empty_log() -> dict[str, Any]:
    return {
        "events": [],
        "status": _default_status(),
        "financial": None,   # live revenue-at-risk numbers from Financial Impact agent
        "report": None,      # final compiled report
        "incident": None,    # current active incident summary (for the incident panel)
        "history": _seed_history(),
    }


def _seed_history() -> list[dict[str, Any]]:
    """Pre-loaded historical incidents so the dashboard history table isn't empty for demos."""
    return [
        {"date": "June 12", "type": "Zero Stock", "duration": "4m 02s", "impact": "Rs.9,800 prevented", "status": "Resolved"},
        {"date": "June 13", "type": "Order Failures", "duration": "2m 51s", "impact": "Rs.15,200 prevented", "status": "Resolved"},
        {"date": "June 13", "type": "Cashflow Risk", "duration": "5m 12s", "impact": "Rs.3,400 prevented", "status": "Resolved"},
    ]


def _default_status() -> dict[str, str]:
    # idle | working | done
    return {a: "idle" for a in AGENT_KEYS}


def _write_log(data: dict[str, Any]) -> None:
    INCIDENT_LOG.write_text(json.dumps(data, indent=2))


def log_event(agent: str, message: str, *, level: str = "info", **extra: Any) -> None:
    """Append an event and mark the agent 'working'. Thread/async-safe via a lock."""
    with _log_lock:
        data = _read_log()
        event = {
            "ts": now_iso(),
            "agent": agent,
            "level": level,
            "message": message,
        }
        if extra:
            event["data"] = extra
        data.setdefault("events", []).append(event)
        if agent in AGENT_KEYS:
            data.setdefault("status", _default_status())[agent] = "working"
        _write_log(data)


def set_status(agent: str, status: str) -> None:
    with _log_lock:
        data = _read_log()
        data.setdefault("status", _default_status())[agent] = status
        _write_log(data)


def save_report(report: dict[str, Any]) -> None:
    with _log_lock:
        data = _read_log()
        data["report"] = report
        _write_log(data)


def save_financial(financial: dict[str, Any]) -> None:
    """Store the Financial Impact agent's numbers; the dashboard banner reads these."""
    with _log_lock:
        data = _read_log()
        data["financial"] = financial
        _write_log(data)


def set_incident(incident: dict[str, Any] | None) -> None:
    """Set/clear the current active incident summary (for the incident panel)."""
    with _log_lock:
        data = _read_log()
        data["incident"] = incident
        _write_log(data)


def push_history(entry: dict[str, Any]) -> None:
    """Prepend a resolved incident to the history table."""
    with _log_lock:
        data = _read_log()
        data.setdefault("history", []).insert(0, entry)
        _write_log(data)


def reset_log() -> None:
    """Clear the incident log + reset all agents to idle (dashboard /clear button).

    History is preserved across clears so the demo's incident-history table stays populated."""
    with _log_lock:
        prev = _read_log()
        fresh = _empty_log()
        fresh["history"] = prev.get("history", _seed_history())
        _write_log(fresh)


def read_log() -> dict[str, Any]:
    with _log_lock:
        return _read_log()


# ─── Businesses (multi-tenant) ───
_biz_lock = threading.Lock()


def _seed_businesses() -> list[dict[str, Any]]:
    """One pre-registered demo business so the dashboard + landing stats aren't empty."""
    return [
        {
            "id": "BIZ-001",
            "name": "Ahmed's Electronics",
            "owner_name": "Ahmed",
            "whatsapp": OWNER_WHATSAPP or "+923001234567",
            "email": "ahmed@shop.com",
            "sheet_id": GOOGLE_SHEET_ID or "demo",
            "business_type": "Online Store",
            "monitors": ["stock", "orders", "tickets", "cashflow"],
            "alert_channels": ["whatsapp", "email"],
            "scan_seconds": 60,
            "active": True,
            "created_at": now_iso(),
        }
    ]


def load_businesses() -> list[dict[str, Any]]:
    with _biz_lock:
        if not BUSINESSES_FILE.exists():
            seed = _seed_businesses()
            BUSINESSES_FILE.write_text(json.dumps(seed, indent=2))
            return seed
        try:
            return json.loads(BUSINESSES_FILE.read_text())
        except (json.JSONDecodeError, OSError):
            return _seed_businesses()


def get_business(business_id: str) -> dict[str, Any] | None:
    return next((b for b in load_businesses() if b["id"] == business_id), None)


def save_business(business: dict[str, Any]) -> dict[str, Any]:
    """Insert or update a business by id; returns the saved record."""
    with _biz_lock:
        businesses = []
        if BUSINESSES_FILE.exists():
            try:
                businesses = json.loads(BUSINESSES_FILE.read_text())
            except (json.JSONDecodeError, OSError):
                businesses = []
        businesses = [b for b in businesses if b["id"] != business["id"]]
        businesses.append(business)
        BUSINESSES_FILE.write_text(json.dumps(businesses, indent=2))
        return business


def next_business_id() -> str:
    existing = load_businesses()
    return f"BIZ-{len(existing) + 1:03d}"
