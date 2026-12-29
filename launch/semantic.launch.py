#!/usr/bin/env python3
# semantic.launch.py — robot activity: build a semantic map while slam maps
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 semantic.launch.py --map_name kitchen
"""Start slam, vision and the semantic map on the robot.

Nothing here drives the robot: use the map view's arrows or the Yellow Pad.
better_launch passes this file's arguments to every included file that
declares the same name, which is how `map_name` reaches dome_nav and
dome_semantic.
"""

from better_launch import BetterLaunch, launch_this

from dome2.launch_refusal import refuse


@launch_this(ui=True)
def semantic_launch(
    map_name: str = "",
    announcer: bool = False,
    foxglove: bool = False,
    sim_time: bool = False,
):
    """Start slam, vision and the semantic map.

    Parameters
    ----------
    map_name : str
        Required. The map slam saves and reloads; it also names the semantic
        map's file.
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
        refuse(bl, "semantic.launch.py needs --map_name <name>.")
        return
    bl.include("dome_nav", "robot.launch.py", unit="slam")
    bl.include("dome_vision_ros", "robot.launch.py")
    bl.include("dome_semantic", "robot.launch.py")
    if announcer:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
