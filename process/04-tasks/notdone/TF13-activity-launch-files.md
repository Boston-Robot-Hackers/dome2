# TF13 — One launch file per activity, and base as a boot service

**Date Created:** 2026-12-05

Feature: `process/03-features/notdone/F13-activity-launch-files.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF13.0 | Settle the file table and the README with the user | done (2026-12-05) |
| TF13.1 | Check four better_launch behaviours | done (2026-12-05) |
| TF13.2 | `base.launch.py` and the Pi activity files | done (2026-12-05) |
| TF13.3 | `station.launch.py` | done (2026-12-05) |
| TF13.4 | dome2's docs and convention | done (2026-12-05) |
| TF13.5 | Sibling packages' docs that name the old commands | done (2026-12-05) |
| TF13.6 | Write the tests | done (2026-12-05) |
| TF13.7 | Verify on the VM and the robot, base run by hand | done (2026-12-05) |
| TF13.8 | The boot service for base | written (2026-12-05); not installed |
| TF13.9 | Verify the service on the robot | not done |

## TF13.0 — Settle the file table and the README with the user

**Description**: By hand, from the old presets (`launch_options.py` at
`e58b073`) and the real package launch files, draft:

- the table of dome2 launch files: computer, includes, arguments and
  defaults;
- which combinations get a boolean argument (voice, foxglove, the explorer
  on the VM, any other);
- `README.md`'s launch section, with the commands for each common run.

Change them with the user until they are settled. No code before that.

**Test**: none; this is agreed by reading.

## TF13.1 — Check four better_launch behaviours

**Description**: Each is unverified and the design leans on it. Try each on
the VM with a throwaway launch file that starts no hardware, and record the
result in `process/04-tasks/results/TF13-results.md`:

- how a boolean argument is given on the command line;
- whether `--help` lists a file's arguments from its signature and
  docstring;
- what happens to the rest of a launch when an included file raises;
- whether a `launch_this(ui=True)` file runs without a terminal, as it must
  under systemd.

If one fails, bring the change to the design back to the user before going
on.

**Test**: manual; these are observations of a third-party tool.

## TF13.2 — `base.launch.py` and the Pi activity files

**Description**: `base`, `explore`, `semantic`, `pad` and `dev`, as settled
in TF13.0. Each is a plain list of includes. The refusal for a missing
required argument (log after the banner, shut down) is a small function in a
dome2 module, used by the files that need it.

**Test**: with better_launch mocked, each file's includes match its table
row; each boolean adds or removes its includes; a missing `map_name`
includes nothing; no activity file includes drivers or battery.

## TF13.3 — `station.launch.py`

**Description**: The VM file, as settled in TF13.0. `map_name` is required
only when the explorer is on.

**Test**: as TF13.2, with better_launch mocked. Run by hand on the VM.

## TF13.4 — dome2's docs and convention

**Description**: Put the settled README section in place. Bring
`stack/launch_conventions.md`, `stack/launch_inventory.md` and
`stack/README.md` in line: dome2's allowed launch files are `drivers`,
`base` and the activity files; no presets or options; activity files never
start drivers. The package-level file-name rule is unchanged. Fix the stale
usage comment in `drivers.launch.py` and the launch command in `CLAUDE.md`. The spec's launch items were rewritten
when F13 was written; check them against what was built.

**Test**: the convention and stale-reference tests pass for dome2's docs.

## TF13.5 — Sibling packages' docs that name the old commands

**Description**: Replace `bl dome2 robot.launch.py ...` and
`remote.launch.py ...` in the other packages' READMEs, current docs and
launch-file usage comments (eight packages, 36 files on 2026-12-05).
Historical records (`done/`, results, history) stay as written. No launch
file is renamed. One commit per repo.

**Test**: `test_no_stale_launch_file_references` passes for every package.

## TF13.6 — Write the tests

**Description**: The test suite for TF13.2 to TF13.4, written once now that
the behaviour is settled. It includes a check that the README's table lists
exactly the files in `launch/`, and that every include names a launch file
that exists, skipping a package that is not installed.

**Test**: this step is the tests. The full suite passes.

## TF13.7 — Verify on the VM and the robot, base run by hand

**Description**: The feature's demo steps 2 to 5 with `base.launch.py` in
its own terminal, plus the robot runs F05 still owed (TF05.4 and TF05.7),
with the new commands. Results go in the results file. Then close F05 as
replaced by F13, with the user's agreement.

**Test**: manual only; launching can move the robot.

## TF13.8 — The boot service for base

**Description**: A systemd unit file in this repo that sources the workspace
and runs `base.launch.py`, plus `make` targets to install it, restart it and
show its log. The README says to restart it after a pull and rebuild, and
not to run `base.launch.py` by hand while it is active. The user runs the
install, which needs `sudo`.

**Test**: the unit file names a launch file that exists and the `make`
targets appear in `make help`. Behaviour is checked in TF13.9.

## TF13.9 — Verify the service on the robot

**Description**: Install the unit on the Pi and reboot. Base comes up
without a login; an activity file then starts with no second driver;
`make` restarts it cleanly after a rebuild. Results go in the results file.

**Test**: manual only; it needs the Pi and a reboot.
