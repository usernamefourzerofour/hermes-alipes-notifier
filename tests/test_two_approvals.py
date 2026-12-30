"""Several approvals waiting in one chat: answering one keeps the notification for the others."""
import sys
import types

import pytest

from test_turn_end_pushes import plugin, pushed  # noqa: F401


@pytest.fixture
def routing(pushed, monkeypatch):
    visible = []
    for module, names in ((plugin.calls, ['alert', 'note_waiting', 'cancel_alerts']),
                          (plugin.live_activity.reporter, ['waiting', 'thinking']), (plugin.live_steps, ['step'])):
        for name in names:
            monkeypatch.setattr(module, name, lambda *a, label=name, **kw: visible.append(label))
    monkeypatch.setattr(plugin, '_approval_routings', {})
    queue = {'run_owner': 'req_owner'}
    gate = types.ModuleType('approval.gate')
    gate.get_pending_gateway_approval = lambda key: (dict(command='example', description='ask', request_id=queue[key])
                                                     if key in queue else None)
    monkeypatch.setitem(sys.modules, 'approval.gate', gate)

    def ask(key, chat='shared'):
        plugin._pre_approval_request(session_key=key, session_id=chat, command='example', description='ask')

    return visible, queue, ask


def two_delivered(monkeypatch):
    """Two approvals delivered under one key, with what the Needs you list and the clears then hold."""
    asked = {command: dict(session_key='run_owner', session_id='shared', command=command, description=command)
             for command in ('example', 'another')}
    listed, clears = [], []
    monkeypatch.setattr(plugin.calls, 'note_waiting', lambda *a, command, **kw: listed.append(command))
    monkeypatch.setattr(plugin.calls, 'alert', lambda key, kind, reason, **kw: listed.append(f'call {reason}'))
    monkeypatch.setattr(plugin.calls, 'cancel_alerts', lambda *a: listed.clear())
    monkeypatch.setattr(plugin, '_emit_approval_clear', lambda key, chat: clears.append((key, chat)))
    for one in asked.values():
        plugin._pre_approval_request(**one)
    return asked, listed, clears


@pytest.mark.parametrize('first, other', [('example', 'another'), ('another', 'example')])
def test_answering_one_of_two_delivered_approvals_keeps_the_other_waiting(first, other, routing, pushed, monkeypatch):
    visible, queue, _ = routing
    asked, listed, clears = two_delivered(monkeypatch)
    assert len(pushed) == 2
    plugin._post_approval_response(**asked[first], choice='once')
    assert not clears and 'thinking' not in visible
    # The chat's one call and Needs you entry are for the approval that still waits.
    assert listed[-1] == other and f'call {other}' in listed
    queue.pop('run_owner')
    plugin._post_approval_response(**asked[other], choice='once')
    assert clears == [('run_owner', 'shared')] and not listed


def test_two_approvals_answered_at_once_leave_nothing_waiting(routing, pushed, monkeypatch):
    asked, listed, clears = two_delivered(monkeypatch)
    pending = sys.modules['approval.gate'].get_pending_gateway_approval

    def answered_meanwhile(key):
        # The other's answer lands while this one asks Hermes what still waits.
        sys.modules['approval.gate'].get_pending_gateway_approval = pending
        plugin._post_approval_response(**asked['another'], choice='once')
        return pending(key)

    sys.modules['approval.gate'].get_pending_gateway_approval = answered_meanwhile
    plugin._post_approval_response(**asked['example'], choice='once')
    assert clears == [('run_owner', 'shared')] and not listed


def test_an_approval_that_ended_unreported_does_not_keep_the_notification(routing, pushed, monkeypatch):
    _, queue, ask = routing
    ask('run_owner')  # interrupted: Hermes never says it ended
    other = dict(session_key='run_owner', session_id='shared', command='another', description='ask')
    plugin._pre_approval_request(**other)
    queue.pop('run_owner')
    clears = []
    monkeypatch.setattr(plugin, '_emit_approval_clear', lambda key, chat: clears.append((key, chat)))
    plugin._post_approval_response(**other, choice='once')
    assert clears == [('run_owner', 'shared')]
