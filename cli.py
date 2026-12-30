"""`hermes conduit-push` pairing and diagnostics commands."""

from __future__ import annotations

import argparse
import http.client
import json
import math
import os
import socket
import sqlite3
import subprocess
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from . import e2e, push_proxy, session_titles
from .client import DEFAULT_RELAY_URL, RelayRejected, UnpairedLocally, build_outgoing, claim_pairing, e2e_status, load_state, other_devices, post_event, record_relay_accepted, record_relay_refusal, request_key_rotation, send_now, set_redact_content, state_path, unpair
from .relay_urls import check_request_url
from .events import event_id, plugin_hello, push_event


def register_cli(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="conduit_push_action")
    pair = commands.add_parser("pair", help="Pair this Hermes profile with a Conduit device")
    pair.add_argument("code")
    pair.add_argument("--relay-url", default=DEFAULT_RELAY_URL)
    pair.add_argument("--name", default="")
    commands.add_parser("status", help="Show pairing status without revealing credentials")
    test = commands.add_parser("test", help="Send a test notification to the paired device")
    test.add_argument(
        "--corrupt",
        action="store_true",
        help="Send an encrypted test push with a broken ciphertext; the phone must show only generic text",
    )
    commands.add_parser("test-call", help="Ring the device calls ring now, at once, and say where it went or where it stopped")
    commands.add_parser("unpair", help="Revoke this profile's relay credentials, on every device it notifies")
    redact = commands.add_parser(
        "redact",
        help="Redact chat text from pushes; choice labels still transit so cards stay answerable",
    )
    redact.add_argument("mode", choices=["on", "off"])
    encryption = commands.add_parser(
        "e2e",
        help="End-to-end encryption of notifications: rotate asks the phone for a new key on its next connect",
    )
    encryption.add_argument("e2e_action", choices=["rotate"])
    encryption.add_argument(
        "--now",
        action="store_true",
        help="For a key that may have leaked: drop the old key as soon as the new one arrives, with no overlap "
             "(pushes already on their way then show generic text). The current key keeps working until Conduit "
             "next connects to this dashboard; `hermes conduit-push unpair` cuts it off now",
    )
    prefs = commands.add_parser(
        "prefs",
        help="Conduit's synced preferences: export them to a file, or import one from another host",
    )
    prefs.add_argument("prefs_action", choices=["show", "export", "import"])
    prefs.add_argument("file", nargs="?", default="",
                       help="for export: where to write (prints to the terminal without one); for import: the file to read")
    prefs.add_argument("--replace", action="store_true",
                       help="for import: drop the preferences the file doesn't list, instead of keeping them")
    rooms = commands.add_parser(
        "rooms",
        help="Group rooms with other people's agents: what this profile's agent may do in them (show, set), "
             "deleting its hidden chat for one (forget), setting this Hermes up for them (setup), and rooms with "
             "people you've linked: make one (invite), see yours (drafts), start one now (start), take it back "
             "(withdraw) or take one of their agents out (remove), and see the ones you're invited to (invites), "
             "join or decline one, or leave one; what your agents' turns in rooms other people host wait for "
             "your approval for (approvals), to approve once or deny; and the copies this Hermes keeps of rooms "
             "other people host (copies)",
    )
    rooms.add_argument("rooms_action", choices=["show", "set", "forget", "setup", "invite", "drafts", "start",
                                                "withdraw", "invites", "join", "decline", "leave", "remove",
                                                "approvals", "approve", "deny", "copies"])
    rooms.add_argument("--room", default="",
                       help="the room's id; without one, show and set use the defaults for rooms with no choices "
                            "of their own, and copies lists them all (forget, start, withdraw, join, decline, leave "
                            "and remove need one)")
    rooms.add_argument("--yes", action="store_true",
                       help="for forget, setup, withdraw, leave and remove: go ahead without asking first")
    rooms.add_argument("--name", help="for invite: the room's name")
    rooms.add_argument("--link", action="append", default=None, metavar="LINK",
                       help="for invite: a Link to invite the person of (links list shows them); repeat it for "
                            "more; for join, decline and leave: the Link that invited you, when two did")
    rooms.add_argument("--agent", action="append", default=None, metavar="PROFILE[=HANDLE]",
                       help="for invite and join: one of your agents to bring, by its profile, with its @handle "
                            "in the room when it isn't the one from its bot's name; repeat it for more "
                            "(without one, this profile's); for leave: one of your agents to take out, by its "
                            "profile (without one, all of them)")
    rooms.add_argument("--just-me", action="store_true",
                       help="for join: join with none of your agents, to read the room and post in it (their "
                            "plugin needs 0.167.5 or later)")
    rooms.add_argument("--member", default="", metavar="@HANDLE",
                       help="for remove: the agent to take out of your room, by its @handle or member id "
                            "(rooms drafts shows them)")
    rooms.add_argument("--run", default="", metavar="RUN",
                       help="for approve and deny: the turn waiting for your approval (rooms approvals shows them)")
    rooms.add_argument("--request", default="", metavar="REQUEST",
                       help="for approve and deny: the approval it waits for (rooms approvals shows them)")
    rooms.add_argument("--ceiling", metavar="TOOLSET,...",
                       help="for setup: the toolsets rooms may use on this profile, comma-separated (empty: none); "
                            "without it, the ones saved before, or web, vision, X search and past-chat search")
    rooms.add_argument("--mcp", metavar="SERVER,...",
                       help="for setup: MCP servers of this profile's that rooms may use, comma-separated (empty: "
                            "none, the default); their tools run only in rooms whose --tools custom names them")
    rooms.add_argument("--no-restart", dest="no_restart", action="store_true",
                       help="for setup: don't restart the gateway; say how to")
    rooms.add_argument("--tools", choices=["talk", "look", "data", "custom"],
                       help="talk: no tools; look: web lookups; data: lookups and when you're busy (free/busy); "
                            "custom: only the tools you pick")
    rooms.add_argument("--tool", action="append", default=None, metavar="NAME",
                       help="a tool to allow with --tools custom; repeat it for more (replaces the list)")
    rooms.add_argument("--share", choices=["helps", "ask", "nothing"],
                       help="what it may share about you: what helps, ask you first, or nothing personal")
    rooms.add_argument("--search", choices=["on", "off"], help="whether it may search your past chats")
    rooms.add_argument("--work", choices=["on", "off"],
                       help="whether it may start work for the room (it asks you before each start)")
    rooms.add_argument("--takes-part", dest="takes_part", choices=["joins", "asked", "listens"],
                       help="joins in, only when asked, or listens only")
    rooms.add_argument("--limit", type=int, help="its turns a day in the room")
    rooms.add_argument("--note", help="a private note for your agent in the room; empty clears it")
    links = commands.add_parser(
        "links",
        help="Links between this Hermes and other people's, for rooms with their agents: make an invite, "
             "preview or accept one, list them, remove a Link or cancel an invite, mark a Link as your own Hermes "
             "(own <Link id> on|off); and what a linked person's "
             "Hermes may ask yours (rules), the asks it sent (asks), and answering one (answer)",
    )
    links.add_argument("links_action", choices=["invite", "preview", "accept", "list", "remove", "cancel", "own",
                                                "rules", "asks", "answer"])
    links.add_argument("target", nargs="?", default="",
                       help="for preview and accept: the invite's conduit://link/ URL; for remove, own and rules: the "
                            "Link's id; for cancel: the invite's id; for answer: the ask's id")
    links.add_argument("value", nargs="?", default="", help="for own: on or off")
    links.add_argument("--name", default="",
                       help="for invite: who the other person sees it's from; for accept: who they see linked")
    links.add_argument("--yes", action="store_true", help="for remove: unlink without asking first")
    links.add_argument("--free-on", dest="free_on", choices=list(_ASK_FREE_ON),
                       help="for rules: when their Hermes asks whether you're free, say free or busy (yes_no), "
                            "also your busy times (times), ask you (ask), or refuse (off)")
    links.add_argument("--questions", choices=list(_ASK_QUESTIONS),
                       help="for rules: when their Hermes asks a question, ask you (ask) or refuse (off)")
    links.add_argument("--answers-from", dest="answers_from", metavar="PROFILE",
                       help="for rules: the profile whose phone and calendar answer their asks")
    links.add_argument("--text", help="for answer: your answer, in your words")
    links.add_argument("--share", action="store_true", help="for answer: say what the calendar shows")
    links.add_argument("--decline", action="store_true", help="for answer: don't answer it")
    guests = commands.add_parser(
        "guests",
        help="Guests: family and friends who reach your bots without a Hermes of their own. List them, or revoke "
             "one (by id or name); invite them from Conduit",
    )
    # The stage 1 probe stays out of the help: no choices= (argparse would list it), checked in _guests.
    guests.add_argument("guests_action", metavar="{list,revoke}", help="list, or revoke <guest id or name>")
    guests.add_argument("target", nargs="?", default="", help="for revoke: the guest's id or name")
    guests.add_argument("--delete-chats", dest="delete_chats", action="store_true",
                        help="for revoke: also delete their Private chats (otherwise they stay, still Private)")
    guests.add_argument("--json", action="store_true", help="for list: print the guests as JSON")
    # The probe's own flags, hidden with it. Hermes takes a --profile before the plugin sees it and makes that
    # profile the active one, so the probe runs in the active profile unless told again.
    guests.add_argument("--profile", default=None, help=argparse.SUPPRESS)
    guests.add_argument("--message", default=None, help=argparse.SUPPRESS)
    guests.add_argument("--interval", type=_positive_seconds, default=0.25, help=argparse.SUPPRESS)
    guests.add_argument("--turns", type=int, default=3, help=argparse.SUPPRESS)
    parser.set_defaults(func=dispatch)


def _positive_seconds(value: str) -> float:
    """argparse's type for a number of seconds: finite and more than 0 (float() takes "nan" and "inf")."""
    try:
        seconds = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} isn't a number of seconds") from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError(f"{value!r} isn't a positive number of seconds")
    return seconds


# What a relay request or a bad saved pairing can raise: printed as one line.
_RELAY_ERRORS = (RuntimeError, OSError, ValueError, LookupError, http.client.HTTPException)


def _printable(value: object) -> str:
    return "".join(c for c in str(value) if c.isprintable())


def _block_operator(relay_url: str) -> str:
    """Who can lift a block in front of the relay."""
    if relay_url.rstrip("/") == DEFAULT_RELAY_URL:
        return "email support@milim.dev with this host's public IP address"
    return "ask whoever runs the relay"


def dispatch(args: argparse.Namespace) -> int:
    action = getattr(args, "conduit_push_action", None)
    if action == "pair":
        try:
            state = claim_pairing(args.code, args.relay_url, args.name)
        except _RELAY_ERRORS as error:
            print(f"Pairing failed: {error}")
            if getattr(error, "detail", "") == "gateway_limit_reached":
                print("The relay holds too many pairings for that phone. Turn notifications off and on again in "
                      "Conduit's Settings > Notifications to start fresh, then pair with a new code.")
            if getattr(error, "edge_blocked", False):
                print("That empty 403 came from something in front of the relay blocking this host, so pairing "
                      f"can't get through. To get it lifted, {_block_operator(str(args.relay_url or DEFAULT_RELAY_URL))}.")
            return 1
        print(f"Paired {state['gateway_name']} with Conduit.")
        try:
            send_now(plugin_hello(), timeout=4.0)
        except Exception as error:
            # Pairing succeeded; a failed announcement only means the app's
            # compatibility view fills in on the first real event instead.
            print(f"Warning: could not announce plugin version: {error}")
        return 0
    if action == "status":
        state = load_state()
        proxy = push_proxy.status()
        if not state:
            print("This Hermes profile is not paired with Conduit.")
            if proxy:
                print(f"Proxy (CONDUIT_PUSH_PROXY): {_printable(proxy)}")
            return 1
        print(f"Paired: {_printable(state.get('gateway_name') or socket.gethostname())}")
        relay_url = str(state.get('relay_url') or DEFAULT_RELAY_URL)
        print(f"Relay: {_printable(relay_url)}")
        if proxy:
            print(f"Proxy (CONDUIT_PUSH_PROXY): {_printable(proxy)}")
        try:
            check_request_url(f"{relay_url.rstrip('/')}/v1/events")
        except ValueError:
            print("Warning: this is not a usable https:// relay URL, so notifications can't be sent. "
                  "Pair again from Conduit, or run `hermes conduit-push unpair`.")
        if state.get("relay_rejected_at"):
            print(f"Warning: the relay refused this pairing's credential "
                  f"(since {_printable(state['relay_rejected_at'])}), so notifications aren't arriving. "
                  "Conduit removed this gateway or the relay lost its data: pair again from Conduit.")
        if state.get("relay_blocked_at"):
            print(f"Warning: something in front of the relay (a firewall or rate limiter) has been answering this host "
                  f"with an empty 403 since {_printable(state['relay_blocked_at'])}, so notifications, calls and "
                  "Lock Screen progress aren't arriving. Pairing again won't help: it meets the same block. "
                  f"To get it lifted, {_block_operator(relay_url)}.")
        moved = state.get("main_moved")
        if isinstance(moved, dict):
            # client.move_main_off_refused: the relay refused the device calls rang.
            was = moved.get("from_device_name") or f"device {str(moved.get('from_installation_id') or '')[:8]}"
            print(f"Calls moved to {_printable(str(state.get('device_name') or str(state.get('installation_id'))[:8]))} "
                  f"on {_printable(str(moved.get('at') or 'an unknown date'))}: the relay no longer knew "
                  f"{_printable(str(was))}. To pick another, use Ring calls here in Conduit's Settings > Notifications.")
        others = other_devices(state)
        if others:
            # hermes-conduit#2758: every device gets the notifications; calls
            # ring the main one.
            names = ", ".join(_printable(str(other.get("device_name") or installation[:8]))
                              for installation, other in others)
            print(f"Also notifying: {names} (calls ring the device paired first, or the one picked in Conduit)")
        print(f"Redact content: {'on' if state.get('redact_content') else 'off'}")
        encryption = e2e_status(state)
        if encryption["enabled"]:
            origin = {
                "mlkem768+x25519": "quantum-safe, from an ML-KEM-768 + X25519 rotation",
                "x25519": "from an X25519 rotation",
            }.get(encryption["suite"], "handed over through the dashboard")
            print(f"End-to-end encryption: on (key {encryption['kid'][:8]}…, "
                  f"since {_printable(encryption['created_at'] or 'an unknown date')}, {origin})")
            if encryption["previous_kid"]:
                print(f"Previous key {encryption['previous_kid'][:8]}… still opens answers for up to 7 days.")
            if encryption["rotate_requested"] and encryption["rotate_without_overlap"]:
                print("Key rotation: asked for with --now; Conduit hands over a new key the next time it connects to "
                      "this dashboard, and the current key stops opening answers then.")
            elif encryption["rotate_requested"]:
                print("Key rotation: asked for; Conduit hands over a new key the next time it connects to this dashboard.")
            elif encryption["rotation_due"]:
                print("Key rotation: due (the key is over 7 days old); Conduit hands over a new key the next time "
                      "it connects to this dashboard.")
        elif not encryption["crypto"]:
            print("End-to-end encryption: off (this host is missing the cryptography package)")
        else:
            print("End-to-end encryption: off (open Conduit > Settings > Notifications to turn it on)")
        print(f"State: {state_path()}")
        return 0
    if action == "test-call":
        from . import calls
        result = calls.test_call(profile=_profile_name())
        print(calls.test_call_summary(result))
        return 0 if result.get("outcome") in ("rang", "computer") else 1
    if action == "test":
        event = push_event(
            "response.ready",
            identifier=event_id("test"),
            profile=_profile_name(),
            profile_name=session_titles.bot_name(),
            title="Hermes Conduit",
            body="Push notifications are connected.",
        )
        if getattr(args, "corrupt", False):
            state = load_state()
            if not state:
                print("This Hermes profile is not paired with Conduit.")
                return 1
            outgoing = build_outgoing(event, state)
            if "e2e" not in outgoing:
                print("End-to-end encryption is off for this profile; nothing to corrupt.")
                return 1
            def corrupted(paired: dict) -> dict:
                broken = build_outgoing(event, paired)
                broken["e2e"]["ct"] = _flipped(broken["e2e"]["ct"])
                return broken

            try:
                post_event(corrupted)
            except _RELAY_ERRORS as error:
                if isinstance(error, RelayRejected) and error.status in (401, 403):
                    record_relay_refusal(state, error)
                print(f"The Conduit relay did not accept the test notification: {error}")
                return 1
            record_relay_accepted(state)
            print("Broken encrypted test notification accepted by the Conduit relay. The phone should show only generic text.")
            return 0
        try:
            send_now(event)
        except _RELAY_ERRORS as error:
            print(f"The Conduit relay did not accept the test notification: {error}")
            if getattr(error, "edge_blocked", False):
                relay_url = str((load_state() or {}).get("relay_url") or DEFAULT_RELAY_URL)
                print("That empty 403 came from something in front of the relay blocking this host, not from the "
                      f"relay, so pairing again won't help. To get it lifted, {_block_operator(relay_url)}.")
            return 1
        print("Test notification accepted by the Conduit relay.")
        return 0
    if action == "redact":
        if not set_redact_content(args.mode == "on"):
            print("This Hermes profile is not paired with Conduit.")
            return 1
        print(
            "Notification content is redacted; approval and clarify cards use generic text."
            if args.mode == "on"
            else "Notification content is no longer redacted."
        )
        return 0
    if action == "e2e":
        state = load_state()
        if not state:
            print("This Hermes profile is not paired with Conduit.")
            return 1
        try:
            requested = request_key_rotation(without_overlap=args.now)
        except _RELAY_ERRORS as error:
            print(f"Couldn't ask for a new key: {error}")
            return 1
        if not requested:
            print("This pairing has no encryption key yet: open Conduit > Settings > Notifications to turn it on.")
            return 1
        print("Asked Conduit for a new encryption key. It hands one over the next time it connects to this "
              "dashboard; until then notifications stay sealed with the current key.")
        if not args.now:
            print("The current key still opens answers for 7 days after the new one arrives, so nothing in "
                  "flight is lost. For a key that may have leaked, use `--now`.")
        else:
            print("The current key stops working as soon as the new one arrives, with no overlap. Until Conduit "
                  "connects it still seals notifications; to cut it off right away, run `hermes conduit-push unpair`.")
        return 0
    if action == "unpair":
        try:
            revoked = unpair()
        except UnpairedLocally as error:
            print(error)
            return 0
        except _RELAY_ERRORS as error:
            print(f"Unpairing failed: {error}")
            return 1
        print("Conduit pairing revoked on every device." if revoked else "This Hermes profile was not paired.")
        return 0
    if action == "prefs":
        return _prefs(args)
    if action == "rooms":
        return _rooms(args)
    if action == "links":
        return _links(args)
    if action == "guests":
        return _guests(args)
    print("Usage: hermes conduit-push {pair|status|test|test-call|redact|e2e|unpair|prefs|rooms|links|guests}")
    return 2


def _prefs(args: argparse.Namespace) -> int:
    from hermes_constants import get_hermes_home

    from . import prefs_store

    store = prefs_store.PrefsStore(Path(get_hermes_home()))
    action = args.prefs_action
    path = str(getattr(args, "file", "") or "")
    if action == "show":
        values = store.view()["values"]
        if not values:
            print("No Conduit preferences are synced to this profile yet.")
            return 0
        for key in sorted(values):
            entry = values[key]
            when = datetime.fromtimestamp(entry["at"]).strftime("%Y-%m-%d %H:%M")
            print(f"{key}: {_printable(json.dumps(entry['value'], ensure_ascii=False))[:120]} "
                  f"({when}, {_printable(entry.get('by_name') or 'Conduit')})")
        return 0
    if action == "export":
        exported = store.export()
        encoded = json.dumps(exported, indent=2, ensure_ascii=False) + "\n"
        if not path:
            print(encoded, end="")
            return 0
        try:
            # Private like the store itself.
            descriptor = os.open(Path(path).expanduser(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            if hasattr(os, "fchmod"):  # an export over an older, wider file
                os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                handle.write(encoded)
        except OSError as error:
            print(f"Couldn't write {path}: {error}")
            return 1
        print(f"Exported {len(exported['values'])} preferences to {path}. "
              "Import it on the other host with `hermes conduit-push prefs import <file>`.")
        return 0
    if not path:
        print("Name the file to import: hermes conduit-push prefs import <file> [--replace]")
        return 2
    try:
        document = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
        imported = store.import_(document, replace=bool(getattr(args, "replace", False)))
    except (OSError, ValueError, RecursionError) as error:
        print(f"Couldn't import {path}: {error}")
        return 1
    print(f"Imported. This profile now syncs {len(imported['values'])} Conduit preferences; "
          "Conduit picks them up the next time it connects.")
    return 0


_ROOM_TOOLS = {"talk": "Talk only", "look": "Look things up", "data": "Use my data", "custom": "Custom"}
_ROOM_SHARE = {"helps": "what helps", "ask": "asks you first", "nothing": "nothing personal"}
_ROOM_TAKES_PART = {"joins": "joins in", "asked": "when asked", "listens": "listens only"}


def _rooms(args: argparse.Namespace) -> int:
    from hermes_constants import get_hermes_home

    from . import room_choices

    room = str(getattr(args, "room", "") or "").strip()
    if args.rooms_action in _LINKED_ROOMS:
        return _linked_rooms(args, room, Path(get_hermes_home()))
    if args.rooms_action in _ROOM_APPROVALS:
        return _room_approvals(args, Path(get_hermes_home()))
    if args.rooms_action == "copies":
        from . import room_identity

        return _room_copies(room, room_identity.root_home(Path(get_hermes_home())))
    if args.rooms_action == "forget":
        return _forget_room(room, Path(get_hermes_home()), bool(getattr(args, "yes", False)))
    if args.rooms_action == "setup":
        return _setup_rooms(args, Path(get_hermes_home()))
    store = room_choices.ChoicesStore(Path(get_hermes_home()))
    try:
        if args.rooms_action == "show":
            if room:
                own = store.saved(room)
                _print_room_choices(f"Room {room}" + ("" if own else " (the defaults: no choices of its own)"),
                                    store.get(room))
                return 0
            _print_room_choices("Defaults for rooms with no choices of their own", store.defaults())
            for room_id in sorted(store.view()["rooms"]):
                _print_room_choices(f"Room {room_id}", store.get(room_id))
            return 0
        changes: dict[str, Any] = {}
        for field, value in (("tools", args.tools), ("custom_tools", args.tool), ("share", args.share),
                             ("takes_part", args.takes_part), ("daily_limit", args.limit), ("note", args.note)):
            if value is not None:
                changes[field] = value
        if args.search is not None:
            changes["search_chats"] = args.search == "on"
        if getattr(args, "work", None) is not None:
            changes["run_work"] = args.work == "on"
        if not changes:
            print("Name a choice to set, for example: hermes conduit-push rooms set --room <id> --tools look")
            return 2
        saved = store.set(room, changes) if room else store.set_defaults(changes)
    except (room_choices.ChoicesError, OSError) as error:
        print(f"Couldn't {'set' if args.rooms_action == 'set' else 'show'} that: {error}")
        return 1
    _print_room_choices(f"Room {room}" if room else "Defaults for rooms with no choices of their own", saved)
    return 0


def _forget_room(room: str, home: Path, yes: bool) -> int:
    """Deletes this profile's hidden chat for a room (room_cleanup), as
    `hermes sessions delete` deletes one, after saying what that does."""
    from . import room_cleanup

    if not room:
        print("Name the room: hermes conduit-push rooms forget --room <id>")
        return 2
    try:
        room_cleanup.check_room_id(room)
    except room_cleanup.CleanupError as error:
        print(f"Couldn't delete it: {error}")
        return 1
    print(f"This deletes your agent's hidden chat for room {room} on this profile, with its earlier history and "
          "its helpers' chats. If the room is still going on someone else's Hermes, your agent starts over "
          "there without it on its next turn.")
    if not yes:
        try:
            answer = input("Delete it? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            print("Cancelled.")
            return 0
    try:
        result = room_cleanup.forget_room(room, home)
    except (room_cleanup.CleanupError, OSError, sqlite3.Error) as error:
        print(f"Couldn't delete it: {error}")
        return 1
    deleted, kept = result["deleted"], result["kept"]
    if deleted:
        print(f"Deleted {deleted} hidden chat{'' if deleted == 1 else 's'} for room {room}.")
    elif not kept:
        print(f"This profile has no hidden chat for room {room}.")
    if kept:
        print(f"Kept {kept}: a turn in it is still finishing. Try again in a minute.")
        return 1
    return 0


def _setup_rooms(args: argparse.Namespace, home: Path) -> int:
    """Sets this Hermes up for rooms with other people's agents (room_setup):
    says what it changes, asks, saves, then restarts the gateway when the
    API server isn't running yet."""
    from . import room_setup

    profile = room_setup.profile_name(home)
    ceiling = None
    if args.ceiling is not None:
        ceiling = [name.strip() for name in str(args.ceiling).split(",") if name.strip()]
    mcp_servers = None
    if getattr(args, "mcp", None) is not None:
        mcp_servers = [name.strip() for name in str(args.mcp).split(",") if name.strip()]
    restart = "hermes gateway restart" if profile == "default" else "hermes -p default gateway restart"
    try:
        hermes = room_setup.Hermes.load()
        state = room_setup.state(hermes, home, profile, ceiling=ceiling, mcp_servers=mcp_servers)
    except room_setup.SetupError as error:
        print(f"Couldn't set it up: {error}")
        return 1
    if state["blockers"]:
        print("This Hermes can't be set up for rooms yet:")
        for blocker in state["blockers"]:
            print(f"  {_printable(blocker['message'])}")
        return 1
    labels = {choice["id"]: choice["label"] for choice in state["choices"]}
    tools = ", ".join(_printable(labels.get(name, name)) for name in state["ceiling"]) or "none: agents only talk"
    servers = ", ".join(_printable(name) for name in state["mcp_servers"]) or "none"
    server = state["api_server"]
    changes = state["changes"]
    if not state["needs"]:
        print(f"This Hermes is already set up for rooms (profile {profile}): its API server runs at "
              f"{server['address']}, and rooms can use {tools}, with MCP servers: {servers}.")
        return 0
    print(f"Setting this Hermes up for rooms with other people's agents (profile {profile}):")
    if "api_server_key" in changes:
        print(f"- Hermes' API server: turned on with a new key, saved in "
              f"{room_setup.room_identity.root_home(home) / '.env'}, at {server['address']}. Rooms reach your "
              "agents through it.")
    elif "api_server_enabled" in changes or "api_server_port" in changes:
        print(f"- Hermes' API server: turned on with the key it has, at {server['address']}. Rooms reach your "
              "agents through it.")
    else:
        print(f"- Hermes' API server: {'on' if server['running'] else 'set up'}, at {server['address']}.")
    if "profile_key" in changes:
        print(f"- Profile {profile} gets a key of its own for it, saved in {home / '.env'}: the API server lets a "
              "room reach a profile's agent only with that profile's key.")
    if server["error"]:
        print(f"  It didn't start the last time: {_printable(server['error'])}")
    print(f"- Tools rooms can use: {tools}.")
    others = [_printable(choice["label"]) for choice in state["choices"] if choice["id"] not in state["ceiling"]]
    if others:
        print(f"  Others you can add with --ceiling: {', '.join(others)}.")
    print(f"- MCP servers: {servers}." + (" Their tools run only in rooms whose Custom choice names them."
                                          if state["mcp_servers"] else ""))
    other_servers = [_printable(choice["id"]) for choice in state["mcp_choices"]
                     if choice["id"] not in state["mcp_servers"]]
    if other_servers:
        print(f"  Others you can add with --mcp: {', '.join(other_servers)}.")
    if (ceiling is not None or mcp_servers is not None) and "ceiling" in changes \
            and "ceiling" not in room_setup.state(hermes, home, profile)["changes"]:
        # A ceiling the setup saved before: each room pins its members'
        # tools when it starts (designs/cross-owner-agents, decision 13).
        print(f"- Profile {profile}'s agent then stops answering in rooms already started with other people's "
              "agents, which hold it to the tools it had when they started. New rooms use these.")
    print("- Tools added later (a plugin, an MCP server, a Hermes update) stay out of rooms until you add them here.")
    if "approvals" in state["needs"]:
        print("- Approvals: off becomes manual, since rooms need manual or smart approvals.")
    if server["enabled"] and "ceiling" in state["needs"]:
        print("- The API server is already on, so these tools are also all that other apps using it get "
              "(Open WebUI and the like).")
    if "restart" in state["needs"] and not args.no_restart:
        print("- Then the gateway restarts to start the API server.")
    if not args.yes:
        try:
            answer = input("Save this? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            print("Cancelled.")
            return 0
    try:
        after = room_setup.apply(hermes, home, profile, ceiling=ceiling, mcp_servers=mcp_servers)
    except (room_setup.SetupError, OSError, ValueError, RuntimeError) as error:
        print(f"Couldn't set it up: {error}")
        return 1
    print("Saved.")
    if "restart" not in after["needs"]:
        return 0
    command = None if args.no_restart else room_setup.restart_command()
    if command is None:
        print(f"Restart the gateway to start the API server, at {after['api_server']['address']}: {restart}")
        return 0
    print("Restarting the gateway to start the API server...")
    code = subprocess.call(command)
    if code != 0:
        print(f"The gateway didn't restart (exit {code}). Restart it yourself: {restart}")
        return 1
    server = _restarted_api_server(room_setup, hermes, home, profile)
    if server["running"]:
        print(f"The gateway restarted, and its API server runs at {server['address']}.")
        return 0
    why = f": {_printable(server['error']).rstrip('.')}" if server["error"] else ""
    print(f"The gateway restarted, but its API server isn't running{why}. See: hermes gateway status")
    return 1


# How long `rooms setup` waits for the restarted gateway to record its API
# server running (or failing).
RESTART_WAIT_S = 20.0


def _restarted_api_server(room_setup: Any, hermes: Any, home: Path, profile: str) -> dict:
    deadline = time.monotonic() + RESTART_WAIT_S
    while True:
        server = room_setup.state(hermes, home, profile)["api_server"]
        if server["running"] or server["error"] or time.monotonic() >= deadline:
            return server
        time.sleep(0.5)


# How long a links command waits for the dashboard's loop to see what it
# changed before saying nothing reads the mailbox: the loop looks every 2 s.
LINKS_READING_WAIT_S = 3.0
_LINK_STATUS = {"linked": "linked", "waiting": "waiting for their Hermes to confirm",
                "unanswered": "never confirmed; link again with a new invite"}
_LINKS_USAGE = {
    "preview": "hermes conduit-push links preview <conduit://link/...>",
    "accept": "hermes conduit-push links accept <conduit://link/...> --name <your name>",
    "remove": "hermes conduit-push links remove <Link id> (links list shows them)",
    "cancel": "hermes conduit-push links cancel <invite id> (links list shows them)",
    "own": "hermes conduit-push links own <Link id> on|off (links list shows them)",
}


# How long `guests revoke` waits for the dashboard's guest loop to finish a
# revoke handed to it: its turns get up to 15 s to close, and each device's
# sender a mailbox call of up to 15 s.
GUEST_REVOKE_WAIT_S = 60.0
_GUESTS_USAGE = "Usage: hermes conduit-push guests list [--json] | guests revoke <guest id or name> [--delete-chats]"


def _guests_root() -> Path:
    from hermes_constants import get_hermes_home

    from . import room_identity

    return room_identity.root_home(get_hermes_home())


def _guests(args: argparse.Namespace) -> int:
    """Guests: ``list`` and ``revoke``, and the stage 1 probe (hidden): a
    throwaway guest's turns through the guest lane and the rooms mailbox, timed."""
    action = getattr(args, "guests_action", None)
    if action == "list":
        return _guests_list(bool(getattr(args, "json", False)))
    if action == "revoke":
        return _guests_revoke(str(getattr(args, "target", "") or "").strip(), bool(getattr(args, "delete_chats", False)))
    if action != "probe":
        print(_GUESTS_USAGE)
        return 2
    return _guests_probe(args)


def _guest_stores(root: Path) -> tuple:
    from . import guest_ledger, guest_loop, guest_records

    return (guest_records.GuestRecords(root, profile_names=lambda: guest_loop._profile_names(root),
                                      profile_identity=lambda bot: guest_records.profile_identity(root, bot)),
            guest_ledger.Ledger(root))


def _guests_list(as_json: bool) -> int:
    from . import guest_handlers, guest_records

    root = _guests_root()
    records, ledger = _guest_stores(root)
    try:
        view = guest_handlers.owner_view(records, ledger)
    except guest_records.GuestRecordError as exc:
        print(f"Guests not read: {exc.message}")
        return 1
    if as_json:
        print(json.dumps(view, indent=2, sort_keys=True))
        return 0
    if not view["guests"]:
        print("No guests. Invite one from Conduit.")
        return 0
    for guest in view["guests"]:
        today = guest["usage"]["today"]
        cap = f" of {guest['cap_per_day']}" if guest["cap_per_day"] is not None else ""
        devices = len(guest["devices"])
        state = " (being revoked; `guests revoke` finishes it)" if guest["revoked"] else ""
        print(f"{_printable(guest['name'])} [{guest['id']}]{state}")
        print(f"  {guest['mode'].capitalize()}, bots: {', '.join(guest['bots'])}; "
              f"{devices} device{'s' if devices != 1 else ''}; {today['turns']}{cap} messages today"
              f"{'; can run commands' if guest.get('commands') and not guest['revoked'] else ''}")
        if guest.get("stale_bots"):
            print("  Remove missing bots in Multiplayer > Guests or revoke access: " +
                  ", ".join(_printable(bot) for bot in guest["stale_bots"]))
        if guest["devices"]:
            print("  Devices: " + ", ".join(
                f"{_printable(d['name'])} (notifications {'on' if d.get('notifications') else 'off'})"
                for d in guest["devices"]))
    return 0


def _guests_revoke(target: str, delete_chats: bool) -> int:
    """Revokes a guest. While the dashboard runs the guest lane, the revoke is
    handed to its loop, which stops the guest's turns where they run; the
    guest is marked revoked here first, so nothing they send is served
    after. Without the dashboard (or if it stops before taking it), it
    runs here."""
    from . import guest_handlers, guest_loop, guest_records

    if not target:
        print(_GUESTS_USAGE)
        return 2
    root = _guests_root()
    records, _ = _guest_stores(root)
    try:
        found = guest_handlers.find_guests(records, target)
    except guest_records.GuestRecordError as exc:
        print(f"Guests not read: {exc.message}")
        return 1
    if not found:
        print("No guest has that id or name; see `hermes conduit-push guests list`.")
        return 1
    if len(found) > 1:
        print("More than one guest has that name; revoke one by its id:")
        for guest in found:
            print(f"  {guest.id}  {_printable(guest.name)}")
        return 2
    guest = found[0]
    name = _printable(guest.name)
    try:
        if guest_loop.lease_held(root):
            records.revoke(guest.id)
            guest_loop.ask_revoke(root, guest.id, delete_chats=delete_chats)
            deadline = time.monotonic() + GUEST_REVOKE_WAIT_S
            while True:
                answer = guest_loop.revoke_answer(root, guest.id)
                if answer is not None:
                    return _guest_revoked(name, answer)
                if not guest_loop.lease_held(root):
                    guest_loop.withdraw_revoke(root, guest.id)
                    break  # the dashboard stopped: it's finished here (again, if it had begun)
                if time.monotonic() >= deadline:
                    if guest_loop.withdraw_revoke(root, guest.id):
                        break  # never taken: it's done here
                    print(f"{name} is revoked: nothing they send reaches your bots. The dashboard is still "
                          "finishing it; `hermes conduit-push guests list` shows them until it's done.")
                    return 0
                time.sleep(0.25)
        guest_handlers.revoke(root, guest.id, delete_chats=delete_chats)
    except guest_records.GuestRecordError as exc:
        return _guest_revoked(name, {"ok": False, "code": exc.code})
    except Exception as exc:  # noqa: BLE001 - the record stays revoked: running this again finishes it
        return _guest_revoked(name, {"ok": False, "code": getattr(exc, "code", None) or type(exc).__name__})
    return _guest_revoked(name, {"ok": True})


def _guest_revoked(name: str, answer: dict) -> int:
    if answer.get("ok"):
        print(f"Revoked {name}: their devices can't reach your bots any more.")
        return 0
    code = answer.get("code") if isinstance(answer.get("code"), str) else "unknown"
    if code == "unknown_guest":
        print(f"{name} was already gone.")
        return 0
    print(f"{name} is revoked, but it didn't finish ({_printable(code)}). Run it again to finish it.")
    return 1


def _guests_probe(args: argparse.Namespace) -> int:
    import io

    from hermes_constants import get_hermes_home

    from . import guest_probe, room_identity

    profile = str(getattr(args, "profile", None) or _profile_name() or guest_probe.DEFAULT_PROFILE).strip().lower()
    message = getattr(args, "message", None) or guest_probe.DEFAULT_MESSAGE
    as_json = bool(getattr(args, "json", False))
    try:
        report = guest_probe.probe(room_identity.root_home(get_hermes_home()), profile=profile, message=message,
                                   interval_s=float(getattr(args, "interval", 0.25)),
                                   turns=int(getattr(args, "turns", 3)), out=io.StringIO() if as_json else None)
    except ValueError as error:
        print(f"Probe not run: {error}")
        return 2
    if as_json:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["failed"] else 0


def _links(args: argparse.Namespace) -> int:
    """Links between this installation and other people's (room_links): the
    CLI makes and changes them, and the dashboard's loop reads the mailbox."""
    from hermes_constants import get_hermes_home

    from . import room_identity, room_links

    action = args.links_action
    if action in ("rules", "asks", "answer"):
        return _link_asks_command(args, room_identity.root_home(get_hermes_home()))
    target = str(getattr(args, "target", "") or "").strip()
    name = str(getattr(args, "name", "") or "").strip()
    value = str(getattr(args, "value", "") or "").strip().lower()
    if action in _LINKS_USAGE and not target or action == "own" and value not in ("on", "off"):
        print(f"Usage: {_LINKS_USAGE[action]}")
        return 2
    if action in ("invite", "accept") and not name:
        print(f"Say who the other person sees {'it is from' if action == 'invite' else 'linked'} with --name, "
              f"for example: hermes conduit-push links {action}{' <url>' if action == 'accept' else ''} --name Eric")
        return 2
    root = room_identity.root_home(get_hermes_home())
    links = room_links.Links(root)
    verb = {"invite": "make the invite", "preview": "read that invite", "accept": "accept it", "list": "list them",
            "remove": "unlink", "cancel": "cancel it", "own": "mark it"}[action]
    try:
        if action == "invite":
            made = links.invite(name)
            print(f"An invite from {_printable(made['invite']['name'])}, for one accept until "
                  f"{_link_time(made['invite']['expires_at'])}:")
            print(made["url"])
            print(f"Your Hermes' words: {' '.join(made['words'])}. The other person should see the same "
                  "four words when they open the invite.")
            _say_if_nothing_reads(room_links, root)
        elif action == "preview":
            shown = links.preview(target)
            print(f"From {_printable(shown['name'])}, through the mailbox at {_printable(shown['mailbox'])}. "
                  f"Their Hermes' words: {' '.join(shown['words'])}.")
            if shown["own"]:
                print("It's your own invite: it's for the person you're linking with.")
            elif shown["expired"]:
                print("It has run out: ask them for a new one.")
            else:
                print(f"It can be accepted until {_link_time(shown['expires_at'])}.")
            if shown["linked_as"]:
                print(f"This Hermes is already linked with them (Link {shown['linked_as']}).")
        elif action == "accept":
            try:
                link = links.accept(target, name)["link"]
            except room_links.AcceptKept as kept:
                print(f"The accept didn't go yet: {kept}.")
                _say_if_nothing_reads(room_links, root, "the accept waits here")
                return 1
            print(f"Linked with {_printable(link['name'])} once their Hermes confirms it (Link {link['id']}).")
            _say_if_nothing_reads(room_links, root)
        elif action == "list":
            view = links.view()
            if not view["links"] and not view["invites"]:
                print("No Links or invites yet. Make an invite: hermes conduit-push links invite --name <your name>")
                return 0
            for link in view["links"]:
                print(f"{_printable(link['name'])}: {_LINK_STATUS.get(link['status'], link['status'])}, words "
                      f"{' '.join(link['words'])} (Link {link['id']}){_own_note(link)}")
            for invite in view["invites"]:
                print(f"Invite from {_printable(invite['name'])}, until {_link_time(invite['expires_at'])} "
                      f"(invite {invite['id']})")
            mailbox = view["mailbox"]
            print(f"Mailbox: {_printable(mailbox['url'])}"
                  + ("" if mailbox["reading"] else "; nothing on this Hermes reads it right now"))
        elif action == "remove":
            return _remove_link(links, target, bool(getattr(args, "yes", False)))
        elif action == "own":
            link = links.set_own(target, value == "on")
            if link is None:
                print(f"No Link {_printable(target)} on this Hermes.")
                return 1
            print(f"{_printable(link['name'])}{_own_note(link) or ': not marked as your own Hermes.'}")
        elif not links.cancel(target)["cancelled"]:
            print(f"No invite {_printable(target)} is waiting on this Hermes.")
            return 1
        else:
            print("Cancelled the invite: it can't be accepted now.")
    except (room_links.LinkError, OSError) as error:
        print(f"Couldn't {verb}: {error}")
        return 1
    return 0


def _own_note(link: dict) -> str:
    """What a Link's own-Hermes marks say, or "" when neither side marked it."""
    if link.get("own_link"):
        return "; your own Hermes on both sides: rooms with only your own Hermes run as at home"
    if link.get("own"):
        return "; marked as your own Hermes here, waiting for the other Hermes to say so too"
    if link.get("their_own"):
        return "; the other Hermes marked it as your own: mark it here too (links own <Link id> on)"
    return ""


# What a linked person's Hermes may ask this one (link_asks), as the CLI names them.
_ASK_FREE_ON = {"yes_no": "says free or busy", "times": "says your busy times", "ask": "asks you", "off": "off"}
_ASK_QUESTIONS = {"ask": "ask you", "off": "off"}
_ASK_STATUS = {"held": "waits for you", "answered": "answered", "declined": "declined", "not_allowed": "refused",
               "too_many": "too many", "unavailable": "couldn't be answered", "unanswered": "not answered",
               "bad_ask": "unreadable"}


def _link_asks_for(root: Path) -> Any:
    from . import link_asks

    return link_asks.Asks(root)


def _link_asks_command(args: argparse.Namespace, root: Path) -> int:
    """What linked people's Hermes may ask this one, and answering their asks (link_asks): asks reach the owner on
    their phone, and here too."""
    from . import link_asks

    action = args.links_action
    target = str(getattr(args, "target", "") or "").strip()
    asks = _link_asks_for(root)
    try:
        if action == "rules":
            changes = {key: value for key, value in (("free_on", getattr(args, "free_on", None)),
                                                     ("questions", getattr(args, "questions", None)),
                                                     ("profile", getattr(args, "answers_from", None)))
                       if value is not None}
            verb = "change the rules" if changes else "show the rules"
            if changes:
                if not target:
                    print("Usage: hermes conduit-push links rules <Link id> [--free-on ...] [--questions ...] "
                          "[--answers-from PROFILE] (links rules shows them)")
                    return 2
                asks.set_rules(target, changes)
            shown = [link for link in asks.rules()["links"] if not target or link["id"] == target]
            if not shown:
                print("No Links yet." if not target else f"No Link {_printable(target)} on this Hermes.")
                return 0 if not target else 1
            for link in shown:
                rules = link["rules"]
                print(f"{_printable(link['name'])}: free on {_ASK_FREE_ON[rules['free_on']]}, questions "
                      f"{_ASK_QUESTIONS[rules['questions']]}, answers from {rules['profile']} (Link {link['id']})")
        elif action == "asks":
            verb = "list the asks"
            found = asks.received()
            if not found:
                print("No asks from linked people.")
                return 0
            for ask in found:
                agent = f" ({_printable(ask['agent'])})" if ask.get("agent") else ""
                print(f"{_printable(ask['from'])}'s Hermes{agent} asks: {_printable(link_asks.described(ask['asked']))}"
                      f", {_ASK_STATUS.get(ask['status'], ask['status'])} (ask {ask['id']})")
                if ask["status"] == "held" and ask.get("share"):
                    print(f"  Your calendar says: {_printable(ask['share'])}")
                if ask.get("answer"):
                    print(f"  Answer: {_printable(ask['answer'])}")
        else:
            verb = "answer it"
            text = str(getattr(args, "text", "") or "").strip()
            share, decline = bool(getattr(args, "share", False)), bool(getattr(args, "decline", False))
            if not target or [bool(text), share, decline].count(True) != 1:
                print("Usage: hermes conduit-push links answer <ask id> --text \"...\" | --share | --decline "
                      "(links asks shows them)")
                return 2
            answered = asks.answer_held(target, text=text or None, share=share, decline=decline)
            print(f"Answered {_printable(answered['from'])}." if not decline
                  else f"Declined {_printable(answered['from'])}'s ask.")
            from . import room_links

            _say_if_nothing_reads(room_links, root, "the answer waits here")
    except (link_asks.AsksError, OSError) as error:
        print(f"Couldn't {verb}: {error}")
        return 1
    return 0


def _remove_link(links: Any, link_id: str, yes: bool) -> int:
    link = links.get(link_id)
    if link is None:
        print(f"No Link {_printable(link_id)} on this Hermes. hermes conduit-push links list shows them.")
        return 1
    who = _printable(link["name"])
    print(f"This unlinks {who}'s Hermes from this one, on both sides. Linking again takes a new invite.")
    if not yes:
        try:
            answer = input("Unlink? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            print("Cancelled.")
            return 0
    links.remove(link_id)
    print(f"Unlinked {who}. Their Hermes drops the Link when it next reads its mailbox.")
    return 0


def _say_if_nothing_reads(room_links: Any, root: Path,
                          then: str = "the answer waits there, for up to 7 days,") -> None:
    deadline = time.monotonic() + LINKS_READING_WAIT_S
    while not room_links.reading(root):
        if time.monotonic() >= deadline:
            print(f"Nothing on this Hermes reads its rooms mailbox right now, so {then} until Hermes' dashboard "
                  "runs with this plugin.")
            return
        time.sleep(0.2)


# Rooms with people you've linked: what each command does, and how to use the ones that name a room.
_LINKED_ROOMS = {"invite": "make the room", "drafts": "list them", "start": "start it", "withdraw": "take it back",
                 "invites": "list them", "join": "join it", "decline": "decline it", "leave": "leave it",
                 "remove": "take it out"}
_LINKED_ROOMS_USAGE = {
    "start": "hermes conduit-push rooms start --room <id> (rooms drafts shows them)",
    "withdraw": "hermes conduit-push rooms withdraw --room <id> (rooms drafts shows them)",
    "join": "hermes conduit-push rooms join --room <id> [--agent PROFILE[=HANDLE]]... (rooms invites shows them)",
    "decline": "hermes conduit-push rooms decline --room <id> (rooms invites shows them)",
    "leave": "hermes conduit-push rooms leave --room <id> [--agent PROFILE]... (rooms invites shows them)",
    "remove": "hermes conduit-push rooms remove --room <id> --member @HANDLE (rooms drafts shows them)",
}
_DRAFT_ENDED = {"withdrawn": "taken back", "lapsed": "ran out before it started",
                "too_few": "ended: nobody else's agents could join", "start_failed": "ended: Hermes couldn't make it",
                "disbanded": "disbanded"}
_INVITE_ENDED = {"started_without_you": "it started without you", "refused": "their Hermes couldn't reach your agents",
                 "too_few": "nobody else's agents could join", "start_failed": "their Hermes couldn't make it",
                 "withdrawn": "they took it back", "lapsed": "it ran out", "removed": "they took your agents out",
                 "disbanded": "they disbanded it"}


def _linked_rooms(args: argparse.Namespace, room: str, home: Path) -> int:
    """Rooms with people you've linked (room_invites): the CLI makes them and
    answers invites, and the dashboard's rooms loop, which reads the answers,
    starts them."""
    from . import room_identity, room_invites, room_links

    action = args.rooms_action
    member = str(getattr(args, "member", "") or "").strip()
    if (action in _LINKED_ROOMS_USAGE and not room) or (action == "remove" and not member):
        print(f"Usage: {_LINKED_ROOMS_USAGE[action]}")
        return 2
    root = room_identity.root_home(home)
    try:
        rooms = room_invites.here(root)
        if action == "invite":
            return _invite_to_room(rooms, room_invites, room_links, root, home, args)
        if action == "leave":
            return _leave_room(rooms, room, args)
        if action == "remove":
            return _remove_from_room(rooms, room, member, bool(getattr(args, "yes", False)))
        if action == "drafts":
            _print_drafts(rooms.drafts())
        elif action == "start":
            draft = rooms.start(room)
            print(f"{_printable(draft['name'])} starts now with whoever has joined, and the rest are told it "
                  "started without them.")
            _say_if_nothing_reads(room_links, root, "it can't start")
        elif action == "withdraw":
            return _withdraw_room(rooms, room, bool(getattr(args, "yes", False)))
        elif action == "invites":
            from . import room_setup

            _print_invites(rooms.invites(), room_setup.profile_name(home))
        else:
            return _answer_invite(rooms, room_invites, room_links, root, home, room, args)
    except (room_invites.RoomsError, room_links.LinkError, OSError) as error:
        print(f"Couldn't {_LINKED_ROOMS[action]}: {error}")
        return 1
    return 0


# Your agents' approvals in rooms other people host: what each command does.
_ROOM_APPROVALS = {"approvals": "list them", "approve": "approve it", "deny": "deny it"}


def _room_approvals(args: argparse.Namespace, home: Path) -> int:
    """What your agents' turns in rooms other people host wait for your
    approval for (room_approvals), answered here, once or deny."""
    from . import room_approvals, room_identity

    action = args.rooms_action
    run, request = (str(getattr(args, name, "") or "").strip() for name in ("run", "request"))
    if action != "approvals" and not (run and request):
        print(f"Usage: hermes conduit-push rooms {action} --run <run id> --request <request id> (rooms approvals "
              "shows them)")
        return 2
    try:
        approvals = room_approvals.here(room_identity.root_home(home))
        if action == "approvals":
            _print_approvals(approvals.waiting())
        elif action == "approve":
            approvals.answer(run, request, "once")
            print("Approved it, once: the turn goes on.")
        else:
            approvals.answer(run, request, "deny")
            print("Denied it: the turn goes on without it.")
    except (room_approvals.ApprovalsError, OSError) as error:
        print(f"Couldn't {_ROOM_APPROVALS[action]}: {error}")
        return 1
    return 0


def _room_copies(room: str, root: Path) -> int:
    """The copies this Hermes keeps of rooms other people host (room_copies),
    each with who hosts it and how much of it the copy has; with a room, its
    members too."""
    from . import room_copies

    try:
        shown = [room_copies.copy(root, room)] if room else room_copies.copies(root)
    except (room_copies.CopiesError, OSError, sqlite3.Error, ValueError) as error:
        print(f"Couldn't show {'it' if room else 'them'}: {error}")
        return 1
    if not shown:
        print("This Hermes keeps no copies of rooms other people host.")
    for copy in shown:
        held = copy["last_seq"]
        status = _printable(copy["status"] + (f" ({copy['reason']})" if copy["reason"] else ""))
        print(f"{copy['room_id']}: {_printable(copy['name'])}, hosted by {_printable(copy['from'])}, {status}; "
              f"{held} event{'' if held == 1 else 's'} of {copy['latest_seq']}")
        if room:
            for member in copy["members"]:
                owner = _printable(f"{member['owner']}'s") if member["owner"] else "the host's"
                print(f"  @{_printable(member['handle'])} ({_printable(member['display_name'])}, {owner})")
    return 0


def _print_approvals(approvals: list) -> None:
    if not approvals:
        print("None of your agents' turns in rooms other people host waits for your approval.")
    for approval in approvals:
        room = _printable(approval["room"] or "A room")
        host = _printable(approval["from"] or "someone")
        handle = approval["agent"]["handle"] or approval["agent"]["profile"]
        command = _printable(approval["command"])
        print(f"{room}, from {host} (room {approval['room_id']}): @{handle} asks to run {command}")
        if approval["description"]:
            print(f"  {_printable(approval['description'])}")
        answer = f"--run {approval['run_id']} --request {approval['request_id']}"
        print(f"  hermes conduit-push rooms approve {answer} (once), or rooms deny {answer}")


def _invite_to_room(rooms: Any, room_invites: Any, room_links: Any, root: Path, home: Path,
                    args: argparse.Namespace) -> int:
    name = str(getattr(args, "name", "") or "").strip()
    links = list(getattr(args, "link", None) or [])
    if not name or not links:
        print(f"Name the room with --name and the people to invite by their Link with --link (links list shows "
              f"them), for example: hermes conduit-push rooms invite --name \"Zoo trip\" --link <Link id>")
        return 2
    draft = rooms.draft(name, _room_agents(room_invites, root, home, args), links, where={"kind": "any"})
    print(f"Invited {_and(_printable(person['name']) for person in draft['people'])} to "
          f"{_printable(draft['name'])} (room {draft['room_id']}) with {_handles(draft['agents'])}. It starts by "
          "itself once everyone has answered; to start it sooner with whoever has joined: "
          f"hermes conduit-push rooms start --room {draft['room_id']}")
    _say_if_nothing_reads(room_links, root, "their answers wait there, and the room can't start,")
    return 0


def _answer_invite(rooms: Any, room_invites: Any, room_links: Any, root: Path, home: Path, room: str,
                   args: argparse.Namespace) -> int:
    links = getattr(args, "link", None) or []
    link = str(links[-1]).strip() if links else ""
    invites = [invite for invite in rooms.invites() if invite["room_id"] == room and link in ("", invite["link"])]
    if not invites:
        print(f"No invite to room {_printable(room)} on this Hermes. hermes conduit-push rooms invites shows them.")
        return 1
    if len(invites) > 1:
        print(f"Two Links invited you to room {_printable(room)}: say which with --link (rooms invites shows them).")
        return 2
    invite = invites[0]
    host = _printable(invite["from"])
    if args.rooms_action == "decline":
        shown = rooms.answer(invite["link"], room, [])
        print(f"Declined {_printable(shown['name'])}; {host}'s Hermes is told.")
        return 0
    if getattr(args, "just_me", False):
        if getattr(args, "agent", None):
            print("Just me joins with none of your agents: leave out --agent, or leave out --just-me.")
            return 2
        shown = rooms.answer(invite["link"], room, [], just_me=True)
        print(f"Joined {_printable(shown['name'])} with none of your agents. It starts on {host}'s Hermes once "
              "everyone has answered.")
        _say_if_nothing_reads(room_links, root, f"{host}'s Hermes can't reach you in it")
        return 0
    shown = rooms.answer(invite["link"], room, _room_agents(room_invites, root, home, args))
    print(f"Joined {_printable(shown['name'])} with {_handles(shown['joined'])}. It starts on {host}'s Hermes "
          "once everyone has answered.")
    _say_if_nothing_reads(room_links, root, f"{host}'s Hermes can't reach your agents in it")
    return 0


def _withdraw_room(rooms: Any, room: str, yes: bool) -> int:
    draft = next((shown for shown in rooms.drafts()["drafts"] if shown["room_id"] == room), None)
    if draft is None:
        print(f"No room {_printable(room)} of yours on this Hermes. hermes conduit-push rooms drafts shows them.")
        return 1
    name = _printable(draft["name"])
    print(f"This takes back {name}: everyone you invited who hasn't declined is told, and their Hermes undoes "
          "their agents' joins.")
    if not yes:
        try:
            answer = input("Take it back? [y/N] ")
        except EOFError:
            answer = ""
        if answer.strip().lower() not in ("y", "yes"):
            print("Cancelled.")
            return 0
    rooms.withdraw(room)
    print(f"Took back {name}.")
    return 0


def _leave_room(rooms: Any, room: str, args: argparse.Namespace) -> int:
    """Takes your agents out of a room you joined, after saying what that
    does: those --agent names, else all of them."""
    links = getattr(args, "link", None) or []
    link = str(links[-1]).strip() if links else ""
    invites = [invite for invite in rooms.invites() if invite["room_id"] == room and link in ("", invite["link"])]
    if not invites:
        print(f"No invite to room {_printable(room)} on this Hermes. hermes conduit-push rooms invites shows them.")
        return 1
    if len(invites) > 1:
        print(f"Two Links invited you to room {_printable(room)}: say which with --link (rooms invites shows them).")
        return 2
    invite = invites[0]
    named = getattr(args, "agent", None)
    if invite.get("just_me") and not named:
        shown = rooms.leave(invite["link"], room, None)
        print(f"Left {_printable(shown['name'])}; {_printable(invite['from'])}'s Hermes is told.")
        return 0
    profiles = [str(spec).partition("=")[0].strip() for spec in named] if named else None
    leaving = [agent for agent in invite["joined"] if profiles is None or agent["profile"] in profiles]
    if invite["status"] == "started" and leaving and len(leaving) == len(profiles or leaving):
        print(f"This takes {_handles(leaving)} out of {_printable(invite['name'])}: {_printable(invite['from'])}'s "
              f"Hermes is told, and {'its' if len(leaving) == 1 else 'their'} turns there stop.")
        if not getattr(args, "yes", False) and not _confirmed("Leave it? [y/N] "):
            print("Cancelled.")
            return 0
    shown = rooms.leave(invite["link"], room, profiles)
    print(f"Left {_printable(shown['name'])} with {_handles(leaving)}. " + (
        "Its hidden chat for the room stays on this Hermes; to delete it:" if len(leaving) == 1
        else "Their hidden chats for the room stay on this Hermes; to delete one:"))
    for agent in leaving:
        named_profile = "" if agent["profile"] == "default" else f"-p {agent['profile']} "
        print(f"  hermes {named_profile}conduit-push rooms forget --room {room}")
    return 0


def _remove_from_room(rooms: Any, room: str, member: str, yes: bool) -> int:
    """Takes another person's agent out of a room you host, after saying
    what that does."""
    draft = next((shown for shown in rooms.drafts()["drafts"] if shown["room_id"] == room), None)
    if draft is None:
        print(f"No room {_printable(room)} of yours on this Hermes. hermes conduit-push rooms drafts shows them.")
        return 1
    members = draft["members"] or []
    handle = member.removeprefix("@").casefold()
    found = next((each for each in members if each["member_id"] == member), None) or next(
        (each for each in members if each["handle"].casefold() == handle), None)
    if found is None:
        # Refused as the plugin refuses it: asking it could take out an agent the room started with meanwhile,
        # unasked.
        why = {"ended": "That room has ended",
               "started": "There's no agent with that handle or id in that room"}.get(
            draft["status"], "That room hasn't started yet")
        print(f"Couldn't {_LINKED_ROOMS['remove']}: {why}")
        return 1
    if found["owner"] is not None and found["status"] == "in":
        owner = _printable(found["owner"])
        print(f"This takes @{found['handle']} ({owner}'s) out of {_printable(draft['name'])}: {owner}'s Hermes is "
              "told, and its turns there stop.")
        if not yes and not _confirmed("Take it out? [y/N] "):
            print("Cancelled.")
            return 0
    rooms.remove(room, member)  # refuses one that isn't a linked person's agent
    took = f"@{found['handle']} ({_printable(found['owner'])}'s) out of {_printable(draft['name'])}"
    print(f"You took {took} already." if found["status"] == "removed" else f"Took {took}.")
    return 0


def _confirmed(prompt: str) -> bool:
    try:
        answer = input(prompt)
    except EOFError:
        answer = ""
    return answer.strip().lower() in ("y", "yes")


def _room_agents(room_invites: Any, root: Path, home: Path, args: argparse.Namespace) -> list:
    """The agents ``--agent`` names (PROFILE or PROFILE=HANDLE), else this
    profile's."""
    from . import room_setup

    agents = []
    for spec in getattr(args, "agent", None) or [room_setup.profile_name(home)]:
        profile, _, handle = str(spec).partition("=")
        agents.append(room_invites.own_agent(root, profile.strip(), handle.strip() or None))
    return agents


def _print_drafts(view: dict) -> None:
    if not view["drafts"]:
        print("No rooms with people you've linked yet. Make one: hermes conduit-push rooms invite --name <name> "
              "--link <Link id>")
    for draft in view["drafts"]:
        if draft["status"] == "waiting":
            status = f"waiting for answers until {_link_time(draft['expires_at'])}"
        elif draft["status"] == "started":
            status = f"started {_link_time(draft['started_at'])}"
            if draft["cut_off"]:
                status += f", with {len(draft['cut_off'])} agent(s) its Hermes can't reach"
        elif draft["status"] == "ended":
            status = _DRAFT_ENDED.get(draft["reason"], "ended")
        else:
            status = "starting"
        print(f"{_printable(draft['name'])} (room {draft['room_id']}): {status}")
        # A started room's handles, which the start made unique: what rooms remove takes.
        handles = {member["member_id"]: member["handle"] for member in draft["members"] or ()}
        for person in draft["people"]:
            agents = [{**agent, "handle": handles.get(agent["member_id"], agent["handle"])}
                      for agent in person["agents"]]
            answered = {"waiting": "hasn't answered", "declined": "declined",
                        "left": "joined without agents (Just me), then left"}.get(person["status"]) \
                or ("joined without agents (Just me)" if person.get("just_me") else f"joined with {_handles(agents)}")
            out = _out([agent["handle"] for agent in agents if agent["member_id"] in draft["left"]],
                       [agent["handle"] for agent in agents if agent["member_id"] in draft["removed"]])
            print(f"  {_printable(person['name'])}: {answered}" + (f" ({out})" if out else ""))
    if not view["starts"]["available"]:
        print("This Hermes can't start rooms with people you've linked: update Hermes.")


def _print_invites(invites: list, profile: str) -> None:
    """The join card for each invite; one waiting for an answer shows the
    choices this profile would join with."""
    from . import room_choices

    if not invites:
        print("No rooms you're invited to over a Link.")
    for invite in invites:
        if invite["status"] == "waiting":
            status = f"waiting for your answer until {_link_time(invite['expires_at'])}"
        elif invite["status"] == "joined":
            status = f"joined with {_handles(invite['joined'])}, waiting for it to start"
        elif invite["status"] == "cancelled":
            status = f"not starting with your agents: {_INVITE_ENDED.get(invite['reason'], 'it ended')}"
        elif invite["status"] == "ended":
            status = f"ended: {_INVITE_ENDED.get(invite['reason'], 'it ended')}"
        else:
            status = {"lapsed": "ran out", "declined": "declined", "started": "started",
                      "left": "you left it"}.get(invite["status"], invite["status"])
            out = _out([agent["handle"] for agent in invite["gone"] if agent["reason"] == "left"],
                       [agent["handle"] for agent in invite["gone"] if agent["reason"] == "removed"])
            if invite["status"] == "started" and out:
                status += f"; {out}"
        host = _printable(invite["from"])
        print(f"{_printable(invite['name'])}, from {host} (room {invite['room_id']}, Link {invite['link']}): "
              f"{status}")
        agents = ", ".join(f"{_printable(agent['display_name'])} (@{agent['handle']})" for agent in invite["agents"])
        others = "".join(f"{_printable(person)}, and " for person in invite["people"])
        print(f"  With {others}{host}'s agents: {agents}")
        if invite["status"] == "waiting":
            print(f"  Places for {invite['slots']} of your agents: hermes conduit-push rooms join --room "
                  f"{invite['room_id']} [--agent PROFILE]..., or rooms decline --room {invite['room_id']}")
            mine = next((entry["choices"] for entry in invite["profiles"] if entry["profile"] == profile), None)
            if mine is not None:
                _print_room_choices(f"{profile} would join with", room_choices.choices_from(mine), indent="  ")


def _handles(agents: Any) -> str:
    return _and(f"@{agent['handle']}" for agent in agents) or "none of your agents"


def _out(left: list, removed: list) -> str:
    """The agents that left a room and those taken out, by handle: "@a left, @b taken out"."""
    return ", ".join(f"{_and(f'@{handle}' for handle in handles)} {what}"
                     for handles, what in ((left, "left"), (removed, "taken out")) if handles)


def _and(names: Any) -> str:
    names = list(names)
    return " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + f" and {names[-1]}"


def _link_time(at: int) -> str:
    return datetime.fromtimestamp(at).strftime("%a %d %b %H:%M")


def _print_room_choices(label: str, choices: Any, indent: str = "") -> None:
    tools = _ROOM_TOOLS.get(choices.tools, choices.tools)
    if choices.custom_tools and choices.tools == "custom":
        tools += f": {', '.join(choices.custom_tools)}"
    print(f"{indent}{_printable(label)}:")
    print(f"{indent}  Can do: {_printable(tools)}")
    print(f"{indent}  Shares: {_ROOM_SHARE.get(choices.share, choices.share)}")
    print(f"{indent}  Searches your past chats: {'yes' if choices.search_chats else 'no'}")
    print(f"{indent}  Runs work: {'yes, asking you before each start' if choices.run_work else 'no'}")
    print(f"{indent}  Takes part: {_ROOM_TAKES_PART.get(choices.takes_part, choices.takes_part)}")
    print(f"{indent}  Turns a day: {choices.daily_limit}")
    if choices.note:
        print(f"{indent}  Note: {_printable(choices.note.replace(chr(10), ' / '))}")


def _flipped(ciphertext: str) -> str:
    raw = bytearray(e2e.unb64u(ciphertext))
    raw[0] ^= 0x01
    return e2e.b64u(bytes(raw))


def _profile_name() -> str:
    try:
        from hermes_cli.profiles import get_active_profile_name
        return get_active_profile_name()
    except Exception:
        return "default"
