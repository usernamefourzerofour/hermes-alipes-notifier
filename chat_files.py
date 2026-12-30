"""Where a file named in a chat's reply is, read from the chat's own rows, and
the marks a compaction leaves in a stored row.

``resolve_name`` finds the file a reply names by its name or a relative path:
in the chat's folder, else at a path one of the chat's tool calls used. It
reads the profile's ``state.db`` read only and a bounded number of rows.

The dashboard loads this module by path, so it imports nothing from the
plugin package.
"""

from __future__ import annotations

import os
import re
import sqlite3
from pathlib import Path
from typing import Any, Callable, Iterable, List, Optional

MAX_PATH_CHARS = 4_096
# A message longer than this is clipped before it is scanned.
MAX_SCAN_CHARS = 200_000

# Hermes' compaction folds its summary into the first row it keeps when no
# role alternates (agent/context_compressor.py, _merge_summary_into_tail_row),
# and a cron note is often that row: the stored text is then the note
# between a header and a delimiter with the summary after, or the summary,
# an end marker and the note. Hermes' own words, held equal by
# upstream/test_cron_bot_chat.py.
MERGED_PRIOR_HEADER = "[PRIOR CONTEXT \u2014 for reference only; not a new message]"
MERGED_SUMMARY_DELIMITER = "[END OF PRIOR CONTEXT \u2014 COMPACTION SUMMARY BELOW]"
SUMMARY_END_MARKER = "--- END OF CONTEXT SUMMARY \u2014 respond to the message below, not the summary above ---"
# A context engine's summary in place of Hermes' own: LCM-X stores its
# frontier as a user row of parts headed "[Session Arc Summary (d1, node
# 22)]" (work_coord.LCM_SUMMARY_HEADER, the same pattern). A row it merged
# with keeps its own copy, so the whole carrier is nobody's attachments.
LCM_SUMMARY_HEADER = re.compile(r"\[(?:Recent|Session Arc|Durable|Depth-\d+) Summary \(d\d+, node \d+\)\]\n")
# Hermes' own summary standing alone, as a user row or a reply
# (work_coord._HERMES_ROWS starts the same way).
HERMES_SUMMARY_HEADS = ("[CONTEXT COMPACTION", "[CONTEXT SUMMARY]:")
_TRAILING = ".,;:!?)]}*_"


def _is_local_path(value: str) -> bool:
    return value.startswith(("/", "~/")) or bool(re.match(r"^[A-Za-z]:[/\\]", value))


def _columns(conn: sqlite3.Connection, table: str) -> set:
    return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}


def open_db(home: Any) -> sqlite3.Connection:
    """The profile's session store, read only."""
    path = Path(home) / "state.db"
    if not path.is_file():
        raise FileNotFoundError(str(path))
    conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=5.0,
                           check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


MAX_LINEAGE = 256


def lineage(conn: sqlite3.Connection, session_ids: Iterable[str], *, ancestors: bool = True) -> list:
    """The chats' sessions with the ones they continue from and the ones
    that continue them (a compression's continuation, a subagent's run),
    since Hermes keeps one chat's history across them. Without
    ``ancestors``, only the ones that continue them."""
    found = [sid for sid in dict.fromkeys(str(s) for s in session_ids if s)][:MAX_LINEAGE]
    if not found or "parent_session_id" not in _columns(conn, "sessions"):
        return found
    known = set(found)
    roots = []
    for sid in found:
        current, chain = sid, {sid}
        # One budget for every chain, so the ids stay a bounded IN (...).
        while ancestors and len(known) < MAX_LINEAGE:
            row = conn.execute("SELECT parent_session_id FROM sessions WHERE id = ?", (current,)).fetchone()
            parent = str(row[0]) if row and row[0] else ""
            if not parent or parent in chain:
                break
            current = parent
            chain.add(current)
            known.add(current)
        roots.append(current)
    frontier = list(dict.fromkeys(roots))
    expanded: set = set()
    while frontier and len(known) < MAX_LINEAGE:
        expanded.update(frontier)
        marks = ",".join("?" * len(frontier))
        children = [str(r[0]) for r in conn.execute(
            f"SELECT id FROM sessions WHERE parent_session_id IN ({marks})", frontier)]
        frontier = [c for c in dict.fromkeys(children) if c not in expanded]
        room = MAX_LINEAGE - len(known)
        frontier = [c for c in frontier if c in known] + [c for c in frontier if c not in known][:room]
        known.update(frontier)
    return list(known)


# The title Hermes gives a bot's one Bot Chat (Desktop's hermes-bots plugin
# and Conduit both find the chat by it, trimmed; a compression's
# continuation is titled "Bot Chat #2" and is found through its parent).
BOT_CHAT_TITLE = "Bot Chat"


def bot_chat_lineage(conn: sqlite3.Connection, session_columns: Optional[set] = None) -> list:
    """The profile's hidden Bot Chat sessions, with the sessions that
    continue them (never the ones they came from: a hidden room stays
    hidden). A profile has one Bot Chat; the same id budget as ``lineage``
    bounds a profile that somehow has more."""
    columns = _columns(conn, "sessions") if session_columns is None else session_columns
    if not {"hidden", "title"} <= columns:
        return []
    ids = [str(row[0]) for row in conn.execute(
        "SELECT id FROM sessions WHERE hidden = 1 AND TRIM(title, char(32, 9, 10, 13)) = ? LIMIT ?",
        (BOT_CHAT_TITLE, MAX_LINEAGE))]
    return lineage(conn, ids, ancestors=False) if ids else []


# --- A file a reply names ------------------------------------------------------
#
# A reply often names a file by its name or a path inside a project
# (`AppState.swift`, `Conduit/Views/X.swift`), not where it lives: the chat's
# working folder is often unset, and the agent worked somewhere else. The
# chat's own history says where: the tool calls and results that read or
# wrote the file carry its full path (hermes-conduit#1809). ``resolve_name``
# looks there, newest first, after the chat's folder.

# Rows of one chat read for a name, newest first.
RESOLVE_MAX_ROWS = 20_000
MAX_RESOLVE_NAME_CHARS = 512
# Paths a row offers, and how many a request checks on disk at most.
MAX_RESOLVE_CANDIDATES = 400
# A path starts at a / or ~/ of its own, never inside a relative one
# (backup/old.md isn't /old.md).
_ABS_PATH_RE = re.compile(r"""(?:(?<![A-Za-z0-9_.~-])~/|(?<![A-Za-z0-9_.~-])/)[^\s'"`<>()\[\]{},;|\\]+"""
                          r"""|(?<![A-Za-z0-9+.-])[A-Za-z]:[\\/][^\s'"`<>()\[\]{},;|]+""")


def _clean_name(name: str) -> str:
    text = str(name or "").strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    return text.rstrip("/")


# A path between quotes or backticks, where it may hold spaces or brackets
# (`/Users/me/My Project/Report (final).pdf`, a tool call's JSON string).
# Only its own quote ends it, so `/Users/me/John's Projects/a.md` is whole.
_QUOTED_PATH_RE = re.compile(r"""(["'`])((?:~/|/|(?<![A-Za-z0-9+.-])[A-Za-z]:[\\/])(?:(?!\1)[^\n]){1,%d})\1""" % MAX_PATH_CHARS)
# A sentence's own end after a path, which a name ending in `_` or `*` keeps.
_SENTENCE_END = ".,;:!?"
# What the bare-path pattern stops at, so a quoted path holding one is read whole.
_PATH_BREAK_RE = re.compile(r"""[\s<>()\[\]{},;|]""")


def _path_candidate(path: str, suffix: str, *, strip: str) -> Optional[str]:
    """``path`` as a file path ending in ``suffix``, or None."""
    path = path.rstrip(strip)
    if not path.startswith(("/", "~")):
        # The escape before a JSON string's closing quote isn't the path's.
        path = path.rstrip(strip + "\\")
        # A Windows path, compared and opened with forward slashes.
        path = re.sub(r"/+", "/", path.replace("\\", "/"))
    # grep's `path:12:` and a compiler's `path:12:5:`.
    path = re.sub(r":\d+(?::\d+)?:?$", "", path).rstrip(":")
    # A URL's //host/... (and a UNC share) is never a file here.
    if path.startswith("//"):
        return None
    if path.endswith("/" + suffix) and len(path) <= MAX_PATH_CHARS:
        return path
    # A folder, named with its trailing slash or by a path inside it
    # (/proj/.agents/skills/x/SKILL.md for .agents/skills/x, desktop issue
    # 686): the path up to the name, its outermost match. The host's check
    # tells a folder from a file that only shares the name.
    cut = path.find("/" + suffix + "/")
    if cut >= 0 and cut + 1 + len(suffix) <= MAX_PATH_CHARS:
        return path[:cut + 1 + len(suffix)]
    return None


# Inside a quoted run, a second path after a space or a , ; |: the run holds several
# paths ("/a/old.md moved to /b/new.md"), not one with spaces in it.
_ANOTHER_PATH_RE = re.compile(r"""[\s,;|](?:~/|/|[A-Za-z]:[\\/])""")


def _name_end(raw: str, suffix: str, strip: str) -> Optional[str]:
    """``raw`` up to where ``suffix`` ends it, when only ``strip``
    characters follow (``/notes/why?.`` for ``why?``)."""
    end = raw.replace("\\", "/").rfind("/" + suffix)
    if end < 0:
        return None
    end += 1 + len(suffix)
    tail = raw[end:]
    return raw[:end] if all(char in strip for char in tail) else None


def _bare_candidate(raw: str, suffix: str) -> Optional[str]:
    """A bare-pattern match as a path ending in ``suffix``, or None.
    Trailing punctuation is the sentence's, unless the name ends in it."""
    return (_path_candidate(raw, suffix, strip=_TRAILING + "'\"")
            or _path_candidate(_name_end(raw, suffix, _TRAILING + "'\"\\") or "", suffix, strip=""))


def _path_tokens(text: str, suffix: str, *, quoted_whole: bool = True) -> Iterable[str]:
    """Absolute paths in ``text`` that contain ``suffix`` (a whole name or
    whole trailing folders: ``/a/b/AppState.swift`` for
    ``AppState.swift``, never ``/a/MyAppState.swift``), in the order they
    appear. A candidate ends in it, or (a folder's own path,
    ``_path_candidate``) is cut at it. A quoted run that is one path with spaces, brackets or an
    apostrophe in it is never read in pieces; with ``quoted_whole`` it is
    read whole. Only a host that checks each candidate can tell a quoted
    path from quoted prose that ends in one, so an SSH profile, which
    can't, reads neither."""
    if suffix.rsplit("/", 1)[-1] not in text:
        return
    found: list = []
    whole_runs: list = []
    for match in _QUOTED_PATH_RE.finditer(text):
        run = match.group(2)
        if not _PATH_BREAK_RE.search(run.replace("'", " ")):
            continue  # the bare-path pattern reads it whole
        # A nested JSON string's quote comes escaped: \" ends the path.
        strip = " \t\\" + _SENTENCE_END
        if _ANOTHER_PATH_RE.search(run):
            # Most likely several paths, read piece by piece. A folder can
            # end in a separator, though (/data/a;/b/old.md), so a host that
            # checks tries the whole run too, before its pieces.
            path = quoted_whole and (
                _path_candidate(run, suffix, strip=" \t\\")
                or _path_candidate(_name_end(run, suffix, strip) or "", suffix, strip=""))
            if path:
                found.append((match.end(2), path))
            continue
        head = _ABS_PATH_RE.match(run)
        if head and _bare_candidate(head.group(0), suffix):
            # It opens with the whole path ("/srv/old.md renamed to
            # backup/old.md"): what follows is prose, read as such.
            continue
        path = (_path_candidate(run, suffix, strip=" \t\\")
                or _path_candidate(_name_end(run, suffix, strip) or "", suffix, strip=""))
        if not path:
            continue  # not a path ending in the name: its pieces may be ("/a/b.md (/c/d.md)")
        # One path: a piece of it (/AppState.swift after `Reports (2026)`)
        # isn't a file the chat named.
        whole_runs.append(match.span(2))
        if quoted_whole:
            found.append((match.start(2), path))
    for match in _ABS_PATH_RE.finditer(text):
        if any(lo <= match.start() < hi for lo, hi in whole_runs):
            continue
        path = _bare_candidate(match.group(0), suffix)
        if path:
            found.append((match.start(), path))
    for _, path in sorted(found, key=lambda item: item[0]):
        yield path


def _join_folder(folder: str) -> str:
    """A recorded folder a relative name can be joined to, or "" for none
    (nothing recorded, the disk's top, a bare ``~``)."""
    folder = (folder or "").strip()
    if re.match(r"^[A-Za-z]:[\\/]", folder):
        folder = re.sub(r"/+", "/", folder.replace("\\", "/"))
    folder = folder.rstrip("/")
    if folder and folder != "~" and not re.fullmatch(r"[A-Za-z]:", folder) and _is_local_path(folder + "/"):
        return folder
    return ""


def resolve_name(conn: sqlite3.Connection, session_ids: Iterable[str], name: str, *,
                 exists: Optional[Callable[[str], bool]] = None,
                 default_folder: Optional[str] = None,
                 max_rows: int = RESOLVE_MAX_ROWS) -> dict:
    """Where the file or folder a chat's reply names as ``name`` (a bare
    name or a relative path) is: joined to the chat's working folder, then to its git
    repository's top (a project chat often works in a subfolder while its
    replies name files from the top, hermes-conduit#1809), then, for a chat
    with no folder recorded, to ``default_folder`` (the profile's configured
    terminal folder, which Hermes' file tools resolve such a chat's relative
    paths against); else the newest absolute path ending in it (or, for a
    folder, holding it: desktop issue 686) that the chat's own messages
    (tool calls, tool results, replies) carry. Hidden sessions in the lineage (a room
    the chat was branched from) are left out, as the Artifacts list leaves
    them out, except the ids asked for and the Bot Chat's. ``exists`` checks
    a candidate on the host (and refuses one it won't show); without it (a
    profile whose files are on another machine) the folder's join, else the
    newest candidate, is taken unchecked. ``{"path": None}`` when nothing
    names it."""
    suffix = _clean_name(name)
    if not suffix or len(suffix) > MAX_RESOLVE_NAME_CHARS or "\n" in suffix:
        return {"path": None}
    if _is_local_path(suffix):
        if suffix.startswith("//"):
            return {"path": None}
        if exists is None or exists(os.path.expanduser(suffix)):
            return {"path": suffix, "via": "absolute"}
        return {"path": None}
    if any(part == ".." for part in suffix.split("/")):
        return {"path": None}
    wanted = [sid for sid in session_ids if sid]
    chat = lineage(conn, wanted)
    session_columns = _columns(conn, "sessions")
    if chat and "hidden" in session_columns:
        shown = {*wanted, *bot_chat_lineage(conn, session_columns)}
        hidden = {str(row[0]) for row in conn.execute(
            f"SELECT id FROM sessions WHERE COALESCE(hidden, 0) != 0 AND id IN ({','.join('?' * len(chat))})", chat)}
        chat = [sid for sid in chat if sid in shown or sid not in hidden]
    if not chat:
        return {"path": None}
    marks = ",".join("?" * len(chat))
    checked: set = set()

    def found(path: str) -> bool:
        if path in checked or len(checked) >= MAX_RESOLVE_CANDIDATES:
            return False
        checked.add(path)
        return exists is None or exists(os.path.expanduser(path))

    # The chat's own folder first, then those of the sessions it continues
    # or that continue it, the most recently active first; after them, the
    # tops of their git repositories; with no folder recorded at all (or a
    # store that keeps none), the terminal's.
    cwds: List[str] = []
    roots: List[str] = []
    if "cwd" in session_columns:
        repo = "s.git_repo_root" if "git_repo_root" in session_columns else "NULL"
        rows = conn.execute(
            f"SELECT s.id, s.cwd, {repo} FROM sessions s WHERE s.id IN ({marks}) ORDER BY "
            f"(SELECT MAX(m.id) FROM messages m WHERE m.session_id = s.id) DESC, s.id", chat).fetchall()
        folders = {str(row[0]): (str(row[1] or ""), str(row[2] or "")) for row in rows}
        order = [sid for sid in wanted if sid in folders] + [str(row[0]) for row in rows if str(row[0]) not in wanted]
        cwds = [_join_folder(folders[sid][0]) for sid in order]
        roots = [_join_folder(folders[sid][1]) for sid in order]
    tried = [*cwds, *roots]
    if not any(cwds) and default_folder:
        tried.append(_join_folder(default_folder))
    for folder in dict.fromkeys(f for f in tried if f):
        candidate = f"{folder}/{suffix}"
        if found(candidate):
            return {"path": candidate, "via": "folder"}

    # Only a host that checks each candidate can tell a quoted path from
    # quoted prose that ends in one.
    host_checks = exists is not None and getattr(exists, "checks_host", True)
    message_columns = _columns(conn, "messages")
    tool_calls = "tool_calls" if "tool_calls" in message_columns else "NULL"
    # The name's last part narrows the rows sqlite hands back (after a / or,
    # on Windows, a \\).
    leaf = suffix.rsplit("/", 1)[-1].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    sql = (f"SELECT content, {tool_calls} AS tool_calls FROM messages WHERE session_id IN ({marks}) "
           f"AND (content LIKE ? ESCAPE '\\' OR {tool_calls} LIKE ? ESCAPE '\\') ORDER BY id DESC LIMIT ?")
    pattern = f"%{leaf}%"
    for row in conn.execute(sql, [*chat, pattern, pattern, max(1, int(max_rows))]):
        for column in ("content", "tool_calls"):
            text = row[column]
            if not isinstance(text, str):
                continue
            # A JSON-encoded tool call escapes nothing in a POSIX path, but
            # a result can hold one as an escaped string.
            text = text[:MAX_SCAN_CHARS].replace("\\/", "/").replace("\\\\", "\\")
            # Newest mention in the row first, as rows are.
            for path in reversed(list(_path_tokens(text, suffix, quoted_whole=host_checks))):
                if found(path):
                    return {"path": path, "via": "chat"}
        if len(checked) >= MAX_RESOLVE_CANDIDATES:
            break
    return {"path": None}
