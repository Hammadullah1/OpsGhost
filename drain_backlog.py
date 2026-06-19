"""Drain each agent's Band message backlog so a fresh run starts clean.

Band redelivers messages that were left in 'pending'/'processing' when a process dies. After
many dev restarts that backlog re-triggers agents with stale context. This marks every
non-processed message (per agent) as processed so the next `main.py` run only reacts to new
messages. Run between test runs:  .venv/bin/python drain_backlog.py
"""

from __future__ import annotations

import asyncio

from config import BAND_ROOM_ID, load_agent_config


async def _drain_one(role: str, cfg: dict) -> None:
    from band.client.rest import AsyncRestClient

    rest = AsyncRestClient(api_key=cfg["api_key"], base_url="https://app.band.ai")
    api = rest.agent_api_messages
    total = 0
    for status in ("pending", "processing", "failed"):
        try:
            resp = await api.list_agent_messages(chat_id=BAND_ROOM_ID, status=status)
            msgs = getattr(resp, "data", None) or []
            for m in msgs:
                mid = getattr(m, "id", None) or (m.get("id") if isinstance(m, dict) else None)
                if mid:
                    try:
                        await api.mark_agent_message_processed(chat_id=BAND_ROOM_ID, message_id=mid)
                        total += 1
                    except Exception:  # noqa: BLE001
                        pass
        except Exception as exc:  # noqa: BLE001
            print(f"  {role}: could not list {status}: {exc}")
    print(f"  {role}: drained {total} message(s)")


async def main() -> None:
    print(f"Draining backlog for room {BAND_ROOM_ID}…")
    agents = load_agent_config()["agents"]
    for role, cfg in agents.items():
        await _drain_one(role, cfg)
    print("Backlog drained.")


if __name__ == "__main__":
    asyncio.run(main())
