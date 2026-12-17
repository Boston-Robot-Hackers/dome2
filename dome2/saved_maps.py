#!/usr/bin/env python3
# saved_maps — lists the saved maps, and checks one before slam or Nav2 starts
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""What `dm maps`, `dm slam` and `dm nav2` ask about the saved maps.

dome_nav saves a map as several files with one name. `slam_toolbox` resumes
from two of them, `.posegraph` and `.data`; the list goes by the `.yaml`.

    python3 -m dome2.saved_maps list
    python3 -m dome2.saved_maps slam kitchen   # new, or continued?
    python3 -m dome2.saved_maps nav2 kitchen   # exits 1 if it is not saved
"""

import argparse
import sys
from pathlib import Path

from dome_common.files import dome_home

RESUME_SUFFIXES = (".posegraph", ".data")


def maps_dir() -> Path:
    return dome_home() / "slam_maps"


def map_names() -> list[str]:
    """Every saved map; `<map>.rooms.yaml` describes a map and is not one."""
    files = maps_dir().glob("*.yaml")
    return sorted(file.stem for file in files if not file.stem.endswith(".rooms"))


def is_continued(map_name: str) -> bool:
    """Whether slam resumes this map rather than starting a new one."""
    return (maps_dir() / f"{map_name}.posegraph").is_file()


def missing_files(map_name: str) -> list[str]:
    """What slam_toolbox needs to resume this map and does not find."""
    names = [f"{map_name}{suffix}" for suffix in RESUME_SUFFIXES]
    return [name for name in names if not (maps_dir() / name).is_file()]


def say_list(_map_name: str) -> int:
    print("\n".join(map_names()) or f"No saved maps in {maps_dir()}.")
    return 0


def say_slam(map_name: str) -> int:
    if is_continued(map_name):
        print(
            f"Continuing map {map_name}: the robot must start at the dock where it "
            "began."
        )
    else:
        print(f"New map {map_name}.")
    print("Save with dm save-map, in a second terminal, before Ctrl-C.")
    return 0


def say_nav2(map_name: str) -> int:
    missing = missing_files(map_name)
    if missing:
        print(
            f'No saved map "{map_name}" in {maps_dir()}: no {" or ".join(missing)}. '
            "dm maps lists the saved maps."
        )
        return 1
    print(
        f"Map {map_name} is read, never changed. Goals come from rviz2: dm rviz on "
        "the VM.\n"
        "BEFORE THE FIRST GOAL set or check the robot's pose in rviz2 (2D Pose "
        "Estimate).\n"
        "It starts at the map's (0, 0), rarely right; a wrong pose stays wrong, with "
        "no warning."
    )
    return 0


SAY = {"list": say_list, "slam": say_slam, "nav2": say_nav2}


def main() -> int:
    parser = argparse.ArgumentParser(description="About the saved maps.")
    parser.add_argument("about", choices=SAY)
    parser.add_argument("map_name", nargs="?", default="")
    chosen = parser.parse_args()
    if chosen.about != "list" and not chosen.map_name:
        parser.error(f"{chosen.about} needs a map name")
    return SAY[chosen.about](chosen.map_name)


if __name__ == "__main__":
    sys.exit(main())
