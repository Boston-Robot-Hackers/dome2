#!/usr/bin/env python3
# explore.launch.py — robot activity: map a space by frontier exploration
# Author: Pito Salas and Claude Code
# Version: 4
# Created: 2026-12-05
# Updated: 2026-12-17
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 explore.launch.py --map_name kitchen
#   bl dome2 explore.launch.py --map_name kitchen --explorer False   # explorer on the remote
#   bl dome2 explore.launch.py --map_name kitchen --voice True
#   bl dome2 explore.launch.py --map_name kitchen --low_obstacles True --floor_clutter True
#   bl dome2 explore.launch.py --map_name kitchen --explorer False --camera True --goals person   # dm slam
"""Start slam, Nav2 and the explorer on the robot.

The explorer idles until it gets an `/explore_area` goal. better_launch
passes this file's arguments to every included file that declares the same
name, which is how `map_name` and `sim_time` reach dome_nav.

The lidar misses whatever is below it. `low_obstacles` and `floor_clutter` add
what the camera sees to Nav2's local costmap, which always listens for both.

Without the explorer, a person sends the goals (rviz's "2D Goal Pose"). Then
`goals person` gives Nav2 the tolerances for a goal with a chosen spot and
heading; the explorer's are far looser (dome_nav `launch_units`).
"""

from better_launch import BetterLaunch, launch_this

from dome2.launch_refusal import refuse


@launch_this(ui=True)
def explore_launch(
    map_name: str = "",
    explorer: bool = True,
    camera: bool = False,
    goals: str = "explorer",
    low_obstacles: bool = False,
    floor_clutter: bool = False,
    voice: bool = False,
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
    goals : str
        Who sends Nav2 its goals: "explorer" (loose tolerances: any heading,
        0.5 m) or "person" (0.25 m, 0.25 rad). Use "person" when the explorer
        is off and rviz sends the goals.
    low_obstacles : bool
        Also start the camera, and mark things 4 to 30 cm high from its depth.
    floor_clutter : bool
        Also start the camera, and mark flat things on the floor from its
        colour image.
    voice : bool
        Also start voice input, speech output, the mission node and the spoken navigation
        announcements. Leave it False when pad.launch.py is running.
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
    bl.include("dome_nav", "robot.launch.py", unit="slam")
    nav2_args = {"unit": "nav2"}
    if goals == "person":
        nav2_args["goals"] = goals
    bl.include("dome_nav", "robot.launch.py", **nav2_args)
    if explorer:
        bl.include("dome_nav", "robot.launch.py", unit="explorer")
    if camera or low_obstacles or floor_clutter:
        bl.include("dome_vision_ros", "robot.launch.py")
    if low_obstacles:
        bl.include("dome_nav", "robot.launch.py", unit="depth_cloud")
    if floor_clutter:
        bl.include("dome_nav", "robot.launch.py", unit="floor_clutter")
    if voice:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
        bl.include("dome_voice", "robot.launch.py")
        bl.include("dome_mission", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
