"""conduit_show calls a model wrote out as text in its reply (leaked_calls),
and the plugin showing them in their place (Eric, 2026-11-09: Furina wrote
her review card out as markup, twice)."""

import importlib.util
import json
import pathlib
import sys

from test_desktop_boards import _plugin
from test_show import MAP

ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("conduit_leaked_calls", ROOT / "leaked_calls.py")
leaked = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = leaked
spec.loader.exec_module(leaked)

# As Furina wrote it, cut short where the reply ended.
FURINA = ("I keep hitting a parser issue with deeply nested JSON. Let me show them the simpler way."
          "<tool_call> <function=conduit_show> <args> <title>Conduit website concepts</title> "
          "<markdown>**Concept 1 — Minimal Dark** (recommended)\nFile: /root/scratch/concept-1-minimal-dark.html\n\n"
          "---\n**Concept 2 — Vibrant Gradient**\nFile: /root/scratch/concept-2-vibrant-gradient.html</markdown> "
          "</args> </")
REVIEW_XML = ("<tool_call><function=conduit_show><args><title>W17</title><cards><item><type>review</type>"
              "<title>Concepts</title><review><for>W17</for><decisions><item><title>Pick one</title><options>"
              "<item><label>A</label><file>/a.html</file></item><item><label>B</label><file>/b.html</file></item>"
              "</options></item></decisions></review></item></cards></args></function></tool_call>")


def test_each_shape_a_model_writes_is_read():
    [leak] = leaked.shows(FURINA)
    assert leak.end == len(FURINA) and FURINA[leak.start:].startswith("<tool_call>"), "to the end of a cut reply"
    assert leak.args["title"] == "Conduit website concepts"
    assert leak.args["markdown"].startswith("**Concept 1") and leak.args["markdown"].endswith(".html")
    [leak] = leaked.shows("Here." + REVIEW_XML + " Pick one.")
    assert leak.args["cards"] == [{"type": "review", "title": "Concepts", "review": {"for": "W17", "decisions": [
        {"title": "Pick one", "options": [{"label": "A", "file": "/a.html"}, {"label": "B", "file": "/b.html"}]}]}}]
    bridged = ('<tool_call>{"name": "tool_call", "arguments": {"calls": [{"name": "conduit_show", '
               '"arguments": {"from_work": "W17", "title": "Concepts"}}]}}</tool_call>')
    assert [leak.args for leak in leaked.shows(bridged)] == [{"from_work": "W17", "title": "Concepts"}]
    qwen = ("<tool_call>\n<function=tool_call>\n<parameter=name>conduit_show</parameter>\n"
            '<parameter=arguments>{"from_work": "W17"}</parameter>\n</function>\n</tool_call>')
    assert [leak.args for leak in leaked.shows(qwen)] == [{"from_work": "W17"}]
    direct = '<tool_call>{"name": "conduit_show", "arguments": "{\\"title\\": \\"T\\", \\"cards\\": []}"}</tool_call>'
    assert [leak.args for leak in leaked.shows(direct)] == [{"title": "T", "cards": []}]
    # Raw line breaks and tabs in the JSON's strings, as Hermes reads a call's own (notifier #1848).
    raw = '<tool_call>{"name": "tool_call", "arguments": {"calls": [{"name": "conduit_show", "arguments": ' \
          + json.dumps('{"markdown": "One\n\tTwo"}') + '}]}}</tool_call>'
    assert [leak.args for leak in leaked.shows(raw)] == [{"markdown": "One\n\tTwo"}]
    raw = '<tool_call>{"name": "conduit_show", "arguments": {"markdown": "One\n\tTwo"}}</tool_call>'
    assert [leak.args for leak in leaked.shows(raw)] == [{"markdown": "One\n\tTwo"}]


def test_other_calls_and_plain_replies_are_left_alone():
    assert leaked.shows("No calls here, <b>bold</b>.") == []
    assert leaked.shows("<tool_call><function=work_send><args><ref>W1</ref></args></function></tool_call>") == []
    assert leaked.shows("<tool_call>not a call</tool_call>") == []
    # Arguments nested too deep to read are no arguments, not an error.
    deep = "[" * 100_000
    assert leaked._arguments(deep) == {}
    assert leaked.shows('<tool_call>{"name": "tool_call", "arguments": {"calls": "' + deep + '"}}</tool_call>') == []
    assert leaked.shows(None) == [] and leaked.shows("<tool_call>" + "x" * leaked.MAX_REPLY) == []
    # Markup in a value stays its text; a tag left open closes with its parent.
    [leak] = leaked.shows("<tool_call><function=conduit_show><args><title>A <b>bold</b> one</title>"
                          "<markdown>x</args></function></tool_call>")
    assert leak.args["markdown"] == "x" and leak.args["title"] == "A <b>bold</b> one"
    # HTML in Markdown is the Markdown as written, in either shape.
    [leak] = leaked.shows("<tool_call><function=conduit_show><args><markdown>Run <code>x</code> next</markdown>"
                          "<cards><item><type>note</type><body>A <i>b</i></body></item></cards></args></function>"
                          "</tool_call>")
    assert leak.args["markdown"] == "Run <code>x</code> next"
    assert leak.args["cards"] == [{"type": "note", "body": "A <i>b</i>"}]
    [leak] = leaked.shows("<tool_call><function=conduit_show><parameter=markdown><b>Bold</b></parameter>"
                          "</function></tool_call>")
    assert leak.args["markdown"] == "<b>Bold</b>"
    # Left unclosed, the call ends at its last closing tag: prose after it stays.
    prose = "Here." + REVIEW_XML.replace("</function></tool_call>", "") + " Which one do you like?"
    [leak] = leaked.shows(prose)
    assert prose[leak.end:] == " Which one do you like?" and leak.args["title"] == "W17"
    cut = "Hi.<tool_call><function=conduit_show><parameter=title>T</parameter><parameter=markdown>Hello"
    [leak] = leaked.shows(cut)
    assert leak.end == len(cut) and leak.args["markdown"] == "Hello", "an unfinished parameter is the call's"
    closed = "<tool_call><function=conduit_show><parameter=markdown>Hello</parameter> Which one do you like?"
    [leak] = leaked.shows(closed)
    assert closed[leak.end:] == " Which one do you like?"
    # A fenced example of a call is the reply's text.
    example = "Call it like this:\n```xml\n" + REVIEW_XML + "\n```\nThen it shows."
    assert leaked.shows(example) == []
    assert len(leaked.shows(example + "\n" + REVIEW_XML)) == 1


def _hermes(monkeypatch, plugin, guards=()):
    """Hermes' handle_function_call as far as these tests need it: each
    plugin's pre_tool_call (``guards``, then this plugin's) may refuse the
    call; else the registered handler runs and post_tool_call sees it. The
    calls it got, for the asserts."""
    from conduit_push import show_tool, tool_dispatch
    calls = []

    def handle_function_call(name, args, session_id=None, turn_id=None, task_id=None):
        calls.append((name, args, session_id, turn_id))
        for guard in (*guards, plugin._pre_tool_call):
            block = guard(tool_name=name, args=args, session_id=session_id, turn_id=turn_id, task_id=task_id)
            if block:
                return json.dumps({"error": block["message"]})
        result = show_tool.handle(args, session_id=session_id, is_child=plugin._is_child, is_room=plugin._is_room_turn,
                                  room_board=plugin._save_room_board, desktop_board=plugin._save_desktop_board,
                                  line_board=plugin._keep_line_board, keep_diff=plugin._keep_diff,
                                  reviews=plugin._ReviewHost())
        plugin._post_tool_call(tool_name=name, args=args, result=result, session_id=session_id, turn_id=turn_id,
                               status="ok")
        return result

    monkeypatch.setattr(tool_dispatch, "dispatcher", lambda: handle_function_call)
    return calls


def test_another_plugins_guard_can_refuse_a_written_out_call(tmp_path, monkeypatch):
    """notifier#1388: a host's own pre_tool_call guard sees the call and its
    refusal stands; the cards are the reply's text."""
    plugin = _plugin()
    from conduit_push import show_tool
    monkeypatch.setattr(plugin, "get_hermes_home", lambda: tmp_path)
    monkeypatch.setattr(plugin, "_in_room_with_others", lambda session_id, platform=None: False)
    monkeypatch.setattr(plugin, "_is_child", lambda session_id: False)
    seen = []

    def guard(**kwargs):
        seen.append((kwargs["tool_name"], kwargs["args"].get("title")))
        return {"action": "block", "message": "Not on this host."}

    _hermes(monkeypatch, plugin, guards=(guard,))
    shown = []
    monkeypatch.setattr(show_tool, "handle", lambda *a, **k: shown.append(a) or "{}")
    cards = ("<tool_call>\n<function=conduit_show>\n<parameter=title>Dinner</parameter>\n<parameter=cards>"
             + json.dumps([MAP]) + "</parameter>\n</function>\n</tool_call>")
    out = plugin._transform_llm_output(response_text="Here you go." + cards, session_id="s1", model="m",
                                       platform="api_server")
    assert seen == [("conduit_show", "Dinner")] and not shown
    assert out.startswith("Here you go.") and "conduit-board" not in out and "<tool_call>" not in out


def test_a_written_out_call_shows_nothing_on_a_hermes_without_dispatch(monkeypatch):
    plugin = _plugin()
    from conduit_push import show_tool, tool_dispatch
    monkeypatch.setattr(tool_dispatch, "dispatcher", lambda: None)
    monkeypatch.setattr(show_tool, "handle", lambda *a, **k: (_ for _ in ()).throw(AssertionError("ran around Hermes")))
    assert plugin._shown_in_place({"title": "Dinner", "cards": [MAP]}, "s1", "").startswith("**"), "its Markdown"


def test_a_room_reply_is_left_as_it_is(monkeypatch):
    plugin = _plugin()
    monkeypatch.setattr(plugin, "_is_child", lambda session_id: False)
    monkeypatch.setattr(plugin, "_is_room_turn", lambda session_id: True)
    assert plugin._rescued_shows("Here." + REVIEW_XML, "room-s") is None
