#!/usr/bin/env python3
# vm_sim.launch.py — the DOME robot simulated in Gazebo on the remote computer
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-10
# Updated: 2026-12-11
# Open Source Under MIT license
#
# Usage (on the VM): `make sim WORLD=house MAP=house1`, which sets the domain.
# By hand, in a terminal with ROS_DOMAIN_ID=42:
#   bl dome2 vm_sim.launch.py --map_name sim1                  # every stage, station
#   bl dome2 vm_sim.launch.py --slam False --nav2 False --explorer False  # robot only
#   bl dome2 vm_sim.launch.py --map_name sim1 --station False  # station run separately
"""Start Gazebo with the robot in it, and dome_nav's units on top.

Gazebo, the robot's spawn, the bridge, robot_state_publisher, the laser
transform and the command watchdog stand in for the robot's drivers, so they
are started here directly, as drivers.launch.py starts twist_mux (F06,
decision b). twist_mux is too: the sim has the robot's single velocity
gate, and Nav2's collision monitor feeds it on cmd_vel_nav2 (decision c).
slam, Nav2 and the explorer are dome_nav's robot units with `sim=True`.

The sim must never reach the robot. The robot runs on ROS domain 0, so this
file refuses to start unless ROS_DOMAIN_ID is set to something else.
"""

import os

from better_launch import BetterLaunch, gazebo, launch_this
from better_launch.gazebo import GazeboBridge
from dome_nav.utils import world_spawn_xy, write_config

from dome2.launch_refusal import refuse

ROBOT_DOMAIN_ID = "0"
SIM_URDF = "dome3_sim.urdf"
# gz merges fixed-jointed links into their topmost fixed ancestor and names
# the sensor frame after it, so the lidar's frame is this, not `laser`
# (checked with `gz topic -e -t /scan` in dome_nav's F13).
LASER_GZ_FRAME = "dome2/base_footprint/lidar"


def is_isolated() -> bool:
    """True if this terminal's ROS domain is not the robot's."""
    return os.environ.get("ROS_DOMAIN_ID", ROBOT_DOMAIN_ID) not in (
        "",
        ROBOT_DOMAIN_ID,
    )


def start_gazebo(world_name: str, urdf_path: str, gui: bool) -> None:
    """Gazebo with the world, the robot spawned in it, and the topic bridge.

    Headless unless `gui`: on the VM the GUI renders in software and took
    over 4 of 8 cores, starving Nav2 until its heartbeat failed (2026-12-10).
    """
    spawn_x, spawn_y = world_spawn_xy(world_name)
    gz_args = ["-r"] if gui else ["-r", "-s"]
    gazebo.gazebo_launch("dome_nav", f"{world_name}.world", gz_args=gz_args)
    gazebo.spawn_model(
        "dome2",
        urdf_path,
        spawn_args=gazebo.get_gazebo_axes_args(x=spawn_x, y=spawn_y, z=0.05),
    )
    gazebo.spawn_topic_bridge(
        GazeboBridge.clock_bridge(),
        GazeboBridge("/scan", "sensor_msgs/msg/LaserScan", "gz2ros"),
        # better_launch maps Odometry to gz.msgs.OdometryWithCovariance, but
        # DiffDrive publishes gz.msgs.Odometry.
        GazeboBridge(
            "/odom", "nav_msgs/msg/Odometry", "gz2ros", gazebo_type="gz.msgs.Odometry"
        ),
        GazeboBridge("/tf", "tf2_msgs/msg/TFMessage", "gz2ros"),
        GazeboBridge("/cmd_vel_base", "geometry_msgs/msg/Twist", "ros2gz"),
        GazeboBridge(
            "/model/dome2/joint_state", "sensor_msgs/msg/JointState", "gz2ros"
        ),
    )


def start_robot_model(bl: BetterLaunch, urdf_path: str) -> None:
    """robot_state_publisher and the laser frame Gazebo's scans are stamped with."""
    with open(urdf_path) as urdf_file:
        robot_description = urdf_file.read()
    # A params file, not params=: the URDF as one command-line argument hangs
    # the process spawn.
    rsp_params_path = write_config(
        {
            "/**": {
                "ros__parameters": {
                    "robot_description": robot_description,
                    "use_sim_time": True,
                }
            }
        }
    )
    # The explicit name= matters: an anonymous node makes better_launch scan
    # every process for a unique name, which can stall on the VM.
    bl.node(
        "robot_state_publisher",
        "robot_state_publisher",
        name="robot_state_publisher",
        param_files=[rsp_params_path],
        remaps={"/joint_states": "/model/dome2/joint_state"},
    )
    bl.node(
        "tf2_ros",
        "static_transform_publisher",
        name="gz_laser_frame",
        params={"use_sim_time": True},
        cmd_args=["0", "0", "0", "0", "0", "0", "laser", LASER_GZ_FRAME],
    )


@launch_this(ui=True)
def vm_sim_launch(
    world_name: str = "multi_room",
    map_name: str = "",
    slam: bool = True,
    nav2: bool = True,
    explorer: bool = True,
    explore_params: str = "",
    gui: bool = False,
    station: bool = True,
):
    """Start the simulated robot, slam, Nav2, the explorer and station.

    Parameters
    ----------
    world_name : str
        A world in dome_nav's worlds/: multi_room, simple_room, narrow_door,
        house.
    map_name : str
        The map slam saves and the explorer records. Required with slam or
        the explorer.
    slam : bool
        dome_nav's slam unit, with the sim's params.
    nav2 : bool
        dome_nav's Nav2 unit, with the sim's params. Needs slam's map.
    explorer : bool
        dome_nav's explorer, idle until a goal on /explore_area
        (`make sim-explore`, or the page).
    explore_params : str
        A params file in dome_nav's config/ to tune the explorer with, in
        place of explorer_sim.yaml.
    gui : bool
        Show Gazebo's window. It costs several cores on the VM, enough to
        stall Nav2; the map page shows the sim without it.
    station : bool
        dome2's station.launch.py on sim time: the page (whose arrows drive
        the sim robot), voice and the LLM, and the pad. Off to run station
        in its own terminal.
    """
    bl = BetterLaunch()
    if not is_isolated():
        refuse(
            bl,
            "vm_sim.launch.py needs its own ROS domain, or the sim drives the "
            "robot. Run `export ROS_DOMAIN_ID=42` first.",
        )
        return
    if (slam or explorer) and not map_name:
        refuse(bl, "vm_sim.launch.py needs --map_name <name> for slam or the explorer.")
        return
    urdf_path = bl.find("dome2", SIM_URDF)
    start_gazebo(world_name, urdf_path, gui)
    start_robot_model(bl, urdf_path)
    # The sim's own gate and watchdog: drivers.launch.py is robot-only.
    bl.node(
        "twist_mux",
        "twist_mux",
        "twist_mux",
        param_files=bl.find("dome2", "twist_mux.yaml"),
        params={"use_sim_time": True},
        remaps={"cmd_vel_out": "/cmd_vel"},
    )
    bl.node(
        "dome2",
        "sim_cmd_watchdog",
        name="sim_cmd_watchdog",
        params={"use_sim_time": True},
    )
    if slam:
        bl.include("dome_nav", "robot.launch.py", unit="slam", sim=True, sim_time=True)
    if nav2:
        bl.include("dome_nav", "robot.launch.py", unit="nav2", sim=True, sim_time=True)
    if explorer:
        bl.include(
            "dome_nav", "robot.launch.py", unit="explorer", sim=True, sim_time=True
        )
    if station:
        # Not this file's arguments: its explorer=True would start a second
        # explorer from station.
        bl.include(
            "dome2", "station.launch.py", pass_launch_func_args=False, sim_time=True
        )
