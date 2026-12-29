#!/usr/bin/env python3
# base.launch.py — what the robot always runs: drivers, battery, pad driving, speech, mission
# Author: Pito Salas and Claude Code
# Version: 4
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage:
#   bl dome2 base.launch.py                    # on the robot, first, and left running
#   bl dome2 base.launch.py --bluetooth True   # a pad flashed with the BLE build
#   bl dome2 base.launch.py --voice False      # no speech output
"""Start the drivers, battery telemetry, pad driving, the mission node and speech.

Base runs once, before any activity file (`explore`, `semantic`, `pad`,
`dev`), and stays up across them. No other dome2 launch file starts what it
starts, so two activities can never start the drivers twice.

The pad drives in every activity, as the map page's arrows do whenever
`station.launch.py` runs. A failed include stops the whole launch, so if
rosbridge fails to start, the drivers stop with it. A speech node that exits
(no Piper, no speaker) stops nothing else. better_launch passes `bluetooth`
to dome_pad, which declares it.

Base speaks but does not listen, so the robot can always say something:
`voice_input` is in `pad.launch.py`. The mission node is here, so the pad's
Status button works whenever base is up: dome_pad's include starts
`pad_buttons`, which publishes the `/intent` it acts on.
It moves the robot only when an intent asks for it, and then only with Nav2
running. It starts with `--voice False` too: it then acts on intents and its
answers are not said.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def base_launch(bluetooth: bool = False, voice: bool = True):
    """Start the drivers, telemetry, pad driving, the mission node and speech.

    Parameters
    ----------
    bluetooth : bool
        Also start joy_node, for a pad flashed with the BLE build.
    voice : bool
        Start speech output, and only that: the mission node starts either way,
        and listening is in pad.launch.py.
    """
    bl = BetterLaunch()
    bl.include("dome2", "drivers.launch.py")
    bl.include("dome_telemetry", "robot.launch.py")
    bl.include("dome_pad", "robot.launch.py")
    bl.include("dome_mission", "robot.launch.py")
    if voice:
        bl.include("dome_voice", "robot.launch.py", unit="speak")
