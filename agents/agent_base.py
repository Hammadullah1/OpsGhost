"""Shared wiring for the reactive Band agents.

All agents except Watchdog follow the same shape (Band SDK README):

    adapter = LangGraphAdapter(llm=ChatGroq(...), additional_tools=[...], prompt=...)
    agent = Agent.create(adapter=adapter, agent_id=..., api_key=...)
    await agent.run()

They sit in one shared Band room and drive each other with @mentions. Their custom tools
do the real work (read data, send email, write the sheet) and log to incident_log.json so
the dashboard reflects activity. This module centralizes the LLM + adapter construction.
"""

from __future__ import annotations

from typing import Any, Sequence

from config import GROQ_API_KEY, GROQ_MODEL, load_agent_config

# Imports from band/langchain are deliberately lazy (inside functions) so the project can be
# explored / unit-tested without the heavy SDK installed.


def build_groq_llm(api_key: str | None = None):
    from langchain_groq import ChatGroq  # type: ignore

    # Each agent uses its OWN Groq key (its own per-org daily/minute budget) so one agent's
    # usage can't exhaust the whole chain — falls back to the shared .env key if unset.
    # max_retries makes the client wait out Groq's free-tier per-minute (TPM) 429s — it honors
    # the Retry-After and retries rather than failing the agent's turn, so brief bursts pause
    # and resume instead of dropping the message.
    return ChatGroq(model=GROQ_MODEL, api_key=api_key or GROQ_API_KEY, temperature=0.2, max_retries=6)


def build_agent(role_key: str, prompt: str, tools: Sequence[Any]):
    """Create a Band Agent for one of the reactive roles (investigator/fixer/comms/reporter)."""
    from band import Agent  # type: ignore
    from band.adapters import LangGraphAdapter  # type: ignore
    from langgraph.checkpoint.memory import InMemorySaver  # type: ignore

    cfg = load_agent_config()["agents"][role_key]
    adapter = LangGraphAdapter(
        llm=build_groq_llm(cfg.get("groq_key")),  # this agent's own Groq budget
        checkpointer=InMemorySaver(),
        additional_tools=list(tools),
        custom_section=prompt,  # per-agent instructions appended to the default prompt template
    )
    return Agent.create(adapter=adapter, agent_id=cfg["agent_id"], api_key=cfg["api_key"])


async def run_agent(agent) -> None:
    """Run an agent via the context-manager lifecycle (start → run_forever → stop).

    We deliberately use `async with` + `run_forever()` rather than `agent.run()`: `run()`
    registers process-global SIGINT/SIGTERM handlers, and with five agents in one event loop
    those registrations stomp each other and trigger spurious graceful shutdowns. The context
    manager path does start/stop without claiming the process signals — so the fleet stays up,
    and main.py's supervisor owns reconnection.
    """
    async with agent:
        await agent.run_forever()


def agent_name(role_key: str) -> str:
    return load_agent_config()["agents"][role_key]["name"]


def agent_handle(role_key: str) -> str:
    """The @handle Band resolves to a real structured mention (e.g. @user/reporter)."""
    return load_agent_config()["agents"][role_key]["handle"]


def post_mention(from_role: str, to_role: str, text: str) -> dict:
    """Post a message into the shared room with a STRUCTURED @mention to `to_role`, via REST.

    LLMs (even 70B) intermittently type the mention as literal '@[[uuid]]' text and leave the
    structured `mentions` field empty, so Band never delivers it. Doing the mention ourselves
    through create_agent_chat_message guarantees the next agent is actually triggered — the
    same reliable pattern the Watchdog uses. Agents call this via a `notify_*` tool instead of
    relying on band_send_message."""
    import asyncio

    from band.client.rest import (  # type: ignore
        AsyncRestClient,
        ChatMessageRequest,
        ChatMessageRequestMentionsItem,
    )
    from config import BAND_ROOM_ID

    agents = load_agent_config()["agents"]
    sender, target = agents[from_role], agents[to_role]
    body = f"@{target['handle'].lstrip('@')} {text}"

    async def _send():
        rest = AsyncRestClient(api_key=sender["api_key"], base_url="https://app.band.ai")
        return await rest.agent_api_messages.create_agent_chat_message(
            chat_id=BAND_ROOM_ID,
            message=ChatMessageRequest(
                content=body,
                mentions=[ChatMessageRequestMentionsItem(
                    id=target["agent_id"], handle=target["handle"], name=target["name"])],
            ),
        )

    try:
        # We're inside a running event loop (agent runtime); use a fresh loop in a thread.
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
            return ex.submit(lambda: asyncio.run(_send())).result(timeout=20) or {"ok": True}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": str(exc)}
