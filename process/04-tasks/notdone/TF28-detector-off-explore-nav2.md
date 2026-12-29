# TF28 Camera detector off in `dm explore` and `dm nav2`, for Feature F28

**Date Created:** 2026-12-29

Feature: `process/03-features/notdone/F28-detector-off-explore-nav2.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF28.0 | `detector` argument and the two targets | done (2026-12-29): dry runs and include lists; not launched |
| TF28.1 | Tests and docs | done (2026-12-29): tests without ROS nodes pass |
| TF28.2 | Run on the robot | not started; needs a `colcon build` of dome2 |

## TF28.0 — `detector` argument and the two targets

**Description**: Add `detector` to `navigate.launch.py`; pass
`--detector False` from the `explore` and `nav2` targets.

**Test**: `detector=False` gives the camera include with `detection: "false"`;
a dry run of each of the four targets carries `--detector False`.

## TF28.1 — Tests and docs

**Description**: Write the tests named above. README, launch conventions,
inventory, spec and `dm help` say the same.

**Test**: this step is the tests.

## TF28.2 — Run on the robot

**Description**: F28's demo. Check that `LOW` and `CLUTTER` still mark the
local costmap.

**Test**: manual; needs the robot.
