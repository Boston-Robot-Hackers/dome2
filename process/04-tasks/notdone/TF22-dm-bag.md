# TF22 `dm bag`, for Feature F22

**Approved by the user, 2026-12-16 (TF22.1, TF22.2) and built the same day. The run on the robot (TF22.3) and the tests (TF22.4) are left.**

**Date Created:** 2026-12-16

Feature: `process/03-features/notdone/F22-dm-bag.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF22.0 | Settle the decisions and the screen | done (2026-12-16) |
| TF22.1 | `dome2/record_bag.py`: find the map, build the command, record | built 2026-12-16; tried with a stand-in `slam_manager` |
| TF22.2 | The `bag` target, its `CAMERA` option and help text | built 2026-12-16 |
| TF22.3 | Try it on the robot | with the camera: used for run `firstfloor3`, 2026-12-16. Left: `CAMERA=0`, and the two raw topics added after it |
| TF22.4 | Test-writing pass, README and spec | not done |

## TF22.0 — Settle the decisions and the screen

**Description**: The user answers F22's three decisions and changes the draft
below. Write the answers into F22. **No code before this.**

**Done 2026-12-16:** decisions as proposed, text as drafted. With `CAMERA=0` the
second line leaves out the 60 MB note.

In `dm help`, under *On the robot*:

```
  bag           Record the running map to a bag, until Ctrl-C
                    dm bag [CAMERA=0]
```

When it starts:

```
Recording map kitchen to /home/pitosalas/.dome/bags/kitchen-20261216-1430
Ctrl-C stops it. With the camera, about 60 MB a minute; 27 GB free.
```

When no map is running:

```
No map is running: slam_manager does not answer. Start dm explore or dm slam
first. (dm nav2 is not covered.)
```

**Test**: none; a screen made by hand. TF22.4 pins the settled text.

## TF22.1 — `dome2/record_bag.py`: find the map, build the command, record

**Description**: A module run as `python3 -m dome2.record_bag`, like
`save_map.py`. It:

- asks `/slam_manager` for `map_persist_path`, with a time limit, and takes the
  last part of the path as the map's name;
- builds the bag's path and the `ros2 bag record` command, with the topics in
  two lists (always, camera) and `--actions /navigate_to_pose` last;
- prints the path, then replaces itself with the recorder (`exec`), so Ctrl-C
  goes straight to it.

Check first, by hand, that `--topics` and `--actions` work in one command.

**Test**: the name from a path; the bag's path from a name and a time, with and
without `DOME_HOME`; the command with and without the camera, and the action
last; no answer from `slam_manager` gives the message and a non-zero exit, and
starts no recorder.

## TF22.2 — The `bag` target, its `CAMERA` option and help text

**Description**: In the `Makefile`: the target in the robot section, `bag` in
`.PHONY` and `ROBOT_TARGETS`, `OPTIONS_bag := CAMERA`, and `CAMERA` in
`ON_OFF_OPTIONS`.

**Test**: in `test_makefile_forwarding.py`: `dm bag` runs the module;
`CAMERA=0` is passed on; `CAMERA=2` and an unknown option such as `MAP=k` are
refused; it is refused on the VM; `dm help` lists it.

## TF22.3 — Try it on the robot

**Description**: F22's *How to Demo*. The robot does not need to move. Write the
message count of each topic, the bags' sizes and whether `metadata.yaml` is
there in `process/04-tasks/results/TF22-results.md`.

**Test**: none; it needs the robot.

## TF22.4 — Test-writing pass, README and spec

**Description**: Write the tests named in TF22.1 and TF22.2
(`test/test_record_bag.py` is new) and run dome2's suite. Add a row to the
README's run table, and `bag` to the spec's run targets. `README.md` had
uncommitted I02 edits on 2026-12-16; leave those as they are.

**Test**: this step is the tests.
