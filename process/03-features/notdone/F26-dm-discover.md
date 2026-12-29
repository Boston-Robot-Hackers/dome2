# F26 — `dm discover`: a label-free discovery run in one command

**Filed by the user's go-ahead, 2026-12-20. Building waits on dome_vision F74.**

**Priority**: not set (only the user ranks; `stack/backlog-rank.md` is untouched)

**Date Created:** 2026-12-20

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: One target that starts a run of dome_semantic's label-free
discovery (F39): slam, Nav2, the camera with detection off, and
`discovery_node`. It replaces today's routine of `dm slam` in one terminal,
a lifecycle check, and `ros2 run dome_semantic discovery_node` in another.

## Why

A run uses one object chain or the other, never both (decided 2026-12-20).
`dm semantic` is the can/cup run. A discovery run today goes through
`dm slam`, which starts the camera with its YOLO detector on: Pi CPU spent
on detections nothing reads, and `target_*` TF frames in RViz.

## What it changes

- **`dm discover MAP=<name>`**: as `dm slam` (explorer off, goals from
  RViz, the same `LOW` and `CLUTTER` options), plus:
  - the camera with `--detection false` (dome_vision F74);
  - dome_semantic's discovery unit (dome_semantic TF39.4);
  - naming (user, 2026-12-28): dome_semantic's Roboflow model server, started
    with the run. **Object crops go to Roboflow.** `NAMES=0` runs without;
  - each run kept in its own folder,
    `~/.dome/discovery_runs/<MAP>/<date-time>` (user, 2026-12-29, decision
    D6; before that one folder a map, and a second run refused).
- **`dm semantic` is unchanged**: detection on, the can/cup chain.

## Decisions

- **A new target, not an option on `dm slam`.** The run's purpose is in
  its name, as with `dm semantic`.
- **`dm slam` also starts the camera with detection off** (user, 2026-12-28:
  "the can/cup detection is deprecated"). `dm semantic` is not changed; what
  else follows is for the user to say.

## Depends on

- dome_vision F74 (the detection switch).
- dome_semantic TF39.4 (a launch unit for `discovery_node`).
