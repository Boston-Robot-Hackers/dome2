# TF23 — Package boundaries, for Feature F23

**Date Created:** 2026-12-17

**Approved for code: TF23.1 to TF23.3 only** (2026-12-17). TF23.4 and TF23.5 approved and built the same day. TF23.6 is next and needs a go.

## Status

| Step | Title | Status |
|---|---|---|
| TF23.0 | Settle the decisions | done 2026-12-17: answered, dome_mission's F08 and TF08 amended, behavior server checked by reading |
| TF23.1 | dome_voice stops importing dome_control | done 2026-12-17; heard on the robot 2026-12-17 (spoken, logged with its priority, empty one silent) |
| TF23.2 | `dm pattern`, and no logic in the Makefile | built 2026-12-17; `line` and `square` driven on the robot 2026-12-17 |
| TF23.3 | `dome_common`, with the one `dome_home()` | done 2026-12-17; not yet run on the robot |
| TF23.4 | dome_mission handles every intent | built 2026-12-17, run without Nav2; tests are TF08.6, robot run TF23.11 |
| TF23.5 | dome2 starts dome_mission | built 2026-12-17; `bl dome_mission robot.launch.py` run alone, not yet through dome2 on the robot |
| TF23.6 | A stop cancels goals on the robot | not done |
| TF23.7 | Remove the dead code | not done |
| TF23.8 | Archive dome_control | not done |
| TF23.9 | Docs match the code | not done |
| TF23.10 | Tests, including the contracts between packages | not done |
| TF23.11 | Demo on the robot | not done |

## TF23.0 — Settle the decisions

**Description**: The answers are in F23. Then
amend dome_mission's F08 and TF08 to match. Check that Nav2's behavior server,
which the turns need, runs in the `explore` and `navigate` stacks.

**Test**: none; a decision step.

## TF23.1 — dome_voice stops importing dome_control

**Description**: `voice_input_node` and `speech_output_node` use
`dome_voice_msgs/Announcement` and its priority constants directly. Drop
`dome_control` from dome_voice's `package.xml`. The JSON and plain-text payload
parsing goes, if nothing still publishes a string on `/announcement`.

**Test**: an announcement is spoken with its priority; an empty one is not; both
nodes import with dome_control absent.

## TF23.2 — `dm pattern`, and no logic in the Makefile

**Description**: As F23 describes. One ROS-free module turns a pattern, size,
direction and speeds into timed velocity segments; a thin node in `dome2/dome2/`
plays them on `/cmd_vel_control`. Speeds are arguments with defaults, not
`control.yaml`. Add the target to the Makefile and its help.

Then move the logic F23 lists under *No logic in the Makefile* into programs the
targets call. What each target does and prints stays the same.

**Test**: the segments add up to the asked distance and angle for each pattern and
direction; a circle's size follows `SIZE`; a stop ends the run and Release does not
resume it; it refuses when Nav2 is up. The drive itself is manual.

## TF23.3 — `dome_common`, with the one `dome_home()`

**Description**: Create the package and add it to `stack/packages.yaml` and the
tables the registry test compares. *Creating its GitHub repo is outward-facing: ask
the user first.* dome_nav, dome_semantic, dome_telemetry and
dome2 use it for every path under `~/.dome`, including the two places in finding 6
that ignore `DOME_HOME` and survive this feature. Fix `write_config`'s half-written
file in the same pass. This closes dome_nav/I41.

**Test**: with `DOME_HOME` set, each writer's path is under it; a reader never sees
a partial config while it is being written.

## TF23.4 — dome_mission handles every intent

**Description**: dome_mission's F08, with F23's changes: the intents, "stop", the
pose from TF, and the typed message (D4). dome_voice and dome_pad
publish it in the same step, and the JSON parsers go. The work is tracked in
dome_mission's TF08.

**Bugs found in dome_mission on 2026-12-17.** The first two are fixed the same day, with
tests; the third is F24's TF24.1:

- A cancel that comes before the action server has accepted the goal is lost, and the goal
  runs on. Same fault and same fix as dome_nav I46 (`dome_common`'s `SingleGoal`).
- `/mission/state` is published on an intent but not when the work ends, so it goes on
  saying `EXPLORING`.
- `mission_explore.launch.py`'s `sim_mode` includes a launch file dome_nav no longer has
  (read, not run).

**Test**: in TF08.

## TF23.5 — dome2 starts dome_mission

**Description**: Give dome_mission a `robot.launch.py` that starts only
`mission_node`. dome2 includes it wherever it includes dome_voice's: `explore`,
`navigate` and `semantic` with voice on, and `pad`. `pad` and `dev` stop including
dome_control. Delete `mission_explore.launch.py` and, as it was the last user,
dome_nav's `robot_explore.launch.py`; take both out of `KNOWN_EXCEPTIONS`.

**Test**: the launch convention tests; each file that starts voice also starts
dome_mission.

## TF23.6 — A stop cancels goals on the robot

**Description**: `mission_node` hears `/stop` and cancels the goals D3 covers,
repeating while the stop holds. dome_viz's own cancelling in `go_to.py` and
`survey.py` stays until TF23.11 shows the robot's works, then goes. If
dome_mission is not running (no voice), decide here whether the page keeps its own.

**Test**: a stop cancels a Nav2 goal and an explorer goal, each sent by another
node; a goal accepted just after the stop is cancelled too.

## TF23.7 — Remove the dead code

**Description**:

- dome_vision: the `/spin_survey/paused` subscription and the embeddings publisher.
- dome_semantic: everything in `geometry.py` except `Intrinsics`.
- dome2: add the missing dependencies to `package.xml`.

List what goes for the user's approval before deleting.

**Test**: each package's suite still passes. No new tests.

## TF23.8 — Archive dome_control

**Description**: Only after TF23.1, TF23.2, TF23.4 and TF23.5.

- Take it out of `stack/packages.yaml` and the tables the registry test compares.
- Close, move or drop its open features and issues, with the user.
- In `~/rosutils`, fix the default `DOME_PIPER_*` paths, which point into
  dome_control, and drop `DOME_SPIN_SURVEY_MAP`.
- Remove its checkout, `build/` and `install/` on the Pi and the VM.
- Archive the GitHub repo. *Outward-facing: ask the user again first.*

**Test**: the registry test; the workspace builds without it on both computers.

## TF23.9 — Docs match the code

**Description**: Rewrite `stack/dome_developer_onboarding.md` for today's packages.
Add F23's layer table to `stack/README.md`. Correct dome2's spec (dome_viz is not
read-only), the launch conventions and inventory, and dome_mission's and
dome_telemetry's specs.

**Test**: the existing tests that compare docs with files.

## TF23.10 — Tests, including the contracts between packages

**Description**: Write the tests named in the steps above, plus two for the whole
stack, in dome2:

- **Layers**: every import of one DOME package by another is allowed by the layer
  table and declared in `package.xml`.
- **Intents**: every intent name that dome_voice (grammar and LLM) and dome_pad can
  send is one dome_mission handles.

**Test**: both fail on today's code, for findings 1 and 3, before the fixes.

## TF23.11 — Demo on the robot

**Description**: F23's *How to Demo*. **The robot moves**; the user runs it.

**Test**: manual. Record the command, setup, expected and actual results.
