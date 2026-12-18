#!/usr/bin/env python3
# pad.launch.py — robot activity: what the Yellow Pad's buttons need on the robot
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-17
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 pad.launch.py
"""Start voice and the mission node, which the pad's Status and Joke buttons need.

Driving with the pad needs neither: its rosbridge and teleop run in
`base.launch.py`. The button node and the LLM node run on the remote
computer, from `station.launch.py`. This file shares no node with
`explore.launch.py` or `semantic.launch.py`, so it may run beside either.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def pad_launch(foxglove: bool = False):
    """Start voice and the mission node.

    Parameters
    ----------
    foxglove : bool
        Also start the Foxglove bridge on port 8765.
    """
    bl = BetterLaunch()
    bl.include("dome_voice", "robot.launch.py")
    bl.include("dome_mission", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
