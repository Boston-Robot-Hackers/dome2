#!/usr/bin/env python3
# pad.launch.py — robot activity: drive and talk to the robot with the Yellow Pad
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 pad.launch.py
#   bl dome2 pad.launch.py --bluetooth True     # a pad flashed with the BLE build
"""Start control, voice and the Yellow Pad's robot side.

The pad's buttons and the LLM node run on the remote computer, from
`station.launch.py`. This file shares no node with `explore.launch.py` or
`semantic.launch.py`, so it may run beside either. better_launch passes
`bluetooth` to dome_pad, which declares it.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def pad_launch(bluetooth: bool = False, foxglove: bool = False):
    """Start control, voice and the pad.

    Parameters
    ----------
    bluetooth : bool
        Also start joy_node, for a pad flashed with the BLE build.
    foxglove : bool
        Also start the Foxglove bridge on port 8765.
    """
    bl = BetterLaunch()
    bl.include("dome_control", "robot.launch.py")
    bl.include("dome_voice", "robot.launch.py")
    bl.include("dome_pad", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
