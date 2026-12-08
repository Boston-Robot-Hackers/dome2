# TF16 — `dm`: the stack's make targets from any directory

**Date Created:** 2026-12-06

Feature: `process/03-features/notdone/F16-one-entry-point.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF16.0 | Agree the target names and `dm help`'s output | done (2026-12-06): `viz-` names; no dome_vision targets; `ros2_dome_bashrc.bash`, sourced by the robot and remote bashrc files |
| TF16.1 | Forwarding targets and `test PKG=` in dome2's Makefile | done (2026-12-06) |
| TF16.2 | `dm` in rosutils | done on the Pi (2026-12-06); rosutils not committed or pushed |
| TF16.3 | `make pull` also pulls rosutils | done (2026-12-06): `--extra`; an absent repo prints SKIP |
| TF16.4 | Docs, spec and notes | done (2026-12-06) |
| TF16.5 | Write the tests | done (2026-12-06): `test_makefile_forwarding.py` (9) and `TestExtraRepos` (3); suite 232 passed, 14 skipped on the Pi |
| TF16.6 | Demo on the Pi and the VM | not done |

## TF16.0 — Agree the target names and `dm help`'s output

**Description**: By hand, write the `dm help` listing as it would look, and
settle with the user:

- the forwarded names (`viz-view`, `viz-drive`, `viz-stop`, `viz-replay`);
- which of dome_vision's targets are forwarded, if any (they are developer
  targets: `fmt`, `lint`, `test`, `check`, `run`, `setup`);
- how arguments pass through (`dm viz-replay BAG=...`);
- which rosutils file gets `dm`. `notes.md` names
  `ros2_dome_bashrc.bash` for the `DOME_*` variables; confirm it is the
  right one on all three computers.

**Test**: none; made by hand. TF16.5 pins the settled names.

## TF16.1 — Forwarding targets and `test PKG=` in dome2's Makefile

**Description**:

- Add the forwarding targets from TF16.0, each `$(MAKE) -C ../<package>
  <target>`, with a `##` help line that keeps the original's warning
  (dome_viz's `drive` moves the robot).
- Add `test`: runs `/usr/bin/python3 -m pytest` in `../$(PKG)`; fails with
  a clear message if `PKG` is missing or not a package directory.

**Test will check**, by dry run only (`make -n`): each forwarded target
prints the `-C ../<package>` command; a variable such as `BAG=` reaches
it; `test` without `PKG` fails with the message; every forwarded target
has a help line.

## TF16.2 — `dm` in rosutils

**Description**: Add the function to the file TF16.0 settled:
`make -C ~/ros2_ws/src/dome2 "$@"`. Commit and push rosutils **only after
asking the user**; it is a different repo.

**Test**: not in dome2's suite, because rosutils is outside the workspace
and may be absent where the tests run. Checked by running `dm help` from
`~` in a new terminal (TF16.6).

## TF16.3 — `make pull` also pulls rosutils

**Description**: `~/rosutils` is not under `~/ros2_ws/src` and is not a
DOME package, so it doesn't belong in `stack/packages.yaml`'s package
list. Add it to `stack_ops`'s pull (and `status-repos`) as an extra repo
with its own path. A computer without `~/rosutils` reports it missing and
carries on.

**Test will check**: with a fixture, pull and status include the extra
repo; a missing one is reported and the exit code is unchanged.

## TF16.4 — Docs, spec and notes

**Description**:

- `process/02-doc/spec.md`, *Cross-package operations*: the forwarding
  targets, `test PKG=`, `dm`, and rosutils in `make pull`.
- `README.md`: commands written as `dm <target>`.
- `process/02-doc/notes.md`: `dm` under the shell-environment note.
- `current.md`: check the "`rosutils` is still uncommitted" line. On the
  Pi its tree was clean on 2026-12-06.
- Tell the user the first-time step for each computer: one manual
  `git pull` in `~/rosutils`, then a new terminal.

**Test**: not feasible for prose.

## TF16.5 — Write the tests

**Description**: Tests for what TF16.1 and TF16.3 say theirs check. Makefile
tests use `make -n` only: **no forwarded target is ever run**, since some
move the robot.

## TF16.6 — Demo on the Pi and the VM

**Description**: Run the feature file's *How to Demo* on both. The Mac, if
it is used for this, is a third run.
