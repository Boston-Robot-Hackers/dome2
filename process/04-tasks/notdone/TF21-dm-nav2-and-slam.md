# TF21 `dm nav2` and `dm slam`, for Feature F21

**PROPOSED, 2026-12-14; revised the same day: slam_toolbox localization, not amcl. Approved by the user on 2026-12-14: TF21.1, TF21.2, TF21.3, with `LOW` on by default.**

**Date Created:** 2026-12-14

Feature: `process/03-features/notdone/F21-dm-nav2-and-slam.md`.

Order gives something usable soonest: `dm slam` first (no dome_nav change),
then the saving, then `dm nav2`. TF36.3 is no longer a prerequisite.

## Status

| Step | Title | Status |
|---|---|---|
| TF21.0 | Settle the help screen and the decisions | not done |
| TF21.1 | dome_nav: a `slam_localize` unit and the person-goal setting (in dome_nav, not here) | not done |
| TF21.2 | `dm slam` and `--camera` | not done |
| TF21.3 | `dm save-map` | not done |
| TF21.4 | `navigate.launch.py` and `dm nav2` | not done; waits on TF21.1 |
| TF21.5 | `dm rviz` and its config (VM) | not done |
| TF21.6 | Demo on the robot and the VM | not done |
| TF21.7 | Measure the camera's load with Nav2 | not done |
| TF21.8 | Test-writing pass, spec, README, F20's "Not yet" line | not done |

## TF21.0 — Settle the help screen and the decisions

**Description**: Change the draft screen below with the user, and take the
decisions in the report. Write the answers into F21. **No code before this.**

Draft, in the style of `dm help`:

```
On the robot (base must be up: dm base-log)
  nav2          Drive to goals set in rviz2, on a saved map; camera on
                    dm nav2 MAP=kitchen [LOW=1] [CLUTTER=1]
  slam          Map by hand: slam, Nav2, camera on, no explorer
                    dm slam MAP=kitchen [LOW=1] [CLUTTER=1]
  save-map      Save the map slam is making now (also: dm explore)

On the VM
  rviz          rviz2 set up for nav2 and slam: set the pose, send goals

Options on nav2, slam and explore (the lidar misses what is below it)
  LOW=1 ... CLUTTER=1 ...   as for explore

Options on explore, semantic, nav2 and slam
  VOICE=1 ...
```

**Test**: none; a screen made by hand. TF21.8 pins the settled list.

## TF21.1 — dome_nav: a `slam_localize` unit and the person-goal setting

**Not done here: another session is working in dome_nav.** Its session
writes it into dome_nav's own task file (a new step, not TF36.3). What is
needed:

- **A `slam_localize` unit.** Starts upstream
  `slam_toolbox/localization_launch.py` as a `ros2 launch` process with
  `NO_SHARED_MEMORY` (I31, I36), like `start_slam`. Its params are
  `mapper_params_online_async.yaml` merged with `mode: localization`,
  `map_file_name: <DOME_HOME>/slam_maps/<map_name>` and
  `map_start_at_dock: true`, written by `utils.write_config`. **No
  `slam_manager`**: it would save over the posegraph. It raises when the
  `.posegraph` is missing.
- **Initial pose.** The unit starts at the dock; any other place is set in
  rviz through `/initialpose`. Whether the node honours it is unverified
  (TF21.4).
- **A goal setting for a person.** `start_nav2` gets a `goals` choice:
  `explorer` (today's file) or `person`. `person` merges a small override
  onto `nav2_params_explore_real.yaml`: `xy_goal_tolerance 0.25`,
  `yaw_goal_tolerance 0.25`, with reasons. Written with `write_config` from a
  merged dict, **no copy of the file**; that needs a small deep-merge helper,
  as `write_config` only writes. Used when the explorer is off.
- Tests: a fake `bl`; the merged slam file has the three values and every
  other value of the online file; the map path follows `--map_name`; the
  merged Nav2 file has 0.25 and 0.25 and every other value of the explore
  file.

**TF36.3 stays as it is, for amcl later.** It is needed only for dome_mission
I02 (`/amcl_pose`), or if TF21.4's test fails.

**Test (here)**: none.

## TF21.2 — `dm slam` and `--camera`

**Description**:

- `explore.launch.py` gains `--camera` (bool, default False, documented),
  which starts dome_vision_ros once, with `low_obstacles` or `floor_clutter`
  or alone.
- The Makefile gains `slam`: `explore.launch.py --map_name $(MAP) --explorer
  False --camera True` plus the LOW, CLUTTER and VOICE arguments. A robot
  target, `OPTIONS_slam := MAP LOW CLUTTER VOICE ARGS`, `need_option MAP`.
- It prints `Continuing map X` when `X.posegraph` exists, else `New map X`.
- With `goals person`, once TF21.1 is built; before that `dm slam` uses the
  explore tolerances, and the help says so.

**Test**: `make -n slam MAP=x` prints the line; missing `MAP`, unknown option
and wrong computer stop; `--help` of `explore.launch.py` parses and documents
`camera`; the conventions test passes. All without the robot.

## TF21.3 — `dm save-map`

**Description**: A robot target that calls `/dome_nav/save_map` (a Trigger),
as `clear-costmap` calls its service: wait 10 s, then say "No answer. Is slam
running?". It prints `Save started`. Works under `dm explore` too.

**Test**: `make -n`; the "no answer" branch with nothing running; the
service name against dome_nav's `SAVE_MAP_SERVICE`. A real save on the robot.

## TF21.4 — `navigate.launch.py` and `dm nav2`

**Description**: A dome2 activity file: `slam_localize`, `nav2` (goals
`person`), the camera, and optionally `depth_cloud`, `floor_clutter`,
`announcer`, `voice`, `foxglove`. No slam, no explorer. The target checks the
map before launching: `<map>.posegraph` and `<map>.data` both exist, else one
line and `dm maps`. It prints that away from the dock the pose must be set in
rviz.

**Test**: file parses, arguments documented, no slam or explorer included
(fake `bl`); `make -n nav2 MAP=x`; the map check with a temporary `DOME_HOME`:
missing, missing `.data`. Robot: **the deciding test**: robot away from the
dock on a saved map, pose set in rviz, the scan lies on the walls and a goal is
driven. If not, amcl and TF36.3 come in instead.

## TF21.5 — `dm rviz` and its config (VM)

**Description**: A VM target running `rviz2 -d` a config kept in dome2's
`config/`, built from Nav2's `nav2_default_view.rviz`. It shows `/map`
(transient local), both costmaps, `/plan`, `/scan` (best effort), the TF tree and the robot model; tools publish `/goal_pose`
and `/initialpose`. **No camera image display**: the 2026-12-11 WiFi stall may
have come from images sent to RViz. The
VM needs `ROS_DOMAIN_ID` 0 (the sim uses 42).

**Test**: the config parses as YAML and names the topics above; `make -n rviz`;
refuses on the robot. Whether the map and costmaps arrive over WiFi needs
both computers.

## TF21.6 — Demo on the robot and the VM

**Description**: F21's *How to Demo*. Also find the station's stop button's
effect on a Nav2 drive. The robot moves.

## TF21.7 — Measure the camera's load with Nav2

**Description**: `dm nav2 LOW=1`, the robot still, then driving: `top -b -d 60
-n 2`, `vcgencmd get_throttled`, `journalctl -kf | grep -i voltage`, pack
power. Results in `results/TF21-results.md`. The user then decides whether
`LOW` defaults on.

## TF21.8 — Test-writing pass, spec, README, F20's "Not yet" line

**Description**: The tests listed above, written once. The spec's *One entry
point*, README's *Running the robot*, the Makefile's `##@` text, and F20's
"Not yet: nav" line. Remove the Makefile's `##@ Not yet: nav` line.
