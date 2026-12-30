"""A Bot Chat from before the gateway owned sessions opens as a desktop chat (bot_chat_desktop).

Hermes adopts such a row as the terminal chat its label says, without the
desktop surface's tools, however often a desktop app opens it. The plugin has
Hermes commit it as a desktop chat at its next open, and changes nothing else
of it: checked against a real gateway.
"""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List

import pytest
import yaml

from conftest import ROOT
from test_gateway_listener import DRIVER, ConduitSocket, _FakeModel, _resume, _submit, listener  # noqa: F401


def _tool_results(marker: str) -> List[str]:
    """What the model was handed back as tool results, in the requests after ``marker``'s."""
    found: List[str] = []
    for request in _FakeModel.seen:
        messages = request["messages"]
        if not any(m.get("role") == "user" and marker in str(m.get("content")) for m in messages):
            continue
        found.extend(str(m.get("content")) for m in messages if m.get("role") == "tool")
    return found


def _plugin_module(name: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"conduit_push_upstream_{name}", ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _stored_policy(home: Path, session_id: str) -> Dict[str, Any]:
    """The policy the gateway keeps for a chat (its receipt in state_meta)."""
    db = sqlite3.connect(home / "state.db")
    try:
        row = db.execute("SELECT value FROM state_meta WHERE key = ?", (f"gateway.local_policy.v1:{session_id}",)).fetchone()
    finally:
        db.close()
    assert row, f"the gateway keeps no policy for {session_id}"
    stored = json.loads(row[0])
    return stored.get("policy") if isinstance(stored.get("policy"), dict) else stored


# What the old Bot Chat's owner had said in it, and what its profile turns off: a toolset every chat would
# have (the host's browser) and one of the desktop's own (the repair must not add what the user turned off).
OLD_TURNS = [("user", "what was on the old menu?"), ("assistant", "The old menu had soup.")]
TURNED_OFF = ["browser", "catalog"]


def _rows(home: Path, session_id: str) -> List[tuple]:
    """A chat's stored messages, oldest first: (id, role, content)."""
    db = sqlite3.connect(home / "state.db")
    try:
        return db.execute("SELECT id, role, content FROM messages WHERE session_id = ? ORDER BY id",
                          (session_id,)).fetchall()
    finally:
        db.close()


@pytest.fixture(scope="module")
def carried(listener):
    """A Bot Chat from before the gateway owned sessions, carried over the way a gateway without the
    plugin's wrapper carried it: a ``tui`` row with its history, taken by a native resume (the plugin's
    sweep, Hermes' bot relay), then opened by Conduit. Its profile turns two toolsets off for as long as
    this module's tests of it run. Its id, the policy the gateway kept for it and its stored messages."""
    sid = f"old-bot-chat-{uuid.uuid4().hex[:8]}"
    config_path = listener.home / "config.yaml"
    config_before = config_path.read_text()
    config = yaml.safe_load(config_before)
    config.setdefault("agent", {})["disabled_toolsets"] = TURNED_OFF
    config_path.write_text(yaml.safe_dump(config))
    db = sqlite3.connect(listener.home / "state.db")
    try:
        started = time.time() - 3600
        db.execute("INSERT INTO sessions (id, source, title, started_at) VALUES (?, 'tui', 'Bot Chat', ?)",
                   (sid, started))
        db.executemany("INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
                       [(sid, role, text, started + index) for index, (role, text) in enumerate(OLD_TURNS)])
        db.commit()
    finally:
        db.close()

    async def opened(sock: ConduitSocket) -> None:
        await sock.result("session.resume", _resume(sid, True))

    status, out = listener.plugin_call("bot-chat-desktop?on=0", plugin=DRIVER)
    assert status == 200 and out == {"wrapped": False}, (status, out)
    try:
        outcome = _plugin_module("bot_chat_adopt").adopt(listener.home, sid)
        assert outcome == "adopted", outcome
        listener.run(opened)
        policy = _stored_policy(listener.home, sid)
    finally:
        status, out = listener.plugin_call("bot-chat-desktop?on=1", plugin=DRIVER)
    assert status == 200 and out == {"wrapped": True}, (status, out)
    try:
        yield {"sid": sid, "policy": policy, "rows": _rows(listener.home, sid)}
    finally:
        config_path.write_text(config_before)


def test_hermes_opens_an_old_bot_chat_with_the_desktops_tools(carried, known_failure):
    """Hermes adopts a row under the label it carries, so an old Bot Chat stays a terminal chat that is
    refused ``desktop_preview`` however often a desktop app opens it."""
    policy = carried["policy"]
    known_failure((policy["source"], policy["platform"]) == ("gui", "desktop") and "desktop_ui" in policy["toolsets"],
                  "old Bot Chat kept as a terminal chat",
                  f"{policy['source']}/{policy['platform']}, desktop_ui in toolsets: {'desktop_ui' in policy['toolsets']}")


def test_a_bot_chat_carried_over_as_a_terminal_chat_gets_the_desktops_tools(listener, carried):
    """The plugin's part (bot_chat_desktop): the next open has Hermes commit the chat as a desktop chat,
    so the desktop's tools work in the chat its owner uses most, and stays that way."""
    sid = carried["sid"]

    async def script(sock: ConduitSocket) -> Dict[str, Any]:
        await sock.result("session.resume", _resume(sid, True))
        await sock.result("prompt.submit", _submit(
            sid, 'CALL desktop_preview {"action": "open", "url": "https://example.com/carried", "label": "Carried"}'))
        opened = await sock.event(sid, "preview.open")
        await sock.event(sid, "message.complete")
        return opened

    opened = listener.run(script)
    assert (opened.get("payload") or {}).get("url") == "https://example.com/carried", opened
    now = _stored_policy(listener.home, sid)
    assert (now["source"], now["platform"]) == ("gui", "desktop"), now
    assert "desktop_ui" in now["toolsets"], now["toolsets"]
    # The launch request is Hermes' record of how the chat began: left as it was.
    assert json.loads(now["request_json"]) == json.loads(carried["policy"]["request_json"]), now["request_json"]

    async def again(sock: ConduitSocket) -> Dict[str, Any]:
        await sock.result("session.resume", _resume(sid, True))
        await sock.result("prompt.submit", _submit(
            sid, 'CALL desktop_preview {"action": "open", "url": "https://example.com/again", "label": "Again"}'))
        opened = await sock.event(sid, "preview.open")
        await sock.event(sid, "message.complete")
        return opened

    assert (listener.run(again).get("payload") or {}).get("url") == "https://example.com/again"
    assert _stored_policy(listener.home, sid)["source"] == "gui"


def test_the_repair_keeps_the_chat_its_history_and_what_its_profile_turns_off(listener, carried):
    """The repair changes what kind of chat Hermes takes the Bot Chat for, and nothing else of it (Eric,
    2026-11-29): the same chat under the same id, every message it had, and no toolset its profile turns
    off, the desktop's own included. The model's next request shows all three."""
    sid, before = carried["sid"], carried["policy"]
    assert [(role, text) for _, role, text in carried["rows"]][:len(OLD_TURNS)] == OLD_TURNS, carried["rows"]
    marker = f"anything else on it? {uuid.uuid4().hex[:8]}"

    async def script(sock: ConduitSocket) -> Dict[str, Any]:
        await sock.result("session.resume", _resume(sid, True))  # the open that repairs, when no test before did
        await sock.result("prompt.submit", _submit(sid, marker))
        await sock.event(sid, "message.complete")
        return await sock.result("session.resume", _resume(sid, omit_messages=False))

    full = listener.run(script)
    now = _stored_policy(listener.home, sid)
    assert (now["source"], now["platform"]) == ("gui", "desktop"), now

    # The same chat: Conduit opens it under the id it had, and no second Bot Chat was made.
    assert full.get("session_id") == sid, {k: v for k, v in full.items() if k != "messages"}
    db = sqlite3.connect(listener.home / "state.db")
    try:
        chats = [row[0] for row in db.execute("SELECT id FROM sessions WHERE title = 'Bot Chat'")]
    finally:
        db.close()
    assert chats == [sid], chats

    # Its history: the rows it had are the rows it has, the open shows them, and the model reads them.
    rows = _rows(listener.home, sid)
    assert rows[:len(carried["rows"])] == carried["rows"], (rows, carried["rows"])
    shown = [(m.get("role"), m.get("text") or m.get("content")) for m in full["messages"]]
    assert shown[:len(OLD_TURNS)] == OLD_TURNS, shown
    request = next((r for r in _FakeModel.seen
                    if any(m.get("role") == "user" and marker in str(m.get("content")) for m in r["messages"])), None)
    assert request, f"no request to the model carried {marker!r}"
    read = [(m.get("role"), m.get("content")) for m in request["messages"] if m.get("role") in ("user", "assistant")]
    assert read[:len(OLD_TURNS)] == OLD_TURNS, read

    # Its tools: what it had, and the desktop's (added by the repair, or already there where Hermes
    # opened the old chat as a desktop chat itself, v1.0.3 on); nothing its profile turns off came with them.
    assert set(before["toolsets"]) <= set(now["toolsets"]), (before["toolsets"], now["toolsets"])
    assert "desktop_ui" in set(now["toolsets"]), (before["toolsets"], now["toolsets"])
    assert not set(TURNED_OFF) & set(now["toolsets"]), now["toolsets"]
    assert not {name for name in request["tools"] if str(name).startswith("browser_")}, request["tools"]

    # A tool of the desktop toolset the profile turns off is refused in the repaired chat, by Hermes.
    async def reach(sock: ConduitSocket) -> None:
        await sock.result("session.resume", _resume(sid, True))
        await sock.result("prompt.submit", _submit(sid, 'CALL manage_catalog {"action": "list"} turned off'))
        await sock.event(sid, "message.complete")

    listener.run(reach)
    refusal = _tool_results("turned off")[-1:]  # the newest result: the request carries the chat's earlier ones
    assert refusal and "manage_catalog" in refusal[0], refusal
    assert any(said in refusal[0] for said in ("does not exist", "not available", "needs a desktop-app session")), refusal
