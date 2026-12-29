# TF26 `dm discover`, for Feature F26

**Filed by the user's go-ahead, 2026-12-20. Building waits on dome_vision F74.**

**Date Created:** 2026-12-20

Feature: `process/03-features/notdone/F26-dm-discover.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF26.0 | A `discovery` option in `explore.launch.py` | done (2026-12-28): include list checked; not launched |
| TF26.1 | The `discover` target and its help text | done (2026-12-28): `dm help` and dry run checked |
| TF26.2 | Run on the robot | done (2026-12-29): `dm discover MAP=disc4`, 12 min; run kept in `~/.dome/discovery_runs/disc4/2026-12-29-133929/` (the dated folder of TF26.6), 10 objects promoted and named, map saved. No bag is recorded by this command |
| TF26.3 | Tests | done (2026-12-28): full suite 460 passed, 7 skipped |
| TF26.4 | Naming and the run folder | done (2026-12-28): tests without ROS nodes pass; not launched |
| TF26.5 | `dm slam` with detection off | done (2026-12-28): tests without ROS nodes pass; not launched |
| TF26.6 | A dated folder for each run | done (2026-12-29): tests without ROS nodes pass; not launched |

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

## TF26.4 — Naming and the run folder

**Description** (user, 2026-12-28): "it should run the model server, and
default to the local ip address and do the naming".

- `explore.launch.py` with `discovery` starts the Roboflow model server on
  `127.0.0.1:8765` and passes that URL to the discovery unit. **Object crops go
  to Roboflow.**
- Without `ROBOFLOW_API_KEY` it starts nothing and says why.
- `NAMES=0` (`--naming False`): no server, no URL, no key needed.
- The run is kept in `~/.dome/discovery_runs/<MAP>` (lead's call, the user to
  confirm). A folder that already holds a run is refused, since discovery would
  overwrite its crops and object list. **Replaced by TF26.6.**

**Test**: what the launch file starts and includes, its two refusals, and the
Makefile's `NAMES`.

## TF26.5 — `dm slam` with detection off

**Description** (user, 2026-12-28): `dm slam` starts the camera with its
detector off, through `explore.launch.py --detector False`. Depth and colour
images are still published, so the low marks work as before.

**Test**: the include list with `detector` False, and the line `dm slam` runs.

## TF26.6 — A dated folder for each run

**Why:** the user's decision D6 (2026-12-29). With one folder a map, a
second `dm discover` on the same map was refused; `room2` and `hard01` were
already refused, since their folders held the F39 runs.

**Description**:

- `explore.launch.py` gives the discovery unit
  `~/.dome/discovery_runs/<MAP>/<date-time>`, the moment the launch started,
  local time, to the second (`2026-12-29-101530`).
- The refusal of a folder that holds a run is removed: no run can write
  over another.
- The two runs already in `~/.dome/discovery_runs/` are moved once, each
  into a dated folder under its map, named from its files' times.
- Not built: a pointer to the newest run of a map. Nothing reads a run
  folder but the scorer, which is given the folder.

**Test**: the run folder is a dated folder under the map's; a run starts
when the map already holds an earlier run. (`test_activity_launch.py`,
changed with the behaviour.)

