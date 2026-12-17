#!/usr/bin/env python3
# pattern_moves — the test patterns as timed moves, and the motion they add up to
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""What `dm pattern` drives, kept free of ROS so it tests alone.

A pattern is a list of `Segment`s: a velocity held for a time. Nothing here
corrects the robot on the way, which is the point: the motion commanded, the
motion `/odom` reports and the motion a tape measures can then be compared.

`Motion` is how all three are described: path length, total turn, and where the
robot ended, in the frame it started in (x ahead, y left). Turns are positive
to the left, as in ROS.
"""

import math
from dataclasses import dataclass

MAX_LINEAR_MPS = 0.8
MAX_ANGULAR_RADPS = 1.0


@dataclass(frozen=True)
class Segment:
    linear_mps: float
    angular_radps: float
    duration_s: float


# Between moves, so the robot is still before it changes direction.
SETTLE = Segment(0.0, 0.0, 0.5)


@dataclass(frozen=True)
class PatternRequest:
    """`count` is turns for a spin, laps for a square or a circle."""

    size_m: float
    count: int
    is_clockwise: bool
    linear_mps: float
    angular_radps: float

    @property
    def turn_sign(self) -> int:
        return -1 if self.is_clockwise else 1


@dataclass(frozen=True)
class Motion:
    distance_m: float
    turned_rad: float
    end_x_m: float
    end_y_m: float


def line(request: PatternRequest) -> list[Segment]:
    return [Segment(request.linear_mps, 0.0, request.size_m / request.linear_mps)]


def spin(request: PatternRequest) -> list[Segment]:
    duration_s = request.count * 2 * math.pi / request.angular_radps
    return [Segment(0.0, request.turn_sign * request.angular_radps, duration_s)]


def square(request: PatternRequest) -> list[Segment]:
    corner = Segment(
        0.0,
        request.turn_sign * request.angular_radps,
        math.pi / 2 / request.angular_radps,
    )
    return [*line(request), SETTLE, corner, SETTLE] * 4 * request.count


def circle(request: PatternRequest) -> list[Segment]:
    """`size_m` is the diameter; the turn rate follows from it and the speed."""
    angular_radps = request.linear_mps / (request.size_m / 2)
    duration_s = request.count * math.pi * request.size_m / request.linear_mps
    return [Segment(request.linear_mps, request.turn_sign * angular_radps, duration_s)]


PATTERNS = {"line": line, "spin": spin, "square": square, "circle": circle}


def build_pattern(name: str, request: PatternRequest) -> list[Segment]:
    """The pattern's segments; ValueError if one is too fast for the robot."""
    segments = PATTERNS[name](request)
    for segment in segments:
        if segment.linear_mps > MAX_LINEAR_MPS:
            raise ValueError(
                f"{segment.linear_mps:.2f} m/s is over the {MAX_LINEAR_MPS} m/s limit"
            )
        if abs(segment.angular_radps) > MAX_ANGULAR_RADPS:
            raise ValueError(
                f"it would turn at {abs(segment.angular_radps):.2f} rad/s, over the "
                f"{MAX_ANGULAR_RADPS} rad/s limit"
            )
    return segments


def commanded_motion(segments: list[Segment]) -> Motion:
    """Where the segments lead if the robot does exactly as it is told."""
    distance_m = heading_rad = x_m = y_m = 0.0
    for segment in segments:
        length_m = segment.linear_mps * segment.duration_s
        turn_rad = segment.angular_radps * segment.duration_s
        # An arc's chord: its length, along the heading halfway through.
        half_rad = turn_rad / 2
        chord_m = length_m * (math.sin(half_rad) / half_rad if half_rad else 1.0)
        x_m += chord_m * math.cos(heading_rad + half_rad)
        y_m += chord_m * math.sin(heading_rad + half_rad)
        distance_m += length_m
        heading_rad += turn_rad
    return Motion(distance_m, heading_rad, x_m, y_m)


class OdomTrack:
    """Adds up `/odom` poses, given as x, y and yaw in the odom frame."""

    def __init__(self, x_m: float, y_m: float, yaw_rad: float):
        self.start = self.last = (x_m, y_m, yaw_rad)
        self.distance_m = 0.0
        self.turned_rad = 0.0

    def add(self, x_m: float, y_m: float, yaw_rad: float) -> None:
        last_x_m, last_y_m, last_yaw_rad = self.last
        self.distance_m += math.hypot(x_m - last_x_m, y_m - last_y_m)
        # The short way round, so a full turn adds up instead of wrapping to 0.
        self.turned_rad += math.remainder(yaw_rad - last_yaw_rad, 2 * math.pi)
        self.last = (x_m, y_m, yaw_rad)

    def motion(self) -> Motion:
        start_x_m, start_y_m, start_yaw_rad = self.start
        east_m, north_m = self.last[0] - start_x_m, self.last[1] - start_y_m
        cos_yaw, sin_yaw = math.cos(start_yaw_rad), math.sin(start_yaw_rad)
        return Motion(
            self.distance_m,
            self.turned_rad,
            east_m * cos_yaw + north_m * sin_yaw,
            north_m * cos_yaw - east_m * sin_yaw,
        )
