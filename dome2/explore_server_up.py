#!/usr/bin/env python3
# explore_server_up — says whether the explorer's action server is answering
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-10
# Updated: 2026-12-12
# Open Source Under MIT license
"""The check `dm go` and `dm sim-go` run before they send an exploration goal.

Exits 0 if `/explore_area` answers within `TIMEOUT_S`, else prints what to do
and exits 1. It asks the action server itself, because `ros2 action list`
can't tell (F06, TF06-results.md): through the daemon it still lists a
stopped sim's action for a while, and `send_goal` then waits forever; with
`--no-daemon` it returns before discovery and misses a running sim.

It asks on the domain it is run on: for the sim, `ROS_DOMAIN_ID=42 python3
-m dome2.explore_server_up`.
"""

import os
import sys

import rclpy
from dome_nav_msgs.action import ExploreArea
from rclpy.action import ActionClient

ACTION_NAME = "/explore_area"
TIMEOUT_S = 5.0


def is_server_up(timeout_s: float = TIMEOUT_S) -> bool:
    """True if the explorer's action server answers within `timeout_s`."""
    rclpy.init()
    try:
        node = rclpy.create_node("explore_server_up")
        client = ActionClient(node, ExploreArea, ACTION_NAME)
        return client.wait_for_server(timeout_sec=timeout_s)
    finally:
        rclpy.shutdown()


def main() -> int:
    if is_server_up():
        return 0
    domain = os.environ.get("ROS_DOMAIN_ID", "0")
    print(
        f"No {ACTION_NAME} on domain {domain}. Start the explorer first: "
        "dm explore MAP=<name> on the robot, dm sim on the VM"
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
