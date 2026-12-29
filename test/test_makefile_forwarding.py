#!/usr/bin/env python3
# test_makefile_forwarding.py — what dm's targets run, and what they refuse
# Author: Pito Salas and Claude Code
# Version: 11
# Created: 2026-12-06
# Updated: 2026-12-29
# Open Source Under MIT license
"""Every run target is checked by dry run only: for real, the robot may move.

The tests copy dome2's Makefile into a temporary workspace beside a stub
dome_viz whose targets only echo. `DOME_MODE` says which computer it is; the
`make` fixture sets it per call.
"""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

MAKEFILE = Path(__file__).parent.parent / "Makefile"
STUB_MAKEFILE = "replay:\n\t@echo stub replay BAG=$(BAG)\n"
ROBOT_RUNS = (
    ("explore", "MAP=k"),
    ("semantic", "MAP=k"),
    ("slam", "MAP=k"),
    ("discover", "MAP=k"),
    ("explore-start",),
)
VM_RUNS = (("station",), ("sim",), ("sim-go",), ("replay",), ("rviz",))
BASE_TARGETS = ("base-restart", "base-stop", "base-log", "base-install")
ANYWHERE = (
    ("maps",),
    ("clear-costmap",),
    ("save-map",),
    ("pull",),
    ("status-repos",),
    ("backlog",),
)


@pytest.fixture
def make(tmp_path):
    """Run make in a copy of dome2's Makefile, next to a stub dome_viz."""
    (tmp_path / "dome2").mkdir()
    shutil.copy(MAKEFILE, tmp_path / "dome2" / "Makefile")
    (tmp_path / "dome_viz").mkdir()
    (tmp_path / "dome_viz" / "Makefile").write_text(STUB_MAKEFILE)
    (tmp_path / "dome_a" / "test").mkdir(parents=True)

    def run_make(*make_args, mode="robot"):
        return subprocess.run(
            ["make", *make_args],
            cwd=tmp_path / "dome2",
            env={**os.environ, "DOME_MODE": mode, "DOME_HOME": str(tmp_path)},
            capture_output=True,
            text=True,
            check=False,
        )

    return run_make


def bl_line(completed) -> str:
    """The `bl` command a dry run would run, from `bl` on."""
    assert completed.returncode == 0, completed.stderr
    return completed.stdout.splitlines()[-1].split("&& ")[-1]


# --- the checks ---


@pytest.mark.parametrize("run", [*ROBOT_RUNS, ("check-cmd-vel",)])
def test_robot_target_runs_only_on_the_robot(make, run):
    assert make("-n", *run, mode="robot").returncode == 0
    for mode in ("remote", ""):
        refused = make("-n", *run, mode=mode)
        assert refused.returncode != 0
        assert refused.stdout == ""


@pytest.mark.parametrize("target", BASE_TARGETS)
def test_base_target_runs_only_on_the_robot(make, target):
    assert make("-n", target, mode="robot").returncode == 0
    assert make("-n", target, mode="remote").returncode != 0


@pytest.mark.parametrize("run", VM_RUNS)
def test_vm_target_runs_only_on_the_vm(make, run):
    assert make("-n", *run, mode="remote").returncode == 0
    for mode in ("robot", ""):
        refused = make("-n", *run, mode=mode)
        assert refused.returncode != 0
        assert refused.stdout == ""


@pytest.mark.parametrize("run", [*ANYWHERE, ("test", "PKG=dome_a")])
@pytest.mark.parametrize("mode", ["robot", "remote", ""])
def test_other_targets_run_on_any_computer(make, run, mode):
    assert make("-n", *run, mode=mode).returncode == 0


@pytest.mark.parametrize(
    "run",
    [
        ("explore", "MAP=k", "MPA=k"),
        ("explore", "MAP=k", "WORLD=house"),  # another target's option
        ("semantic", "MAP=k", "LOW=1"),  # nothing there drives by Nav2
        ("slam", "MAP=k", "WORLD=house"),
        ("discover", "MAP=k", "WORLD=house"),
        ("save-map", "MAP=k"),
        ("explore-start", "MAP=k"),
        ("backlog", "FOO=1"),
    ],
)
def test_option_the_target_does_not_take_is_refused(make, run):
    refused = make("-n", *run)
    assert refused.returncode != 0
    assert refused.stdout == ""
    assert run[-1].split("=")[0] in refused.stderr


@pytest.mark.parametrize("target", ["explore", "semantic", "slam", "discover"])
def test_missing_map_is_refused(make, target):
    refused = make("-n", target)
    assert refused.returncode != 0
    assert "MAP" in refused.stderr


def test_test_target_needs_a_package(make):
    refused = make("-n", "test")
    assert refused.returncode != 0
    assert "PKG" in refused.stderr


def test_on_off_option_takes_only_0_or_1(make):
    assert make("-n", "explore", "MAP=k", "VOICE=yes").returncode != 0


# --- what the run targets run ---


@pytest.mark.parametrize(
    ("target", "default_marks"),
    [("explore", " --detector False --low_obstacles True"), ("semantic", "")],
)
def test_activity_gets_the_map_and_options(make, target, default_marks):
    start = f"bl dome2 {target}.launch.py --map_name k{default_marks}"
    assert bl_line(make("-n", target, "MAP=k")) == start
    assert bl_line(make("-n", target, "MAP=k", "VOICE=0")) == start
    assert (
        bl_line(make("-n", target, "MAP=k", "VOICE=1")) == f"{start} --announcer True"
    )
    passed_on = make("-n", target, "MAP=k", "ARGS=--foxglove True")
    assert bl_line(passed_on) == f"{start} --foxglove True"


def test_explore_passes_on_what_the_camera_should_mark(make):
    start = "bl dome2 explore.launch.py --map_name k --detector False"
    low, clutter = "--low_obstacles True", "--floor_clutter True"
    assert bl_line(make("-n", "explore", "MAP=k", "LOW=0", "CLUTTER=0")) == start
    assert bl_line(make("-n", "explore", "MAP=k")) == f"{start} {low}"
    assert bl_line(make("-n", "explore", "MAP=k", "LOW=1")) == f"{start} {low}"
    clutter_only = make("-n", "explore", "MAP=k", "LOW=0", "CLUTTER=1")
    assert bl_line(clutter_only) == f"{start} {clutter}"
    both = make("-n", "explore", "MAP=k", "CLUTTER=1")
    assert bl_line(both) == f"{start} {low} {clutter}"


# --- dm slam ---

SLAM_START = (
    "bl dome2 explore.launch.py --map_name k --explorer False --camera True "
    "--goals person --detector False"
)
LOW_ON = "--low_obstacles True"


def test_slam_starts_without_the_explorer_with_the_camera_and_low_marks(make):
    assert bl_line(make("-n", "slam", "MAP=k")) == f"{SLAM_START} {LOW_ON}"


def test_slam_low_0_really_turns_the_marks_off(make):
    line = bl_line(make("-n", "slam", "MAP=k", "LOW=0"))
    assert line == SLAM_START
    assert "low_obstacles" not in line


def test_slam_low_1_is_the_same_as_the_default(make):
    assert bl_line(make("-n", "slam", "MAP=k", "LOW=1")) == f"{SLAM_START} {LOW_ON}"


def test_slam_passes_on_clutter_voice_and_args(make):
    run = (
        "-n",
        "slam",
        "MAP=k",
        "LOW=0",
        "CLUTTER=1",
        "VOICE=1",
        "ARGS=--foxglove True",
    )
    expected = f"{SLAM_START} --floor_clutter True --announcer True --foxglove True"
    assert bl_line(make(*run)) == expected


def test_explore_turns_low_on_without_the_camera_option(make):
    line = bl_line(make("-n", "explore", "MAP=k"))
    assert line.endswith(LOW_ON)
    assert "--camera" not in line


def test_save_map_runs_the_saver(make):
    stdout = make("-n", "save-map").stdout
    assert "python3 -m dome2.save_map" in stdout


def test_help_lists_slam_and_save_map(make):
    lines = make("help").stdout.splitlines()
    assert any(line.startswith("  slam ") for line in lines)
    assert any(line.startswith("  save-map ") for line in lines)


@pytest.mark.parametrize("target", ["explore", "slam", "discover", "nav2"])
def test_drive_targets_start_the_camera_with_the_detector_off(make, saved_map, target):
    assert "--detector False" in bl_line(make("-n", target, "MAP=k"))


def test_semantic_keeps_the_detector(make):
    assert "--detector" not in bl_line(make("-n", "semantic", "MAP=k"))


# --- dm discover ---


@pytest.mark.parametrize(
    "options",
    [
        (),
        ("LOW=0",),
        ("LOW=0", "CLUTTER=1", "VOICE=1", "ARGS=--foxglove True"),
    ],
)
def test_discover_is_slam_plus_discovery(make, options):
    slam = bl_line(make("-n", "slam", "MAP=k", *options))
    discover = bl_line(make("-n", "discover", "MAP=k", *options))
    assert discover == slam.replace(
        "--detector False", "--detector False --discovery True"
    )


def test_discover_names_unless_names_is_0(make):
    assert "--naming" not in bl_line(make("-n", "discover", "MAP=k"))
    assert "--naming" not in bl_line(make("-n", "discover", "MAP=k", "NAMES=1"))
    off = bl_line(make("-n", "discover", "MAP=k", "NAMES=0"))
    assert "--discovery True --naming False" in off


def test_slam_takes_no_names_option(make):
    assert make("-n", "slam", "MAP=k", "NAMES=0").returncode != 0


def test_discover_says_whether_the_map_is_new_as_slam_does(make):
    assert (
        "python3 -m dome2.saved_maps slam k" in make("-n", "discover", "MAP=k").stdout
    )


def test_help_lists_discover(make):
    lines = make("help").stdout.splitlines()
    assert any(line.startswith("  discover ") for line in lines)


# --- dm nav2 ---

NAV2_START = "bl dome2 navigate.launch.py --map_name k --detector False"


@pytest.fixture
def saved_map(tmp_path):
    """Map `k` as dome_nav saves it, in the DOME_HOME the `make` fixture sets."""
    maps = tmp_path / "slam_maps"
    maps.mkdir()
    for name in ("k.posegraph", "k.data"):
        (maps / name).write_text("")
    return maps


def test_nav2_starts_the_navigate_file_with_low_marks_on(make, saved_map):
    assert bl_line(make("-n", "nav2", "MAP=k")) == f"{NAV2_START} {LOW_ON}"


def test_nav2_low_0_really_turns_the_marks_off(make, saved_map):
    line = bl_line(make("-n", "nav2", "MAP=k", "LOW=0"))
    assert line == NAV2_START
    assert "low_obstacles" not in line


def test_nav2_passes_on_clutter_voice_and_args(make, saved_map):
    run = (
        "-n",
        "nav2",
        "MAP=k",
        "LOW=0",
        "CLUTTER=1",
        "VOICE=1",
        "ARGS=--sim_time True",
    )
    expected = f"{NAV2_START} --floor_clutter True --announcer True --sim_time True"
    assert bl_line(make(*run)) == expected


def test_nav2_has_no_explorer_and_no_slam_options(make, saved_map):
    line = bl_line(make("-n", "nav2", "MAP=k"))
    assert "explorer" not in line
    assert "--goals" not in line  # navigate.launch.py always sets it


def test_nav2_needs_a_map_name(make):
    refused = make("-n", "nav2")
    assert refused.returncode != 0
    assert refused.stdout == ""
    assert "MAP" in refused.stderr


def test_nav2_runs_only_on_the_robot(make, saved_map):
    assert make("-n", "nav2", "MAP=k", mode="robot").returncode == 0
    for mode in ("remote", ""):
        refused = make("-n", "nav2", "MAP=k", mode=mode)
        assert refused.returncode != 0
        assert refused.stdout == ""


def test_nav2_refuses_an_option_it_does_not_take(make, saved_map):
    refused = make("-n", "nav2", "MAP=k", "WORLD=house")
    assert refused.returncode != 0
    assert "WORLD" in refused.stderr


def test_nav2_and_slam_leave_explore_alone(make, saved_map):
    assert (
        bl_line(make("-n", "explore", "MAP=k"))
        == f"bl dome2 explore.launch.py --map_name k --detector False {LOW_ON}"
    )
    assert bl_line(make("-n", "slam", "MAP=k")) == f"{SLAM_START} {LOW_ON}"


# --- dm rviz ---


def test_rviz_runs_rviz2_with_the_dome_config(make):
    stdout = make("-n", "rviz", mode="remote").stdout
    assert "rviz2 -d" in stdout
    assert "config/dome_nav.rviz" in stdout


def test_rviz_passes_args(make):
    stdout = make("-n", "rviz", "ARGS=--ros-args -p use_sim_time:=true", mode="remote")
    assert stdout.stdout.splitlines()[-1].endswith("--ros-args -p use_sim_time:=true")


def test_rviz_takes_only_args(make):
    assert make("-n", "rviz", "MAP=k", mode="remote").returncode != 0


def test_help_lists_nav2_and_rviz_and_no_longer_says_not_yet(make):
    lines = make("help").stdout.splitlines()
    assert any(line.startswith("  nav2 ") for line in lines)
    assert any(line.startswith("  rviz ") for line in lines)
    assert not any("Not yet" in line for line in lines)


def test_run_target_shows_the_command_it_runs(make):
    completed = make("-n", "explore", "MAP=k")
    assert f"echo '{bl_line(completed)}'" in completed.stdout


def test_station_passes_args(make):
    completed = make("-n", "station", "ARGS=--llm False", mode="remote")
    assert bl_line(completed) == "bl dome2 station.launch.py --llm False"


@pytest.mark.parametrize(
    ("run", "mode", "program"),
    [
        (("explore-start",), "robot", "explore_start"),
        (("sim-go",), "remote", "explore_start"),
        (("maps",), "robot", "saved_maps list"),
        (("slam", "MAP=k"), "robot", "saved_maps slam k"),
        (("nav2", "MAP=k"), "robot", "saved_maps nav2 k"),
        (("clear-costmap",), "robot", "clear_costmap"),
        (("pattern", "NAME=spin"), "robot", "drive_pattern spin"),
        (
            ("pattern", "NAME=square", "SIZE=1", "DIR=cw", "LAPS=3", "ARGS=--linear 1"),
            "robot",
            "drive_pattern square --size 1 --dir cw --laps 3 --linear 1",
        ),
    ],
)
def test_target_runs_its_program(make, run, mode, program):
    lines = make("-n", *run, mode=mode).stdout.splitlines()
    assert any(line.endswith(f"python3 -m dome2.{program}") for line in lines)


def test_only_the_sim_goal_is_sent_on_the_sim_domain(make):
    assert "ROS_DOMAIN_ID=42" in make("-n", "sim-go", mode="remote").stdout
    assert "ROS_DOMAIN_ID" not in make("-n", "explore-start").stdout


def test_pattern_needs_a_name(make):
    refused = make("-n", "pattern")
    assert refused.returncode != 0
    assert "NAME" in refused.stderr


def test_sim_runs_vm_sim_on_the_sim_domain(make):
    stdout = make("-n", "sim", mode="remote").stdout
    assert "ROS_DOMAIN_ID=42 bl dome2 vm_sim.launch.py" in stdout
    assert "--world_name house --map_name house" in stdout
    assert "--gui" not in stdout


def test_sim_passes_world_map_and_gui(make):
    run = ("-n", "sim", "WORLD=multi_room", "MAP=m1", "GUI=1")
    assert "--world_name multi_room --map_name m1 --gui True" in (
        make(*run, mode="remote").stdout
    )


def test_sim_map_defaults_to_the_world(make):
    stdout = make("-n", "sim", "WORLD=narrow_door", mode="remote").stdout
    assert "--map_name narrow_door" in stdout


def test_replay_reaches_dome_viz_with_its_bag(make):
    completed = make("replay", "BAG=/bags/one", mode="remote")
    assert completed.stdout.strip() == "stub replay BAG=/bags/one"


def test_test_target_refuses_a_package_with_no_tests(make):
    completed = make("test", "PKG=dome_viz")
    assert completed.returncode != 0
    assert "../dome_viz/test" in completed.stdout


def test_test_target_runs_pytest_in_the_package(make):
    completed = make("-n", "test", "PKG=dome_a")
    assert "cd ../dome_a && /usr/bin/python3 -m pytest test" in completed.stdout


# --- help ---


def test_help_names_every_target_and_option(make):
    makefile = MAKEFILE.read_text()
    declared = " ".join(re.findall(r"^\.PHONY: (.*)$", makefile, re.MULTILINE)).split()
    taken = " ".join(re.findall(r"^OPTIONS_\S+ := (.*)$", makefile, re.MULTILINE))
    help_text = make("help").stdout
    for target in set(declared) - {"help"}:
        assert re.search(rf"^  {target} ", help_text, re.MULTILINE), target
    for option in set(taken.split()):
        assert f"{option}=" in help_text, option


@pytest.mark.parametrize("mode", ["robot", "remote"])
def test_help_says_which_computer_this_is(make, mode):
    assert mode in make("help", mode=mode).stdout.splitlines()[0]


# --- the rviz config ---

RVIZ_CONFIG = Path(__file__).parent.parent / "config" / "dome_nav.rviz"


def rviz_displays(displays):
    for display in displays:
        yield display
        yield from rviz_displays(display.get("Displays", []))


@pytest.fixture
def rviz_config():
    return yaml.safe_load(RVIZ_CONFIG.read_text())


def test_rviz_config_shows_what_nav2_and_slam_need(rviz_config):
    manager = rviz_config["Visualization Manager"]
    shown = {
        display.get("Topic", {}).get("Value")
        for display in rviz_displays(manager["Displays"])
    }
    assert {"map", "scan", "plan"} <= shown
    assert {"global_costmap/costmap", "local_costmap/costmap"} <= shown
    assert manager["Global Options"]["Fixed Frame"] == "map"


def test_rviz_config_sets_the_pose_and_goal_topics(rviz_config):
    tools = {
        tool["Class"]: tool.get("Topic", {}).get("Value")
        for tool in rviz_config["Visualization Manager"]["Tools"]
    }
    assert tools["rviz_default_plugins/SetInitialPose"] == "initialpose"
    assert tools["rviz_default_plugins/SetGoal"] == "goal_pose"


def test_rviz_config_asks_for_the_map_the_way_it_is_published(rviz_config):
    maps = [
        d
        for d in rviz_displays(rviz_config["Visualization Manager"]["Displays"])
        if d["Class"] == "rviz_default_plugins/Map"
    ]
    assert maps
    assert all(m["Topic"]["Durability Policy"] == "Transient Local" for m in maps)


def test_rviz_config_has_no_camera_image_and_no_nav2_plugin(rviz_config):
    manager = rviz_config["Visualization Manager"]
    classes = {d["Class"] for d in rviz_displays(manager["Displays"])}
    classes |= {t["Class"] for t in manager["Tools"]}
    classes |= {p["Class"] for p in rviz_config["Panels"]}
    assert "rviz_default_plugins/Image" not in classes
    assert not {c for c in classes if c.startswith("nav2_rviz_plugins")}


def test_rviz_config_shows_no_topic_nothing_publishes(rviz_config):
    """`local_plan` is a DWB topic; the controller here is MPPI (TF21.5)."""
    manager = rviz_config["Visualization Manager"]
    shown = {
        d.get("Topic", {}).get("Value") for d in rviz_displays(manager["Displays"])
    }
    assert "local_plan" not in shown
    assert "local_plan" not in RVIZ_CONFIG.read_text().replace("No local plan", "")
