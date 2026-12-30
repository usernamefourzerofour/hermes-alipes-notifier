"""Where an installation keeps what its profiles share (installation.py)."""
import importlib.util
import os
import pathlib
import sys
import threading
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]

if "hermes_constants" not in sys.modules:
    _hermes_constants = types.ModuleType("hermes_constants")
    _hermes_constants.get_hermes_home = lambda: pathlib.Path(os.environ["HERMES_HOME"])
    sys.modules["hermes_constants"] = _hermes_constants
if "conduit_push" not in sys.modules:
    _pkg = types.ModuleType("conduit_push")
    _pkg.__path__ = [str(ROOT)]
    sys.modules["conduit_push"] = _pkg


def _load(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


installation = _load("conduit_push.installation", ROOT / "installation.py")


def test_the_root_home_of_a_profile_home(tmp_path, monkeypatch):
    monkeypatch.delattr(sys.modules["hermes_constants"], "get_default_hermes_root", raising=False)
    (tmp_path / "profiles" / "work").mkdir(parents=True)

    assert installation.root_home(tmp_path / "profiles" / "work") == tmp_path
    assert installation.root_home(tmp_path) == tmp_path


def test_the_root_home_is_hermes_own_where_it_says(tmp_path, monkeypatch):
    asked = []

    def get_default_hermes_root(*, home=None):
        asked.append(home)
        return tmp_path / "root"

    monkeypatch.setattr(sys.modules["hermes_constants"], "get_default_hermes_root", get_default_hermes_root,
                        raising=False)

    assert installation.root_home(tmp_path / "somewhere") == tmp_path / "root"
    assert asked == [tmp_path / "somewhere"]


def test_a_profiles_name_is_hermes_own_else_its_folder(tmp_path, monkeypatch):
    constants = sys.modules["hermes_constants"]
    monkeypatch.delattr(constants, "get_default_hermes_root", raising=False)
    monkeypatch.delattr(constants, "profile_name_for_home", raising=False)
    assert installation.profile_name(tmp_path) == "default"
    assert installation.profile_name(tmp_path / "profiles" / "work") == "work"
    monkeypatch.setattr(constants, "profile_name_for_home", lambda home: "named", raising=False)
    assert installation.profile_name(tmp_path) == "named"


def test_one_holder_at_a_time(tmp_path):
    held, done = threading.Event(), threading.Event()

    def second():
        held.wait(5)
        with open(tmp_path / "lock", "a+b") as handle, installation.exclusive(handle):
            done.set()

    worker = threading.Thread(target=second)
    worker.start()
    with open(tmp_path / "lock", "a+b") as handle, installation.exclusive(handle):
        held.set()
        assert not done.wait(0.2)
    worker.join(5)
    assert done.is_set()
