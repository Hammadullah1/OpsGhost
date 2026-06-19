# OpsGhost 🪦

**The autonomous business operations system.** Six AI agents that silently monitor a
business 24/7 and, the moment something breaks, **detect → investigate → quantify → fix →
communicate → report** — with zero human clicks.

> Built for Band Hackathon 2026 · Team Los Santos Coders

A product goes to 0 stock at 2AM. Watchdog notices within 60s and **buzzes the owner's
WhatsApp**, Investigator finds the root cause, Financial Impact calculates the money bleeding
out, Fixer emails the supplier a real purchase order, Comms apologizes to every affected
customer, Reporter compiles the incident report — and when the supplier confirms dispatch,
inventory is restored automatically. The owner wakes up to a *solved* problem.

---

## Architecture

```
Watchdog ──WhatsApp alert──▶ owner's phone
   │  ──@mention──▶ Investigator
   │                    │
   │        ┌───────────┼───────────────┐
   │        ▼           ▼                ▼   (all three in parallel)
   │   Financial      Fixer            Comms
   │  (loss/hour)  (real PO email)  (apology emails)
   │        └───────────┼────────────────┘
   │                    ▼
   │                 Reporter  ◀── waits for all 3 ── compiles full report → owner
   │                    │
   └ supplier reply ──Mailgun webhook──▶ FastAPI ──▶ writes Sheet ──▶ inventory restored
```

All six agents share one Band room and drive each other with `@mentions` (by handle, so Band
delivers them as real structured mentions). Every action is logged to
`events/incident_log.json`, which the React dashboard polls every 2 seconds.

| Agent | Role | Key tools |
|-------|------|-----------|
| **Watchdog** | 60s loop; scans all metrics; WhatsApp alert + fires chain | `check_all_anomalies`, `send_anomaly_alert` |
| **Investigator** | One unified root cause from real data | `run_full_investigation` |
| **Financial Impact** | Revenue at risk, loss/hour, 24h projection | `calculate_financial_impact` |
| **Fixer** | Real supplier PO + incident ticket | `create_restock_order`, `create_incident_ticket` |
| **Comms** | Real customer apologies + team alert | `draft_customer_apology`, `draft_internal_alert` |
| **Reporter** | Compiles report (incl. financials); closes inventory loop | `save_incident_report`, `update_inventory_from_delivery` |

## Frontend (4 screens)

A React + Vite + Tailwind app (`dashboard/`) with React Router:

- **Landing** (`/`) — hero + live stats from `/stats`.
- **Onboarding** (`/onboarding`) — 3-step no-code signup: business info → connect Google Sheet
  (validated via `/validate-sheet`) → choose monitors. Posts to `/onboard`.
- **Dashboard** (`/dashboard/:businessId`) — the demo screen: live **financial-impact banner**
  (revenue-at-risk counts up in real time), 6 agent status cards, event feed, incident panel,
  health metrics (Recharts), incident history, and an **Inject Anomaly** button.
- **Incident Report** (`/report/:reportId`) — full report: exec summary, financial impact,
  timeline, root cause, actions, communications, prevention recommendations.

---

## Quick start (DEMO_MODE — no keys needed)

`DEMO_MODE` is **on by default**: connectors return baked-in demo data (Wireless Headphones at
0 stock) and emails / sheet-writes are simulated but still logged and saved as artifacts. This
runs the entire agent chain so you can develop and demo the dashboard without any account.

> Requires **Python 3.11+** (Band SDK) and **uv**. Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`

```bash
# 1. Backend deps
uv sync                       # installs from pyproject.toml

# 2. Config (demo mode works with the example files as-is)
cp .env.example .env
cp agent_config.example.yaml agent_config.yaml

# 3. Run the API server (dashboard data source)
uv run uvicorn api_server:app --host 0.0.0.0 --port 8000

# 4. In another terminal: the dashboard
cd dashboard && npm install && npm run dev      # http://localhost:3000
```

Open the dashboard and click **Inject Anomaly** — watch the five cards light up and the
incident report appear. To run the live agents on Band too: `uv run python main.py`.

---

## Going live (real integrations)

Set `OPSGHOST_DEMO_MODE=false` in `.env`, then wire up each service:

1. **Band** (app.band.ai) — create 5 remote agents (Watchdog, Investigator, Fixer, Comms,
   Reporter), add all 5 to one room. Put their UUIDs/keys in `agent_config.yaml` and the room
   id in `BAND_ROOM_ID`. The `name:` fields **must** match the registered agent names exactly.
2. **Groq** (console.groq.com) — free key → `GROQ_API_KEY`. Model `llama-3.3-70b-versatile`.
3. **Google Sheets** — service account JSON → `GOOGLE_SERVICE_ACCOUNT_JSON`; share the sheet
   with the service-account email; set `GOOGLE_SHEET_ID`. Columns:
   `Product | Stock | Threshold | Supplier Email | Status | Last Updated`.
4. **Shopify** dev store + **Zapier** — Zap 1 Shopify→Sheet, Zap 2 Sheet→Shopify.
5. **SendGrid** (free, 100/day) — verify a sender → `SENDGRID_API_KEY`, `SENDGRID_FROM_EMAIL`.
6. **Mailgun** inbound — point the route at `https://<ngrok-id>.ngrok-free.app/webhooks/mailgun-inbound`.
7. **ngrok** — `ngrok http 8000` (webhook) and/or `ngrok http 3000` (submission URL).

---

## Project layout

```
opsghost/
├── config.py              shared env + incident-log helpers
├── main.py                starts all 5 agents (asyncio.gather + crash isolation)
├── api_server.py          FastAPI: /events /status /inject-anomaly /clear /inventory + webhook
├── connectors/            google_sheets · shopify_connector · email_receiver (Mailgun)
├── tools/                 business_tools · anomaly_detector · email_tools · sheets_writer
├── agents/                watchdog · investigator · fix · comms · report · agent_base
├── events/                incident_log.json + fix_actions/ communications/ reports/
└── dashboard/             Vite + React + Tailwind live dashboard
```

## Team split

- **M1 — Agents:** `agents/`, `main.py`, Band registration, Groq.
- **M2 — Integration:** `connectors/`, `tools/email_tools.py`, `tools/sheets_writer.py`, Shopify/Zapier/SendGrid/Mailgun.
- **M3 — Product:** `dashboard/`, `api_server.py`, demo data, pitch deck, demo video.

## Troubleshooting

- **Groq 30 req/min** — burst of 5 agents can hit it; agents are concise to stay under it.
- **Band @mentions** — all 5 in the same room, exact names, live websocket.
- **One agent crashing** — `main.py` isolates + retries each agent independently.
- **Dashboard blank** — confirm the API server is up on :8000; the dev server proxies `/events`.
- **Reporter never fires** — it waits for both Fixer and Comms; the Mailgun path can still
  close the loop independently.
