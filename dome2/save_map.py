#!/usr/bin/env python3
# save_map — asks slam_manager to save the map, and reports how the save ended
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-14
# Updated: 2026-12-14
# Open Source Under MIT license
"""The check `dm save-map` runs: save the map slam is making, and say so.

slam_manager's `/dome_nav/save_map` answers "save started" at once. How the
save ended comes later, as a `map_saved` or `map_save_failed` row on
`/dome_nav/events`. This listens to that topic before it asks, so the result
cannot be missed, and waits up to `TIMEOUT_S` for it.

What `map_saved` vouches for is the pose graph (`.posegraph`, `.data`), which
`dm slam` and `dm nav2` resume from. The `.pgm` and `.yaml` are written just
after and are not reported (dome_nav I16); this says so.

Exits 0 when the save is reported done, 1 when it is not, 2 when nothing was
reported in time.
"""

import json
import os
import sys
import time

import rclpy
from std_msgs.msg import String
from std_srvs.srv import Trigger

SERVICE = "/dome_nav/save_map"
EVENTS_TOPIC = "/dome_nav/events"
SERVICE_WAIT_S = 10.0
TIMEOUT_S = 60.0


def outcome(payload: str) -> dict | None:
    """The event row if `payload` says a save ended, else None."""
    try:
        row = json.loads(payload)
    except json.JSONDecodeError:
        return None
    if isinstance(row, dict) and row.get("event") in ("map_saved", "map_save_failed"):
        return row
    return None


def describe(row: dict) -> tuple[int, str]:
    """The exit status and the line to print for a save's ending."""
    name = row.get("map_name", "the map")
    if row["event"] == "map_saved":
        return 0, (
            f"Saved the pose graph of {name} (what dm slam and dm nav2 resume "
            "from). The .pgm and .yaml are written just after and not "
            "reported here."
        )
    return 1, f"Save of {name} FAILED: {row.get('reason', 'no reason given')}."


def ask_for_save(
    timeout_s: float = TIMEOUT_S, service_wait_s: float = SERVICE_WAIT_S
) -> tuple[int, str]:
    """Ask slam_manager to save; return the exit status and what to print."""
    rclpy.init()
    try:
        node = rclpy.create_node("save_map")
        ended = []

        def on_event(msg: String):
            row = outcome(msg.data)
            if row is not None:
                ended.append(row)

        node.create_subscription(String, EVENTS_TOPIC, on_event, 10)
        client = node.create_client(Trigger, SERVICE)
        if not client.wait_for_service(timeout_sec=service_wait_s):
            domain = os.environ.get("ROS_DOMAIN_ID", "0")
            return 1, (
                f"No answer from {SERVICE} on domain {domain}. "
                "Is dm slam or dm explore running?"
            )
        future = client.call_async(Trigger.Request())
        rclpy.spin_until_future_complete(node, future, timeout_sec=service_wait_s)
        reply = future.result()
        if reply is None or not reply.success:
            why = reply.message if reply else "no reply"
            return 1, f"The save was not started: {why}."
        deadline = time.monotonic() + timeout_s
        while not ended and time.monotonic() < deadline:
            rclpy.spin_once(node, timeout_sec=0.5)
        if not ended:
            return 2, (
                f"Save started, but no result in {timeout_s:.0f} s. "
                "Check the robot's log for map_saved or map_save_failed."
            )
        return describe(ended[0])
    finally:
        rclpy.shutdown()


def main() -> int:
    status, line = ask_for_save()
    print(line)
    return status


if __name__ == "__main__":
    sys.exit(main())
