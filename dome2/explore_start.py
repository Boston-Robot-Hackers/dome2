#!/usr/bin/env python3
# explore_start — starts exploring, if the explorer is answering
# Author: Pito Salas and Claude Code
# Version: 4
# Created: 2026-12-10
# Updated: 2026-12-17
# Open Source Under MIT license
"""What `dm explore-start` and `dm sim-go` run. **The robot moves.**

If `/explore_area` answers within `TIMEOUT_S`, this process becomes
`ros2 action send_goal`, which shows the progress and cancels the goal on
Ctrl-C. Else it prints what to do and exits 1. It asks the action server itself, because `ros2 action list`
can't tell (F06, TF06-results.md): through the daemon it still lists a
stopped sim's action for a while, and `send_goal` then waits forever; with
`--no-daemon` it returns before discovery and misses a running sim.

It uses the domain it is run on: for the sim, `ROS_DOMAIN_ID=42 python3 -m
dome2.explore_start`.
"""

import os
import sys

import rclpy
from dome_nav_msgs.action import ExploreArea
from rclpy.action import ActionClient

ACTION_NAME = "/explore_area"
TIMEOUT_S = 5.0
# An empty map_name means the running session's map.
SEND_GOAL = (
    *("ros2", "action", "send_goal", "--feedback", ACTION_NAME),
    *("dome_nav_msgs/action/ExploreArea", "{map_name: ''}"),
)


def is_server_up(timeout_s: float = TIMEOUT_S) -> bool:
    """True if the explorer's action server answers within `timeout_s`."""
    rclpy.init()
    try:
        node = rclpy.create_node("explore_start")
        client = ActionClient(node, ExploreArea, ACTION_NAME)
        return client.wait_for_server(timeout_sec=timeout_s)
    finally:
        rclpy.shutdown()


def main() -> int:
    if not is_server_up():
        domain = os.environ.get("ROS_DOMAIN_ID", "0")
        print(
            f"No {ACTION_NAME} on domain {domain}. Start the explorer first: "
            "dm explore MAP=<name> on the robot, dm sim on the VM"
        )
        return 1
    os.execvp(SEND_GOAL[0], SEND_GOAL)


if __name__ == "__main__":
    sys.exit(main())
