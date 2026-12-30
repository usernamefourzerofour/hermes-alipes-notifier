"""Read-only reading of the rows in Hermes' own state.db, for the chats lists.

Each read opens its own short connection and raises ``HermesUnreadable`` when the
database or a column it needs isn't there, so the caller can tell "Hermes has no
row" from "can't tell". A row's words are read as the chat shows them: without a
turn's added context, and without a summary a compaction folded in.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

STATE_DB = "state.db"


class HermesUnreadable(Exception):
    """state.db is missing, locked past the timeout, or shaped differently."""


def _drawn(content: Any, metadata: Any) -> Any:
    try:
        from . import joined_words  # this module is also read on its own
    except ImportError:
        return content
    return joined_words.drawn(content, metadata)


def _connect(home: Path) -> sqlite3.Connection:
    path = Path(home) / STATE_DB
    if not path.exists():
        raise HermesUnreadable(f"no {STATE_DB} in the Hermes home")
    try:
        conn = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2.0)
    except sqlite3.Error as error:
        raise HermesUnreadable(str(error)) from error
    conn.row_factory = _row
    conn.create_function("conduit_drawn", 2, _drawn, deterministic=True)  # _shown calls it
    return conn


# Hermes gives the model a turn's recalled memory (fenced in
# <memory-context>) and plugins' pre_llm_call notes, ours included, with the
# user's message. On a text turn they ride in api_content and content stays
# what was typed. On a turn with a picture they go in as one more text part
# after the pictures, and the stored row keeps it (Hermes #71998): flattened,
# the text after the pictures' [screenshot] lines. Conduit's bubble drops it
# the same way (MessageNormalizer.removingTurnContext).
_MEMORY_CONTEXT = re.compile(r"<\s*memory-context\s*>[\s\S]*?(?:<\s*/\s*memory-context\s*>|\Z)", re.IGNORECASE)
# One line per picture the prompt held (agent/session_persistence.py _image_marker).
_PICTURE_LINE = re.compile(r"[ \t]*\[screenshot(?: detail=(?:low|high|auto))?\][ \t]*")


def typed(content: Any) -> Any:
    """A stored prompt as the user typed it, without the turn's context;
    anything but text as it is."""
    if not isinstance(content, str) or ("[screenshot" not in content and "memory-context" not in content.lower()):
        return content
    lines = content.split("\n")
    last = max((index for index, line in enumerate(lines) if _PICTURE_LINE.fullmatch(line)), default=None)
    text = "\n".join(lines[:last + 1]) if last is not None else content
    text = _MEMORY_CONTEXT.sub("", text)
    return content if text == content else text.strip()


# A chat's summary is nobody's message: Hermes' own handoff, standing alone
# (a row it merged into keeps the user's words after its end marker), and a
# context engine's in its place, LCM-X's frontier stored as a user row of
# parts headed "[Session Arc Summary (d1, node 22)]" (work_coord's
# LCM_SUMMARY_HEADER, the same shape), which a compaction carries forward as
# a fresh row; a row it merged with keeps its own copy. Read as the user
# writing, an 88,000-character summary of old arcs passed for today's chat.
_SUMMARY_HEADS = tuple(f"[[]{label} Summary (d[0-9]*, node [0-9]*)]*"
                       for label in ("Recent", "Session Arc", "Durable", "Depth-[0-9]*"))
_HERMES_SUMMARY_HEADS = ("[[]CONTEXT COMPACTION*", "[[]CONTEXT SUMMARY]:*")
_SUMMARY_END = "END OF CONTEXT SUMMARY"


def _not_summary(alias: str = "") -> str:
    """SQL: the row (``alias``-qualified) is not a summary: a context engine's
    (``_SUMMARY_HEADS``), or Hermes' own standing alone
    (``_HERMES_SUMMARY_HEADS`` with no end marker)."""
    content, role = f"COALESCE({alias}content, '')", f"{alias}role"
    head = f"ltrim(substr({content}, 1, 80), ' ' || char(9, 10, 13))"
    lcm = " OR ".join(f"{head} GLOB '{glob}'" for glob in _SUMMARY_HEADS)
    hermes = " OR ".join(f"{head} GLOB '{glob}'" for glob in _HERMES_SUMMARY_HEADS)
    return (f"NOT ({role} IN ('user', 'assistant') AND ({lcm} OR (({hermes}) AND instr({content}, '{_SUMMARY_END}') = 0)))")


# Hermes' compaction folds its summary into the first row it keeps when no
# role alternates (agent/context_compressor.py, _merge_summary_into_tail_row),
# a user row or a reply: the row's words between a header and a delimiter
# with the summary after, or the summary, an end marker and the row's words (artifacts_index reads
# the same shapes, held equal by upstream/test_cron_bot_chat.py).
_MERGED_PRIOR_HEADER = "[PRIOR CONTEXT \u2014 for reference only; not a new message]"
_MERGED_SUMMARY_DELIMITER = "[END OF PRIOR CONTEXT \u2014 COMPACTION SUMMARY BELOW]"
_SUMMARY_END_MARKER = "--- END OF CONTEXT SUMMARY \u2014 respond to the message below, not the summary above ---"


def _shown(alias: str = "") -> str:
    """SQL: the row's ``content`` (``alias``-qualified), a user row's or a
    reply's without the summary a compaction folded into it, so a cut from
    its head reads the row's own words. A row Hermes joined from several
    reads as the chat draws it (``joined_words``), so a bot's note joined to
    the user's message never passes for theirs."""
    content, role, blank = f"{alias}content", f"{alias}role", "' ' || char(9, 10, 13)"
    header, delimiter, end = len(_MERGED_PRIOR_HEADER), _MERGED_SUMMARY_DELIMITER, _SUMMARY_END_MARKER
    metadata = f"{alias}display_metadata"
    return (f"(CASE WHEN {role} = 'user' AND instr(COALESCE({metadata}, ''), '\"withheld_prompt\"') > 0 "
            f"AND conduit_drawn({content}, {metadata}) != {content} THEN conduit_drawn({content}, {metadata}) "
            f"WHEN {role} IN ('user', 'assistant') AND substr({content}, 1, {header}) = '{_MERGED_PRIOR_HEADER}' "
            f"AND instr({content}, '{delimiter}') > 0 "
            f"THEN trim(substr({content}, {header + 1}, instr({content}, '{delimiter}') - {header + 1}), {blank}) "
            f"WHEN {role} IN ('user', 'assistant') AND instr({content}, '{end}') > 0 "
            f"THEN ltrim(substr({content}, instr({content}, '{end}') + {len(end)}), {blank}) "
            f"ELSE {content} END)")


def _row(cursor: sqlite3.Cursor, values: tuple) -> sqlite3.Row:
    """A row, a user row's ``content`` as the user typed it (``typed``)."""
    row = sqlite3.Row(cursor, values)
    keys = row.keys()
    if "content" in keys and "role" in keys and row["role"] == "user":
        index = keys.index("content")
        content = typed(values[index])
        if content is not values[index]:
            row = sqlite3.Row(cursor, values[:index] + (content,) + values[index + 1:])
    return row


# How much of a first message's end to read for the prompt, and how far up a
# compression chain to look for the session that has it.
_PROMPT_TAIL, _WORKER_DEPTH = 300, 20
