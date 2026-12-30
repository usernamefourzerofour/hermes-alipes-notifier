"""Group rooms this Hermes hosts: deleting their hidden chats, which of their
Hermes peers are yours, and which replies push.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, Optional

from fastapi import HTTPException, Request, Response

from . import core, phone_data

router = core.router

FEATURE = "Group rooms"
ROOMS_WINDOW_S = 60.0
ROOMS_LIMIT = 60
ROOMS_MAX_BODY_BYTES = 8 * 1024

_room_pushes_limiter = core._MintLimiter(ROOMS_LIMIT, ROOMS_WINDOW_S,
                                         message="Too many room setting changes; try again shortly")


async def _rooms_route(profile: Optional[str], run: Callable[[], Dict[str, Any]], *, limiter: "core._MintLimiter",
                       route: str) -> Dict[str, Any]:
    try:
        return {"ok": True, **(await core._run_scoped(profile, core._limited(limiter, profile, run)))}
    except core.TokenError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc), headers={"Cache-Control": "no-store"})
    except HTTPException as exc:
        exc.headers = {**(exc.headers or {}), "Cache-Control": "no-store"}
        raise
    except Exception as exc:
        raise core._unexpected(route, exc, feature=FEATURE)


# Deleting this profile's hidden chats for one room (room_cleanup.py): the
# home deletes its own agents' when a room is disbanded, and what's left of an
# ended room hosted elsewhere is deleted here.

ROOM_FORGET_LIMIT = 10
_room_forget_limiter = core._MintLimiter(ROOM_FORGET_LIMIT, ROOMS_WINDOW_S,
                                         message="Too many room chat deletes; try again shortly")


def room_forget(room_id: Any) -> Dict[str, Any]:
    module = core._plugin_package_module("room_cleanup")
    try:
        return module.forget_room(room_id, Path(core._calls_home()))
    except module.CleanupError as exc:
        raise core.TokenError(exc.status, str(exc))


@router.delete("/rooms/sessions")
async def delete_room_sessions(response: Response, room_id: Optional[str] = None,
                               profile: Optional[str] = None) -> Dict[str, Any]:
    """Deletes this profile's hidden chats for a room, with their earlier
    history; ``kept`` counts any a turn is still finishing in. A room still
    going here is refused (409): disbanding it ends them."""
    response.headers["Cache-Control"] = "no-store"
    return await _rooms_route(profile, lambda: room_forget(room_id), limiter=_room_forget_limiter, route="room chats")


# Your own Hermes among a room's Hermes peers (room_own_peers.py, notifier#1644): marked
# on this Hermes alone (Eric, 2026-12-17), so a room it hosts with only your own
# Hermes runs without the rules for other people's agents here. The marks are the
# installation's, in its root home, so these routes take no profile.

_own_peers_limiter = core._MintLimiter(ROOMS_LIMIT, ROOMS_WINDOW_S,
                                       message="Too many requests about your own Hermes; try again shortly")


def _own_peers(action: Callable[[Any, Path], Dict[str, Any]]) -> Dict[str, Any]:
    module = core._plugin_package_module("room_own_peers")
    home = Path(core._calls_home())
    try:
        return action(module, home)
    except module.OwnPeersError as exc:
        raise core.TokenError(exc.status, exc.message, exc.code)


async def _own_peers_route(request: Request, action: Callable[[Any, Path], Dict[str, Any]], route: str) -> Any:
    core._owner_only(request, FEATURE)
    try:
        answer = await core._run_scoped(None, core._limited(_own_peers_limiter, None, lambda: _own_peers(action)))
        return {"ok": True, **answer}
    except core.TokenError as exc:
        return phone_data._store_refusal(exc)
    except HTTPException as exc:
        exc.headers = {**(exc.headers or {}), "Cache-Control": "no-store"}
        raise
    except Exception as exc:
        raise core._unexpected(route, exc, feature=FEATURE)


@router.get("/rooms/own-peers")
async def get_room_own_peers(request: Request, response: Response) -> Any:
    """The Hermes peers in the rooms this Hermes hosts (``peers``: each
    ``{peer_id, handles, rooms: [{room_id, name}], own}``), and the ones
    marked as yours that no room names now."""
    response.headers["Cache-Control"] = "no-store"
    return await _own_peers_route(request, lambda module, home: module.listed(home), "own_peers")


@router.put("/rooms/own-peers")
async def put_room_own_peer(request: Request, response: Response) -> Any:
    """Marks a Hermes peer as your own Hermes on this Hermes, or not
    (``peer_id``, ``own``). A room this Hermes hosts whose peers are all
    marked runs without the room rules here; other Hermes keep their own."""
    response.headers["Cache-Control"] = "no-store"
    body = await core._read_json_body(request, ROOMS_MAX_BODY_BYTES)
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail='Expected {"peer_id": ..., "own": true|false}',
                            headers={"Cache-Control": "no-store"})
    root_of = core._plugin_package_module("installation").root_home
    return await _own_peers_route(
        request, lambda module, home: {"peer": module.set_own(root_of(home), body.get("peer_id"), body.get("own"))},
        "own_peer")


# Which replies in a room push (room_pushes.py): every agent's, or only its
# lead's. The room's own setting, in the installation's root home, so it
# takes no profile.


def room_pushes(room_id: Any, lead_only: Any = None) -> Dict[str, Any]:
    module = core._plugin_package_module("room_pushes")
    root = core._plugin_package_module("installation").root_home(core._calls_home())
    try:
        return module.view(root, room_id) if lead_only is None else module.put(root, room_id, lead_only)
    except module.PushesError as exc:
        raise core.TokenError(400, str(exc))


@router.get("/rooms/pushes")
async def get_room_pushes(request: Request, response: Response,
                          room_id: Optional[str] = None) -> Dict[str, Any]:
    """``lead_only``: whether only the lead's replies in the room push, while a
    lead picks who answers there (capability room-lead-pushes)."""
    response.headers["Cache-Control"] = "no-store"
    core._owner_only(request, FEATURE)
    return await _rooms_route(None, lambda: room_pushes(room_id), limiter=_room_pushes_limiter, route="room pushes")


@router.put("/rooms/pushes")
async def put_room_pushes(request: Request, response: Response) -> Dict[str, Any]:
    """Sets ``lead_only`` for one room: ``{"room_id": ..., "lead_only": true}``."""
    response.headers["Cache-Control"] = "no-store"
    core._owner_only(request, FEATURE)
    body = await core._read_json_body(request, ROOMS_MAX_BODY_BYTES)
    if not isinstance(body, dict) or not isinstance(body.get("lead_only"), bool):
        raise HTTPException(status_code=400, headers={"Cache-Control": "no-store"},
                            detail="Expected {\"room_id\": ..., \"lead_only\": true or false}")
    return await _rooms_route(None, lambda: room_pushes(body.get("room_id"), body["lead_only"]),
                              limiter=_room_pushes_limiter, route="room pushes")
