"""Start all 5 OpsGhost agents simultaneously.

    uv run python main.py

Each agent's run() is wrapped so one failing connection cannot kill the others
(asyncio.gather would otherwise propagate the first exception). Each wrapper retries the
connection with backoff so a transient Band websocket drop self-heals.
"""

from __future__ import annotations

import asyncio
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("opsghost.main")

from agents import (
    comms_agent,
    financial_agent,
    fix_agent,
    investigator_agent,
    report_agent,
    watchdog_agent,
)
from config import DEMO_MODE, log_event

AGENTS = {
    "watchdog": watchdog_agent.run,
    "investigator": investigator_agent.run,
    "financial": financial_agent.run,
    "fixer": fix_agent.run,
    "comms": comms_agent.run,
    "reporter": report_agent.run,
}


async def _supervise(name: str, run_coro_factory) -> None:
    """Run one agent forever, isolating + retrying its failures.

    Each agent's run() owns its own start/run_forever/stop lifecycle. We supervise here so a
    websocket drop on one agent reconnects that agent only, without taking down the fleet.
    """
    # Band supersedes an agent's old websocket when a new one connects and rate-limits rapid
    # reconnects, so we start with a generous delay (≥15s) and back off further. Reconnecting
    # too fast triggers "reconnect rate-limited after recent supersede" and a churn spiral.
    backoff = 15
    while True:
        try:
            log.info("Starting agent: %s", name)
            await run_coro_factory()
            log.warning("Agent %s exited; reconnecting in %ss", name, backoff)
            log_event(name, "connection dropped; reconnecting", level="warn")
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            log.exception("Agent %s crashed: %s", name, exc)
            log_event(name, f"crashed: {exc}; retrying in {backoff}s", level="error")
        await asyncio.sleep(backoff)
        backoff = min(backoff * 2, 60)


async def main() -> None:
    log.info("OpsGhost starting — DEMO_MODE=%s — launching %d agents", DEMO_MODE, len(AGENTS))
    await asyncio.gather(*[_supervise(name, fn) for name, fn in AGENTS.items()])


def _acquire_singleton_lock() -> None:
    """Refuse to start if another fleet is already running.

    Two fleets connecting as the same agents make Band supersede each other's websockets in an
    endless reconnect spiral. A PID-file lock guarantees exactly one fleet per machine.
    """
    import os

    from config import ROOT

    lock = ROOT / "opsghost.fleet.pid"
    if lock.exists():
        try:
            old = int(lock.read_text().strip())
            os.kill(old, 0)  # raises if not running
            log.error("A fleet is already running (pid %s). Refusing to start a duplicate. "
                      "Stop it first: kill %s", old, old)
            raise SystemExit(1)
        except (ValueError, ProcessLookupError):
            pass  # stale lock; overwrite
    lock.write_text(str(os.getpid()))

    import atexit
    atexit.register(lambda: lock.unlink(missing_ok=True))


if __name__ == "__main__":
    _acquire_singleton_lock()
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("OpsGhost stopped.")
