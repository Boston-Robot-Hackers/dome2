# F21 — `dm nav2` and `dm slam`: drive to rviz goals, with the camera on

**PROPOSED, 2026-12-14; revised the same day (slam_toolbox localization instead of amcl, user's steer). Approved by the user on 2026-12-14: `dm slam` and `dm save-map` (TF21.2, TF21.3), and the dome_nav part (TF21.1). `dm nav2` (TF21.4) and `dm rviz` (TF21.5) approved 2026-12-14 and built the same day: dry runs and tests only, the drive on the robot is pending.**

**Decided by the user, 2026-12-14:** `LOW` is **on by default** in both commands (`LOW=0` turns it off); `CLUTTER` stays off. This replaces the recommendation under *LOW and CLUTTER* below.

**Priority**: not set (only the user ranks; `stack/backlog-rank.md` is untouched)

**Date Created:** 2026-12-14

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Two more run targets on the robot. `dm nav2 MAP=x` loads the
saved map x, finds the robot on it, and starts Nav2 and the camera, so a goal
set in rviz2 is driven to. `dm slam MAP=x` starts slam, Nav2 and the camera
with no explorer, so the user drives or sends goals while the map is made or
extended.

Filed in dome2, the lead repo, because it spans dome2 (targets, launch files),
dome_nav (a slam localization unit, Nav2 settings for a person's goals) and
dome_vision_ros (the camera).

**Revision (user, 2026-12-14):** the explore runs already localize well with
slam_toolbox, which is not amcl. So `dm nav2` uses slam_toolbox too, in its
`localization` mode on the saved posegraph. amcl and dome_nav's TF36.3 are
not needed for either command; they wait until dome_mission I02 needs
`/amcl_pose`.

## The user's words (2026-12-14)

"For these I want the camera to be turned on. dm nav2 - takes a map as
parameter and gets things so that I can plug a navigation target into rviz2
and it will drive there. dm slam with a map starts both nav2 and slam."

## What each command starts

| Unit | Package | `dm nav2` | `dm slam` | Exists? |
|---|---|---|---|---|
| `slam` (slam_toolbox + slam_manager) | dome_nav | no | yes | exists |
| `slam_localize`: slam_toolbox's `localization_launch.py` on the saved posegraph, no slam_manager | dome_nav | yes | no | **must be built** (small; not TF36.3) |
| `nav2` (one container) | dome_nav | yes | yes | exists; **needs a person-goal setting** |
| camera (`dome_vision_node`) | dome_vision_ros | yes | yes | exists; today only with LOW or CLUTTER |
| `depth_cloud`, `floor_clutter` | dome_nav | only `LOW=1`, `CLUTTER=1` | same | exist |
| `explorer`, `announcer` | dome_nav | no; announcer only with `VOICE=1` | same | exist |
| `dm slam`: `explore.launch.py --explorer False` + a new `--camera` | dome2 | no | yes | exists; **`--camera` must be added** |
| `navigate.launch.py` | dome2 | yes | no | **must be built** |
| `save-map`, `rviz` targets | dome2 | | | **must be built** |
| rviz config for the VM | dome2 | | | **must be built** |

## Findings that shape the design

- **Explore runs localize well with slam_toolbox** (user, 2026-12-14). That
  supports using it for `dm nav2`. It does not prove that it finds the robot
  placed away from the map's (0, 0): see the next point.
- **slam_toolbox's localization mode exists on Kilted.** The package has
  `localization_launch.py` (node `localization_slam_toolbox_node`) and
  `mapper_params_localization.yaml` with `map_file_name` and `map_start_pose`.
  Measured by the dome_nav session (2026-12-14, today's recordings replayed
  on a private domain): **it has no `map_start_at_dock`**, so dome_nav's
  `slam_localize` unit uses `map_start_pose [0, 0, 0]`: where odometry was zero, not where
  mapping began (corrected 2026-12-14: `low5` began 1.6 m from it, and on
  `viztest` it lies outside the map).
  **`/initialpose` works**: a pose 0.3 m and 15 degrees wrong, 6 m from the
  origin, was pulled right at once. **With no pose and the robot away from
  the origin it stayed wrong, 6 m off for all 70 s, and nothing warned.** It
  used little processor time, and the saved map files were unchanged.
- **No `.pgm` is needed.** The `.posegraph` and `.data` are always saved, so
  I16 (missing or stale `.pgm`) does not touch `dm nav2`.
- **No `/amcl_pose`.** dome_mission I02 stays open; TF36.3 is its fix.
- **The explore Nav2 config is wrong for a person's goal.** Uncommitted today:
  `xy_goal_tolerance 0.5`, `yaw_goal_tolerance 3.15` (I39). A goal with a
  chosen spot and heading needs about 0.25 m and 0.25 rad (upstream).
- **slam_manager already resumes the named map** (loads the posegraph when it
  exists, starts fresh when it does not), **but it starts at the posegraph's
  first node, the dock.** `dm slam` on an old map needs the robot at the
  dock.
- **Saving.** The map is saved at the first `/map`, at the end of an
  exploration session, and on a `/dome_nav/save_map` call. The save at
  shutdown fails under a launch (I30). With no explorer, **a `dm slam` run
  keeps almost nothing unless the user saves.** F55 (a save about every
  minute) fixes it.
- **No rviz config exists in the DOME repos.** Upstream ships
  `nav2_default_view.rviz`, on the Pi (`nav2_bringup/rviz/`); whether the VM
  has it is unverified.
- **The camera does nothing for Nav2 by itself.** The vision node publishes
  most topics only to a subscriber. It matters for navigation only with
  `LOW=1` or `CLUTTER=1`, or when someone views the image.

## Locating the robot: slam_toolbox localization, amcl later

| | slam_toolbox `mode: localization` | amcl |
|---|---|---|
| Works on this robot | **yes in mapping mode (explore runs)**; localization mode untested | untested |
| Map input | `.posegraph` + `.data`, always saved | `.yaml` + `.pgm`, I16 |
| Pose when started | `map_start_pose` [0, 0, 0], or `/initialpose`; wrong with no warning if neither fits | rviz "2D Pose Estimate" |
| Changes the map while driving | no (mapping mode would) | no |
| `/amcl_pose` for dome_mission I02 | no | **yes** |
| New code | a merged slam config + a unit | TF36.3, whole |
| Start-up faults | I31, I36 apply; the unit starts like `slam` | not affected |

**Recommended: slam_toolbox in `localization` mode for `dm nav2`.** It is
cheaper, it is the engine that works here, and it needs no `.pgm`. Its limit
is that it does not publish `/amcl_pose`; amcl stays a later step.

**The deciding test is mostly answered** by the measurements above. What is
left is the drive (TF21.4): set the pose away from the origin, send a goal,
see that it arrives. If that fails, fall back to amcl and TF36.3.

## The user experience

### `dm nav2 MAP=kitchen`

- **Robot terminal:** `dm nav2 MAP=kitchen`. The target echoes its `bl` line.
- **Missing or unknown map:** stops with one line, before anything starts:
  `No saved map "kittchen" (needs kittchen.posegraph and kittchen.data in ~/.dome/slam_maps). dm maps lists them.`
- **rviz2, on the VM:** `dm rviz`. Fixed frame `map`. The map, costmaps and scan show.
- **Set or check the pose, always, before the first goal.** Nothing warns
  when it is wrong. "2D Pose Estimate": click and drag at the robot's true
  spot and heading, and check that the scan lies on the walls. It is
  right already only if the robot stands at the map's (0, 0).
- **Send a goal:** "2D Goal Pose", click and drag at the target and heading.
  The robot drives there. A new goal replaces the old one.
- **Ready means:** rviz shows the map and the scan on its walls; Nav2's log has no error.
  The target always prints a line saying to set or check the pose: a wrong
  pose sends Nav2 by the wrong part of the map, with no warning.
- **Stop:** Ctrl-C in the robot terminal ends the run. To halt a drive and
  keep running, use the station's stop button (to verify, TF21.6).
- **Saving:** nothing is saved or changed: slam_manager does not run.

### `dm slam MAP=kitchen`

- **Robot terminal:** `dm slam MAP=kitchen` (`LOW=0` for no low marks). It prints `Continuing map kitchen`
  or `New map kitchen`, so a misspelt name does not silently start a new map.
- **An old map:** the robot must be at the dock where that map began.
- **rviz2:** the same, but no pose click. The map grows as the robot moves.
  "2D Goal Pose" drives it; the pad drives it too.
- **Saving:** `dm save-map` in a second robot terminal, whenever wanted and
  before Ctrl-C. Until F55 is built nothing else is dependable (I30). It
  prints `Save started`; the robot's log says whether it worked.
- **Stop:** save, then Ctrl-C.

## What conflicts with earlier decisions

- **F20 reserved the name `nav`** ("Not yet: nav") and said "a small follow-on
  feature". The user now says `nav2`. *Recommended:* `nav2`, as the user wrote
  it, and update F20's line.
- **F20, `ROBOT_TARGETS`, `OPTIONS_*`, `need_option`:** both targets are robot
  targets and take `MAP LOW CLUTTER VOICE ARGS`. No conflict.
- **F19 renames** `--low_obstacles` and `--floor_clutter` to `--depth` and
  `--clutter`, and has dome_nav's files named `slam`, `nav2`. *Conflict:* a
  dome2 file `navigate.launch.py` and a dome_nav `nav2.launch.py` would read
  alike. *Recommended:* name the dome2 file `navigate.launch.py`; the option
  names follow whichever F19 stage lands.
- **`launch_conventions.md`:** "variants are arguments, not files". `dm slam`
  is a variant of `explore.launch.py` (explorer off), so it is an argument.
  `dm nav2` starts different units (localization, no mapping), so it is an activity file.
- **F20's `LOW`/`CLUTTER`:** unchanged for the new targets.

## LOW and CLUTTER, and the power risk

**Decided by the user (2026-12-14): the camera is on in both commands, and
`LOW` is ON by default in `dm slam` (and later `dm nav2`); `LOW=0` turns it
off. `CLUTTER` stays off (`CLUTTER=1`). `dm explore` keeps its default: LOW
off.** Built that way in `dm slam`; `LOW=0` really leaves out
`--low_obstacles`.

- **Risk the user accepted:** the depth marks worked on the robot on
  2026-12-14, but a rug edge is still marked falsely. A false mark can make a
  person's goal unreachable (`NO_VALID_PATH`), and there is no explorer to
  skip it. `LOW=0` is the way out.
- **Cost is not measured.** dome_vision's `current.md` lists "CPU with Nav2
  or a point-cloud node running" under *Not measured*. Documented: F67, on
  battery, camera + depth + neural net at 1 thread, peak pack power 12.82 W,
  no undervoltage in 8 minutes. The Pi's rail browns out at about 12 W (F69,
  open; hardware not fixed). The neural net does not run without a
  subscriber, so `dm slam` is below that test; Nav2, slam and the depth
  filter are on top of it, unmeasured. **With LOW on by default, TF21.7
  matters more**: `journalctl -kf | grep -i voltage` during the first runs.

## Out of scope

- Mission sequencing and go-to-label (dome_mission).
- Choosing the pose from a saved spot, or setting the pose without rviz.
- F55 itself, TF36.3 and its file deletions, amcl.
- A new rviz plugin. The map page of dome_viz does not take goals (unverified:
  not read in depth).

## How to Demo

**Setup**: base up on the Pi; a saved map with `.posegraph` and `.data`; the VM pulled and built, same ROS domain. The robot in free space.

**Steps**:
1. Pi: `dm nav2 MAP=nosuchmap`. 2. Pi: `dm nav2 MAP=<saved>`. 3. VM: `dm rviz`,
set the pose, send a goal. 4. Ctrl-C. 5. Pi: `dm slam MAP=<saved>`; VM: send a
goal; Pi: `dm save-map`; check `ls -l ~/.dome/slam_maps`.

**Expected**: 1. one line, nothing starts. 2. slam localization and Nav2 come up active.
3. the robot drives to the goal within 0.25 m. 4. a clean stop. 5. the goal
is driven, and the map files get a new time.

## Process Gate

After creating this feature file and the corresponding task file, **stop and
present the plan to the user**. Do not write any code until the user gives
explicit approval.
