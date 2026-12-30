"""Whose call a tool call without a session id is.

execute_code's script calls tools through Hermes with no session id, only the
task of the execute_code call it runs in (its RPC and its kernel both pass that
call's task_id). Each running execute_code is kept here by its task, with its
chat and turn, so every rule reads a script's calls as that chat's
(notifier#784).
"""

from __future__ import annotations

import json
import threading
import time
from typing import Any

CODE_TOOL = "execute_code"
# A task whose end never came is forgotten after this long without a call.
KEEP_S = 3600.0

# By task: the chat, its turn, how many execute_code calls run under the task,
# and when its script last called a tool.
_running: dict[str, list] = {}
_lock = threading.Lock()


def chat(session_id: Any, turn_id: Any, task_id: Any) -> tuple[Any, Any]:
    """The chat and turn a call is from: for one with no session id, those
    of the execute_code call running under its task, if there is one."""
    if (isinstance(session_id, str) and session_id.strip()) or not isinstance(task_id, str) or not task_id:
        return session_id, turn_id
    with _lock:
        cell = _running.get(task_id)
        if not cell:
            return session_id, turn_id
        cell[3] = time.monotonic()  # kept while its script still calls tools
        return cell[0], cell[1]


def began(tool_name: Any, args: Any, session_id: Any, turn_id: Any, task_id: Any) -> None:
    """A tool call that may run (pre_tool_call): an execute_code's task is
    its chat's from here on."""
    if not isinstance(session_id, str) or not session_id.strip() or not isinstance(task_id, str) or not task_id \
            or not _runs_code(tool_name, args):
        return
    now = time.monotonic()
    with _lock:
        for stale in [key for key, cell in _running.items() if now - cell[3] > KEEP_S]:
            del _running[stale]
        cell = _running.get(task_id)
        if cell and cell[0] == session_id:
            cell[2] += 1
        else:
            _running[task_id] = [session_id, str(turn_id or ""), 1, now]


def ended(tool_name: Any, task_id: Any, args: Any = None) -> None:
    """An execute_code call ended (post_tool_call): its script calls no more
    tools under its task."""
    if not isinstance(task_id, str) or not task_id or not _runs_code(tool_name, args):
        return
    with _lock:
        cell = _running.get(task_id)
        if cell:
            cell[2] -= 1
            if cell[2] <= 0:
                del _running[task_id]


def _runs_code(tool_name: Any, args: Any) -> bool:
    return tool_name == CODE_TOOL or (tool_name == "tool_call" and CODE_TOOL in _called(args))


def _called(args: Any) -> list[str]:
    """The tools a tool_call names, as Hermes reads them: ``calls`` as a
    list, one call or JSON text, and the single ``name``."""
    if not isinstance(args, dict):
        return []
    calls = args.get("calls")
    if isinstance(calls, str):
        try:
            calls = json.loads(calls, strict=False)
        except (ValueError, RecursionError):
            calls = None
    entries = [*(calls if isinstance(calls, list) else [calls]), args]
    return [str(entry.get("name") or "").strip() for entry in entries if isinstance(entry, dict)]
