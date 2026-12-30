"""The chats of workstreams an earlier version ran: this plugin has none, and only
keeps their chats out of the lists that left them out before."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any


def session_ids(home: Any) -> list[str]:
    """Every workstream's chat, but a call's job's. Raises when the kept registry can't be read."""
    path = Path(home) / "conduit" / "workstreams.db"
    if not path.is_file():
        return []
    with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, timeout=5)) as con:
        rows = con.execute("SELECT session_id FROM work WHERE kind = 'workstream' AND session_id != ''").fetchall()
    return [row[0] for row in rows]
