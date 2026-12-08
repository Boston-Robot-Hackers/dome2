#!/usr/bin/env python3
# explore.launch.py — robot activity: map a space by frontier exploration
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 explore.launch.py --map_name kitchen
#   bl dome2 explore.launch.py --map_name kitchen --explorer False   # explorer on the remote
#   bl dome2 explore.launch.py --map_name kitchen --voice True
"""Start slam, Nav2 and the explorer on the robot.

The explorer idles until it gets an `/explore_area` goal. better_launch
passes this file's arguments to every included file that declares the same
name, which is how `map_name` and `sim_time` reach dome_nav.
"""

from better_launch import BetterLaunch, launch_this

from dome2.launch_refusal import refuse


@launch_this(ui=True)
def explore_launch(
    map_name: str = "",
    explorer: bool = True,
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
    voice : bool
        Also start voice input, speech output and the spoken navigation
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
    bl.include("dome_nav", "robot.launch.py", unit="slam")
    bl.include("dome_nav", "robot.launch.py", unit="nav2")
    if explorer:
        bl.include("dome_nav", "robot.launch.py", unit="explorer")
    if voice:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
        bl.include("dome_voice", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
