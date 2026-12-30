"""Sends words into a chat through Hermes' session API, in the process that
hosts Conduit's chats: a voice message's (dashboard/api/voice_messages.py) and
what was said on a call Hermes placed (dashboard/api/voice_calls.py).

Two rules come from how that API binds its client:

- ``server.dispatch(request, transport)`` binds the transport it's given for
  the call, and Hermes streams a session's events to whichever transport last
  bound it. A session the broker reopens is bound to the broker's own
  transport, so none of its events reach the app's socket.
- A session someone has open (the user in Conduit) is bound to theirs. Calling
  the method table from that thread would move the session's stream. So every
  call runs on a thread of its own: through ``dispatch`` with the broker's
  transport, or, for a session another client holds, straight through the
  method table with nothing bound.

Only a process that already runs the session host has ``tui_gateway.server``
loaded. A plugin host process (``plugins.isolation: host``) doesn't, and the
broker says so instead of starting a second, private host.

A process whose gateway serves its own listener (the Webapp, and the
dashboard mounted on it, gateway_chats.py) runs the chats clients see on the
gateway's session authority. Its TUI gateway module may be loaded too (a
socket's handler imports it), but a session there is private to it: it holds
the chat, and the phone's resume through the authority is refused
(``runtime_coordination_required``). So there the broker goes through
gateway_chats' session API: every request names the bot's profile, since a
gateway serving several profiles finds a sibling profile's chat only by it,
and each transport has a connection of its own, so a session someone has open
keeps their stream whatever the broker sends.
"""

from __future__ import annotations

import contextvars
import logging
import os
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Optional


logger = logging.getLogger(__name__)

RPC_TIMEOUT_S = 30.0
# A redirect Hermes' agent refused between two requests goes again after this
# long: a tool or the next request takes it, or the turn has ended by then.
REDIRECT_RETRY_S = 0.3
REDIRECT_ATTEMPTS = 3
CALL_TIMEOUT_S = 45.0
# Hermes answers a submit another surface refused with this code, and says
# why in data.reason: SESSION_NOT_OWNED (another window holds the chat),
# SESSION_OWNER_BUSY (the window that holds it is mid-turn and sent nothing;
# send it again when the turn ends) or SESSION_OWNER_UNCONFIRMED (it may
# already be queued there, so it's never sent again). Issue 2522.
NOT_OWNED = 4090
OWNER_BUSY = "SESSION_OWNER_BUSY"
OWNER_UNCONFIRMED = "SESSION_OWNER_UNCONFIRMED"
# prompt.submit statuses that mean the words went out.
# "started" is the session authority's word for a turn that runs now.
WAKE_SENT = frozenset({"", "queued", "streaming", "accepted", "started"})
# prompt.submit statuses for a turn that runs now (the TUI gateway's, the authority's).
RUNNING_NOW = frozenset({"streaming", "started"})

UNAVAILABLE_HOST = ("This Hermes runs plugins in a separate plugin host (plugins.isolation: host), where there is "
                    "no session API to reach a chat through.")
UNAVAILABLE_NO_API = "This Hermes process has no session API to reach a chat through."


class BrokerError(Exception):
    def __init__(self, message: str, code: Any = None, timed_out: bool = False, reason: str = "") -> None:
        super().__init__(message)
        self.code = code
        # The call gave up waiting while its thread ran on: what it asked
        # Hermes for may still happen.
        self.timed_out = timed_out
        # Hermes' data.reason, the refusal's machine-readable word.
        self.reason = reason
        # Raised while sending the words themselves (Broker.send), not while
        # reopening the session before them.
        self.submitted = False

    @property
    def not_owned(self) -> bool:
        """Another window holds the session. A 4090 with another reason
        isn't: Hermes words several refusals with that code."""
        if self.reason:
            return self.reason == "SESSION_NOT_OWNED"
        return self.code == NOT_OWNED or "SESSION_NOT_OWNED" in str(self)

    @property
    def owner_busy(self) -> bool:
        """The window that holds the session is mid-turn: nothing was sent."""
        return self.reason == OWNER_BUSY

    @property
    def uncertain(self) -> bool:
        """What was asked may still happen (a call that gave up waiting, or
        a send Hermes couldn't confirm), so it's never sent again."""
        return self.timed_out or self.reason == OWNER_UNCONFIRMED

    @property
    def unsupported(self) -> bool:
        message = str(self).lower()
        return self.code == -32601 or "method not found" in message or "unknown method" in message


def _authority_api() -> Any:
    """The session API over this process's gateway authority (gateway_chats.py), or None."""
    try:
        from . import gateway_chats
    except ImportError:  # loaded on its own (tests): no gateway here
        return None
    return gateway_chats.session_api()


def _gateway_runs_here() -> bool:
    return getattr(sys.modules.get("gateway.run_api"), "_ACTIVE_RUNNER", None) is not None


def on_authority(api: Any) -> bool:
    return getattr(api, "serves_authority", False) is True


def server() -> Any:
    """Hermes' session API when this process hosts the chats, else None: the
    gateway's session authority where its listener runs here, else the
    dashboard's TUI gateway module."""
    authority = _authority_api()
    if authority is not None:
        return authority
    if _gateway_runs_here():
        # Never the listener's TUI registry, even when the authority can't be
        # reached: nobody else sees its chats, and it would hold them.
        return None
    module = sys.modules.get("tui_gateway.server")
    if module is None or not callable(getattr(module, "dispatch", None)):
        return None
    sessions = getattr(module, "_sessions", None)
    methods = getattr(module, "_methods", None)
    if sessions is None or not callable(getattr(sessions, "get", None)) or not isinstance(methods, dict):
        return None
    return module


def unavailable_reason() -> str:
    """Why the broker can't run here, or "" when it can."""
    if server() is not None:
        return ""
    if os.environ.get("HERMES_PLUGIN_HOST_PROCESS") == "1":
        return UNAVAILABLE_HOST
    return UNAVAILABLE_NO_API


def profile_of(home: Path) -> str:
    """The profile a Hermes home is: profiles/<name>, else "default"."""
    home = Path(home)
    return home.name if home.parent.name == "profiles" and home.name else "default"


class _Transport:
    """The broker's end of the sessions it runs. Hermes writes their events
    here as it would to a socket; responses to the broker's own calls are
    picked out, the rest is dropped (the registry follows a session through
    the plugin's hooks, which see it whoever holds it). ``_closed`` is what
    Hermes' session reaper reads."""

    # Turns the broker sends are Conduit's (reply_sources.py), from no screen.
    conduit_client = "conduit"

    def __init__(self) -> None:
        self._closed = False
        self._lock = threading.Lock()
        self._waiters: dict[str, tuple[threading.Event, list]] = {}

    def write(self, obj: dict) -> bool:
        if self._closed:
            return False
        if isinstance(obj, dict) and "method" not in obj and isinstance(obj.get("id"), str):
            with self._lock:
                waiter = self._waiters.get(obj["id"])
            if waiter is not None:
                waiter[1].append(obj)
                waiter[0].set()
        return True

    def close(self) -> None:
        self._closed = True

    def expect(self, rid: str) -> tuple[threading.Event, list]:
        waiter = (threading.Event(), [])
        with self._lock:
            self._waiters[rid] = waiter
        return waiter

    def forget(self, rid: str) -> None:
        with self._lock:
            self._waiters.pop(rid, None)


_transport = _Transport()


def _on_own_thread(work: Callable[[], Any], timeout: float = CALL_TIMEOUT_S) -> Any:
    """Runs ``work`` on a new thread with no transport bound, and returns
    what it returned (or raises what it raised)."""
    out: list = []
    failed: list = []

    def run() -> None:
        try:
            transport_module = sys.modules.get("tui_gateway.transport")
            if transport_module is not None and hasattr(transport_module, "bind_transport"):
                transport_module.bind_transport(None)
            out.append(work())
        except BaseException as error:  # noqa: BLE001 — handed back to the caller
            failed.append(error)

    thread = threading.Thread(target=contextvars.Context().run, args=(run,), name="conduit-session-broker",
                              daemon=True)
    thread.start()
    thread.join(timeout)
    if thread.is_alive():
        raise BrokerError("Hermes didn't answer in time", timed_out=True)
    if failed:
        raise failed[0]
    return out[0] if out else None


def _answer(response: Any, method: str) -> dict:
    if not isinstance(response, dict):
        raise BrokerError(f"{method} gave no answer")
    error = response.get("error")
    if error:
        message = error.get("message") if isinstance(error, dict) else str(error)
        code = error.get("code") if isinstance(error, dict) else None
        data = error.get("data") if isinstance(error, dict) else None
        reason = data.get("reason") if isinstance(data, dict) else ""
        reason = reason if isinstance(reason, str) else ""
        # gateway_chats answers a call that ran out of time this way: it may
        # still have reached Hermes, as a timed-out TUI call may.
        timed_out = isinstance(message, str) and message.endswith("timed out; it may still have started")
        raise BrokerError(f"{message or method + ' failed'}{f' ({reason})' if reason else ''}"[:300], code=code,
                          timed_out=timed_out, reason=reason)
    result = response.get("result")
    return result if isinstance(result, dict) else {}


class Broker:
    """One bot's broker: its profile home decides which profile every
    session is made and reopened on, never the model."""

    def __init__(self, home: Path, api: Any = None) -> None:
        self.home = Path(home)
        self.profile = profile_of(self.home)
        self._api = api

    @property
    def api(self) -> Any:
        api = self._api if self._api is not None else server()
        if api is None:
            raise BrokerError(unavailable_reason() or UNAVAILABLE_NO_API)
        return api

    # Calls

    def _dispatch(self, method: str, params: dict, timeout: float = RPC_TIMEOUT_S) -> dict:
        api = self.api
        if on_authority(api):
            # Its sibling profile's chat is found only by the profile the request names.
            params = {**params, "profile": self.profile}

            def ask() -> Any:
                return api.dispatch({"jsonrpc": "2.0", "id": f"conduit-broker-{uuid.uuid4().hex[:12]}",
                                     "method": method, "params": params}, _transport, timeout)

            return _answer(_on_own_thread(ask, timeout + 5), method)

        def call() -> Any:
            rid = f"conduit-broker-{uuid.uuid4().hex[:12]}"
            done, box = _transport.expect(rid)
            try:
                response = api.dispatch({"jsonrpc": "2.0", "id": rid, "method": method, "params": params},
                                        _transport)
                if response is None:
                    # A slow method answers from Hermes' worker pool.
                    if not done.wait(timeout):
                        raise BrokerError(f"{method} timed out", timed_out=True)
                    response = box[0]
                return response
            finally:
                _transport.forget(rid)

        return _answer(_on_own_thread(call, timeout + 5), method)

    def _unbound(self, method: str, params: dict) -> dict:
        if on_authority(self.api):
            # Each transport has its own connection there: nothing to keep unbound.
            return self._dispatch(method, params)
        methods = self.api._methods
        if method not in methods:
            raise BrokerError(f"unknown method {method}", code=-32601)
        return _answer(_on_own_thread(lambda: methods[method](f"conduit-broker-{uuid.uuid4().hex[:12]}", params)),
                       method)

    def _profile_params(self) -> dict:
        return {"profile": self.profile} if self.profile != "default" else {}

    # Sessions

    def live(self, session_id: str) -> Optional[tuple[str, dict]]:
        """The live session (runtime id, record) for a stored id on this
        bot's profile, else None. On the authority the record is what its
        snapshot says (``running``), read through the broker's connection."""
        if not session_id:
            return None
        if on_authority(self.api):
            if session_id not in self._authority_session_ids():
                return None
            snapshot = self._snapshot(session_id)
            runtime_id = str(snapshot.get("session_id") or session_id)
            return runtime_id, {"session_key": str(snapshot.get("stored_session_id") or runtime_id),
                                "running": snapshot.get("running") is True, "transport": _transport}
        sessions = getattr(self.api, "_sessions", {})
        home = str(self.home)
        for runtime_id, record in list(sessions.items()):
            if not isinstance(record, dict) or record.get("_finalized"):
                continue
            if str(record.get("session_key") or "") != session_id:
                continue
            record_home = record.get("profile_home")
            if record_home and Path(str(record_home)).resolve() != self.home.resolve():
                continue
            if not record_home and self.profile != "default" and home:
                continue
            return runtime_id, record
        return None

    def _authority_session_ids(self) -> set[str]:
        from . import gateway_chats

        found = gateway_chats.authority_session_ids(self.home)
        if found is None:
            raise BrokerError(f"No session authority here serves {self.profile}")
        return found

    def _snapshot(self, session_id: str) -> dict:
        """The authority's snapshot of a chat (no transcript), opened on the
        broker's connection; it notes the chat's turn and open approvals."""
        return self._dispatch("session.resume", {"session_id": session_id, "omit_messages": True})

    def _end(self, runtime_id: str) -> None:
        """Best effort: a session the broker made but couldn't keep."""
        for method in ("session.interrupt", "session.close"):
            try:
                self._dispatch(method, {"session_id": runtime_id}, timeout=10)
            except Exception:  # noqa: BLE001 — the start's own failure is what gets reported
                pass

    def _open(self, session_id: str) -> tuple[str, str, bool, Optional[bool]]:
        """(runtime id, stored id at the lineage tip, whether another client
        holds it, whether its turn runs) for a session on this profile, reopening it if needed.
        Whether it runs is None when the reopen didn't say; send reads it
        then."""
        if on_authority(self.api):
            # Opened on the broker's own connection: nobody else's stream moves.
            # Its snapshot says whether it runs, so send takes no second one
            # (each opens a view and detaches the last, notifier #756).
            snapshot = self._snapshot(session_id)
            runtime_id = snapshot.get("session_id")
            if not isinstance(runtime_id, str) or not runtime_id:
                raise BrokerError("couldn't reopen the session")
            tip = snapshot.get("stored_session_id")
            return (runtime_id, tip if isinstance(tip, str) and tip else runtime_id, False,
                    snapshot.get("running") is True)
        found = self.live(session_id)
        if found is not None:
            runtime_id, record = found
            return runtime_id, session_id, record.get("transport") not in (None, _transport), None
        resumed = self._dispatch("session.resume", {"session_id": session_id, "source": "desktop",
                                                    **self._profile_params()})
        runtime_id = resumed.get("session_id")
        if not isinstance(runtime_id, str) or not runtime_id:
            raise BrokerError("couldn't reopen the session")
        landed = (resumed.get("info") or {}).get("profile_name") if isinstance(resumed.get("info"), dict) else None
        if isinstance(landed, str) and landed and landed.lower() != self.profile.lower():
            self._end(runtime_id)
            raise BrokerError(f"the session reopened on {landed[:64]}, not {self.profile}")
        tip = resumed.get("stored_session_id")
        return runtime_id, tip if isinstance(tip, str) and tip else session_id, False, None

    def send(self, session_id: str, text: str, how: str = "auto",
             compose: Optional[Callable[[str, bool], tuple[str, str, str]]] = None,
             submission_id: str = "", receipt: Optional[dict] = None) -> tuple[str, str]:
        """Words into a session: ``auto`` (running: redirect, idle: a new
        turn), ``add`` (steered into the running turn) or ``after`` (queued
        behind it). Returns (what Hermes did, the stored id at the tip):
        "started", "redirected", "steered" or "queued". ``compose``: hears the
        runtime id and whether a turn runs just before the words go, and
        answers the (text, how) to send in place of the ones given, and the
        text for a turn of its own, when the running one doesn't take them.
        ``submission_id``: the id the gateway's queue keeps the turn to
        across retries. ``receipt``: filled with
        what Hermes answered the words' own turn (its ``admission_id``)."""
        runtime_id, tip, held, running = self._open(session_id)
        call = self._unbound if held else self._dispatch
        if running is None:
            found = self.live(tip) or self.live(session_id)
            running = bool(found and found[1].get("running"))
        alone = text
        if compose is not None:
            text, how, alone = compose(runtime_id, bool(running))
        try:
            return self._send_words(call, runtime_id, tip, text, how, running, alone, submission_id, receipt)
        except BrokerError as error:
            # Only now did the words go out: a timeout from here on may
            # still have them queued, unlike one while reopening (issue 2522).
            error.submitted = True
            raise

    def _send_words(self, call: Callable[..., dict], runtime_id: str, tip: str, text: str, how: str,
                    running: bool, alone: str, submission_id: str = "",
                    receipt: Optional[dict] = None) -> tuple[str, str]:
        def own_turn() -> tuple[str, str]:
            submit = {"session_id": runtime_id, "text": alone, "queued": True}
            if submission_id and on_authority(self.api):
                submit["submission_id"] = submission_id  # an authority-only key
            answer = call("prompt.submit", submit)
            if receipt is not None:
                receipt.update(answer)
            return ("started" if answer.get("status") in RUNNING_NOW else "queued"), tip

        if how == "after" or (running and how not in ("auto", "add")):
            return own_turn()
        if running and how == "add":
            try:
                answer = call("session.steer", {"session_id": runtime_id, "text": text})
                if str(answer.get("status") or "").lower() != "rejected":
                    return "steered", tip
                self._check_undelivered(answer)
            except BrokerError as error:
                if not error.unsupported:
                    raise
            # Couldn't add it to the turn: it goes after it, never redirecting it.
            return own_turn()
        if running:
            try:
                for attempt in range(REDIRECT_ATTEMPTS):
                    if attempt:
                        time.sleep(REDIRECT_RETRY_S)
                    answer = call("session.redirect", {"session_id": runtime_id, "text": text})
                    status = str(answer.get("status") or "")
                    # Only a live agent's refusal is worth another try.
                    if status != "rejected" or not self._check_undelivered(answer):
                        break
            except BrokerError as error:
                if not error.unsupported:
                    raise
                status = ""
            if status in ("redirected", "queued"):
                return status, tip
        return own_turn()

    def _check_undelivered(self, answer: dict) -> bool:
        """Raises unless a rejected steer or redirect is known not to have
        reached the turn. The authority can refuse one after delivering it:
        its ``delivered: false`` rules that out, and so does the agent that
        refused when it's Hermes' own loop (gateway_chats._AuthorityRefusal,
        notifier issue 2112). The TUI gateway's refusal, which carries none of
        the authority's fields, never did (as watch_jobs reads them). Answers
        whether a live agent refused it, so the turn may take it in a moment."""
        proof = getattr(answer, "_conduit_loop_refusal", None)
        if answer.get("delivered") is False or not (
                proof is not None or "execution_generation" in answer or "authority_epoch" in answer
                or answer.get("delivered") is True):
            return False
        if proof is True and answer.get("delivered") is not True and on_authority(self.api):
            return True
        raise BrokerError("Hermes couldn't say whether the running turn took the words", reason=OWNER_UNCONFIRMED)

    def wake(self, chat_id: str, text: str) -> str:
        """A hidden, queued turn into a chat: reopened through the method
        table with nothing bound, so the app keeps its stream. Hermes' status
        back."""
        authority = on_authority(self.api)
        methods = {"prompt.submit": None} if authority else self.api._methods
        found = None if authority else self.live(chat_id)
        if authority:
            # Viewed on the broker's own connection, so the app keeps its stream.
            resumed = self._snapshot(chat_id)
            runtime_id = str(resumed.get("session_id") or "")
            if not runtime_id:
                raise BrokerError("couldn't reopen the chat")
        elif found is not None:
            runtime_id = found[0]
        else:
            # Bounded, as the authority's snapshot is: Hermes checks only the
            # chat's tip against sessions.max_resume_messages, so a long Bot
            # Chat a restart closed still takes its wake (issue 2395).
            resumed = self._unbound("session.resume", {"session_id": chat_id, "source": "desktop",
                                                       "omit_messages": True, **self._profile_params()})
            runtime_id = str(resumed.get("session_id") or "")
            if not runtime_id:
                raise BrokerError("couldn't reopen the chat")
        if "prompt.submit" not in methods:
            raise BrokerError("unknown method prompt.submit", code=-32601)
        from . import turn_surface

        submit = {"session_id": runtime_id, "text": text, "display_kind": "hidden", "queued": True}
        # Its turn is the plugin's own, whichever client has the chat open.
        mark = turn_surface.expect_wake(text)
        try:
            answer = self._unbound("prompt.submit", submit)
            status = str(answer.get("status") or "")
        except BrokerError as error:
            # The submit itself was tried (not a reopen before it), so a timeout here leaves its outcome unknown.
            error.submitted = True
            # A submit that timed out may still queue the turn (its thread
            # runs on): the mark stays so that turn counts as the plugin's,
            # as gateway_chats keeps its surface line (notifier#659). It
            # goes only when the send is known not to have gone out.
            if not error.uncertain:
                turn_surface.discard_wake(text, mark)
            raise
        except BaseException:
            turn_surface.discard_wake(text, mark)
            raise
        if status not in WAKE_SENT:
            # Refused: no turn answers it.
            turn_surface.discard_wake(text, mark)
        return status
