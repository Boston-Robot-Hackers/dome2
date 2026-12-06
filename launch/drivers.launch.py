#!/usr/bin/env python3
# drivers.launch.py — hardware driver bringup for the DOME robot
# Author: Pito Salas and Claude Code
# Version: 3
# Created: 2026-11-19
# Updated: 2026-12-05
# Open Source Under MIT license
#
# Usage:
#   bl dome2 drivers.launch.py                      # the drivers alone
#   bl dome2 base.launch.py                         # with battery telemetry: the usual way
"""Start linorobot2_bringup with dome2's URDF and EKF config, and the cmd_vel gate.

That brings up the micro-ROS agent for the ESP32 on /dev/esp32, the EKF and
robot_state_publisher. dome2 owns this file, rather than a subsystem package,
because dome2 owns `dome3.urdf` and `ekf.yaml`. It runs only on the robot,
and only `base.launch.py` includes it.

It also starts twist_mux (F14), the only publisher of `/cmd_vel`: every DOME
source publishes on its own `/cmd_vel_<source>` topic and twist_mux passes
on the highest-priority one, or none while `/stop` is true. Its inputs,
priorities and lock are in `config/twist_mux.yaml`.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def drivers_launch():
    """Start the hardware drivers. Takes no arguments."""
    bl = BetterLaunch()
    bl.include(
        "linorobot2_bringup",
        "bringup.launch.py",
        rviz=False,
        sim=False,
        base_serial_port="/dev/esp32",
        micro_ros_baudrate="921600",
        madgwick="false",
        orientation_stddev="0.01",
        joy="false",
        urdf=bl.find("dome2", "dome3.urdf"),
        ekf_config_path=bl.find("dome2", "ekf.yaml"),
    )
    bl.node(
        "twist_mux",
        "twist_mux",
        "twist_mux",
        param_files=bl.find("dome2", "twist_mux.yaml"),
        remaps={"cmd_vel_out": "/cmd_vel"},
    )
