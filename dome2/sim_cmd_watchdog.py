#!/usr/bin/env python3
# sim_cmd_watchdog — stops the sim robot when velocity commands stop coming
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-10
# Updated: 2026-12-10
# Open Source Under MIT license
"""Sit between `twist_mux` and Gazebo's diff drive, as the robot's firmware does.

Gazebo's DiffDrive keeps the last command it got, so a publisher that stops
leaves the sim robot driving (measured 2026-12-09, TF06-results.md). The
robot's base firmware stops the motors when no command has come for 200 ms
(`linorobot2_hardware/firmware/src/firmware.cpp`). This node does the same
for the sim: it passes `/cmd_vel` through to `/cmd_vel_base`, which the
diff drive listens to, and publishes one zero command once commands stop.
Start it with `use_sim_time: True`: the timeout is in sim time.
"""

import contextlib

import rclpy
from geometry_msgs.msg import Twist
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

from dome2.command_watchdog import CommandWatchdog

TIMEOUT_S = 0.2
CHECK_PERIOD_S = 0.05


class SimCmdWatchdog(Node):
    def __init__(self):
        super().__init__("sim_cmd_watchdog")
        self.watchdog = CommandWatchdog(TIMEOUT_S)
        self.base_pub = self.create_publisher(Twist, "/cmd_vel_base", 10)
        self.create_subscription(Twist, "/cmd_vel", self.on_cmd_vel, 10)
        self.create_timer(CHECK_PERIOD_S, self.on_check)

    def now_s(self) -> float:
        return self.get_clock().now().nanoseconds / 1e9

    def on_cmd_vel(self, msg: Twist) -> None:
        self.watchdog.on_command(self.now_s())
        self.base_pub.publish(msg)

    def on_check(self) -> None:
        if self.watchdog.is_stop_due(self.now_s()):
            self.base_pub.publish(Twist())


def main() -> None:
    rclpy.init()
    node = SimCmdWatchdog()
    with contextlib.suppress(KeyboardInterrupt, ExternalShutdownException):
        rclpy.spin(node)
    node.destroy_node()
    rclpy.try_shutdown()


if __name__ == "__main__":
    main()
