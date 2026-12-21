# TF26 `dm discover`, for Feature F26

**Filed by the user's go-ahead, 2026-12-20. Building waits on dome_vision F74.**

**Date Created:** 2026-12-20

Feature: `process/03-features/notdone/F26-dm-discover.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF26.0 | A `discovery` option in `explore.launch.py` | not started; waits on dome_vision F74 and dome_semantic TF39.4 |
| TF26.1 | The `discover` target and its help text | not started |
| TF26.2 | Run on the robot | not started |
| TF26.3 | Tests | not started |

## TF26.0 — A `discovery` option in `explore.launch.py`

**Description**: `--discovery True` starts the camera with
`detection: "false"` and includes dome_semantic's discovery unit. Without
it, nothing changes.

**Test**: the launch file's existing argument checks, with the new option.

## TF26.1 — The `discover` target

**Description**: In the Makefile, `discover` as `slam` plus
`--discovery True`, with `##` help lines.

**Test**: `dm help` lists it; a dry run prints the launch command.

## TF26.2 — Run on the robot

**Description**: `dm discover MAP=<name>`, drive, and check: slam active,
markers in RViz, no `/oak/detections`, no `target_*` frames.

**Test**: manual; needs the robot.

## TF26.3 — Tests

**Description**: Write the tests named above. The suite passes.
