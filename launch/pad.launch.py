#!/usr/bin/env python3
# pad.launch.py — robot activity: listening for spoken commands
# Author: Pito Salas and Claude Code
# Version: 4
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage (base.launch.py must already be running):
#   bl dome2 pad.launch.py
"""Start voice input: listen for spoken commands.

What acts on them, the mission node, runs in `base.launch.py`, as do the
speech output that says the answers and the pad's rosbridge and teleop. So
the pad drives, and its Status and Joke buttons work, without this file. With
no microphone `voice_input` exits; there is no argument to leave it out, since
it is all this file starts. The button node and the LLM node run on the remote computer,
from `station.launch.py`. This file shares no node with
`explore.launch.py` or `semantic.launch.py`, so it may run beside either.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def pad_launch(foxglove: bool = False):
    """Start voice input.

    Parameters
    ----------
    foxglove : bool
        Also start the Foxglove bridge on port 8765.
    """
    bl = BetterLaunch()
    bl.include("dome_voice", "robot.launch.py", unit="listen")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
