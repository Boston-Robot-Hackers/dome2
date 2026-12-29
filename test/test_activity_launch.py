#!/usr/bin/env python3
# test_activity_launch — what each of dome2's launch files includes
# Author: Pito Salas and Claude Code
# Version: 9
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
"""Run each dome2 launch file's entry function against a recording stand-in.

Nothing is launched: `RecordingLaunch` replaces `BetterLaunch` and keeps the
includes and shutdowns it is asked for. The tests check the include list for
the defaults, for each boolean argument, and that a missing required
argument includes nothing and shuts down.
"""

import inspect
import logging
import re
from pathlib import Path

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
VISION_NO_DETECTOR = ("dome_vision_ros", "robot.launch.py", {"detection": "false"})
DEPTH_CLOUD = ("dome_nav", "robot.launch.py", {"unit": "depth_cloud"})
FLOOR_CLUTTER = ("dome_nav", "robot.launch.py", {"unit": "floor_clutter"})
SPEAK = ("dome_voice", "robot.launch.py", {"unit": "speak"})
LISTEN = ("dome_voice", "robot.launch.py", {"unit": "listen"})
LLM = ("dome_voice", "remote.launch.py", {})
PAD_BUTTONS = ("dome_pad", "remote.launch.py", {})
VIZ = ("dome_viz", "remote.launch.py", {"teleop": True, "sim_time": False})
FOXGLOVE = ("foxglove_bridge", "foxglove_bridge_launch.xml", {})

ACTIVITY_FILES = ["explore", "navigate", "semantic", "pad", "dev", "station"]
MAP_FILES = {"explore", "navigate", "semantic"}


class RecordingLaunch:
    """Stands in for BetterLaunch: records includes and shutdowns."""

    def __init__(self):
        self.includes = []
        self.processes = []
        self.shutdown_reasons = []
        self.errors = []
        self.logger = logging.getLogger("recording_launch")
        self.logger.error = self.errors.append

    def process(self, cmd, name):
        self.processes.append(cmd)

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


@pytest.mark.parametrize(
    "launch_args, expected",
    [
        ({}, [DRIVERS, BATTERY, PAD, MISSION, SPEAK]),
        ({"voice": False}, [DRIVERS, BATTERY, PAD, MISSION]),
    ],
)
def test_base_includes(monkeypatch, launch_args, expected):
    assert run_launch(monkeypatch, "base", **launch_args).includes == expected


@pytest.mark.parametrize(
    "name, launch_args, expected",
    [
        ("explore", {}, [SLAM, NAV2, EXPLORER]),
        ("explore", {"explorer": False}, [SLAM, NAV2]),
        (
            "explore",
            {"announcer": True},
            [SLAM, NAV2, EXPLORER, ANNOUNCER],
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
            {"explorer": False, "goals": "person", "announcer": True},
            [SLAM, NAV2_FOR_A_PERSON, ANNOUNCER],
        ),
        (
            "explore",
            {"explorer": False, "camera": True, "goals": "person", "detector": False},
            [SLAM, NAV2_FOR_A_PERSON, VISION_NO_DETECTOR],
        ),
        ("explore", {"detector": False}, [SLAM, NAV2, EXPLORER]),
        ("semantic", {}, [SLAM, VISION, SEMANTIC]),
        (
            "semantic",
            {"announcer": True},
            [SLAM, VISION, SEMANTIC, ANNOUNCER],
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
        ("pad", {}, [LISTEN]),
        ("pad", {"foxglove": True}, [LISTEN, FOXGLOVE]),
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
        ("explore", {"announcer": True, "foxglove": True}),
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
    for base_include in (DRIVERS, BATTERY, PAD, MISSION, SPEAK):
        assert base_include not in includes


@pytest.mark.parametrize("name", ["base", *ACTIVITY_FILES])
def test_only_pad_listens(monkeypatch, name):
    recording = run_launch(
        monkeypatch, name, **({"map_name": "k"} if name in MAP_FILES else {})
    )
    units = [
        args.get("unit")
        for package, file_name, args in recording.includes
        if (package, file_name) == SPEAK[:2]
    ]
    assert units == {"base": ["speak"], "pad": ["listen"]}.get(name, [])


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
            {"announcer": True, "foxglove": True},
            [
                SLAM_LOCALIZE,
                NAV2_FOR_A_PERSON,
                VISION,
                ANNOUNCER,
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
        monkeypatch, "navigate", map_name="k", low_obstacles=True, announcer=True
    )
    units = {args.get("unit") for _, _, args in recording.includes}
    assert not units & {"slam", "explorer"}


def test_navigate_always_starts_the_camera_once(monkeypatch):
    for launch_args in ({}, {"low_obstacles": True, "floor_clutter": True}):
        includes = run_launch(
            monkeypatch, "navigate", map_name="k", **launch_args
        ).includes
        assert includes.count(VISION) == 1


def test_navigate_detector_false_starts_the_camera_with_detection_off(monkeypatch):
    recording = run_launch(monkeypatch, "navigate", map_name="k", detector=False)
    assert recording.includes == [SLAM_LOCALIZE, NAV2_FOR_A_PERSON, VISION_NO_DETECTOR]


def test_navigate_without_a_map_name_includes_nothing(monkeypatch):
    recording = run_launch(monkeypatch, "navigate")
    assert recording.includes == []
    assert recording.shutdown_reasons == ["nothing launched"]
    assert "--map_name" in recording.errors[0]


SERVER_URL = "http://127.0.0.1:8765"


@pytest.fixture
def dome_folder(monkeypatch, tmp_path):
    """An empty DOME_HOME, and a Roboflow key that is not a real one."""
    monkeypatch.setenv("DOME_HOME", str(tmp_path))
    monkeypatch.setenv("ROBOFLOW_API_KEY", "not-a-key")
    return tmp_path


def run_discovery(monkeypatch, **launch_args) -> RecordingLaunch:
    return run_launch(
        monkeypatch,
        "explore",
        map_name="kitchen",
        explorer=False,
        goals="person",
        discovery=True,
        **launch_args,
    )


def run_folder_of(recording) -> Path:
    """The run folder the discovery include was given."""
    [args] = [args for _, _, args in recording.includes if "run_folder" in args]
    return Path(args["run_folder"])


def discovery_include(recording, **extra):
    """The discovery include, with whichever dated folder the run was given."""
    args = {"unit": "discovery", "run_folder": str(run_folder_of(recording)), **extra}
    return ("dome_semantic", "robot.launch.py", args)


def test_discovery_names_with_a_server_it_starts(monkeypatch, dome_folder):
    recording = run_discovery(monkeypatch)
    assert recording.includes == [
        SLAM,
        NAV2_FOR_A_PERSON,
        VISION_NO_DETECTOR,
        discovery_include(recording, model_server_url=SERVER_URL),
    ]
    [command] = recording.processes
    assert "dome_semantic.model_service.roboflow_models" in command
    assert command[-4:] == ["--host", "127.0.0.1", "--port", "8765"]


def test_discovery_without_naming_needs_no_key_and_no_server(monkeypatch, dome_folder):
    monkeypatch.delenv("ROBOFLOW_API_KEY")
    recording = run_discovery(monkeypatch, naming=False, low_obstacles=True)
    assert recording.includes == [
        SLAM,
        NAV2_FOR_A_PERSON,
        VISION_NO_DETECTOR,
        discovery_include(recording),
        DEPTH_CLOUD,
    ]
    assert recording.processes == []


def test_discovery_refuses_to_name_without_a_key(monkeypatch, dome_folder):
    monkeypatch.delenv("ROBOFLOW_API_KEY")
    recording = run_discovery(monkeypatch)
    assert recording.includes == []
    assert recording.processes == []
    assert recording.shutdown_reasons == ["nothing launched"]
    assert "ROBOFLOW_API_KEY" in recording.errors[0]


def test_discovery_run_folder_is_dated_under_the_map(monkeypatch, dome_folder):
    folder = run_folder_of(run_discovery(monkeypatch))
    assert folder.parent == dome_folder / "discovery_runs" / "kitchen"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}-\d{6}", folder.name)


def test_discovery_starts_beside_an_earlier_run(monkeypatch, dome_folder):
    earlier = dome_folder / "discovery_runs" / "kitchen" / "2026-12-23-171337"
    earlier.mkdir(parents=True)
    (earlier / "objects.json").write_text("")
    recording = run_discovery(monkeypatch)
    assert recording.errors == []
    assert run_folder_of(recording) != earlier


def test_explore_without_discovery_starts_no_server(monkeypatch):
    assert run_launch(monkeypatch, "explore", map_name="k").processes == []
