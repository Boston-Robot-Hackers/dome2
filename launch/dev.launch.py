#!/usr/bin/env python3
# dev.launch.py — robot activity: control and vision, for development
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-17
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 dev.launch.py
"""Start vision on the robot, with no mapping or navigation."""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def dev_launch(foxglove: bool = False):
    """Start vision.

    Parameters
    ----------
    foxglove : bool
        Also start the Foxglove bridge on port 8765.
    """
    bl = BetterLaunch()
    bl.include("dome_vision_ros", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
