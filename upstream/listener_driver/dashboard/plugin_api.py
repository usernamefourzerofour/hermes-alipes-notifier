"""Test-only routes that drive the Conduit plugin's own chats on the gateway's
listener, as its features do (upstream/test_gateway_listener.py). The plugin
runs them from its Watch and voice calls, which a test can't reach without the
relay and a Watch, so these call the same code: the session API Watch jobs and
a Watch call's Local Live chat use, the Local Live chat itself, and the hidden
turn a voice call sends. Each runs off the gateway's loop, as the plugin's do.

Never install this outside the upstream harness: its routes send turns into
any chat with no sign-in check. It isn't shipped (upstream/ stays out of the
plugin's copy)."""

from __future__ import annotations

import asyncio
import sys
import threading
import time
from typing import Any, Dict, List

from fastapi import APIRouter

router = APIRouter()
WAIT_S = 60.0


def _conduit(suffix: str, marker: str) -> Any:
    """The Conduit plugin's module whose name ends with ``suffix``, as Hermes loaded it."""
    for name, module in list(sys.modules.items()):
        if name.endswith(suffix) and hasattr(module, marker):
            return module
    raise LookupError(f"no Conduit module {suffix} loaded")


class _Transport:
    """A Watch transport as the plugin's are: it names the Watch, spoken."""

    conduit_client = "conduit"
    conduit_surface = "watch"
    conduit_input = "spoken"

    def __init__(self) -> None:
        self.frames: List[Dict[str, Any]] = []
        self.seen = threading.Condition()
        self._closed = False

    def write(self, obj: Dict[str, Any]) -> bool:
        with self.seen:
            self.frames.append(obj)
            self.seen.notify_all()
        return True

    def event(self, kind: str) -> Dict[str, Any]:
        deadline = time.monotonic() + WAIT_S
        with self.seen:
            while True:
                for frame in self.frames:
                    params = frame.get("params") or {}
                    if frame.get("method") == "event" and params.get("type") == kind:
                        return params
                left = deadline - time.monotonic()
                if left <= 0:
                    raise TimeoutError(f"no {kind}; saw {[(f.get('params') or {}).get('type') for f in self.frames]}")
                self.seen.wait(left)


def _session_api_turn() -> Dict[str, Any]:
    watch_jobs = _conduit(".watch_jobs", "WATCH_JOB_TOOLS")
    server = watch_jobs._hermes_session_api()
    transport = _Transport()
    out: Dict[str, Any] = {"api": type(server).__name__}

    def rpc(rid: str, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        return server.dispatch({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}, transport)

    # Watch jobs' own shapes (watch_jobs._start_session and its approval answer).
    created = rpc("a", "session.create", {"cols": 96, "source": "desktop", "title": "Watch job"})
    out["create"] = created
    sid = (created.get("result") or {}).get("session_id")
    out["submit"] = rpc("b", "prompt.submit", {"session_id": sid, "text": "RUN the job"})
    asked = transport.event("approval.request")
    out["approval"] = asked.get("payload")
    out["viewer"] = server._sessions.get(sid) is not None
    out["respond"] = rpc("c", "approval.respond", {"session_id": sid, "choice": "deny",
                                                   "request_id": asked["payload"].get("request_id")})
    out["settled"] = transport.event("approval.cancelled").get("payload")
    out["complete"] = transport.event("message.complete").get("payload", {}).get("text")
    # The turn has ended: a stale control reads as nothing running, as on the dashboard.
    out["steer_after"] = rpc("d", "session.steer", {"session_id": sid, "text": "late"})
    out["again"] = rpc("e", "approval.respond", {"session_id": sid, "choice": "deny"})
    out["close"] = rpc("f", "session.close", {"session_id": sid})
    out["viewer_after_close"] = server._sessions.get(sid) is not None
    watch_jobs.core._release_authority_link(transport)
    out["session_id"] = sid
    return out


def _session_api_start() -> Dict[str, Any]:
    """A Watch job's chat with its turn running, left running (a restart cuts it off)."""
    watch_jobs = _conduit(".watch_jobs", "WATCH_JOB_TOOLS")
    server = watch_jobs._hermes_session_api()
    transport = _Transport()

    def rpc(rid: str, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        return server.dispatch({"jsonrpc": "2.0", "id": rid, "method": method, "params": params}, transport)

    created = rpc("a", "session.create", {"cols": 96, "source": "desktop", "title": "Watch job"})
    sid = (created.get("result") or {}).get("session_id")
    submitted = rpc("b", "prompt.submit", {"session_id": sid, "text": "a long job"})
    transport.event("message.start")
    return {"session_id": sid, "submit": submitted}


def _watch_call_turn() -> Dict[str, Any]:
    watch_local_live = _conduit(".watch_local_live", "_WatchCallChat")
    watch_jobs = _conduit(".watch_jobs", "WATCH_JOB_TOOLS")
    chat = watch_local_live._WatchCallChat(watch_jobs._hermes_session_api(), None)
    kinds: List[str] = []
    ended = threading.Event()

    def heard(kind: str, payload: Dict[str, Any]) -> None:
        kinds.append(kind)
        if kind in ("message.complete", "error"):
            ended.set()

    chat.listener = heard
    chat.open()
    status = chat.submit("hello from the watch")
    finished = ended.wait(WAIT_S)
    sid = chat.session_id
    chat.close()
    return {"status": status, "finished": finished, "kinds": sorted(set(kinds)), "session_id": sid}


def _plugin_send(chat_id: str) -> Dict[str, Any]:
    """A hidden turn the plugin sends into a chat (session_broker.Broker.wake), as a voice call's is."""
    # Loaded when first used, as the voice routes load it.
    session_broker = _conduit(".core", "_plugin_package_module")._plugin_package_module("session_broker")
    from hermes_constants import get_hermes_home

    broker = session_broker.Broker(get_hermes_home())
    return {"api": type(broker.api).__name__, "status": broker.wake(chat_id, "PLUGIN check in")}


# Hermes' own Bot Chat follow, held while a test runs the gateway without the plugin's wrapper on it.
_UNWRAPPED: List[Any] = []


def _bot_chat_desktop(on: bool) -> Dict[str, Any]:
    """Takes the plugin's wrapper off Hermes' Bot Chat follow (bot_chat_desktop), or puts it back: a test
    carries a Bot Chat over the way a gateway without the wrapper did."""
    from gateway import session_local_migration as migration

    flag = "__conduit_bot_chat_desktop__"
    current = migration.follow_bot_chat
    wrapped = bool(getattr(current, flag, False))
    if on and _UNWRAPPED and not wrapped:
        held = _UNWRAPPED.pop()
        # Only one its load still has on duty (notifier#1175): an unloaded load's would outlive it.
        holder = sys.modules.get("conduit_push_bot_chat_desktop")
        on_duty = [entry[1] for entry in getattr(holder, "wrappers", []) if isinstance(entry, tuple)]
        if held in on_duty:
            migration.follow_bot_chat = held
        elif on_duty:
            migration.follow_bot_chat = on_duty[-1]
    elif not on and wrapped:
        _UNWRAPPED.append(current)
        migration.follow_bot_chat = current.__wrapped__
    return {"wrapped": bool(getattr(migration.follow_bot_chat, flag, False))}


@router.get("/bot-chat-desktop")
async def bot_chat_desktop(on: int) -> Dict[str, Any]:
    return _bot_chat_desktop(bool(on))


@router.get("/session-api-turn")
async def session_api_turn() -> Dict[str, Any]:
    return await asyncio.to_thread(_session_api_turn)


@router.get("/session-api-start")
async def session_api_start() -> Dict[str, Any]:
    return await asyncio.to_thread(_session_api_start)


@router.get("/watch-call-turn")
async def watch_call_turn() -> Dict[str, Any]:
    return await asyncio.to_thread(_watch_call_turn)


@router.get("/plugin-send")
async def plugin_send(chat_id: str) -> Dict[str, Any]:
    return await asyncio.to_thread(_plugin_send, chat_id)
