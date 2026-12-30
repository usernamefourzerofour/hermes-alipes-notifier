"""Files named in a chat, and the folder a hosted install keeps its files in."""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sqlite3
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from fastapi import HTTPException, Query, Response

from . import core

logger = core.logger
router = core.router


# --- Files a chat names ---

CHAT_FILES_LIMIT = 60
CHAT_FILES_WINDOW_S = 60.0
# The ids one chat is known by (its runtime and stored ids).
CHAT_FILES_MAX_SESSIONS = 16
CHAT_FILES_MAX_ID_LENGTH = 200
# Each read is bounded (rows scanned, sqlite's busy wait); this backstops it.
CHAT_FILES_TIMEOUT_S = 25.0
# File lookups (GET /workspace/resolve) share the readers, with a bucket
# of their own.
_resolve_limiter = core._MintLimiter(CHAT_FILES_LIMIT, CHAT_FILES_WINDOW_S,
                                     message="Too many file lookups; try again shortly")
_chat_files_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="conduit-chat-files")
# A timed-out read keeps its worker until it ends, so a request finding both
# busy is turned away rather than queued behind them.
_chat_files_slots = threading.BoundedSemaphore(2)
_chat_files_module: Any = None
_chat_files_module_lock = threading.Lock()


def _chat_files() -> Any:
    """chat_files.py in the plugin's folder, loaded once."""
    global _chat_files_module
    with _chat_files_module_lock:
        if _chat_files_module is None:
            path = os.path.join(core._plugin_root(), "chat_files.py")
            spec = importlib.util.spec_from_file_location("conduit_push_dashboard_chat_files", path)
            if spec is None or spec.loader is None or not os.path.isfile(path):
                raise core.TokenError(501, "This plugin install is missing chat_files.py; update the plugin")
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            _chat_files_module = module
        return _chat_files_module


class _BoundaryUnknown(Exception):
    """Hermes has a managed-files policy but couldn't say what it is."""


def _managed_boundary() -> Optional[str]:
    """The one folder a hosted or locked install keeps its files under, as
    Hermes' own file routes do there (its real path), or None on an install
    with none: a personal one, or a Hermes from before the policy existed.
    A policy Hermes has but can't read (an unreadable file, an upstream
    change, or HERMES_DASHBOARD_FILES_ROOT set without Hermes' policy helper)
    raises _BoundaryUnknown: an unknown limit is never no limit
    (notifier issue 834)."""
    global _boundary_unknown_logged
    try:
        from hermes_cli.web_server_files import _managed_files_policy
    except ImportError as exc:
        _managed_files_policy = getattr(sys.modules.get("hermes_cli.web_server"), "_managed_files_policy", None)
        if not callable(_managed_files_policy):
            if os.environ.get("HERMES_DASHBOARD_FILES_ROOT", "").strip():
                _note_degraded(True)
                if not _boundary_unknown_logged:
                    _boundary_unknown_logged = True
                    logger.warning(
                        "Conduit workspace files: HERMES_DASHBOARD_FILES_ROOT is set but Hermes' "
                        "managed-files policy couldn't be imported (%s); workspace files are refused until it can",
                        type(exc).__name__)
                raise _BoundaryUnknown() from exc
            _note_degraded(False)
            return None
    try:
        locked = _managed_files_policy(None, create_root=False).locked_root
        boundary = os.path.realpath(str(locked)) if locked is not None else None
    except Exception as exc:
        # On Conduit's plugin page too, until the policy reads again.
        _note_degraded(True)
        if not _boundary_unknown_logged:
            _boundary_unknown_logged = True
            logger.warning("Conduit workspace files: Hermes' managed-files policy couldn't be read (%s); "
                           "workspace files are refused until it can", type(exc).__name__)
        raise _BoundaryUnknown() from exc
    _note_degraded(False)
    return boundary


_boundary_unknown_logged = False
# Whether the log says this Hermes has no Docker path mapping.
_workspace_unmapped_logged = False


def _note_degraded(unknown: bool) -> None:
    """Whether the Folder is refusing for an unreadable files policy, for
    the capabilities route's ``degraded`` (degraded.py); never fails a read."""
    try:
        module = core._plugin_package_module("degraded")
        (module.note if unknown else module.clear)(module.WORKSPACE_FILES)
    except Exception:  # noqa: BLE001 — a plugin folder without degraded.py
        logger.debug("Conduit workspace files: couldn't note the Folder's state", exc_info=True)


# GET /workspace/resolve: where a file a chat's reply names by its name or a
# relative path is (hermes-conduit#1809), from the chat's folder, its git
# repository's top, the terminal's folder for a chat with none, and its own
# tool calls (chat_files.resolve_name). Conduit asks when such a link is
# tapped, with each id the chat goes by, and opens the Folder at the answer.

def resolve_file(name: str, session_ids: Optional[List[str]], profile: Optional[str]) -> Dict[str, Any]:
    """Where ``name`` is, for the profile's chat (called inside the profile scope)."""
    from hermes_constants import get_hermes_home

    ids = [sid.strip() for sid in session_ids or []
           if sid and sid.strip() and len(sid) <= CHAT_FILES_MAX_ID_LENGTH][:CHAT_FILES_MAX_SESSIONS]
    index = _chat_files()
    try:
        conn = index.open_db(get_hermes_home())
    except FileNotFoundError:
        return {"path": None}
    try:
        exists = _host_file_check(profile)
        found = index.resolve_name(conn, ids, name, exists=exists, default_folder=_terminal_folder())
    finally:
        conn.close()
    if found.get("path"):
        # A folder opens on its entries (desktop issue 686). A profile whose
        # files are on its SSH machine asks that machine (notifier#1139); if
        # it can't, a name written with its trailing slash is a folder there.
        is_folder = getattr(exists, "is_folder", None)
        if is_folder is not None:
            found["isDirectory"] = bool(is_folder(os.path.expanduser(found["path"])))
        else:
            found["isDirectory"] = _remote_is_folder(profile, found["path"], name)
    return found


def _remote_is_folder(profile: Optional[str], path: str, name: str) -> bool:
    guess = name.strip().endswith(("/", "\\"))
    try:
        from hermes_cli.web_routers.files import _fs_backend

        machine = _fs_backend(profile)
        return _host_files().ssh_is_folder(machine, path) if machine is not None else guess
    except Exception:  # the SSH machine didn't answer: the name's own slash says
        logger.debug("Conduit workspace resolve: couldn't ask the SSH machine about %s", path, exc_info=True)
        return guess


def _terminal_folder() -> Optional[str]:
    """The profile's configured terminal folder (``terminal.cwd``), which
    Hermes' file tools resolve a relative path against when a chat recorded
    no folder of its own; None when it isn't set to an absolute folder on
    this host (unset, ``.``, ``auto``, or a sandbox's own path). Read inside
    the profile scope."""
    try:
        from hermes_cli.config import load_config
        terminal = load_config().get("terminal") or {}
    except Exception:
        return None
    if not isinstance(terminal, dict):
        return None
    backend = str(terminal.get("backend") or "local").strip().lower()
    raw = terminal.get("cwd")
    if backend != "local" or not isinstance(raw, str):
        return None
    folder = os.path.expanduser(raw.strip())
    return folder if os.path.isabs(folder) else None


def _host_file_check(profile: Optional[str]) -> Callable[[str], bool]:
    """Whether a path the chat named is one the Folder would open: not a
    secret file, inside a hosted install's folder, and (on this host, through
    Hermes' own mapping of a Docker profile's paths) a file or a folder
    (desktop issue 686; ``is_folder`` tells which). A profile whose
    files are on its SSH machine checks only the first, and the folder's
    join, else the newest path, is taken."""
    # Without the plugin's own denylist, refuse as the Folder's routes do.
    sensitive_default = _host_files().default_sensitive
    try:
        from hermes_cli.web_routers.files import _fs_backend, _fs_profile_home, _is_sensitive_path
        remote = _fs_backend(profile) is not None
        home = None if remote else _fs_profile_home(profile)
    except Exception:
        # Without Hermes' own routing an SSH profile's paths would be checked
        # on this host and its secret-file check lost: refuse, as the Folder does.
        raise core.TokenError(501, "This Hermes can't route workspace files; update Hermes")
    try:
        from hermes_cli.web_server_files import _agent_fs_path
    except Exception:
        global _workspace_unmapped_logged
        if not _workspace_unmapped_logged:
            _workspace_unmapped_logged = True
            logger.warning("Conduit workspace files: Hermes has no _agent_fs_path; Docker paths aren't mapped")
        _agent_fs_path = None
    boundary = None
    if not remote:
        try:
            boundary = _managed_boundary()
        except _BoundaryUnknown:
            # No file is one the Folder would open while its limit is unknown.
            unknown = lambda path: False
            unknown.checks_host = True  # type: ignore[attr-defined]
            return unknown

    def host_path(path: str) -> str:
        return str(_agent_fs_path(path, profile_home=home)) if _agent_fs_path is not None else path

    def exists(path: str) -> bool:
        try:
            if sensitive_default is not None and sensitive_default(path):
                return False
            if _is_sensitive_path is not None and _is_sensitive_path(Path(path)):
                return False
            if remote:
                return True
            target = host_path(path)
            if boundary is not None:
                real = os.path.realpath(target)
                if real != boundary and not real.startswith(boundary.rstrip(os.sep) + os.sep):
                    return False
            return os.path.isfile(target) or os.path.isdir(target)
        except Exception:
            return False

    if not remote:
        def is_folder(path: str) -> bool:
            try:
                return os.path.isdir(host_path(path))
            except Exception:
                return False

        exists.is_folder = is_folder  # type: ignore[attr-defined]

    # An SSH profile's answer isn't a check of the file, so quoted prose
    # ending in a name can't be told from a quoted path there.
    exists.checks_host = not remote
    return exists


@router.get("/workspace/resolve")
async def get_workspace_resolve(response: Response, path: str, session_id: Optional[List[str]] = Query(None),
                                profile: Optional[str] = None) -> Dict[str, Any]:
    response.headers["Cache-Control"] = "no-store"
    no_store = {"Cache-Control": "no-store"}
    # The slot is freed exactly once, however the request ends.
    state = {"started": False, "abandoned": False}
    state_lock = threading.Lock()

    def job() -> Dict[str, Any]:
        with state_lock:
            if state["abandoned"]:
                return {"path": None}
            state["started"] = True
        try:
            return resolve_file(path, session_id, profile)
        finally:
            _chat_files_slots.release()

    try:
        await core._scoped_acquire(_resolve_limiter, profile)
        if not _chat_files_slots.acquire(blocking=False):
            raise HTTPException(status_code=503, detail="Hermes is still reading chats; try again shortly",
                                headers=no_store)
        try:
            result = await asyncio.wait_for(core._run_scoped(profile, job, _chat_files_executor),
                                            timeout=CHAT_FILES_TIMEOUT_S)
        except BaseException:
            with state_lock:
                if not state["started"]:
                    state["abandoned"] = True
                    _chat_files_slots.release()
            raise
    except HTTPException:
        raise
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Finding that file took too long; try again", headers=no_store)
    except core.TokenError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc), headers=no_store)
    except sqlite3.Error as exc:
        logger.warning("Conduit couldn't read the session store to find a file: %s", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Hermes' session store is busy; try again shortly",
                            headers=no_store)
    except Exception as exc:
        raise core._unexpected("resolve", exc, feature="Workspace files")
    return {"ok": True, **result}

def _host_files() -> Any:
    """host_files.py in the plugin's folder."""
    return core._plugin_package_module("host_files")
