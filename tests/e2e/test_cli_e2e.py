import json
import os
import subprocess
import sys

import pytest


def run_cli(tmp_path, *args):
    env = {**os.environ, "DEMANDSCOUT_CACHE_DIR": str(tmp_path)}
    return subprocess.run([sys.executable, "-m", "demandscout.cli", *args], capture_output=True,
                          text=True, env=env, timeout=120)


def test_cli_version(tmp_path):
    out = run_cli(tmp_path, "--version")
    assert out.returncode == 0 and "demandscout 0.2.0" in out.stdout


@pytest.mark.live
def test_cli_doctor_runs(tmp_path):
    out = run_cli(tmp_path, "doctor", "--json")
    assert out.returncode in (0, 1), out.stderr
    data = json.loads(out.stdout)
    assert len(data["statuses"]) >= 10


@pytest.mark.live
def test_cli_validate_compact(tmp_path):
    out = run_cli(tmp_path, "validate", "habit tracker for students")
    assert out.returncode == 0, out.stderr
    assert "## Competitors" in out.stdout and "Sources:" in out.stdout
