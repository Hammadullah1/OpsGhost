"""Create a fresh Band room with all 5 agents — no stale backlog.

The dev room accumulates Band's message-recovery backlog across restarts, which re-triggers
agents with stale context. This spins up a clean room (via Watchdog's REST client) and adds
the other four agents as participants, then prints the new room id to put in .env as
BAND_ROOM_ID.  Run:  .venv/bin/python create_room.py
"""

from __future__ import annotations

import asyncio

from config import load_agent_config


async def main() -> None:
    from band.client.rest import AsyncRestClient, ChatRoomRequest, ParticipantRequest

    agents = load_agent_config()["agents"]
    wd = agents["watchdog"]
    rest = AsyncRestClient(api_key=wd["api_key"], base_url="https://app.band.ai")

    resp = await rest.agent_api_chats.create_agent_chat(chat=ChatRoomRequest())
    chat = getattr(resp, "data", resp)
    room_id = getattr(chat, "id", None) or (chat.get("id") if isinstance(chat, dict) else None)
    print("Created room:", room_id)

    # Add the other agents (Watchdog is implicitly the creator/participant).
    for role in ("investigator", "financial", "fixer", "comms", "reporter"):
        aid = agents[role]["agent_id"]
        try:
            await rest.agent_api_participants.add_agent_chat_participant(
                chat_id=room_id,
                participant=ParticipantRequest(participant_id=aid, role="member"),
            )
            print(f"  added {role}")
        except Exception as exc:  # noqa: BLE001
            print(f"  could not add {role}: {exc}")

    print("\nSet this in .env:")
    print(f"BAND_ROOM_ID={room_id}")


if __name__ == "__main__":
    asyncio.run(main())
