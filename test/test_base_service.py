#!/usr/bin/env python3
# test_base_service — static checks of the boot service for base
# Author: Pito Salas and Claude Code
# Version: 5
# Created: 2026-12-05
# Updated: 2026-12-17
# Open Source Under MIT license
"""Check `systemd/dome-base.service` and its `make` targets without systemd.

The unit is never installed or started here: that needs the robot and `sudo`.
"""

import os
import re
import shlex
import subprocess
from pathlib import Path

import pytest

REPO_DIR = Path(__file__).parent.parent
UNIT_TEXT = (REPO_DIR / "systemd" / "dome-base.service").read_text()


def test_unit_runs_a_dome2_launch_file_that_exists():
    launch_file = re.search(
        r"^ExecStart=.*\bbl dome2 (\S+\.launch\.py)", UNIT_TEXT, re.MULTILINE
    )
    assert launch_file
    assert (REPO_DIR / "launch" / launch_file.group(1)).is_file()


def test_unit_sources_the_workspace_before_bl():
    """~/.bashrc doesn't source the workspace, so `bl` isn't on the PATH."""
    assert re.search(
        r"^ExecStart=.*source @WS@/install/setup\.bash && bl ", UNIT_TEXT, re.MULTILINE
    )


def test_install_fills_in_every_placeholder():
    rendered = subprocess.run(
        ["make", "-n", "base-install"],
        cwd=REPO_DIR,
        env={**os.environ, "DOME_MODE": "robot"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    for placeholder in re.findall(r"@\w+@", UNIT_TEXT):
        assert f"|{placeholder}|" in rendered, placeholder


def test_unit_turns_the_launch_ui_off():
    """better_launch's UI exits when there is no terminal, as under systemd."""
    assert re.search(r"^Environment=.*\bBL_UI=false\b", UNIT_TEXT, re.MULTILINE)


def run_network_wait(tmp_path, ip_output: str, limit_s: str) -> int:
    """Run the unit's wait with a stand-in `ip`; returns its exit code."""
    fake_ip = tmp_path / "ip"
    fake_ip.write_text(f"#!/bin/sh\nprintf '{ip_output}'\n")
    fake_ip.chmod(0o755)
    command = shlex.split(
        re.search(r"^ExecStartPre=-(.+)$", UNIT_TEXT, re.MULTILINE).group(1)
    )
    command[1] = limit_s
    path = f"{tmp_path}:{os.environ['PATH']}"
    return subprocess.run(
        command, env={**os.environ, "PATH": path}, check=False
    ).returncode


def test_base_starts_once_there_is_a_network_address(tmp_path):
    address = "3: wlan0 inet 192.0.2.10/24 scope global wlan0\\n"
    assert run_network_wait(tmp_path, address, "5") == 0


def test_base_waits_while_there_is_no_network_address(tmp_path):
    """Started too early, base's nodes are never heard off the robot."""
    timed_out = 124
    assert run_network_wait(tmp_path, "", "0.5") == timed_out


def test_network_wait_ends_before_systemd_gives_up():
    systemd_start_timeout_s = 90
    limit_s = re.search(r"^ExecStartPre=-\S*timeout (\d+) ", UNIT_TEXT, re.MULTILINE)
    assert int(limit_s.group(1)) < systemd_start_timeout_s


@pytest.mark.parametrize(
    "target",
    [
        "base-install",
        "base-restart",
        "base-stop",
        "base-log",
    ],
)
def test_make_help_lists_the_service_targets(target):
    listed = subprocess.run(
        ["make", "help"], cwd=REPO_DIR, capture_output=True, text=True, check=True
    ).stdout
    assert re.search(rf"^\s*{target}\s", listed, re.MULTILINE)
