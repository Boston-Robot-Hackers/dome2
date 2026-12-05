# TF12 — One launcher, `bringup.launch.py`, driven by `--do` words in a YAML file

> **Replaced by F13 on 2026-12-05, before any work started.** Kept for the record; see `process/03-features/notdone/F13-activity-launch-files.md`.

**Date Created:** 2026-12-05

Feature: `process/03-features/notdone/F12-bringup-do-words.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF12.0 | Settle `do.yaml` and both READMEs with the user | not done |
| TF12.1 | Read, check and expand `do.yaml` | not done |
| TF12.2 | `bringup.launch.py` | not done |
| TF12.3 | dome2's docs and convention | not done |
| TF12.4 | Sibling packages' docs that name the old commands | not done |
| TF12.5 | Write the tests | not done |
| TF12.6 | Verify on the VM and the robot | not done |
| TF12.7 | Rename package launch files; one file per dome_nav piece | not done |
| TF12.8 | dome_nav speaks its own events; no announcer node | not done |
| TF12.9 | Drop `runs_on` from the registry | not done |
| TF12.10 | Verify again after the renames | not done |

## TF12.0 — Settle `do.yaml` and both READMEs with the user

**Description**: By hand, from the real packages, draft:

- `config/do.yaml`, with the starting words (`base`, `pad`, `explore`,
  `semantic`, `dev`, `vm`) and every option the packages offer today,
  `announcer` included;
- `README.md`: how this repo works and how to use it;
- `stack/README.md`: how the stack works, how to add a package or make a
  change, and what dome2 defines as against a `dome_xxx` repo.

Change them with the user until they are settled. No code before that.

**Test**: none; this is agreed by reading.

## TF12.1 — Read, check and expand `do.yaml`

**Description**: A pure module (no ROS) that loads the file, validates it
once, and turns `--do` words and `--options` names into an ordered list of
launch entries. Every problem in the file or the selection is reported
together, naming the entry.

**Test**: unknown word, unknown option, a word naming a missing option, a
malformed entry and an empty selection each raise; several words give the
union with each option once; the shipped `do.yaml` loads.

## TF12.2 — `bringup.launch.py`

**Description**: The one launcher: `do`, `options`, `map_name`, `sim_time`.
It includes each entry, or logs the refusal after better_launch's banner and
shuts down. It finds `do.yaml` in the installed package.

**Test**: with better_launch mocked, the includes match the entries and a
refusal includes nothing. Run by hand on the VM with a word that starts no
hardware.

## TF12.3 — dome2's docs and convention

**Description**: Put the settled READMEs in place. Bring
`stack/launch_conventions.md` and `stack/launch_inventory.md` in line: one
launcher, `do.yaml`, no presets. The spec's launch items were rewritten when
F12 was written; check them against what was built.
dome2's allowed launch files become `bringup.launch.py` and
`drivers.launch.py`.

**Test**: the convention and stale-reference tests pass for dome2's docs.

## TF12.4 — Sibling packages' docs that name the old commands

**Description**: Replace `bl dome2 robot.launch.py ...` and
`remote.launch.py ...` in the other packages' READMEs, current docs and
launch-file usage comments. Historical records (`done/`, results, history)
stay as written. One commit per repo.

**Test**: `test_no_stale_launch_file_references` passes for every package.

## TF12.5 — Write the tests

**Description**: The test suite for TF12.1 to TF12.3, written once now that
the behaviour is settled, including a check that every option in `do.yaml`
names a launch file that exists and that the README's lists match the file.

**Test**: this step is the tests. The full suite passes.

## TF12.6 — Verify on the VM and the robot

**Description**: The feature's demo, plus the robot runs F05 still owed
(TF05.4 and TF05.7), with the new commands. Results go in
`process/04-tasks/results/TF12-results.md`. Then close F05 as replaced by
F12, with the user's agreement.

**Test**: manual only; launching can move the robot.

## TF12.7 — Rename package launch files; one file per dome_nav piece

**Description**: In the eight packages that have a `robot.launch.py` or
`remote.launch.py`, name launch files for what they start. Split dome_nav's
into `slam`, `nav2`, `explorer` and `announcer`, and close dome_nav's F40 as
replaced. Update `do.yaml`'s `options`, the convention, its test, the
inventory, and dome_nav's spec (*Node placement*, *Launch files*). The
files blocked on dome_nav I13 and the `sim_*` files are left alone. The new
names are agreed with the user first. One commit per repo.

**Test**: the convention test enforces the new naming rule; every option
still resolves to an existing file.

## TF12.8 — dome_nav speaks its own events; no announcer node

**Description**: In dome_nav, the event emitter that `slam_manager` and
`explorer_manager` share publishes each event's phrase on `/announcement`
itself. Delete `event_announcer_node`, its launch file and the `announcer`
option in `do.yaml`. The phrase table and its tests move with the code.

**Test**: in dome_nav, an emitted event with a phrase publishes one
`Announcement`, and one without publishes none. In dome2, `do.yaml` has no
`announcer`.

## TF12.9 — Drop `runs_on` from the registry

**Description**: Remove the field from `stack/packages.yaml`,
`stack_registry.py`, the spec (its registry item and table), the stack README table, and their
tests.

**Test**: the registry tests pass without the field; an entry that still has
it is reported.

## TF12.10 — Verify again after the renames

**Description**: Repeat TF12.6's runs on both computers after pulling and
rebuilding every package. With voice running, a map save and the end of an
exploration are still spoken.

**Test**: manual only.
