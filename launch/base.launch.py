#!/usr/bin/env python3
# base.launch.py — what the robot always runs: drivers, battery, pad driving, speech
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-05
# Updated: 2026-12-29
# Open Source Under MIT license
#
# Usage:
#   bl dome2 base.launch.py                    # on the robot, first, and left running
#   bl dome2 base.launch.py --bluetooth True   # a pad flashed with the BLE build
#   bl dome2 base.launch.py --voice False      # no speech output
"""Start the hardware drivers, battery telemetry, the pad's driving and speech output.

Base runs once, before any activity file (`explore`, `semantic`, `pad`,
`dev`), and stays up across them. No other dome2 launch file starts what it
starts, so two activities can never start the drivers twice.

The pad drives in every activity, as the map page's arrows do whenever
`station.launch.py` runs. A failed include stops the whole launch, so if
rosbridge fails to start, the drivers stop with it. A speech node that exits
(no Piper, no speaker) stops nothing else. better_launch passes `bluetooth`
to dome_pad, which declares it.

Base only speaks, so the robot can always say something. Listening is not
here: `pad.launch.py` starts `voice_input`, with the mission node that acts
on what it hears.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def base_launch(bluetooth: bool = False, voice: bool = True):
    """Start the drivers, battery telemetry, pad driving and speech output.

    Parameters
    ----------
    bluetooth : bool
        Also start joy_node, for a pad flashed with the BLE build.
    voice : bool
        Start speech output, and only that: listening is in pad.launch.py.
    """
    bl = BetterLaunch()
    bl.include("dome2", "drivers.launch.py")
    bl.include("dome_telemetry", "robot.launch.py")
    bl.include("dome_pad", "robot.launch.py")
    if voice:
        bl.include("dome_voice", "robot.launch.py", unit="speak")
