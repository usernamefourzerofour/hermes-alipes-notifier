"""Whether a path is a folder on a profile's SSH machine, asked through Hermes' own adapter."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from conftest import ROOT, _hermes_bin

# Hermes' own SshWorkspaceFs under the plugin's host_files, with only the SSH
# hop replaced: commands run in this machine's sh, as the remote shell would.
SSH_PROBE = r"""
import importlib.util, json, subprocess, sys
from hermes_cli.ssh_workspace_fs import SshWorkspaceFs

class LocalTransport:
    def __init__(self, cwd):
        self.cwd = cwd
        self._remote_home = cwd
        self.timeout = 30

    def execute(self, command, *, cwd=None, stdin_data=None, timeout=None):
        done = subprocess.run(["sh", "-c", command], input=stdin_data, capture_output=True, text=True,
                              cwd=cwd or self.cwd, timeout=timeout or 30)
        return {"output": done.stdout + done.stderr, "returncode": done.returncode}

plugin, root = sys.argv[1], sys.argv[2]
spec = importlib.util.spec_from_file_location("conduit_host_files", plugin + "/host_files.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
machine = SshWorkspaceFs(LocalTransport(root))
# A relative path, so the adapter's own normalize joins it to the cwd.
print(json.dumps([module.ssh_is_folder(machine, "docs"), module.ssh_is_folder(machine, "auth.json")]))
"""


def _tree(tmp_path):
    root = tmp_path / "workspace"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "guide.md").write_text("# Guide\nGrouping videos by topic\n")
    (root / ".env").write_text("SECRET=1\n")
    (root / "auth.json").write_text("{}\n")
    return root


def test_an_ssh_profile_is_asked_for_a_folder_through_hermes_own_adapter(tmp_path):
    # The plugin's tests use fake adapters; this one is Hermes' (hermes_cli.ssh_workspace_fs),
    # so a change to the methods ssh_is_folder calls fails here, not on a link a user taps.
    root = _tree(tmp_path)
    python = Path(_hermes_bin()).resolve().parent / "python"
    env = {**os.environ, "HERMES_HOME": str(tmp_path / "home"), "NO_COLOR": "1"}
    out = subprocess.run([str(python), "-c", SSH_PROBE, str(ROOT), str(root)], env=env, capture_output=True,
                         text=True, timeout=180, cwd=tmp_path)
    assert out.returncode == 0, out.stderr[-4000:]
    assert json.loads(out.stdout.strip().splitlines()[-1]) == [True, False], out.stdout
