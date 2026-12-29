"""The plugin as Alipes ships it: no bot has workstreams, whatever it or its host picked before."""
import argparse
import asyncio
import json

import pytest
from fastapi import Response
from test_work import work, plugin, home, on, bots, hermes, BOT_CHAT  # noqa: F401
from test_turn_end_pushes import ROOT, _load

stores = work.work_store
cli = _load("conduit_push.cli", ROOT / "cli.py")


@pytest.fixture
def kept(home, monkeypatch):
    """A bot that had workstreams, one of them still open, from upstream's plugin."""
    monkeypatch.setattr(stores, "WORKSTREAMS", True)
    store = stores.Store(home)
    store.set_policy("open")
    stores.set_host_default_policy(home, "strict")
    stores.set_host_managed_work(home, "on")
    assert stores.exists(home) and store.policy() == "open"
    monkeypatch.setattr(stores, "WORKSTREAMS", False)
    work._policy_cache.clear()
    return store


def test_they_are_off_as_shipped():
    assert "\nWORKSTREAMS = False\n" in (ROOT / "work_store.py").read_text()


def test_a_bots_and_its_hosts_earlier_picks_dont_bring_them_back(kept, home):
    assert kept.policy() == stores.default_policy(home) == work.policy(home) == "off"
    assert not stores.exists(home) and stores.path_for(home).is_file(), "what was kept stays on disk"
    assert not work.work_passive.enabled(home) and not work.work_runtime.enabled(home)


def test_no_work_tool_is_offered_and_none_starts_anything(kept, home, hermes):
    assert not work.offered() and not work.available() and not work.has_registry()
    said = json.loads(work.handle("work_start", {"title": "Clean up", "task": "Clean up"}, session_id=BOT_CHAT))
    assert said["ok"] is False and said["error"] == "off"
    assert "work on" not in said["note"], "nothing tells the bot they can be turned on"
    assert hermes.created == 0


@pytest.mark.parametrize("tool", ["terminal", "delegate_task", "message_agent", "memory", "write_file"])
def test_the_bot_chat_runs_its_own_tools(kept, home, tool):
    for _ in range(12):  # past what a quick turn could once do itself
        assert work.tool_block(BOT_CHAT, tool, {}) is None


def test_the_bot_chat_hears_nothing_about_them(kept, home):
    assert not work.digest(BOT_CHAT)


def test_a_client_cant_turn_them_on(kept, home):
    assert work.app_set_settings(home, {"policy": "lookups"})["policy"] == "off"
    assert work.policy(home) == "off"


@pytest.mark.parametrize("action, code", [("status", 0), ("off", 0), ("on", 2)])
def test_the_command_says_they_are_gone(home, capsys, action, code):
    parser = argparse.ArgumentParser()
    cli.register_cli(parser)
    assert cli.dispatch(parser.parse_args(["work", action])) == code
    assert "this plugin has none" in capsys.readouterr().out
    assert not stores.path_for(home).exists()


def test_the_app_isnt_told_of_them(monkeypatch):
    from test_calls_routes import api

    monkeypatch.setattr(api.capabilities, "_has_workstreams", lambda: stores.WORKSTREAMS)
    listed = asyncio.run(api.capabilities.get_capabilities(Response()))["capabilities"]
    assert not api.capabilities.WORK_CAPABILITIES & set(listed)
    assert "waiting-list" in listed and "voice-sessions" in listed
    assert api.capabilities.WORK_CAPABILITIES <= set(api.capabilities.ROUTE_CAPABILITIES)
