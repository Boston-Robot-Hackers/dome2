#!/usr/bin/env python3
# navigate.launch.py — robot activity: drive to goals a person sets, on a saved map
# Author: Pito Salas and Claude Code
# Version: 6
# Created: 2026-12-14
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 navigate.launch.py --map_name kitchen
#   bl dome2 navigate.launch.py --map_name kitchen --low_obstacles True
#   bl dome2 navigate.launch.py --map_name kitchen --announcer True --foxglove True
"""Start localization on a saved map, Nav2 and the camera on the robot.

dome_nav's `slam_localize` unit puts slam_toolbox on the saved map in its
localization mode: it does not change the saved map, and it takes the robot to
be at the map's (0, 0) until a pose arrives on `/initialpose` (rviz's "2D Pose
Estimate"). That is where odometry was zero, usually the last base start; it
can lie outside the map. **With a wrong or missing pose it stays wrong, with no warning.**
Nav2 takes the tolerances for a goal set by a person (`goals person`), and
rviz's "2D Goal Pose" sends the goals.

The camera always starts; `detector False` (`dm nav2`) starts it with its
can/cup detector off. `low_obstacles` and `floor_clutter` add what it sees
to Nav2's local costmap; the lidar misses what is below it. better_launch
passes this file's `map_name` and `sim_time` on to dome_nav.
"""

from better_launch import BetterLaunch, launch_this

from dome2.launch_refusal import refuse


@launch_this(ui=True)
def navigate_launch(
    map_name: str = "",
    detector: bool = True,
    low_obstacles: bool = False,
    floor_clutter: bool = False,
    announcer: bool = False,
    foxglove: bool = False,
    sim_time: bool = False,
):
    """Start localization on a saved map, Nav2 and the camera.

    Parameters
    ----------
    map_name : str
        Required. The saved map to find the robot on. Not changed.
    detector : bool
        False starts the camera with its can/cup detector off.
    low_obstacles : bool
        Also mark things 4 to 30 cm high from the camera's depth.
    floor_clutter : bool
        Also mark flat things on the floor from the camera's colour image.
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
        refuse(bl, "navigate.launch.py needs --map_name <name>.")
        return
    bl.include("dome_nav", "robot.launch.py", unit="slam_localize")
    bl.include("dome_nav", "robot.launch.py", unit="nav2", goals="person")
    vision_args = {} if detector else {"detection": "false"}
    bl.include("dome_vision_ros", "robot.launch.py", **vision_args)
    if low_obstacles:
        bl.include("dome_nav", "robot.launch.py", unit="depth_cloud")
    if floor_clutter:
        bl.include("dome_nav", "robot.launch.py", unit="floor_clutter")
    if announcer:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
