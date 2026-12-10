#!/usr/bin/env python3
# test_vm_sim_launch — what vm_sim.launch.py starts, and when it refuses (F06)
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-10
# Updated: 2026-12-10
# Open Source Under MIT license
"""Run `vm_sim.launch.py`'s entry function against a recording stand-in.

Nothing is launched. Gazebo's part (`start_gazebo`, `start_robot_model`) is
replaced with a recorder, since it needs better_launch's gazebo module; the
tests check the refusals, the nodes started directly and dome_nav's units.
"""

import logging
import sys
import types

import pytest
from conftest import install_better_launch_stub, load_launch_file

ROBOT_DOMAIN = "0"
SIM_DOMAIN = "42"


def sim_unit(unit: str) -> tuple:
    return (
        "dome_nav",
        "robot.launch.py",
        {"unit": unit, "sim": True, "sim_time": True},
    )


class RecordingLaunch:
    """Stands in for BetterLaunch: records includes, nodes and shutdowns."""

    def __init__(self):
        self.includes = []
        self.nodes = []
        self.shutdown_reasons = []
        self.logger = logging.getLogger("recording_launch")

    def find(self, package, file_name):
        return f"/share/{package}/{file_name}"

    def include(self, package, launch_file, **fixed_args):
        self.includes.append((package, launch_file, fixed_args))

    def node(self, package, executable, *args, **kwargs):
        self.nodes.append(executable)

    def shutdown(self, reason):
        self.shutdown_reasons.append(reason)


@pytest.fixture
def vm_sim(monkeypatch):
    """The launch module, with better_launch.gazebo and dome_nav.utils stubbed."""
    install_better_launch_stub()
    gazebo = types.ModuleType("better_launch.gazebo")
    gazebo.GazeboBridge = object
    sys.modules["better_launch"].gazebo = gazebo
    monkeypatch.setitem(sys.modules, "better_launch.gazebo", gazebo)
    utils = types.ModuleType("dome_nav.utils")
    utils.world_spawn_xy = utils.write_config = None
    monkeypatch.setitem(sys.modules, "dome_nav", types.ModuleType("dome_nav"))
    monkeypatch.setitem(sys.modules, "dome_nav.utils", utils)
    return load_launch_file("vm_sim.launch.py")


def run(monkeypatch, module, domain: str | None, **launch_args) -> RecordingLaunch:
    if domain is None:
        monkeypatch.delenv("ROS_DOMAIN_ID", raising=False)
    else:
        monkeypatch.setenv("ROS_DOMAIN_ID", domain)
    recording = RecordingLaunch()
    monkeypatch.setattr(module, "BetterLaunch", lambda: recording)
    monkeypatch.setattr(
        module, "start_gazebo", lambda *args: recording.nodes.append("gazebo")
    )
    monkeypatch.setattr(
        module, "start_robot_model", lambda *args: recording.nodes.append("model")
    )
    module.vm_sim_launch(**launch_args)
    return recording


@pytest.mark.parametrize("domain", [None, "", ROBOT_DOMAIN])
def test_robot_domain_starts_nothing(monkeypatch, vm_sim, domain):
    recording = run(monkeypatch, vm_sim, domain, map_name="sim1")
    assert recording.nodes == []
    assert recording.includes == []
    assert len(recording.shutdown_reasons) == 1


def test_missing_map_name_starts_nothing(monkeypatch, vm_sim):
    recording = run(monkeypatch, vm_sim, SIM_DOMAIN)
    assert recording.nodes == []
    assert len(recording.shutdown_reasons) == 1


def test_every_stage_by_default(monkeypatch, vm_sim):
    recording = run(monkeypatch, vm_sim, SIM_DOMAIN, map_name="sim1")
    assert recording.nodes == ["gazebo", "model", "twist_mux", "sim_cmd_watchdog"]
    assert recording.includes == [
        sim_unit("slam"),
        sim_unit("nav2"),
        sim_unit("explorer"),
        (
            "dome2",
            "station.launch.py",
            {"pass_launch_func_args": False, "sim_time": True},
        ),
    ]
    assert recording.shutdown_reasons == []


def test_robot_alone_needs_no_map_name(monkeypatch, vm_sim):
    recording = run(
        monkeypatch,
        vm_sim,
        SIM_DOMAIN,
        slam=False,
        nav2=False,
        explorer=False,
        station=False,
    )
    assert recording.nodes == ["gazebo", "model", "twist_mux", "sim_cmd_watchdog"]
    assert recording.includes == []
    assert recording.shutdown_reasons == []


def test_station_can_be_left_out(monkeypatch, vm_sim):
    recording = run(monkeypatch, vm_sim, SIM_DOMAIN, map_name="sim1", station=False)
    assert (
        "dome2",
        "station.launch.py",
        {"pass_launch_func_args": False, "sim_time": True},
    ) not in (recording.includes)
    assert len(recording.includes) == 3
