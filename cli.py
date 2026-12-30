"""`hermes conduit-push` pairing and diagnostics commands."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import socket
import sqlite3
from datetime import datetime
from pathlib import Path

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
        help="Group rooms: delete this profile's hidden chat for one (forget)",
    )
    rooms.add_argument("rooms_action", choices=["forget"])
    rooms.add_argument("--room", default="", help="the room's id")
    rooms.add_argument("--yes", action="store_true", help="go ahead without asking first")
    parser.set_defaults(func=dispatch)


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
    print("Usage: hermes conduit-push {pair|status|test|test-call|redact|e2e|unpair|prefs|rooms}")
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


def _rooms(args: argparse.Namespace) -> int:
    from hermes_constants import get_hermes_home

    return _forget_room(str(getattr(args, "room", "") or "").strip(), Path(get_hermes_home()),
                        bool(getattr(args, "yes", False)))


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
          "its helpers' chats. If the room is still going on another Hermes, your agent starts over "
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
