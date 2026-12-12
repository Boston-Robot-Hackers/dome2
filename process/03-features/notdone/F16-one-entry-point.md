# F16 — `dm`: the stack's make targets from any directory

**Priority**: Medium

**Date Created:** 2026-12-06

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: A short command, `dm`, runs dome2's Makefile from whatever
directory the shell is in. dome2's Makefile forwards to the other packages'
targets. **No more `cd` to run a make target.**

## Why

`bl dome2 station.launch.py` works from anywhere, because `bl` finds a
launch file by package name. `make` doesn't: its targets work only in the
directory of the Makefile.

Three packages have one (2026-12-06):

- **dome2:** `pull`, `clone`, `status-repos`, `check-cmd-vel`,
  `base-install`, `base-restart`, `base-log`
- **dome_viz:** `view`, `drive`, `stop`, `replay`
- **dome_vision:** `setup`, `fmt`, `lint`, `test`, `check`, `run`

So operating the robot means moving between dome2 and dome_viz, and
running a package's tests means going into that package.

## What is built

- **Forwarding targets in dome2's Makefile.** For example `viz-view` runs
  dome_viz's `view` (`$(MAKE) -C ../dome_viz view`). The other packages'
  Makefiles stay as they are and still work from inside the package.
- **A test target for any package:** `dm test PKG=dome_nav` runs that
  package's pytest.
- **`dm`, a shell function in `~/rosutils`**, in the file that holds the
  DOME shell setup. It runs `make -C ~/ros2_ws/src/dome2` with its
  arguments.
- **`make pull` also pulls `~/rosutils`**, so a change to `dm` reaches
  every computer.

## Why rosutils, not a colcon-installed script

- `~/.bashrc` already sources `~/rosutils/ros2_robot_bashrc.bash`
  (`notes.md`), and the repo is on every computer.
- Nothing in that chain sources the workspace; only the `cw` alias does. A
  script installed by colcon would be missing until `cw` had run. A
  function from rosutils is there in every terminal.

## Hazard

**Some forwarded targets move the robot** (dome_viz's `drive`). Tests only
ever dry-run them (`make -n`); they are never run by the test suite.

> **Note, 2026-12-12:** F20 (`F20-dm-front-door.md`)
> reversed the line below, "Replacing `bl`, or wrapping launch
> commands": `dm` targets now wrap the launch commands. `bl` itself stays.

## Out of scope

- Removing the other packages' Makefiles.
- Replacing `bl`, or wrapping launch commands.
- A `dm` for shells with no rosutils (the base service doesn't need it).

## Spec

The spec's *Cross-package operations* lists dome2's tools. TF16.4 adds the
forwarding targets and `dm` to it.

## How to Demo

**Setup**: `~/rosutils` pulled on the computer, and a new terminal opened.
Step 3 needs base running on the Pi.

**Steps**:
1. Pi or VM, from `~`: `dm help`.
2. From `~/ros2_ws/src/dome_nav`: `dm status-repos`.
3. VM, from `~`: `dm viz-view`, then `dm viz-stop`.
4. Pi or VM, from `~`: `dm test PKG=dome_telemetry`.
5. Pi or VM: `dm pull`.

**Expected output**:
1. dome2's target list, with the forwarded targets in it.
2. The CLEAN/DIRTY table, as from dome2's own directory.
3. The map page starts and stops, as `make view` and `make stop` do in
   dome_viz.
4. That package's tests run.
5. Every package is pulled, and `~/rosutils` too.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
