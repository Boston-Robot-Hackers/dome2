#!/usr/bin/env python3
# test_makefile_forwarding.py — dome2's Makefile reaches other packages' targets
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-06
# Updated: 2026-12-10
# Open Source Under MIT license
"""The forwarded targets run against a stub dome_viz, never the real one.

dome_viz's real `drive` lets a web page move the robot, so these tests copy
dome2's Makefile into a temporary workspace beside a stub Makefile that only
echoes. `make test` is checked by dry run.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

MAKEFILE = Path(__file__).parent.parent / "Makefile"
VIZ_TARGETS = ("view", "drive", "stop", "replay")
STUB_MAKEFILE = "".join(
    f"{target}:\n\t@echo stub {target} BAG=$(BAG)\n" for target in VIZ_TARGETS
)


@pytest.fixture
def make(tmp_path):
    """Run make in a copy of dome2's Makefile, next to a stub dome_viz."""
    (tmp_path / "dome2").mkdir()
    shutil.copy(MAKEFILE, tmp_path / "dome2" / "Makefile")
    (tmp_path / "dome_viz").mkdir()
    (tmp_path / "dome_viz" / "Makefile").write_text(STUB_MAKEFILE)
    (tmp_path / "dome_a" / "test").mkdir(parents=True)

    def run_make(*make_args):
        return subprocess.run(
            ["make", *make_args],
            cwd=tmp_path / "dome2",
            capture_output=True,
            text=True,
            check=False,
        )

    return run_make


@pytest.mark.parametrize("target", VIZ_TARGETS)
def test_viz_target_runs_dome_viz_target(make, target):
    completed = make(f"viz-{target}")
    assert completed.returncode == 0
    assert completed.stdout.strip() == f"stub {target} BAG="


def test_variable_reaches_the_forwarded_target(make):
    assert (
        make("viz-replay", "BAG=/bags/one").stdout.strip()
        == "stub replay BAG=/bags/one"
    )


def test_help_lists_every_forwarded_target(make):
    help_text = make("help").stdout
    for name in (*(f"viz-{target}" for target in VIZ_TARGETS), "test"):
        assert f"  {name} " in help_text


def test_test_target_needs_a_package(make):
    completed = make("test")
    assert completed.returncode != 0
    assert "Say which package" in completed.stdout


def test_test_target_refuses_a_package_with_no_tests(make):
    completed = make("test", "PKG=dome_viz")
    assert completed.returncode != 0
    assert "No test folder at ../dome_viz/test" in completed.stdout


def test_test_target_runs_pytest_in_the_package(make):
    completed = make("-n", "test", "PKG=dome_a")
    assert completed.returncode == 0
    assert "cd ../dome_a && /usr/bin/python3 -m pytest test" in completed.stdout


def test_sim_runs_vm_sim_on_the_sim_domain(make):
    completed = make("-n", "sim")
    assert completed.returncode == 0
    assert "ROS_DOMAIN_ID=42 bl dome2 vm_sim.launch.py" in completed.stdout
    assert "--world_name house --map_name house" in completed.stdout
    assert "--gui" not in completed.stdout


def test_sim_passes_world_map_and_gui(make):
    stdout = make("-n", "sim", "WORLD=multi_room", "MAP=m1", "GUI=1").stdout
    assert "--world_name multi_room --map_name m1 --gui True" in stdout


def test_map_defaults_to_the_world(make):
    assert "--map_name narrow_door" in make("-n", "sim", "WORLD=narrow_door").stdout


def test_sim_explore_sends_the_goal_on_the_sim_domain(make):
    stdout = make("-n", "sim-explore").stdout
    assert "export ROS_DOMAIN_ID=42" in stdout
    assert "python3 -m dome2.explore_server_up || exit 1" in stdout
    assert "ros2 action send_goal --feedback /explore_area" in stdout
