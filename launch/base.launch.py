#!/usr/bin/env python3
# base.launch.py — what the robot always runs: drivers, battery telemetry and pad driving
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-05
# Updated: 2026-12-05
# Open Source Under MIT license
#
# Usage:
#   bl dome2 base.launch.py                    # on the robot, first, and left running
#   bl dome2 base.launch.py --bluetooth True   # a pad flashed with the BLE build
"""Start the hardware drivers, battery telemetry and the Yellow Pad's driving.

Base runs once, before any activity file (`explore`, `semantic`, `pad`,
`dev`), and stays up across them. No other dome2 launch file starts what it
starts, so two activities can never start the drivers twice.

The pad drives in every activity, as the map page's arrows do whenever
`station.launch.py` runs. A failed include stops the whole launch, so if
rosbridge fails to start, the drivers stop with it. better_launch passes
`bluetooth` to dome_pad, which declares it.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def base_launch(bluetooth: bool = False):
    """Start the drivers, battery telemetry and pad driving.

    Parameters
    ----------
    bluetooth : bool
        Also start joy_node, for a pad flashed with the BLE build.
    """
    bl = BetterLaunch()
    bl.include("dome2", "drivers.launch.py")
    bl.include("dome_telemetry", "robot.launch.py")
    bl.include("dome_pad", "robot.launch.py")
