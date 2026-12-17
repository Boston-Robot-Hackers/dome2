#!/usr/bin/env python3
# clear_costmap — wipes the obstacle marks from Nav2's local costmap
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""What `dm clear-costmap` runs. Nav2 marks again whatever the sensors still see.

Exits 0 when Nav2 says it is done, 1 when Nav2 does not answer in `TIMEOUT_S`.
"""

import sys

import rclpy
from nav2_msgs.srv import ClearEntireCostmap

SERVICE = "/local_costmap/clear_entirely_local_costmap"
TIMEOUT_S = 10.0


def clear_local_costmap(timeout_s: float = TIMEOUT_S) -> bool:
    """True when Nav2 has cleared it; False if no answer came within `timeout_s`."""
    rclpy.init()
    try:
        node = rclpy.create_node("clear_costmap")
        client = node.create_client(ClearEntireCostmap, SERVICE)
        if not client.wait_for_service(timeout_sec=timeout_s):
            return False
        future = client.call_async(ClearEntireCostmap.Request())
        rclpy.spin_until_future_complete(node, future, timeout_sec=timeout_s)
        return future.done()
    finally:
        rclpy.shutdown()


def main() -> int:
    if clear_local_costmap():
        print("Cleared the local costmap.")
        return 0
    print("No answer from Nav2's local costmap. Is dm explore running?")
    return 1


if __name__ == "__main__":
    sys.exit(main())
