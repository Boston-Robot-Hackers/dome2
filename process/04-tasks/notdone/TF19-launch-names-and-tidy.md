# TF19 Launch names and tidy, for Feature F19

**Date Created:** 2026-12-12

## Status

| Step | Title | Status |
|---|---|---|
| TF19.0 | Settle the decisions | done (2026-12-15) |
| TF19.1 | Change the naming rule | not done |
| TF19.2 | Stage 1: add the new dome_nav files | not done |
| TF19.3 | Stage 1: add the new files in the other packages | not done |
| TF19.4 | Stage 2: switch dome2 to the new files | not done |
| TF19.5 | Make targets | not done |
| TF19.6 | Check on the robot and the VM | not done |
| TF19.7 | Stage 3: delete the old files | not done |
| TF19.8 | Commands in the docs | not done |
| TF19.9 | Write the F19 test suite | not done |
| TF19.10 | Demo | not done |

## TF19.0 — Settle the decisions

**Description**: Go through F19's *Decisions for the user* and write the
answers into the feature file. **No code before this step is approved.**

**Test**: none; decisions.

## TF19.1 — Change the naming rule

**Description**: In `stack/launch_conventions.md`:

- A package launch file is named for what it starts.
- `robot.launch.py` and `remote.launch.py` are not used.
- The header says where the file runs.
- "Variants are arguments, not files" still covers config and sim time, but
  no longer the choice of what to start.

`test_launch_conventions.py` accepts old and new names until TF19.7.

**Test**: `test_launch_conventions.py` checks each package's files against
the agreed list of names, and that each header says where the file runs.

## TF19.2 — Stage 1: add the new dome_nav files

**Description**: Add `slam`, `nav2`, `explorer`, `announcer`, `depth_cloud`
and `floor_clutter` launch files, each calling its function in
`launch_units.py` and declaring only the arguments that function uses. The
old files stay.

**Test**: dome_nav's `test_launch_files.py`: each new file starts the same
nodes and includes, with the same parameters, as the matching `--unit`.

## TF19.3 — Stage 1: add the new files in the other packages

**Description**: dome_voice, dome_pad, dome_control, dome_vision_ros,
dome_semantic, dome_telemetry and dome_viz, as in F19's table. The old files
stay. Check that each package's `setup.py` or `CMakeLists.txt` installs them.

**Test**: in each package, the new files start the nodes the old ones did;
for dome_voice, `listen` and `speak` together equal the old `robot`.

## TF19.4 — Stage 2: switch dome2 to the new files

**Description**:

- Point all dome2 activity files, `base.launch.py` and `vm_sim.launch.py` at
  the new files. No `unit=` is left.
- Add the arguments settled in TF19.0.
- **Not pulled onto a computer until stage 1 is built there.**

**Test**: `test_activity_launch.py` and `test_vm_sim_launch.py`:

- Each activity includes the expected files.
- `--depth` and `--clutter` each start their own node, and vision starts
  once with either or both.

> **Note, 2026-12-12:** TF19.5 below was done as F20's TF20.4, and
> decision 6 was settled in TF20.0.

## TF19.5 — Make targets

**Description**: Change dome2's Makefile to the list settled in TF19.0.
dome_viz's Makefile calls `remote.launch.py`, and its `stop` finds processes
by that name, so it changes too. Update the spec's *Cross-package operations*
and *One entry point*. Check `dm` in `~/rosutils` for target names.

**Test**: `test_makefile_forwarding.py`: the targets are exactly the agreed
list, and `replay` reaches dome_viz. `test_stack_ops.py`: `pull` clones a
missing repo.

## TF19.6 — Check on the robot and the VM

**Description**: With the old files still present, build both computers and
run each activity once, including a reboot of the Pi. Record the results in
`process/04-tasks/results/TF19-results.md`.

**Test**: manual only; it needs the robot and the VM, and the robot may move.

## TF19.7 — Stage 3: delete the old files

**Description**: Delete every `robot.launch.py` and `remote.launch.py` in the
DOME packages, and `--unit` with them. A build leaves deleted files in
`install/`, so remove them there too, on both computers. Tighten
`test_launch_conventions.py` to refuse the old names.

**Test**: `test_launch_conventions.py`: no DOME package has either file.

## TF19.8 — Commands in the docs

**Description**: Replace old commands in the docs people use now, in every
DOME repo: READMEs, specs, `notes.md`, `current.md`, `stack/`, open features
and issues, and the "Run" lines in `.claude/settings.json`. This includes
commands with `--options`, which stopped working in F13, such as dome_pad
F02's demo. Update dome_nav F36 for the end of `--unit`. Closed features and
history stay as they are.

**Test**: none kept. A search finds no `--unit`, `--options`,
`robot.launch.py` or `remote.launch.py` outside history and closed files,
apart from literate docs.

## TF19.9 — Write the F19 test suite

**Description**: Write and finish the tests named in the steps above, in each
package, and run every changed package's suite.

**Test**: this task is the test suite.

## TF19.10 — Demo

**Description**: Run F19's demo after the old files are gone. Add the
results to `process/04-tasks/results/TF19-results.md`.

**Test**: manual only; it needs the robot and the VM.
