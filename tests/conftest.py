"""Shared fixtures: no test leaves Pulse's loop thread running.

Test modules stand in for the Hermes modules they need when Hermes isn't
there (``if "hermes_constants" not in sys.modules: ...``). Inside a real
Hermes install, the way Hermes' update check runs this suite, the real
modules are imported here first, before any test module is collected, so a
stand-in never shadows one (notifier #321)."""

import atexit
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.request

import pytest

# Never the real Hermes home: inside a Hermes install, Hermes' own
# get_hermes_home would hand the tests ~/.hermes, where a test's files (the
# workstreams registry, the calls store) would land among the user's and
# change what later tests read. Set before anything imports Hermes.
# HOME goes with it: a real Hermes takes any home under ~/.hermes for ~/.hermes
# itself (get_default_hermes_root), and that's where the temporary folder is
# when a bot runs this suite. Children get both.
_theirs = [os.path.expanduser("~/.hermes"), *filter(None, [os.environ.get("HERMES_HOME")])]
_theirs += [os.path.dirname(os.path.dirname(home)) for home in _theirs if os.path.basename(os.path.dirname(home)) == "profiles"]
_area = os.path.realpath(tempfile.mkdtemp(prefix="conduit-tests-hermes-"))
atexit.register(shutil.rmtree, _area, True)
os.environ.update(HOME=os.path.join(_area, "home"), HERMES_HOME=os.path.join(_area, "hermes"))
for _name in ("HOME", "HERMES_HOME"):
    os.mkdir(os.environ[_name])
for _name in ("XDG_CACHE_HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_STATE_HOME", "XDG_RUNTIME_DIR"):
    os.environ.pop(_name, None)

# And whatever a test gets wrong, the guest lane's files (its reminders, chats
# and locks) are only ever touched in a temporary folder. Refused before the
# file is opened, and said again as the test ends, since the plugin may take
# the refusal for a busy file.
GUEST_FILES = "conduit-guests"
_private = [os.path.realpath(tempfile.gettempdir()), _area]
# The guest files of the Hermes this was started in: never, even with the temporary folder above them.
_theirs = [os.path.realpath(os.path.join(home, GUEST_FILES)) for home in _theirs]
_strays = []


def _inside(path, roots):
    return any(os.path.commonpath((path, root)) == root for root in roots)


def _stray(path):
    if isinstance(path, bytes):
        path = os.fsdecode(path)
    if not isinstance(path, (str, os.PathLike)) or GUEST_FILES not in str(path):
        return False
    path = str(path)
    if path.startswith("file:"):
        path = urllib.request.url2pathname(path[5:].split("?", 1)[0])
        path = "/" + path.lstrip("/") if path.startswith("//") else path
    path = os.path.realpath(path)
    return GUEST_FILES in path.split(os.sep) and (_inside(path, _theirs) or not _inside(path, _private))


# Where each event has its paths, and the open folder a relative one starts from.
_reaches = {"open": ((0, None),), "sqlite3.connect": ((0, None),), "os.truncate": ((0, None),),
            "os.mkdir": ((0, 2),), "os.remove": ((0, 1),), "os.rmdir": ((0, 1),), "os.rename": ((0, 2), (1, 3))}


def _reached(event, args):
    for at, folder in _reaches[event]:
        path = args[at]
        if not isinstance(path, (str, bytes, os.PathLike)) or os.path.isabs(path):
            yield path
            continue
        path = os.fsdecode(path)
        if folder is not None and args[folder] >= 0:
            try:
                path = os.path.join(os.readlink(f"/proc/self/fd/{args[folder]}"), path)
            except OSError:
                continue
        elif event == "open" and path == GUEST_FILES and not (args[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
            # The folder itself, to read: shutil.rmtree opens one from its parent, which this event leaves out.
            # Refused, pytest could never clear its old runs away. A file in the folder is still refused.
            continue
        yield path


def _keep_out(event, args):
    if event in _reaches and any(map(_stray, _reached(event, args))):
        _strays.append(event)
        raise PermissionError("a test reached for guest files outside its own folder")


sys.addaudithook(_keep_out)
for _name in ("hermes_constants", "tools.clarify_tool", "hermes_cli.urllib_security"):
    if _name not in sys.modules:
        try:
            __import__(_name)
        except ImportError:  # no Hermes here: the test modules' stand-ins
            pass
del _name
# One stand-in for every file, with a home that's there: else the first file collected decides it for all the others, and
# one of those names a home that can't exist, where no approval can be told from a guest's.
if "hermes_constants" not in sys.modules:
    _constants = types.ModuleType("hermes_constants")
    _constants.get_hermes_home = lambda: pathlib.Path(os.environ["HERMES_HOME"])
    sys.modules["hermes_constants"] = _constants
    del _constants
# Asked before any test is collected: where would the guest lane's files go?
_root_of = getattr(sys.modules["hermes_constants"], "get_default_hermes_root", None)
if _root_of is not None and not _inside(os.path.realpath(_root_of()), [_area]):
    pytest.exit("Hermes puts the guest lane's files outside this run's own folder: nothing was run", returncode=4)
del _root_of
# A home that can't be made, even by root: under a file. Tests of a Hermes
# home that isn't there use it (a path at / would be made by a root run).
_no_home_parent = os.path.join(os.environ["HERMES_HOME"], "not-a-folder")
open(_no_home_parent, "w").close()
os.environ["CONDUIT_TESTS_NO_HOME"] = os.path.join(_no_home_parent, "hermes")
del _no_home_parent
# The host's clock in UTC, as on CI's runners, whatever zone the machine is
# in (notifier #742). Pulse falls back to the host's zone, and a fixture
# that puts the morning brief out of reach does so in that zone; a test that
# then sets Pulse's zone to UTC moved the brief into reach on a host east
# of UTC (or late in the day west of it). Tests of a zone set one themselves.
os.environ["TZ"] = "UTC"
if hasattr(time, "tzset"):
    time.tzset()


@pytest.fixture(autouse=True, scope="session")
def _this_runs_own_folder(tmp_path_factory):
    _private.append(os.path.realpath(tmp_path_factory.getbasetemp()))


@pytest.fixture(autouse=True)
def _no_guest_files_but_its_own():
    _strays.clear()
    yield
    assert not _strays, f"a test reached for guest files outside its own folder ({', '.join(_strays)})"


@pytest.fixture(autouse=True)
def _no_host_managed_plugin(monkeypatch):
    # A host that manages the plugin (CONDUIT_PUSH_MANAGED) changes what
    # /capabilities answers and refuses /self/update. Tests run unmanaged
    # unless one sets it, even on a host that exports it.
    monkeypatch.delenv("CONDUIT_PUSH_MANAGED", raising=False)


@pytest.fixture(autouse=True)
def _plugin_functions_where_the_work_tools_look(request, monkeypatch):
    if request.module.__name__.endswith("test_explicit_progress_only"):
        return  # it watches the plugin's own reads, and lending them would show it a push's threading too
    # The work tools import these from the package they're in. Tests load them in a bare
    # stand-in package beside the plugin itself, so it's lent the plugin's own.
    root = pathlib.Path(__file__).resolve().parent.parent
    own = next((m for m in list(sys.modules.values()) if getattr(m, "__file__", None) == str(root / "__init__.py")
                and hasattr(m, "_guest_sandbox")), None)
    package = sys.modules.get("conduit_push")
    for name in ("_guest_sandbox", "_compaction_ancestors"):
        if own is not None and package is not None and not hasattr(package, name):
            monkeypatch.setattr(package, name, lambda *a, _name=name, **k: getattr(own, _name)(*a, **k), raising=False)


# The plugin's guards on Hermes' own modules. Without Hermes they patch the
# stand-ins a test made; inside a Hermes install a test that registers the
# plugin and never unloads it would leave them on the real modules, where a
# later test's stand-in finds them already installed (notifier #321).
_GUARDS = ("room_memory", "room_planner", "room_cutoff", "room_wakeups", "room_cleanup", "cron_bot_chat",
           "compaction_skip", "hidden_silence", "helper_holds", "helper_routes", "cron_recovery_scope", "goal_continuations", "review_notices", "forks", "memory_scan", "dictation_vocabulary",
           "hook_gap")


def _plugin_copies(names):
    """Every loaded copy of the plugin's modules named ``names``, each once:
    the package (conduit_push.*), the copies tests and the dashboard load
    under names of their own (conduit_push_personality.forks,
    conduit_push_dashboard_pkg.pulse), and the ones the dashboard's rooms
    routes hold outside sys.modules (conduit_push_dashboard_room_planner)."""
    seen = set()
    for module in _plugin_copies_found(names):
        if id(module) not in seen:
            seen.add(id(module))
            yield module


def _plugin_copies_found(names):
    for name, module in list(sys.modules.items()):
        if module is None or not name.startswith("conduit_push"):
            continue
        tail = name.rsplit(".", 1)[-1]
        if tail in names or any(tail.endswith("_" + wanted) for wanted in names):
            yield module
    # The dashboard's rooms routes keep their own guard copies on the module
    # (rooms._room_planner_module), outside sys.modules.
    for name, module in list(sys.modules.items()):
        if module is None or not name.endswith(".api.rooms"):
            continue
        for wanted in names:
            copy = getattr(module, f"_{wanted}_module", None)
            if copy is not None:
                yield copy


@pytest.fixture(autouse=True)
def _nothing_degraded_before_the_test(monkeypatch):
    # degraded.py keeps its codes on one object in sys.modules for every copy
    # of the plugin in the process, and so for every test: a test whose
    # Hermes has no turn stopper would leave its code in a later test's
    # /capabilities. Each test starts with none.
    import sys
    import types
    monkeypatch.setitem(sys.modules, "_conduit_push_degraded", types.ModuleType("_conduit_push_degraded"))


@pytest.fixture(autouse=True)
def _guards_come_off_with_the_test():
    yield
    for module in _plugin_copies(_GUARDS):
        uninstall = getattr(module, "uninstall", None)
        if callable(uninstall):
            try:
                uninstall()
            except Exception:  # noqa: BLE001 - a test's own stand-in may be gone already
                pass


@pytest.fixture(autouse=True)
def _pulse_loop_stops_with_the_test():
    yield
    # plugin.register(ctx) starts Pulse's loop (pulse.register). A test that
    # registers without an on_unload would leave it ticking, every TICK_S,
    # through every later test's monkeypatched home and host: a tick of its
    # own racing a test's tick can send or settle what the test expected
    # to find in flight.
    for pulse in _plugin_copies(("pulse",)):
        thread = getattr(pulse, "_thread", None)
        if thread is not None and getattr(thread, "is_alive", lambda: False)() and callable(getattr(pulse, "stop", None)):
            pulse.stop(timeout=2.0)


@pytest.fixture(autouse=True)
def _desktop_watchers_stop_with_the_test():
    yield
    # Reading /link-status or /sessions/desktop-views starts a watcher that
    # looks for a gateway until the process ends. Left running, it finds the
    # stand-in gateway of a later test and takes over its handlers (notifier
    # #2038). Found by its thread: each test file loads a copy of the
    # dashboard's files under a name of its own. It ends the way a newer load
    # of the files ends it, at its next look (1 s at most).
    for thread in threading.enumerate():
        watch = getattr(thread, "_target", None) if thread.name == "conduit-desktop-views" else None
        if watch is None:  # another thread, or one that just ended
            continue
        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(watch.__globals__["core"], "superseded", lambda: True)
            watch.__self__._wake.set()
            thread.join(timeout=10)
        assert not thread.is_alive(), "a Desktop watcher outlived its test"


_ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def mailbox_url():
    """A real mailbox on a free local port, for the module; skipped where Node can't run it."""
    node = shutil.which("node")
    version = subprocess.run([node, "--version"], capture_output=True, text=True, timeout=10).stdout.strip() \
        if node else ""
    found = re.match(r"^v(\d+)\.(\d+)", version)
    if not found or (int(found.group(1)), int(found.group(2))) < (22, 13):
        pytest.skip("the mailbox needs Node 22.13 or later")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    data = tempfile.mkdtemp(prefix="conduit-mailbox-test-")
    url = f"http://127.0.0.1:{port}"
    # Every test makes inboxes from this one address.
    env = dict(os.environ, PUBLIC_URL=url, DATA_PATH=os.path.join(data, "mailbox.sqlite"), PORT=str(port),
               HOST="127.0.0.1", MAILBOX_REGISTRATIONS_PER_HOUR_PER_CLIENT="1000",
               MAILBOX_REGISTRATIONS_PER_MINUTE="1000")
    # Its log goes to a file, which can't fill up and stall it as a pipe nobody reads can.
    log = pathlib.Path(data) / "server.log"
    with open(log, "wb") as output:
        server = subprocess.Popen([shutil.which("node"), str(_ROOT / "mailbox" / "src" / "server.mjs")], env=env,
                                  stdout=output, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 15
        while True:
            try:
                with urllib.request.urlopen(f"{url}/healthz", timeout=1) as answer:
                    if json.load(answer) == {"ok": True}:
                        break
            except OSError:
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("the mailbox didn't start: " + log.read_text(errors="replace")[-2000:])
                time.sleep(0.1)
        yield url
    finally:
        server.terminate()
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            server.kill()
        shutil.rmtree(data, ignore_errors=True)
