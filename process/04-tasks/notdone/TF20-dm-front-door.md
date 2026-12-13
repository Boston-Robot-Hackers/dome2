# TF20 `dm` is the front door, for Feature F20

**Date Created:** 2026-12-12

Feature: `process/03-features/notdone/F20-dm-front-door.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF20.0 | Settle the help screen and the open decisions | done 2026-12-12 |
| TF20.1 | The checks: unknown option, wrong computer, missing option | built 2026-12-12 |
| TF20.2 | The run targets | built 2026-12-12; no `EXPLORER=`, which the accepted screen leaves to `ARGS` |
| TF20.3 | `VOICE=1` | built 2026-12-12: `--voice True`, microphone included, until F18 or F19 |
| TF20.4 | The old targets, and `help` | built 2026-12-12 |
| TF20.5 | Tab completion for `dm` | built 2026-12-12 in `~/rosutils`; not committed, ask the user first |
| TF20.6 | README, spec and the Makefile's header | done 2026-12-12; the style guide's line is the user's to change |
| TF20.7 | Write the F20 test suite | done 2026-12-12, 320 pass on the Pi |
| TF20.8 | Demo on the robot and the VM | not done |

## TF20.0 — Settle the help screen and the open decisions

**Description**: Change F20's draft `dm help` screen with the user until it
is settled, and go through F20's *Open decisions*. Write the answers into the
feature file. **No code before this step is approved.**

**Test**: none; a screen made by hand, and decisions. TF20.7 pins the
settled target list.

## TF20.1 — The checks: unknown option, wrong computer, missing option

**Description**: In the Makefile, shared by every run target:

- **Unknown option:** each name given on the command line is checked against
  the options the Makefile knows; an unknown one stops with
  `Unknown option <NAME>` and the known list.
- **Wrong computer:** robot targets need `DOME_MODE=robot`, VM targets
  `DOME_MODE=remote`; otherwise one line names the right computer. What
  happens with `DOME_MODE` unset follows TF20.0.
- **Missing option:** a target that needs `MAP` stops with one line.

Also find out what `bl` does with an unknown `--argument`, for `ARGS`.
**Found:** better_launch sets `ignore_unknown_options`, so the launch starts
without it. Read from its source, not run.

**Built beyond this:** each target has its own option list, so `VOICE=1` on
`station` is refused too, and `VOICE` and `GUI` take only 0 or 1.

**Test will check**, by dry run (`make -n`) with `DOME_MODE` set in the
test's environment:

- `MPA=x` stops any run target with the message; a known option does not.
- `explore` with `DOME_MODE=remote` and `station` with `DOME_MODE=robot`
  stop with the message; the right mode passes.
- `explore` with no `MAP` stops.
- The repo targets (`pull`, `backlog`, `test`) run under either mode.

## TF20.2 — The run targets

**Description**: Add `explore`, `semantic`, `station`, `go` and `maps`, and
rename `sim-explore` if TF20.0 says so. Each launch target sources the
workspace, echoes its `bl` line and runs it:

| Target | Runs |
|---|---|
| `explore` | `bl dome2 explore.launch.py --map_name $(MAP)`, plus `--explorer False` with `EXPLORER=0` |
| `semantic` | `bl dome2 semantic.launch.py --map_name $(MAP)` |
| `station` | `bl dome2 station.launch.py`, plus `--explorer True --map_name $(MAP)` with `EXPLORER=1` |
| `explore-start` (was `go` until 2026-12-13) | the `/explore_area` goal, on the robot's domain |
| `maps` | the names of the `.yaml` files in `~/.dome/slam_maps` |

`ARGS` is appended to the `bl` line. `sim` does not change.

**Test will check**, by dry run only: each target prints its `bl` line with
the map and options in place; `ARGS` reaches it; `station EXPLORER=1` with no
`MAP` stops; `go` sends the goal with no `ROS_DOMAIN_ID=42`. **No test runs a
launch target for real: the robot may move.**

## TF20.3 — `VOICE=1`

**Description**: `VOICE=1` on `explore` and `semantic`, as settled in TF20.0
(decisions 2 and 3). If the launch change is made here: an argument on both
activity files that starts dome_nav's announcer and `speech_output` without
`voice_input`. If it waits for F18 or F19: `VOICE=1` passes `--voice True`,
and the help line says the microphone starts too.

**Test will check**: by dry run, `VOICE=1` adds the agreed argument and its
absence adds none. If the launch files change, `test_activity_launch.py`:
with the argument on, the announcer and speech output start and
`voice_input` does not.

## TF20.4 — The old targets, and `help`

**Description**:

- Apply the folds settled in TF20.0: `clone` into `pull`, `base-start` into
  `base-restart`, `base-status` into `base-log`, the `viz-*` targets dropped
  and `viz-replay` renamed `replay`. dome_viz's Makefile keeps its own
  targets.
- `help` prints the settled screen: the header with this computer's
  `DOME_MODE`, the usage lines under a target, and the options section. The
  one-line `##` rule stays for a target's first line.

**Test will check**: `test_makefile_forwarding.py`: the targets are exactly
the agreed list; `help` names every target and every option, and the
computer; `replay` reaches dome_viz with `BAG`. `test_stack_ops.py`: `pull`
clones a missing repo.

## TF20.5 — Tab completion for `dm`

**Description**: One line in `~/rosutils/ros2_dome_bashrc.bash` so that
`dm <Tab>` lists the targets. Commit and push rosutils **only after asking
the user**; it is a different repo.

**Test**: not in dome2's suite; rosutils is outside the workspace. Checked
by hand in TF20.8.

## TF20.6 — README, spec and the Makefile's header

**Description**:

- README, *Running the robot*: `dm` first, with the `bl` line each target
  runs beside it.
- `spec.md`: *One entry point* and the "dome2 does not check it" line, as
  agreed in TF20.0.
- The Makefile's header comment (line 7).
- F16, F18 and F19: turn their dated notes about F20 into settled text.
- `.claude/style_guide.md` is the user's to change (a `j3` kit file).

**Test**: none kept. A search finds no `viz-view`, `viz-drive`, `viz-stop`,
`sim-explore` or `base-start` in the README, spec, notes or open features.

## TF20.7 — Write the F20 test suite

**Description**: Write and finish the tests named in the steps above, in
`test_makefile_forwarding.py` (which today covers the `viz-*` forwarding,
`test PKG=`, `sim` and `sim-explore`, all by dry run),
`test_activity_launch.py` and `test_stack_ops.py`. Run dome2's suite.

**Test**: this task is the test suite.

## TF20.8 — Demo on the robot and the VM

**Description**: Run F20's demo. Record the results in
`process/04-tasks/results/TF20-results.md`. Includes `dm <Tab>`, and Ctrl-C
in `dm explore`: every node stops and none is left behind.

**Test**: manual only; it needs the robot and the VM, and the robot moves.
