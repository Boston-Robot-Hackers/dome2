#!/usr/bin/env python3
# explore.launch.py — robot activity: map a space by frontier exploration
# Author: Pito Salas and Claude Code
# Version: 6
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 explore.launch.py --map_name kitchen
#   bl dome2 explore.launch.py --map_name kitchen --explorer False   # explorer on the remote
#   bl dome2 explore.launch.py --map_name kitchen --announcer True
#   bl dome2 explore.launch.py --map_name kitchen --low_obstacles True --floor_clutter True
#   bl dome2 explore.launch.py --map_name kitchen --explorer False --camera True --goals person --detector False   # dm slam
#   bl dome2 explore.launch.py --map_name kitchen --explorer False --goals person --discovery True   # dm discover
#   ... --discovery True --naming False                             # dm discover NAMES=0
"""Start slam, Nav2 and the explorer on the robot.

The explorer idles until it gets an `/explore_area` goal. better_launch
passes this file's arguments to every included file that declares the same
name, which is how `map_name` and `sim_time` reach dome_nav.

The lidar misses whatever is below it. `low_obstacles` and `floor_clutter` add
what the camera sees to Nav2's local costmap, which always listens for both.

Without the explorer, a person sends the goals (rviz's "2D Goal Pose"). Then
`goals person` gives Nav2 the tolerances for a goal with a chosen spot and
heading; the explorer's are far looser (dome_nav `launch_units`).

`discovery` adds dome_semantic's label-free discovery. It reads no detections,
so the camera then starts with its detector off. Each run is kept in
its own folder, `~/.dome/discovery_runs/<map_name>/<date-time>`, so a second
run on the same map never writes over the first. With `naming`, this file also starts dome_semantic's
Roboflow model server, which **sends a crop of each object to Roboflow**. It
needs ROBOFLOW_API_KEY in the environment.
"""

import os
import sys
from datetime import datetime
from pathlib import Path

from better_launch import BetterLaunch, launch_this
from dome_common.files import dome_home

from dome2.launch_refusal import refuse

# Where the model server listens, and discovery calls it: this machine only.
MODEL_SERVER_HOST = "127.0.0.1"
MODEL_SERVER_PORT = 8765
KEY_VARIABLE = "ROBOFLOW_API_KEY"


# The name of one run's folder: when it started, to the second, local time.
RUN_STAMP = "%Y-%m-%d-%H%M%S"


def discovery_run_folder(map_name: str, started: datetime) -> Path:
    """A folder of its own for the run that started at `started`."""
    return dome_home() / "discovery_runs" / map_name / started.strftime(RUN_STAMP)


def discovery_problem(map_name: str, naming: bool) -> str | None:
    """Why discovery can't start, or None if it can."""
    if naming and not os.environ.get(KEY_VARIABLE):
        return (
            f"{KEY_VARIABLE} is not set, so objects can't be named. Set it, or run "
            "without names: dm discover NAMES=0 (--naming False)."
        )
    return None


def start_discovery(bl, map_name: str, naming: bool) -> None:
    """dome_semantic's discovery unit and, to name objects, its model server."""
    discovery_args = {
        "unit": "discovery",
        "run_folder": str(discovery_run_folder(map_name, datetime.now())),
    }
    if naming:
        bl.process(
            [sys.executable, "-m", "dome_semantic.model_service.roboflow_models"]
            + ["--host", MODEL_SERVER_HOST, "--port", str(MODEL_SERVER_PORT)],
            name="model_server",
        )
        discovery_args["model_server_url"] = (
            f"http://{MODEL_SERVER_HOST}:{MODEL_SERVER_PORT}"
        )
    bl.include("dome_semantic", "robot.launch.py", **discovery_args)


@launch_this(ui=True)
def explore_launch(
    map_name: str = "",
    explorer: bool = True,
    camera: bool = False,
    detector: bool = True,
    goals: str = "explorer",
    low_obstacles: bool = False,
    floor_clutter: bool = False,
    discovery: bool = False,
    naming: bool = True,
    announcer: bool = False,
    foxglove: bool = False,
    sim_time: bool = False,
):
    """Start slam, Nav2 and, unless turned off, the explorer.

    Parameters
    ----------
    map_name : str
        Required. The map slam saves and reloads, and the explorer records.
    explorer : bool
        False leaves the explorer out, to run it on the remote computer.
    camera : bool
        Start the camera, with or without the two marking options below.
    detector : bool
        False starts the camera, if anything starts it, with its can/cup
        detector off. Discovery always does.
    goals : str
        Who sends Nav2 its goals: "explorer" (loose tolerances: any heading,
        0.5 m) or "person" (0.25 m, 0.25 rad). Use "person" when the explorer
        is off and rviz sends the goals.
    low_obstacles : bool
        Also start the camera, and mark things 4 to 30 cm high from its depth.
    floor_clutter : bool
        Also start the camera, and mark flat things on the floor from its
        colour image.
    discovery : bool
        Also start the camera with detection off, and dome_semantic's
        discovery unit.
    naming : bool
        With discovery, also start the model server and name the objects,
        which sends their crops to Roboflow.
    announcer : bool
        Also start the spoken navigation announcements. base.launch.py's voice
        speaks them.
    foxglove : bool
        Also start the Foxglove bridge on port 8765.
    sim_time : bool
        Use simulated time (/clock) instead of the wall clock.
    """
    bl = BetterLaunch()
    if not map_name:
        refuse(bl, "explore.launch.py needs --map_name <name>.")
        return
    if goals not in ("explorer", "person"):
        refuse(
            bl, f'explore.launch.py: --goals is "explorer" or "person", not {goals!r}.'
        )
        return
    if discovery and (problem := discovery_problem(map_name, naming)):
        refuse(bl, f"explore.launch.py: {problem}")
        return
    bl.include("dome_nav", "robot.launch.py", unit="slam")
    nav2_args = {"unit": "nav2"}
    if goals == "person":
        nav2_args["goals"] = goals
    bl.include("dome_nav", "robot.launch.py", **nav2_args)
    if explorer:
        bl.include("dome_nav", "robot.launch.py", unit="explorer")
    if camera or low_obstacles or floor_clutter or discovery:
        is_detecting = detector and not discovery
        vision_args = {} if is_detecting else {"detection": "false"}
        bl.include("dome_vision_ros", "robot.launch.py", **vision_args)
    if discovery:
        start_discovery(bl, map_name, naming)
    if low_obstacles:
        bl.include("dome_nav", "robot.launch.py", unit="depth_cloud")
    if floor_clutter:
        bl.include("dome_nav", "robot.launch.py", unit="floor_clutter")
    if announcer:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
