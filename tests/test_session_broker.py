"""Words into a chat through Hermes' session API (session_broker): what a refusal
means, and in what form words go when a running turn doesn't take them."""
import contextvars
import sys
import types

import pytest

from test_turn_end_pushes import ROOT, _load, plugin  # noqa: F401 - the plugin's package

session_broker = _load("conduit_push.session_broker", ROOT / "session_broker.py")

NAHIDA_CHAT = "20261031_120000_nahida"


class FakeHermes:
    """The parts of tui_gateway the broker uses: dispatch binds the transport
    it's given, the method table uses whatever is bound, prompt.submit
    rebinds a live session to the caller's transport as Hermes does."""

    def __init__(self, home):
        self.home = home
        self._sessions = {}
        self.calls = []
        self._current = contextvars.ContextVar("transport", default=None)
        self.created = 0
        self._methods = {name: self._method(name) for name in (
            "session.create", "session.resume", "prompt.submit", "session.steer", "session.redirect",
            "session.interrupt", "session.close", "approval.pending", "approval.respond", "config.set")}
        self.transport_module = types.SimpleNamespace(bind_transport=self._current.set,
                                                      current_transport=self._current.get)
        self.refuse = {}
        self.pending = {}  # session_key -> approvals waiting

    def _method(self, name):
        def run(rid, params):
            self.calls.append((name, dict(params), self._current.get()))
            if name in self.refuse:
                return {"jsonrpc": "2.0", "id": rid, "error": self.refuse[name]}
            return {"jsonrpc": "2.0", "id": rid, "result": getattr(self, name.replace(".", "_"))(params)}
        return run

    def dispatch(self, request, transport):
        token = self._current.set(transport)
        try:
            return self._methods[request["method"]](request["id"], request["params"])
        finally:
            self._current.reset(token)

    def live(self, stored, *, transport=None, running=False):
        runtime = f"rt-{stored}"
        self._sessions[runtime] = {"session_key": stored, "transport": transport, "running": running,
                                   "profile_home": str(self.home)}
        return runtime

    def session_create(self, params):
        self.created += 1
        stored = f"20261031_work_{self.created}"
        runtime = f"rt-{stored}"
        self._sessions[runtime] = {"session_key": stored, "transport": self._current.get(), "running": False,
                                   "profile_home": str(self.home)}
        return {"session_id": runtime, "stored_session_id": stored,
                "profile": params.get("profile", "default")}

    def session_resume(self, params):
        runtime = self.live(params["session_id"], transport=self._current.get())
        return {"session_id": runtime, "stored_session_id": params["session_id"],
                "info": {"profile_name": params.get("profile", "default")}}

    def prompt_submit(self, params):
        session = self._sessions[params["session_id"]]
        if self._current.get() is not None:
            session["transport"] = self._current.get()
        if session["running"]:
            return {"status": "queued"}
        session["running"] = True
        return {"status": "streaming"}

    def session_steer(self, params):
        return {"status": "queued" if self._sessions[params["session_id"]]["running"] else "rejected"}

    def session_redirect(self, params):
        return {"status": "redirected" if self._sessions[params["session_id"]]["running"] else "not_running"}

    def session_interrupt(self, params):
        self._sessions[params["session_id"]]["running"] = False
        return {"status": "interrupted"}

    def session_close(self, params):
        self._sessions.pop(params["session_id"], None)
        return {"closed": True}

    def approval_pending(self, params):
        key = self._sessions[params["session_id"]]["session_key"]
        return {"approvals": list(self.pending.get(key, []))}

    def approval_respond(self, params):
        key = self._sessions[params["session_id"]]["session_key"]
        queue = self.pending.get(key, [])
        hits = [entry for entry in queue if entry.get("request_id") == params.get("request_id")]
        self.pending[key] = [entry for entry in queue if entry not in hits]
        return {"resolved": len(hits)}

    def config_set(self, params):
        if params["key"] in ("model", "reasoning"):
            # A session's own pick, as /model … --session and /reasoning take it.
            agent = self._sessions[params["session_id"]].setdefault("agent", types.SimpleNamespace(model="", provider=""))
            if params["key"] == "reasoning":
                agent.reasoning_config = {"enabled": True, "effort": params["value"]}
                return {"key": "reasoning", "value": params["value"]}
            words = params["value"].split()
            assert words[-1] == "--session"
            agent.model = words[0]
            agent.provider = words[words.index("--provider") + 1] if "--provider" in words else agent.provider
            return {"key": "model", "value": params["value"]}
        # Session-scoped only: a call naming no live session would be Hermes'
        # process-wide bypass, which the broker must never reach.
        assert params["session_id"] in self._sessions and params.get("scope") == "session"
        self._sessions[params["session_id"]]["yolo"] = params["value"] == "on"
        return {"key": params["key"], "value": "1" if params["value"] == "on" else "0"}

    def named(self, name):
        return [call for call in self.calls if call[0] == name]


@pytest.fixture
def hermes(tmp_path, monkeypatch):
    home = tmp_path / "hermes"
    home.mkdir()
    fake = FakeHermes(home)
    server = types.ModuleType("tui_gateway.server")
    server.dispatch, server._sessions, server._methods = fake.dispatch, fake._sessions, fake._methods
    transport = types.ModuleType("tui_gateway.transport")
    transport.bind_transport, transport.current_transport = fake._current.set, fake._current.get
    monkeypatch.setitem(sys.modules, "tui_gateway.server", server)
    monkeypatch.setitem(sys.modules, "tui_gateway.transport", transport)
    return fake


def test_a_wake_is_a_hidden_queued_turn_that_leaves_the_apps_stream(hermes):
    app = object()
    hermes.live(NAHIDA_CHAT, transport=app)
    assert session_broker.Broker(hermes.home).wake(NAHIDA_CHAT, "What was said on the call") in session_broker.WAKE_SENT
    [(_, params, bound)] = hermes.named("prompt.submit")
    assert bound is None and params["display_kind"] == "hidden" and params["queued"] is True
    assert hermes._sessions[f"rt-{NAHIDA_CHAT}"]["transport"] is app


def test_a_wake_reopens_a_closed_chat_without_its_messages(hermes):
    assert session_broker.Broker(hermes.home).wake(NAHIDA_CHAT, "words") in session_broker.WAKE_SENT
    [(_, params, bound)] = hermes.named("session.resume")
    assert params["omit_messages"] is True and bound is None


def test_a_4090_without_a_reason_is_still_another_windows_hold():
    """An older Hermes words SESSION_NOT_OWNED in the message only."""
    broker = session_broker
    assert broker.BrokerError("This chat is open in another Hermes window.", code=4090).not_owned
    assert broker.BrokerError("held (SESSION_NOT_OWNED)", code=4090, reason="SESSION_NOT_OWNED").not_owned
    busy = broker.BrokerError("busy (SESSION_OWNER_BUSY)", code=4090, reason="SESSION_OWNER_BUSY")
    assert busy.owner_busy and not busy.not_owned and not busy.uncertain
    unsure = broker.BrokerError("x", code=4090, reason="SESSION_OWNER_UNCONFIRMED")
    assert unsure.uncertain and not unsure.not_owned


def test_a_worker_pool_answer_that_never_comes_times_out(monkeypatch, tmp_path):
    # Notifier issue 831: Hermes answers a slow method from its worker pool (dispatch returns None); one
    # that never arrives raises a timeout the hand-off can read, never a hang or a plain failure.
    broker_module = session_broker

    class Pool:
        def dispatch(self, request, transport):
            return None

    broker = broker_module.Broker(tmp_path, api=Pool())
    with pytest.raises(broker_module.BrokerError) as raised:
        broker._dispatch("session.resume", {"session_id": "w1"}, timeout=0.05)
    assert raised.value.timed_out and "session.resume timed out" in str(raised.value)


@pytest.mark.parametrize("how, control", [("add", "session_steer"), ("auto", "session_redirect")])
def test_words_a_running_turn_didnt_take_go_in_the_form_of_their_own_turn(hermes, monkeypatch, how, control):
    # A voice message (issue 5291): the words alone join a turn, its recording comes with them otherwise.
    broker = session_broker
    hermes.live(NAHIDA_CHAT, running=True)
    refusal = {"status": "rejected"}
    monkeypatch.setattr(hermes, control, lambda params: refusal)
    submitted = lambda: [params["text"] for _, params, _ in hermes.named("prompt.submit")]  # noqa: E731

    def send():
        return broker.Broker(hermes.home).send(NAHIDA_CHAT, "", compose=lambda _runtime, running: ("words", how, "whole"))

    assert send()[0] == "queued"
    assert submitted() == ["whole"]
    refusal.update(authority_epoch=3, delivered=False)
    send()
    assert submitted() == ["whole", "whole"]
    # Refused after it may have been delivered: never sent a second time.
    refusal.update(delivered=None)
    with pytest.raises(broker.BrokerError) as error:
        send()
    assert error.value.uncertain and error.value.submitted
    assert submitted() == ["whole", "whole"]
