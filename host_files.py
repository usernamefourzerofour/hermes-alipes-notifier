"""Files on the host the plugin never opens, and a look at a profile's SSH machine.

``default_sensitive`` is Hermes' own read-side denylist (``.env``, credential
stores) with the plugin's own secret files: a voice message, the speech
server's key file and a file name tapped in a chat are each checked with it.
``ssh_is_folder`` asks a profile's SSH machine whether a path a reply names is
a folder there, through Hermes' own SSH adapter.
"""

from __future__ import annotations

import posixpath
import shlex
from typing import Any

# Hermes' read-side denylist, used when its own isn't importable.
_SENSITIVE_FILES = frozenset({
    ".env", ".envrc", "auth.json", "credentials.json", ".netrc", ".pgpass", "id_rsa", "id_ed25519",
    "id_ecdsa", "id_dsa",
    "conduit-push.json", "conduit-local-live.json", "dashboard-forward.key",
    "conduit-health.sqlite3", "conduit-location.sqlite3", "conduit-phone.sqlite3",
    "conduit-inbox.sqlite3",
})
_SENSITIVE_DIRS = frozenset({
    "mcp-tokens", "pairing", ".ssh", ".gnupg",
    "conduit-push-devices", "conduit-rooms", "conduit-studio", "conduit-pc",
})

MAX_PATH_CHARS = 4096
# A folder check for a reply's link: long enough for a slow machine to
# answer, and with room inside the resolve request's own 25 s limit, so one
# that doesn't answer falls back to the name's slash rather than a 504.
SSH_FOLDER_CHECK_TIMEOUT_S = 15


def is_sensitive_name(name: str) -> bool:
    lowered = name.lower()
    if lowered == ".env" or lowered.startswith(".env.") or lowered == ".envrc":
        return True
    if lowered in _SENSITIVE_FILES:
        return True
    if lowered.endswith(("-wal", "-shm", "-journal")):
        return lowered.rsplit("-", 1)[0] in _SENSITIVE_FILES
    return False


def default_sensitive(path: str) -> bool:
    parts = [part for part in path.replace("\\", "/").split("/") if part]
    if parts and is_sensitive_name(parts[-1]):
        return True
    return any(part.lower() in _SENSITIVE_DIRS for part in parts)


def ssh_is_folder(fs: Any, path: str) -> bool:
    """Whether ``path`` is a folder on the SSH machine behind Hermes' adapter
    ``fs`` (a reply's link, desktop issue 686): one bounded step. Raises when
    the path isn't one or the machine doesn't answer."""
    if not isinstance(path, str) or not path.strip() or len(path) > MAX_PATH_CHARS or "\x00" in path:
        raise ValueError("not a path")
    # Hermes made the adapter's normalize public (hermes-agent 9d4724c,
    # 2026-11-11); hosts from before it only have _normalize.
    normalize = getattr(fs, "normalize", None) or fs._normalize
    # It trims a path, and a name's own last space with it, so it's given
    # something inside the path and the path is read off that.
    folder = posixpath.dirname(normalize(path.rstrip("/") + "/x"))
    result = fs._execute(f"[ -d {shlex.quote(folder)} ] && echo folder || echo other", stdin_data=None,
                         timeout=SSH_FOLDER_CHECK_TIMEOUT_S)
    if result.get("returncode") not in (0, None):
        raise OSError("the SSH machine didn't answer")
    return "folder" in (result.get("output", "") or "").splitlines()
