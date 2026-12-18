#!/usr/bin/env python3
# test_activity_launch — what each of dome2's launch files includes
# Author: Pito Salas and Claude Code
# Version: 7
# Created: 2026-12-05
# Updated: 2026-12-17
# Open Source Under MIT license
"""Run each dome2 launch file's entry function against a recording stand-in.

Nothing is launched: `RecordingLaunch` replaces `BetterLaunch` and keeps the
includes and shutdowns it is asked for. The tests check the include list for
the defaults, for each boolean argument, and that a missing required
argument includes nothing and shuts down.
"""

import inspect
import logging

import pytest
from conftest import load_launch_file

DRIVERS = ("dome2", "drivers.launch.py", {})
BATTERY = ("dome_telemetry", "robot.launch.py", {})
PAD = ("dome_pad", "robot.launch.py", {})
SLAM = ("dome_nav", "robot.launch.py", {"unit": "slam"})
NAV2 = ("dome_nav", "robot.launch.py", {"unit": "nav2"})
NAV2_FOR_A_PERSON = (
    "dome_nav",
    "robot.launch.py",
    {"unit": "nav2", "goals": "person"},
)
EXPLORER = ("dome_nav", "robot.launch.py", {"unit": "explorer"})
ANNOUNCER = ("dome_nav", "robot.launch.py", {"unit": "announcer"})
REMOTE_EXPLORER = (
    "dome_nav",
    "remote.launch.py",
    {"unit": "explorer", "map_name": "kitchen", "sim_time": False},
)
MISSION = ("dome_mission", "robot.launch.py", {})
VISION = ("dome_vision_ros", "robot.launch.py", {})
SEMANTIC = ("dome_semantic", "robot.launch.py", {})
DEPTH_CLOUD = ("dome_nav", "robot.launch.py", {"unit": "depth_cloud"})
FLOOR_CLUTTER = ("dome_nav", "robot.launch.py", {"unit": "floor_clutter"})
SPEECH = ("dome_voice", "robot.launch.py", {})
LLM = ("dome_voice", "remote.launch.py", {})
PAD_BUTTONS = ("dome_pad", "remote.launch.py", {})
VIZ = ("dome_viz", "remote.launch.py", {"teleop": True, "sim_time": False})
FOXGLOVE = ("foxglove_bridge", "foxglove_bridge_launch.xml", {})

ACTIVITY_FILES = ["explore", "navigate", "semantic", "pad", "dev", "station"]


class RecordingLaunch:
    """Stands in for BetterLaunch: records includes and shutdowns."""

    def __init__(self):
        self.includes = []
        self.shutdown_reasons = []
        self.errors = []
        self.logger = logging.getLogger("recording_launch")
        self.logger.error = self.errors.append

    def include(self, package, launch_file, **fixed_args):
        self.includes.append((package, launch_file, fixed_args))

    def shutdown(self, reason):
        self.shutdown_reasons.append(reason)


def run_launch(monkeypatch, name: str, **launch_args) -> RecordingLaunch:
    """Call `<name>.launch.py`'s entry function; return what it asked for."""
    module = load_launch_file(f"{name}.launch.py")
    recording = RecordingLaunch()
    monkeypatch.setattr(module, "BetterLaunch", lambda: recording)
    getattr(module, f"{name}_launch")(**launch_args)
    return recording


def test_base_includes_drivers_battery_and_pad(monkeypatch):
    assert run_launch(monkeypatch, "base").includes == [DRIVERS, BATTERY, PAD]


@pytest.mark.parametrize(
    "name, launch_args, expected",
    [
        ("explore", {}, [SLAM, NAV2, EXPLORER]),
        ("explore", {"explorer": False}, [SLAM, NAV2]),
        (
            "explore",
            {"voice": True},
            [SLAM, NAV2, EXPLORER, ANNOUNCER, SPEECH, MISSION],
        ),
        ("explore", {"foxglove": True}, [SLAM, NAV2, EXPLORER, FOXGLOVE]),
        (
            "explore",
            {"low_obstacles": True},
            [SLAM, NAV2, EXPLORER, VISION, DEPTH_CLOUD],
        ),
        (
            "explore",
            {"floor_clutter": True},
            [SLAM, NAV2, EXPLORER, VISION, FLOOR_CLUTTER],
        ),
        (
            "explore",
            {"low_obstacles": True, "floor_clutter": True},
            [SLAM, NAV2, EXPLORER, VISION, DEPTH_CLOUD, FLOOR_CLUTTER],
        ),
        ("explore", {"camera": True}, [SLAM, NAV2, EXPLORER, VISION]),
        ("explore", {"goals": "explorer"}, [SLAM, NAV2, EXPLORER]),
        (
            "explore",
            {"explorer": False, "camera": True, "goals": "person"},
            [SLAM, NAV2_FOR_A_PERSON, VISION],
        ),
        (
            "explore",
            {"explorer": False, "camera": True, "low_obstacles": True},
            [SLAM, NAV2, VISION, DEPTH_CLOUD],
        ),
        (
            "explore",
            {
                "explorer": False,
                "camera": True,
                "low_obstacles": True,
                "floor_clutter": True,
                "goals": "person",
            },
            [SLAM, NAV2_FOR_A_PERSON, VISION, DEPTH_CLOUD, FLOOR_CLUTTER],
        ),
        (
            "explore",
            {"explorer": False, "goals": "person", "voice": True},
            [SLAM, NAV2_FOR_A_PERSON, ANNOUNCER, SPEECH, MISSION],
        ),
        ("semantic", {}, [SLAM, VISION, SEMANTIC]),
        (
            "semantic",
            {"voice": True},
            [SLAM, VISION, SEMANTIC, ANNOUNCER, SPEECH, MISSION],
        ),
        ("semantic", {"foxglove": True}, [SLAM, VISION, SEMANTIC, FOXGLOVE]),
    ],
)
def test_mapping_activity_includes(monkeypatch, name, launch_args, expected):
    recording = run_launch(monkeypatch, name, map_name="kitchen", **launch_args)
    assert recording.includes == expected
    assert recording.shutdown_reasons == []


@pytest.mark.parametrize(
    "name, launch_args, expected",
    [
        ("pad", {}, [SPEECH, MISSION]),
        ("pad", {"foxglove": True}, [SPEECH, MISSION, FOXGLOVE]),
        ("dev", {}, [VISION]),
        ("dev", {"foxglove": True}, [VISION, FOXGLOVE]),
        ("station", {}, [VIZ, LLM, PAD_BUTTONS]),
        ("station", {"viz": False}, [LLM, PAD_BUTTONS]),
        ("station", {"llm": False}, [VIZ, PAD_BUTTONS]),
        ("station", {"pad": False}, [VIZ, LLM]),
        (
            "station",
            {"explorer": True, "map_name": "kitchen"},
            [VIZ, LLM, PAD_BUTTONS, REMOTE_EXPLORER],
        ),
    ],
)
def test_activity_includes(monkeypatch, name, launch_args, expected):
    recording = run_launch(monkeypatch, name, **launch_args)
    assert recording.includes == expected
    assert recording.shutdown_reasons == []


def test_station_passes_sim_time_itself(monkeypatch):
    """Not by better_launch's pass-through, which carries the top-level
    file's arguments: vm_sim.launch.py has no sim_time (F06 TF06.12)."""
    recording = run_launch(
        monkeypatch, "station", sim_time=True, explorer=True, map_name="kitchen"
    )
    viz, remote_explorer = recording.includes[0], recording.includes[-1]
    assert viz[2]["sim_time"] is True
    assert remote_explorer[2] == {
        "unit": "explorer",
        "map_name": "kitchen",
        "sim_time": True,
    }


@pytest.mark.parametrize(
    "name, launch_args",
    [
        ("explore", {}),
        ("explore", {"voice": True, "foxglove": True}),
        ("semantic", {}),
        ("station", {"explorer": True}),
    ],
)
def test_missing_map_name_starts_nothing(monkeypatch, name, launch_args):
    recording = run_launch(monkeypatch, name, **launch_args)
    assert recording.includes == []
    assert len(recording.shutdown_reasons) == 1


@pytest.mark.parametrize("name", ACTIVITY_FILES)
def test_no_activity_starts_base(monkeypatch, name):
    """With every optional part on, an activity still leaves base alone."""
    module = load_launch_file(f"{name}.launch.py")
    parameters = inspect.signature(getattr(module, f"{name}_launch")).parameters
    everything_on = {
        arg: True
        for arg, parameter in parameters.items()
        if parameter.annotation is bool
    }
    if "map_name" in parameters:
        everything_on["map_name"] = "kitchen"
    includes = run_launch(monkeypatch, name, **everything_on).includes
    for base_include in (DRIVERS, BATTERY, PAD):
        assert base_include not in includes


def test_explore_refuses_a_goals_value_it_does_not_know(monkeypatch):
    recording = run_launch(monkeypatch, "explore", map_name="k", goals="anyone")
    assert recording.includes == []
    assert recording.shutdown_reasons == ["nothing launched"]
    assert "--goals" in recording.errors[0]


SLAM_LOCALIZE = ("dome_nav", "robot.launch.py", {"unit": "slam_localize"})


@pytest.mark.parametrize(
    "launch_args, expected",
    [
        ({}, [SLAM_LOCALIZE, NAV2_FOR_A_PERSON, VISION]),
        (
            {"low_obstacles": True},
            [SLAM_LOCALIZE, NAV2_FOR_A_PERSON, VISION, DEPTH_CLOUD],
        ),
        (
            {"floor_clutter": True},
            [SLAM_LOCALIZE, NAV2_FOR_A_PERSON, VISION, FLOOR_CLUTTER],
        ),
        (
            {"low_obstacles": True, "floor_clutter": True},
            [SLAM_LOCALIZE, NAV2_FOR_A_PERSON, VISION, DEPTH_CLOUD, FLOOR_CLUTTER],
        ),
        (
            {"voice": True, "foxglove": True},
            [
                SLAM_LOCALIZE,
                NAV2_FOR_A_PERSON,
                VISION,
                ANNOUNCER,
                SPEECH,
                MISSION,
                FOXGLOVE,
            ],
        ),
    ],
)
def test_navigate_includes(monkeypatch, launch_args, expected):
    recording = run_launch(monkeypatch, "navigate", map_name="kitchen", **launch_args)
    assert recording.includes == expected
    assert recording.shutdown_reasons == []


def test_navigate_never_includes_slam_the_mapper_or_the_explorer(monkeypatch):
    recording = run_launch(
        monkeypatch, "navigate", map_name="k", low_obstacles=True, voice=True
    )
    units = {args.get("unit") for _, _, args in recording.includes}
    assert not units & {"slam", "explorer"}


def test_navigate_always_starts_the_camera_once(monkeypatch):
    for launch_args in ({}, {"low_obstacles": True, "floor_clutter": True}):
        includes = run_launch(
            monkeypatch, "navigate", map_name="k", **launch_args
        ).includes
        assert includes.count(VISION) == 1


def test_navigate_without_a_map_name_includes_nothing(monkeypatch):
    recording = run_launch(monkeypatch, "navigate")
    assert recording.includes == []
    assert recording.shutdown_reasons == ["nothing launched"]
    assert "--map_name" in recording.errors[0]
