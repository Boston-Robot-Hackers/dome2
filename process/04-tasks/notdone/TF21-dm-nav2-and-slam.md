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
| TF21.1 | dome_nav: a `slam_localize` unit and the person-goal setting (in dome_nav, not here) | built 2026-12-14 (dome_nav TF36.7, `f873e2d`); driven once |
| TF21.2 | `dm slam` and `--camera` | built 2026-12-14; run on the robot the same day (`viztest`) |
| TF21.3 | `dm save-map` | built 2026-12-14; saved `viztest` on the robot the same day |
| TF21.4 | `navigate.launch.py` and `dm nav2` | built 2026-12-14; first drive the same day, see TF21.6 |
| TF21.5 | `dm rviz` and its config (VM) | built 2026-12-14; not yet opened against the robot |
| TF21.6 | Demo on the robot and the VM | `dm nav2` driven 2026-12-14 (below), and `dm slam` with `dm save-map` |
| TF21.7 | Measure the camera's load with Nav2 | not done |
| TF21.8 | Test-writing pass, spec, README, F20's "Not yet" line | not done |

## TF21.0 — Settle the help screen and the decisions

**Description**: Change the draft screen below with the user, and take the
decisions in the report. Write the answers into F21. **No code before this.**

Draft, in the style of `dm help`:

```
On the robot (base must be up: dm base-log)
  slam          Map by hand: slam, Nav2, the camera, no explorer; goals from rviz
                    dm slam MAP=kitchen [LOW=0] [CLUTTER=1]
  (nav2, not built:  Drive to goals set in rviz2, on a saved map; camera on
                    dm nav2 MAP=kitchen [LOW=0] [CLUTTER=1])
  save-map      Save the map now, and say whether it worked (either computer)

On the VM
  rviz          rviz2 set up for nav2 and slam: set the pose, send goals

Options on explore and slam (the lidar misses what is below it)
  LOW=1         ... (slam has it on already; LOW=0 turns it off)
  CLUTTER=1     ...

Options on explore, semantic and slam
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
  `map_start_pose: [0, 0, 0]` (the node has no `map_start_at_dock`),
  written by `utils.write_config`. **No
  `slam_manager`**: it would save over the posegraph. It raises when the
  `.posegraph` is missing.
- **Initial pose.** The unit starts at the map's origin; any other place is
  set in rviz through `/initialpose`, which works (measured on recordings,
  2026-12-14). Built in dome_nav as its TF36.7, `--unit slam_localize
  --map_name X`; nav2 takes `--goals person`.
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

**Built 2026-12-14.** `explore.launch.py` gained `--camera` (vision alone) and
`--goals` (`explorer` or `person`, a `str` to match dome_nav's
`robot.launch.py`; anything else refuses). With `person` the nav2 include
carries `goals=person`; with the default it carries nothing, so an older
dome_nav still starts. `dm slam` is `explore.launch.py --map_name X
--explorer False --camera True --goals person`, plus `--low_obstacles True`
**unless `LOW=0`** (user, 2026-12-14), `--floor_clutter True` for
`CLUTTER=1`, `--voice True` for `VOICE=1` and `ARGS`. It says `New map X` or
`Continuing map X` (with the dock warning), and how to save.

- Camera once: one vision include for any mix of `--camera`, LOW, CLUTTER.
- Nothing waits for the explorer: it is not included, and the announcer does
  not wait for it.
- `--goals person` on a separate explorer run stays off: `dm explore
  ARGS="--explorer False"` keeps the explorer's tolerances.

**Test** (written, `test_makefile_forwarding.py`, `test_activity_launch.py`):
the `bl` line for default, `LOW=0`, `LOW=1`, CLUTTER, VOICE, ARGS; refusals;
new or continued map; help; the include list for every mix of camera, low,
clutter, voice and goals.

## TF21.3 — `dm save-map`

**Built 2026-12-14.** `dm save-map` runs `python3 -m dome2.save_map`, either
computer. It listens to `/dome_nav/events` first, then calls
`/dome_nav/save_map`, then waits up to 60 s for `map_saved` or
`map_save_failed`. Exit 0 when saved, 1 when failed, not started or no
service, 2 when nothing was reported. **It can tell the user the save
worked, for the pose graph only**: the `.pgm` and `.yaml` are written after
the event and not reported (I16), and the output says so.

**Test** (written, `test_save_map.py`): the event parsing and wording; on a
private ROS domain with a stand-in slam_manager: saved, failed, never
reported, not started, no service; the topic and service names against
dome_nav's. A real save on the robot is not yet run.

## TF21.4 — `navigate.launch.py` and `dm nav2`

**Description**: A dome2 activity file: `slam_localize`, `nav2` (goals
`person`), the camera, and optionally `depth_cloud`, `floor_clutter`,
`announcer`, `voice`, `foxglove`. No slam, no explorer. The target checks the
map before launching: `<map>.posegraph` and `<map>.data` both exist, else one
line and `dm maps`. **It always prints a line to set or check the pose before the
first goal**: with no pose, away from the origin, the localization stays wrong
with no warning (measured). The same line goes into the help text then.

**Test**: file parses, arguments documented, no slam or explorer included
(fake `bl`); `make -n nav2 MAP=x`; the map check with a temporary `DOME_HOME`:
missing, missing `.data`. Robot: **the drive**: robot away from the
origin on a saved map, pose set in rviz, the scan lies on the walls and a goal
is driven. If not, amcl and TF36.3 come in instead.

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

**First drive, 2026-12-14 17:11, `dm nav2 MAP=low5`.** The user's verdict: it went
well, but the map looked corrupted.

- **The saved map did not change.** The map shown did: slam_toolbox draws its recent
  scans into `/map`. A room appeared a second time, tilted. *Probable cause:* a wrong pose.
- **Second start, 17:26, no pose set:** the robot was parked about 5 m from the
  map's (0, 0), so the scan did not fit the map. Matching one scan against the whole map by hand
  gave one clear place (99 % of points within 10 cm of a wall; next best 43 %).
- **Decided with the user:** no automatic pose search, too much code for this. Set the pose
  with "2D Pose Estimate" at every start. The map's (0, 0) is where odometry was
  zero, usually the last base start, and not where mapping began.
- **If the map goes wrong again after a good pose:** give Nav2 and rviz the saved picture
  as a fixed map, and use slam_toolbox for the pose only.
- **Not explained:** the first two goals (17:13) failed with "Start occupied".

**`dm slam MAP=viztest`, 2026-12-14 17:41.** About 45 m² mapped by hand, and saved at 17:56 with
`dm save-map`: all four files, a clean map. Two goals outside the map drawn so far were
refused ("outside bounds"); one at 17:56:09 ended in "Failed to make progress", cause unknown.

## TF21.7 — Measure the camera's load with Nav2

**Description**: `dm nav2 LOW=1`, the robot still, then driving: `top -b -d 60
-n 2`, `vcgencmd get_throttled`, `journalctl -kf | grep -i voltage`, pack
power. Results in `results/TF21-results.md`. The user then decides whether
`LOW` defaults on.

## TF21.8 — Test-writing pass, spec, README, F20's "Not yet" line

**Description**: The tests listed above, written once. The spec's *One entry
point*, README's *Running the robot*, the Makefile's `##@` text, and F20's
"Not yet: nav" line. Remove the Makefile's `##@ Not yet: nav` line.
