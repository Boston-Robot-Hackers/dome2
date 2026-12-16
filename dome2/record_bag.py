#!/usr/bin/env python3
# record_bag — records the running map's topics to a bag named after the map
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-16
# Updated: 2026-12-16
# Open Source Under MIT license
"""What `dm bag` runs: record the run in progress, until Ctrl-C.

The map's name comes from slam_manager's `map_persist_path` parameter, so it
works under any launch that runs slam_manager (`dm explore`, `dm slam`,
`dm semantic`) and not under `dm nav2`, which does not. With no slam_manager,
nothing is recorded and it exits 1.

The bag is `<DOME_HOME>/bags/<map>-<YYYYMMDD-HHMM>`. This process then becomes
`ros2 bag record`, so Ctrl-C reaches the recorder itself and it can finish the
bag and write its `metadata.yaml`.
"""

import argparse
import os
import shutil
import sys
from datetime import datetime
from pathlib import Path

import rclpy
from rcl_interfaces.srv import GetParameters

SERVICE = "/slam_manager/get_parameters"
MAP_PATH_PARAMETER = "map_persist_path"
TIMEOUT_S = 10.0

TOPICS = (
    "/map",
    "/scan",
    "/odom",
    "/odom/unfiltered",
    "/imu/data",
    "/tf",
    "/tf_static",
    "/plan",
    "/local_costmap/costmap",
    "/global_costmap/costmap",
    "/cmd_vel_nav",
    "/cmd_vel_nav2",
    "/cmd_vel",
    "/collision_monitor_state",
    "/behavior_tree_log",
    "/explore/status",
    "/explore/markers",
    "/dome_nav/events",
    "/rosout",
)
CAMERA_TOPICS = (
    "/oak/image/compressed",
    "/oak/depth_small",
    "/oak/depth_small/camera_info",
    "/dome_nav/depth_marks",
    "/local_costmap/voxel_grid",
)
ACTIONS = ("/navigate_to_pose",)


def running_map_name(timeout_s: float = TIMEOUT_S) -> str | None:
    """The name of the map slam_manager is making; None if it does not answer."""
    rclpy.init()
    try:
        node = rclpy.create_node("record_bag")
        client = node.create_client(GetParameters, SERVICE)
        if not client.wait_for_service(timeout_sec=timeout_s):
            return None
        request = GetParameters.Request(names=[MAP_PATH_PARAMETER])
        future = client.call_async(request)
        rclpy.spin_until_future_complete(node, future, timeout_sec=timeout_s)
        reply = future.result()
        return Path(reply.values[0].string_value).name if reply else None
    finally:
        rclpy.shutdown()


def bags_dir() -> Path:
    """Where bags go: beside dome_nav's maps, under DOME_HOME or ~/.dome."""
    return Path(os.environ.get("DOME_HOME") or Path.home() / ".dome") / "bags"


def bag_path(map_name: str, started: datetime) -> Path:
    return bags_dir() / f"{map_name}-{started:%Y%m%d-%H%M}"


def record_command(bag: Path, has_camera: bool) -> list[str]:
    """The recorder's command line.

    `ros2 bag record` drops an action's topics when they are named as topics,
    so actions have their own option.
    """
    topics = TOPICS + CAMERA_TOPICS if has_camera else TOPICS
    command = ["ros2", "bag", "record", "-s", "mcap", "-o", str(bag)]
    return [*command, "--topics", *topics, "--actions", *ACTIONS]


def main() -> int:
    parser = argparse.ArgumentParser(description="Record the running map to a bag.")
    parser.add_argument("--no-camera", action="store_true", help="smaller bag")
    has_camera = not parser.parse_args().no_camera

    map_name = running_map_name()
    if map_name is None:
        print(
            "No map is running: slam_manager does not answer. Start dm explore "
            "or dm slam\nfirst. (dm nav2 is not covered.)"
        )
        return 1

    bag = bag_path(map_name, datetime.now())
    bag.parent.mkdir(parents=True, exist_ok=True)
    free_gb = shutil.disk_usage(bag.parent).free / 1e9
    size_note = "With the camera, about 60 MB a minute; " if has_camera else ""
    print(f"Recording map {map_name} to {bag}")
    # Flushed, or the text is lost when the recorder replaces this process.
    print(f"Ctrl-C stops it. {size_note}{free_gb:.0f} GB free.", flush=True)
    command = record_command(bag, has_camera)
    os.execvp(command[0], command)


if __name__ == "__main__":
    sys.exit(main())
