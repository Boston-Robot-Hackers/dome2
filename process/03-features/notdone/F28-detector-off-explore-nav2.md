# F28 — Camera detector off in `dm explore` and `dm nav2`

**Priority**: not set (only the user ranks; `stack/backlog-rank.md` is untouched)

**Date Created:** 2026-12-29

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: `dm explore` and `dm nav2` start the OAK-D camera with its
can/cup detector off, as `dm slam` and `dm discover` already do (F26). The
camera still publishes its image and depth, so `LOW` and `CLUTTER` work as
before.

Decided 2026-12-29 (D7: "yes"). The can/cup detection is deprecated
(2026-12-28): no new work, and its code stays.

## What it changes

- The `explore` and `nav2` targets pass `--detector False`.
- `navigate.launch.py` gains `detector: bool = True`, as `explore.launch.py`
  has. By hand with `bl`, both files still start the detector.
- `dm semantic` and `dev.launch.py` keep the detector on.

## Known consequences, not fixed here

With the detector off these stop working in an `explore` or `nav2` run.
Separate features cover them.

- dome_viz's default camera view (the annotated image).
- dome_viz's "vision" light.
- dome_mission's "what do you see".

## How to Demo

**Setup**: the robot, with `dome2` built and base up.

**Steps**:
1. `dm explore MAP=f28` (the robot does not move until `dm explore-start`).
2. `ros2 topic list | grep /oak` in a second terminal.
3. Ctrl-C, then `dm nav2 MAP=<saved map>` and repeat step 2.

**Expected output**: `/oak/depth_small` and `/oak/image/compressed` are there;
`/oak/detections` is not; the local costmap still marks low things.
