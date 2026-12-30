#!/usr/bin/env python3
# drive_pattern — drives a test pattern and compares it with /odom
# Author: Pito Salas and Claude Code
# Version: 2
# Created: 2026-12-17
# Updated: 2026-12-30
# Open Source Under MIT license
"""What `dm pattern` runs on the robot, with base up. **The robot moves.**

It publishes on `/cmd_vel_control`, one of `twist_mux`'s inputs, so the master
stop, the pad and the page's arrows all outrank it. `pattern_moves` decides the
moves; this plays them and prints the motion commanded beside `/odom`'s.

**It always ends by sending zeros.** They tell the base to stop without
waiting for its firmware's timeout, which leaves the robot moving for about
half a second after the last command (measured 2026-12-30;
`process/02-doc/notes.md`, *The velocity gate*). So Ctrl-C, a kill and a lost terminal all count as a normal
stop here, and rclpy's own signal handling, which would close the publisher
first, is off. After `kill -9` no zeros go out and the firmware's stop is all
there is.

**It refuses to start** while the master stop is on, while Nav2 is up (this
outranks Nav2 in `twist_mux`), or without base.

**It ends early** when the master stop comes on, so Release does not resume it,
and when `/odom` falls silent, which would spoil the comparison (I02).

Exits 0 when the pattern was driven to its end, 1 otherwise, 2 for bad options.
"""

import argparse
import math
import signal
import sys
import time
from enum import Enum

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from std_msgs.msg import Bool

from dome2.pattern_moves import (
    PATTERNS,
    Motion,
    OdomTrack,
    PatternRequest,
    Segment,
    build_pattern,
    commanded_motion,
)

VELOCITY_TOPIC = "/cmd_vel_control"
NAV2_VELOCITY_TOPIC = "/cmd_vel_nav2"
PERIOD_S = 0.05
# The map page repeats a stop once a second; this must be longer to hear it.
LISTEN_S = 2.0
ODOM_SILENCE_S = 1.0
COAST_S = 1.0
ZERO_COUNT = 5
ZERO_PERIOD_S = 0.1
END_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


class Refusal(Enum):
    STOP_IS_ON = "The master stop is on. Press Release on the map page first."
    NAV2_IS_UP = "Nav2 is running, and a pattern would override it. Stop it first."
    NO_BASE = "Base is not answering. Check it with dm base-log."


class Ending(Enum):
    DONE = "Done."
    STOPPED = "Ended by the master stop. Release will not resume it."
    ODOM_LOST = "Ended: /odom fell silent, so the comparison is worthless."


class PatternDriver(Node):
    def __init__(self):
        super().__init__("drive_pattern")
        self.is_stopped = False
        self.track: OdomTrack | None = None
        self.odom_heard_s = -math.inf
        self.velocity_pub = self.create_publisher(Twist, VELOCITY_TOPIC, 1)
        self.create_subscription(Bool, "/stop", self.on_stop, 10)
        self.create_subscription(Odometry, "/odom", self.on_odom, 10)

    def on_stop(self, message: Bool) -> None:
        self.is_stopped = message.data

    def on_odom(self, message: Odometry) -> None:
        self.odom_heard_s = time.monotonic()
        place = message.pose.pose.position
        turn = message.pose.pose.orientation
        yaw_rad = 2 * math.atan2(turn.z, turn.w)
        if self.track is None:
            self.track = OdomTrack(place.x, place.y, yaw_rad)
        else:
            self.track.add(place.x, place.y, yaw_rad)

    def listen(self, duration_s: float) -> None:
        """Take messages for `duration_s`."""
        until_s = time.monotonic() + duration_s
        while (left_s := until_s - time.monotonic()) > 0:
            rclpy.spin_once(self, timeout_sec=left_s)

    def refusal(self) -> Refusal | None:
        """Why it must not drive now, or None. Call after `listen`."""
        if self.is_stopped:
            return Refusal.STOP_IS_ON
        if self.count_publishers(NAV2_VELOCITY_TOPIC):
            return Refusal.NAV2_IS_UP
        if self.track is None or not self.velocity_pub.get_subscription_count():
            return Refusal.NO_BASE
        return None

    def send(self, segment: Segment) -> None:
        twist = Twist()
        twist.linear.x = segment.linear_mps
        twist.angular.z = segment.angular_radps
        self.velocity_pub.publish(twist)

    def play(self, segments: list[Segment]) -> Ending:
        for segment in segments:
            until_s = time.monotonic() + segment.duration_s
            while (left_s := until_s - time.monotonic()) > 0:
                if self.is_stopped:
                    return Ending.STOPPED
                if time.monotonic() - self.odom_heard_s > ODOM_SILENCE_S:
                    return Ending.ODOM_LOST
                self.send(segment)
                self.listen(min(PERIOD_S, left_s))
        return Ending.DONE

    def halt(self) -> None:
        for _ in range(ZERO_COUNT):
            self.velocity_pub.publish(Twist())
            time.sleep(ZERO_PERIOD_S)


def describe(source: str, motion: Motion) -> str:
    return (
        f"{source:<10} {motion.distance_m:7.2f} m driven "
        f"{math.degrees(motion.turned_rad):8.1f} deg turned, ended "
        f"{motion.end_x_m:6.2f} m ahead, {motion.end_y_m:6.2f} m left"
    )


def drive(segments: list[Segment]) -> int:
    """Play the segments on a running robot; return the exit status."""
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    for end_signal in END_SIGNALS:
        signal.signal(end_signal, signal.default_int_handler)
    driver = PatternDriver()
    try:
        driver.listen(LISTEN_S)
        refusal = driver.refusal()
        if refusal is not None:
            print(refusal.value)
            return 1
        driver.track = OdomTrack(*driver.track.last)  # count from here
        try:
            ending = driver.play(segments)
        finally:
            # A second Ctrl-C must not cut the zeros short.
            for end_signal in END_SIGNALS:
                signal.signal(end_signal, signal.SIG_IGN)
            driver.halt()
        driver.listen(COAST_S)
        print(ending.value)
        if ending is Ending.DONE:
            print(describe("Commanded", commanded_motion(segments)))
        print(describe("/odom", driver.track.motion()))
        return 0 if ending is Ending.DONE else 1
    except KeyboardInterrupt:
        print("Stopped.")
        return 1
    finally:
        driver.destroy_node()
        rclpy.try_shutdown()


def positive(text: str) -> float:
    number = float(text)
    if not 0 < number < math.inf:
        raise argparse.ArgumentTypeError(f"must be more than 0, not {text}")
    return number


def whole(text: str) -> int:
    if not text.isdecimal() or int(text) == 0:
        raise argparse.ArgumentTypeError(f"must be 1, 2, 3 ..., not {text}")
    return int(text)


def segments_from(arguments: list[str]) -> list[Segment]:
    """Read the options; argparse prints what is wrong and exits with 2."""
    parser = argparse.ArgumentParser(prog="dm pattern", description=__doc__)
    commands = parser.add_subparsers(dest="name", required=True)
    for name in PATTERNS:
        command = commands.add_parser(name)
        command.set_defaults(size=0.0, count=1, dir="ccw")
        if name != "spin":
            command.add_argument("--size", type=positive, required=True, help="metres")
        if name != "line":
            count = "--turns" if name == "spin" else "--laps"
            command.add_argument(count, dest="count", type=whole)
            command.add_argument("--dir", choices=("cw", "ccw"))
        command.add_argument("--linear", type=positive, default=0.2, help="m/s")
        command.add_argument("--angular", type=positive, default=0.7, help="rad/s")
    chosen = parser.parse_args(arguments)
    request = PatternRequest(
        size_m=chosen.size,
        count=chosen.count,
        is_clockwise=chosen.dir == "cw",
        linear_mps=chosen.linear,
        angular_radps=chosen.angular,
    )
    try:
        return build_pattern(chosen.name, request)
    except ValueError as error:
        parser.error(str(error))


def main() -> int:
    segments = segments_from(sys.argv[1:])
    duration_s = sum(segment.duration_s for segment in segments)
    print(f"THE ROBOT MOVES, for about {duration_s:.0f} s. Ctrl-C stops it.")
    return drive(segments)


if __name__ == "__main__":
    sys.exit(main())
