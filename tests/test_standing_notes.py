"""Standing guidance is told once while the chat's replayed context holds it (notifier#1476)."""
from test_turn_surface import CONDUIT, client, gateway, plugin, progress_gateway  # noqa: F401

standing = plugin.standing_notes


def _replayed(*contexts, clean="earlier message"):
    """A conversation_history whose earlier user rows Hermes replays with *contexts* injected."""
    history = []
    for context in contexts:
        history.append({"role": "user", "content": clean, "api_content": f"{clean}\n\n{context}"})
        history.append({"role": "assistant", "content": "ok"})
    history.append({"role": "user", "content": "this turn"})
    return history


def test_replayed_reads_only_earlier_user_rows_api_content():
    history = [{"role": "user", "content": "a", "api_content": "a\n\nnote A"},
               {"role": "assistant", "content": "b", "api_content": "assistant bytes"},
               {"role": "user", "content": "c"},
               {"role": "user", "content": "d", "api_content": ""},
               "not a message", None,
               {"role": "user", "content": "e", "api_content": "e\n\nnote E"}]
    assert standing.replayed(history) == ["e\n\nnote E", "a\n\nnote A"]
    assert standing.replayed(None) == [] and standing.replayed({"role": "user"}) == []


def test_told_by_matches_word_for_word_only():
    told = standing.told_by(["hi\n\n[Conduit: rule one.]\n\n[Conduit: rule two.]"])
    assert told("[Conduit: rule one.]") and told("[Conduit: rule two.]")
    assert not told("[Conduit: rule one, reworded.]")
    assert not told("")
    assert standing.unless_told("[Conduit: rule one.]", told) is None
    assert standing.unless_told("[Conduit: new.]", told) == "[Conduit: new.]"
    assert standing.unless_told(None, told) is None


def test_only_the_newest_copy_of_a_note_counts():
    # Muse on notifier#1599: a note changed and changed back (A, then B, then
    # A) is told again, since the chat's newest copy of it is B's.
    a = "[Conduit: the user's iPhone shares Health with you.]"
    b = "[Conduit: the user's iPhone shares Health and Location with you.]"
    told = standing.told_by([f"two\n\n{b}", f"one\n\n{a}"])  # newest first
    assert standing.unless_told(a, told) == a
    assert standing.unless_told(b, told) is None
    assert not told("Health with you.]", slot="[Conduit: the user's iPhone shares")
    # A pointer told since isn't a copy: the newest full one still counts.
    told = standing.told_by(["three\n\n[Conduit: as told earlier.]", f"two\n\n{b}"])
    assert standing.unless_told(b, told) is None
    # Two kinds of note each have their own newest copy.
    other = "[Conduit: draw a board when it helps.]"
    told = standing.told_by([f"two\n\n{b}", f"one\n\n{a}\n\n{other}"])
    assert standing.unless_told(other, told) is None
    assert standing.never_told(a, slot="x") is False


def test_a_note_that_shrank_to_a_prefix_of_its_older_copy_is_told_again():
    # A rule that loses its last line is a prefix of the replayed one, not a copy of it.
    rule = "[Conduit: draw a board when it helps.]"
    told = standing.told_by([f"hi\n\n{rule}\n[Your saved card templates: weekly.]\n\n[Conduit: other.]"])
    assert told(rule)  # a part of a block is still found, for the browser how-to
    assert standing.unless_told(rule, told) == rule
    told = standing.told_by([f"hi\n\n{rule}\n\n[Conduit: other.]", f"hi\n\n{rule}"])
    assert standing.unless_told(rule, told) is None


def test_a_told_check_that_raises_keeps_the_note():
    def broken(_note):
        raise RuntimeError("boom")

    assert standing.unless_told("[Conduit: rule.]", broken) == "[Conduit: rule.]"


def test_old_history_beyond_the_scan_is_told_again():
    history = _replayed("[Conduit: old rule.]") + [{"role": "user", "content": "x"}] * standing.SCAN_MESSAGES
    assert not standing.told_by(standing.replayed(history))("[Conduit: old rule.]")


def test_progress_guidance_is_told_once_while_the_chat_replays_it(progress_gateway):
    gateway = progress_gateway
    guide = plugin.notify_tool.PROGRESS_NOTE
    first = gateway.turn(CONDUIT, "first")
    assert first == guide
    # Hermes replays the first turn's injected context on the next request: no second copy.
    assert gateway.turn(CONDUIT, "second", conversation_history=_replayed(first)) == ""
    # A history without api_content (compacted away, a new session, or a Hermes that doesn't replay):
    # told again.
    assert gateway.turn(CONDUIT, "third", conversation_history=[{"role": "user", "content": "first"}]) == guide
    assert gateway.turn(CONDUIT, "fourth") == guide


def test_changed_guidance_is_told_again(progress_gateway, monkeypatch):
    gateway = progress_gateway
    first = gateway.turn(CONDUIT, "first")
    monkeypatch.setattr(plugin.notify_tool, "progress_note", lambda: "[Conduit: a reworded progress note.]")
    assert gateway.turn(CONDUIT, "second", conversation_history=_replayed(first)) == \
        "[Conduit: a reworded progress note.]"


def test_conduit_first_and_progress_are_standing(progress_gateway, monkeypatch):
    gateway = progress_gateway
    monkeypatch.setattr(plugin.conduit_first, "note", lambda: "[Conduit: the user's iPhone shares X.]")
    first = gateway.turn(CONDUIT, "first")
    for note in ("[Conduit: the user's iPhone shares X.]", plugin.notify_tool.PROGRESS_NOTE):
        assert first.count(note) == 1
    assert gateway.turn(CONDUIT, "second", conversation_history=_replayed(first)) == ""
    # Only the one that changed comes back.
    monkeypatch.setattr(plugin.conduit_first, "note", lambda: "[Conduit: the user's iPhone shares X and Z.]")
    assert gateway.turn(CONDUIT, "third", conversation_history=_replayed(first)) == \
        "[Conduit: the user's iPhone shares X and Z.]"


def test_news_of_the_turn_is_never_held_back(progress_gateway, monkeypatch):
    gateway = progress_gateway
    monkeypatch.setattr(plugin, "_own_room_note", lambda _session, _message=None: "[Conduit: about the room.]")
    first = gateway.turn(CONDUIT, "first")
    second = gateway.turn(CONDUIT, "second", conversation_history=_replayed(first))
    assert second == "[Conduit: about the room.]"
