"""Where this Hermes installation keeps what every profile shares.

``root_home`` is the installation's root Hermes home, whichever profile asks.
Files there are written by more than one process, so ``exclusive`` locks one
across processes and ``sync_directory`` puts a rename on disk. The group room
settings (room_pushes, room_own_peers) keep theirs in ``ROOMS_DIRECTORY``.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None  # type: ignore[assignment]
try:
    import msvcrt
except ImportError:  # everything but Windows
    msvcrt = None  # type: ignore[assignment]

ROOMS_DIRECTORY = "conduit-rooms"


def root_home(home: Any = None) -> Path:
    """The root Hermes home of ``home`` (this process's when None), which
    every profile shares: Hermes' own answer where it has one
    (9e01b44 and later), else the home with ``profiles/<name>`` taken off."""
    import hermes_constants

    if home is None:
        home = hermes_constants.get_hermes_home()
    home = Path(home)
    root_of = getattr(hermes_constants, "get_default_hermes_root", None)
    if callable(root_of):
        try:
            return Path(root_of(home=home))
        except Exception:  # noqa: BLE001 - a Hermes that answers oddly gets the plain rule
            pass
    if home.parent.name == "profiles":
        return home.parent.parent
    return home


def profile_name(home: Path) -> str:
    """Hermes' name for the profile whose home ``home`` is."""
    import hermes_constants

    name_of = getattr(hermes_constants, "profile_name_for_home", None)
    if callable(name_of):
        try:
            name = name_of(home)
        except Exception:  # noqa: BLE001 - the plain rule below
            name = None
        if name:
            return str(name)
    home = Path(home)
    return "default" if root_home(home) == home else home.name


def sync_directory(directory: Path) -> None:
    if os.name == "posix":
        descriptor = os.open(directory, os.O_RDONLY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


@contextmanager
def exclusive(handle: Any) -> Iterator[None]:
    # The same locking as calls_store: flock where there is one, a
    # first-byte lock on Windows.
    if fcntl is not None:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
    elif msvcrt is not None:
        handle.seek(0)
        for attempt in range(6):  # about a minute
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
                break
            except OSError:
                if attempt == 5:
                    raise
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        yield
