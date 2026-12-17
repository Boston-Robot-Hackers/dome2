#!/usr/bin/env python3
# image_lag — how late the camera's stamps are, measured from a bag
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""While the robot turns, each image pair shows how fast the view pans. This finds the
delay at which that best matches `/odom`'s turning (dome_vision I10).

    python3 tools/image_lag.py ~/.dome/bags/<bag>

The bag needs `/odom`, `/oak/image/compressed` and some turning. It only reads.
"""

import itertools
import sys

import cv2
import numpy as np
import rosbag2_py
from nav_msgs.msg import Odometry
from rclpy.serialization import deserialize_message
from sensor_msgs.msg import CompressedImage

IMAGE_TOPIC = "/oak/image/compressed"
FOCAL_PX = 250.0  # at half size; only scales the rate, so the best delay is unaffected
PAIR_GAP_S = (0.05, 0.2)
MIN_MATCH = 0.15
TURNING_RADPS = 0.1
MIN_TURNING_PAIRS = 100
DELAYS_S = np.arange(-0.1, 0.5, 0.01)


def stamp_s(header) -> float:
    return header.stamp.sec + header.stamp.nanosec * 1e-9


def read_bag(path: str) -> tuple[np.ndarray, list]:
    """(time, yaw rate) rows from /odom, and (time, grey half-size image) pairs."""
    reader = rosbag2_py.SequentialReader()
    reader.open(
        rosbag2_py.StorageOptions(uri=path, storage_id=""),
        rosbag2_py.ConverterOptions("", ""),
    )
    reader.set_filter(rosbag2_py.StorageFilter(topics=[IMAGE_TOPIC, "/odom"]))
    turns, images = [], []
    while reader.has_next():
        topic, raw, _ = reader.read_next()
        if topic == "/odom":
            odom = deserialize_message(raw, Odometry)
            turns.append((stamp_s(odom.header), odom.twist.twist.angular.z))
        elif topic == IMAGE_TOPIC:  # the filter lets action topics through
            image = deserialize_message(raw, CompressedImage)
            grey = cv2.imdecode(
                np.frombuffer(image.data, np.uint8), cv2.IMREAD_REDUCED_GRAYSCALE_2
            )
            images.append((stamp_s(image.header), grey.astype(np.float32)))
    return np.array(turns), images


def pan_rates(images: list) -> np.ndarray:
    """(start, end, pan rate) for each image pair that matches well enough."""
    window = cv2.createHanningWindow(images[0][1].shape[::-1], cv2.CV_32F)
    rows = []
    for (start_s, before), (end_s, after) in itertools.pairwise(images):
        gap_s = end_s - start_s
        if not PAIR_GAP_S[0] < gap_s < PAIR_GAP_S[1]:
            continue
        (shift_px, _), match = cv2.phaseCorrelate(before, after, window)
        if match >= MIN_MATCH:
            rows.append((start_s, end_s, np.arctan(shift_px / FOCAL_PX) / gap_s))
    return np.array(rows)


def best_delay(turns: np.ndarray, pans: np.ndarray) -> tuple[float, float]:
    """(correlation, delay in seconds) where image panning best matches /odom."""
    times_s, rates = turns[:, 0], turns[:, 1]
    steps = np.diff(times_s) * (rates[1:] + rates[:-1]) / 2
    yaw_rad = np.concatenate([[0.0], np.cumsum(steps)])
    start_s, end_s, pan = pans.T
    results = []
    for delay_s in DELAYS_S:
        turned = np.interp(end_s - delay_s, times_s, yaw_rad) - np.interp(
            start_s - delay_s, times_s, yaw_rad
        )
        rate = turned / (end_s - start_s)
        is_turning = np.abs(rate) > TURNING_RADPS
        results.append((np.corrcoef(rate[is_turning], pan[is_turning])[0, 1], delay_s))
    return max(results)


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    turns, images = read_bag(sys.argv[1])
    pans = pan_rates(images)
    rates = np.interp(pans[:, 0], turns[:, 0], turns[:, 1])
    turning_pairs = int((np.abs(rates) > TURNING_RADPS).sum())
    if turning_pairs < MIN_TURNING_PAIRS:
        print(f"Too little turning to tell: {turning_pairs} image pairs.")
        return 1
    match, delay_s = best_delay(turns, pans)
    print(f"Image stamps are {delay_s * 1000:.0f} ms late (correlation {match:.3f}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
