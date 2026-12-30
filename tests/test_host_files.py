"""Which files on the host the plugin never opens, the folder a hosted install keeps its files in,
and whether a path is a folder on a profile's SSH machine (host_files, dashboard/api/workspace)."""
import importlib.util
import os
import pathlib
import subprocess
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

if "hermes_constants" not in sys.modules:
    _hermes_constants = types.ModuleType("hermes_constants")
    _hermes_constants.get_hermes_home = lambda: pathlib.Path(os.environ["CONDUIT_TESTS_NO_HOME"])
    sys.modules["hermes_constants"] = _hermes_constants

_spec = importlib.util.spec_from_file_location("conduit_host_files_test", ROOT / "host_files.py")
host_files = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(host_files)

_api_spec = importlib.util.spec_from_file_location("conduit_plugin_api_host_files", ROOT / "dashboard" / "plugin_api.py")
api = importlib.util.module_from_spec(_api_spec)
_api_spec.loader.exec_module(api)


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "project"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "guide.md").write_text("# Guide\n")
    (root / "notes.txt").write_text("nothing here\n")
    return root


# --- Secret files --------------------------------------------------------------


@pytest.mark.parametrize("secret_file", [
    ".env", ".env.local", "auth.json", "id_ed25519",
    "conduit-push.json", "conduit-local-live.json", "dashboard-forward.key",
    "conduit-health.sqlite3", "conduit-location.sqlite3", "conduit-phone.sqlite3",
    "conduit-inbox.sqlite3", "conduit-health.sqlite3-wal", "conduit-inbox.sqlite3-shm", "CONDUIT-PUSH.JSON-WAL",
])
def test_secret_and_conduit_db_files_are_refused(tree, monkeypatch, secret_file):
    target = tree / secret_file
    target.write_text("secret\n")
    assert host_files.default_sensitive(str(target)) is True
    # Nor does a file name tapped in a chat open one.
    _hermes_files(monkeypatch, lambda *a, **k: types.SimpleNamespace(locked_root=None))
    check = api.workspace._host_file_check(None)
    assert check(str(target)) is False and check(str(tree / "notes.txt")) is True


@pytest.mark.parametrize("secret_dir", [".ssh", "conduit-push-devices", "conduit-rooms", "conduit-studio", "conduit-pc"])
def test_secret_directories_are_refused(tree, secret_dir):
    assert host_files.default_sensitive(str(tree / secret_dir / "device.json")) is True
    assert host_files.default_sensitive("C:\\Users\\me\\" + secret_dir.upper() + "\\device.json") is True


def test_an_ordinary_database_file_is_no_secret(tree):
    assert host_files.default_sensitive(str(tree / "notes.db-wal")) is False


# --- A hosted install's folder ---------------------------------------------------


def _hermes_files(monkeypatch, policy):
    files = types.ModuleType("hermes_cli.web_routers.files")
    files._fs_backend = lambda profile: None
    files._fs_profile_home = lambda profile: None
    files._is_sensitive_path = lambda path: False
    monkeypatch.setitem(sys.modules, "hermes_cli.web_routers.files", files)
    server_files = types.ModuleType("hermes_cli.web_server_files")
    if policy is not None:
        server_files._managed_files_policy = policy
    monkeypatch.setitem(sys.modules, "hermes_cli.web_server_files", server_files)


def _degraded(monkeypatch):
    degraded = api.core._plugin_package_module("degraded")
    monkeypatch.setitem(sys.modules, degraded._HOLDER, types.ModuleType(degraded._HOLDER))
    return degraded


def test_a_files_policy_hermes_cant_read_refuses_rather_than_lifting_the_limit(tree, monkeypatch):
    def unreadable(*args, **kwargs):
        raise OSError("policy file unreadable")

    _hermes_files(monkeypatch, unreadable)
    degraded = _degraded(monkeypatch)
    with pytest.raises(api.workspace._BoundaryUnknown):
        api.workspace._managed_boundary()
    # Conduit's plugin page says so (the capabilities route's `degraded`), until the policy reads again.
    assert degraded.current() == ["workspace-files"]
    # Nor does a tapped file name read a file meanwhile.
    assert api.workspace._host_file_check(None)(str(tree / "notes.txt")) is False
    # A policy whose answer has another shape is as unknown.
    _hermes_files(monkeypatch, lambda *a, **k: object())
    with pytest.raises(api.workspace._BoundaryUnknown):
        api.workspace._managed_boundary()
    _hermes_files(monkeypatch, lambda *a, **k: types.SimpleNamespace(locked_root=tree))
    assert api.workspace._managed_boundary() == os.path.realpath(tree)
    assert degraded.current() == []


def test_a_hermes_from_before_the_files_policy_or_with_no_locked_folder_has_no_limit(tree, monkeypatch):
    monkeypatch.delenv("HERMES_DASHBOARD_FILES_ROOT", raising=False)
    _hermes_files(monkeypatch, None)
    assert api.workspace._managed_boundary() is None
    _hermes_files(monkeypatch, lambda *a, **k: types.SimpleNamespace(locked_root=None))
    assert api.workspace._host_file_check(None)(str(tree / "notes.txt")) is True
    _hermes_files(monkeypatch, lambda *a, **k: types.SimpleNamespace(locked_root=tree / "docs"))
    check = api.workspace._host_file_check(None)
    assert check(str(tree / "notes.txt")) is False and check(str(tree / "docs" / "guide.md")) is True


def test_a_link_out_of_the_hosted_folder_is_outside_it(tree, monkeypatch):
    (tree / "docs" / "out.txt").symlink_to(tree / "notes.txt")
    _hermes_files(monkeypatch, lambda *a, **k: types.SimpleNamespace(locked_root=tree / "docs"))
    assert api.workspace._host_file_check(None)(str(tree / "docs" / "out.txt")) is False


def test_managed_boundary_falls_back_to_web_server_and_fails_closed_when_env_root_is_set(tree, monkeypatch):
    _hermes_files(monkeypatch, None)
    degraded = _degraded(monkeypatch)

    # Pre-split Hermes (e.g. Farm) keeps _managed_files_policy on hermes_cli.web_server.
    web_server = types.ModuleType("hermes_cli.web_server")
    web_server._managed_files_policy = lambda *a, **k: types.SimpleNamespace(locked_root=tree / "docs")
    monkeypatch.setitem(sys.modules, "hermes_cli.web_server", web_server)
    monkeypatch.setenv("HERMES_DASHBOARD_FILES_ROOT", str(tree / "docs"))
    assert api.workspace._managed_boundary() == os.path.realpath(tree / "docs")
    assert degraded.current() == []

    # When neither web_server_files nor web_server exposes _managed_files_policy,
    # HERMES_DASHBOARD_FILES_ROOT must fail closed (degraded) rather than lift the limit.
    monkeypatch.delitem(sys.modules, "hermes_cli.web_server", raising=False)
    with pytest.raises(api.workspace._BoundaryUnknown):
        api.workspace._managed_boundary()
    assert "hermes_cli.web_server" not in sys.modules
    assert degraded.current() == ["workspace-files"]
    assert api.workspace._host_file_check(None)(str(tree / "notes.txt")) is False

    # Clearing HERMES_DASHBOARD_FILES_ROOT on an older Hermes clears the degraded flag too.
    monkeypatch.delenv("HERMES_DASHBOARD_FILES_ROOT", raising=False)
    assert api.workspace._managed_boundary() is None
    assert degraded.current() == []
    assert "hermes_cli.web_server" not in sys.modules


# --- A folder on an SSH machine ----------------------------------------------------


class _LocalShell:
    """Hermes' SSH adapter, its commands run by this machine's sh."""

    def __init__(self, cwd):
        self.cwd = str(cwd)

    def normalize(self, path):
        import posixpath
        raw = str(path).strip()
        if not raw.startswith("/"):
            raw = posixpath.join(self.cwd, raw)
        return posixpath.normpath(raw)

    def _execute(self, command, *, stdin_data=None, timeout=None):
        done = subprocess.run(["sh", "-c", command], input=stdin_data, capture_output=True, text=True,
                              cwd=self.cwd, timeout=timeout or 30)
        return {"output": done.stdout + done.stderr, "returncode": done.returncode}


class _PrivateNormalizeShell:
    """Hermes' SSH adapter before 9d4724c (2026-11-11): normalize was _normalize."""

    def __init__(self, cwd):
        self._shell = _LocalShell(cwd)
        self._normalize = self._shell.normalize
        self._execute = self._shell._execute


def test_ssh_reads_paths_through_the_adapters_normalize_old_or_new(tree):
    for shell in (_LocalShell(tree), _PrivateNormalizeShell(tree)):
        assert host_files.ssh_is_folder(shell, "docs") is True
        assert host_files.ssh_is_folder(shell, str(tree / "notes.txt")) is False


def test_a_name_with_shell_characters_is_only_a_name(tree):
    (tree / "a $(touch hacked) 'b'").mkdir()
    assert host_files.ssh_is_folder(_LocalShell(tree), str(tree / "a $(touch hacked) 'b'")) is True
    assert host_files.ssh_is_folder(_LocalShell(tree), "x'; touch hacked; echo folder; '") is False
    assert not (tree / "hacked").exists()


def test_a_path_that_isnt_one_or_a_step_that_failed_raises(tree):
    class _NoNormalize:
        _execute = _LocalShell(tree)._execute

    class _Down(_LocalShell):
        def _execute(self, command, *, stdin_data=None, timeout=None):
            return {"output": "", "returncode": 255}

    for shell, path in ((_NoNormalize(), str(tree)), (_Down(tree), str(tree)), (_LocalShell(tree), ""),
                        (_LocalShell(tree), "a\x00b"), (_LocalShell(tree), "x" * 5000)):
        with pytest.raises(Exception):
            host_files.ssh_is_folder(shell, path)
