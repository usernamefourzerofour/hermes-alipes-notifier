"""Tools that only Conduit can act on are offered once a Conduit uses the profile (notifier#1476)."""
import sys
import types

import pytest

from test_turn_surface import plugin

GATED = {"conduit_chat_done": plugin.chat_done_tool, "conduit_page_publish": plugin.page_tool,
         "conduit_page_list": plugin.page_tool, "conduit_page_read": plugin.page_tool,
         "conduit_page_data": plugin.page_tool}


def _registered():
    tools = {}
    ctx = types.SimpleNamespace(register_tool=lambda **tool: tools.update({tool["name"]: tool}))
    for module in {id(module): module for module in GATED.values()}.values():
        module.register(ctx, is_child=lambda _session: False)
    return tools


@pytest.fixture
def conduit(monkeypatch):
    state = {"paired": False, "device": False}
    monkeypatch.setattr(plugin.client, "load_state", lambda: {"relay": "x"} if state["paired"] else None)
    monkeypatch.setattr(plugin.PresentStore, "used_recently", lambda self: state["device"])
    return state


def test_every_gated_tool_has_a_check(conduit):
    tools = _registered()
    for name in GATED:
        assert callable(tools[name].get("check_fn")), name


@pytest.mark.parametrize("paired, device, offered", [(False, False, False), (True, False, True),
                                                     (False, True, True), (True, True, True)])
def test_conduit_tools_follow_the_pairing_or_a_desktop_that_exchanged(conduit, paired, device, offered):
    conduit.update(paired=paired, device=device)
    tools = _registered()
    for name in GATED:
        assert tools[name]["check_fn"]() is offered, name


def test_a_desktop_that_exchanged_on_an_unpaired_profile_gets_the_tools(monkeypatch, tmp_path):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    # Another file's stand-in for Hermes may still be loaded, naming its own home.
    monkeypatch.setitem(sys.modules, "hermes_constants", types.SimpleNamespace(get_hermes_home=lambda: tmp_path))
    monkeypatch.setattr(plugin.client, "load_state", lambda: None)
    assert plugin.conduit_here.available() is False
    plugin.PresentStore(tmp_path).exchange({"installation_id": "desktop-install-1", "device": "Conduit for desktop",
                                            "features": ["chat-cards"]})
    assert plugin.conduit_here.available() is True
    tools = _registered()
    assert all(tools[name]["check_fn"]() for name in GATED)


def test_a_store_that_cant_be_read_offers_nothing(monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("gone")

    monkeypatch.setattr(plugin.client, "load_state", broken)
    monkeypatch.setattr(plugin.PresentStore, "used_recently", broken)
    assert plugin.conduit_here.available() is False
