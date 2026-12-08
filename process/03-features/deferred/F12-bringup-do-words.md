# F12 — One launcher, `bringup.launch.py`, driven by `--do` words in a YAML file

> **Replaced by F13 on 2026-12-05, before any work started.** Kept for the record; see `process/03-features/done/F13-activity-launch-files.md`.

**Priority**: High

**Date Created:** 2026-12-05

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Presets, services, options and prefixes, spread over two
launchers, were confusing. This feature replaces all of it with **one
launcher and one small YAML file that the user edits**.

It **replaces F11's presets** and the robot/remote launcher pair. The spec's
*Launch orchestration* items were rewritten for it on 2026-12-05. **F05's
remaining robot runs are done here** (TF12.6), and F05 then closes. The old launchers and their selection code were deleted on
2026-12-05, before this design, so that it started clean.

## What changes

### The command

```bash
bl dome2 bringup.launch.py --do explore --map_name kitchen   # on the Pi
bl dome2 bringup.launch.py --do vm                           # on the VM
bl dome2 bringup.launch.py --options "drivers slam" --map_name test
bl dome2 bringup.launch.py                                   # lists words and options
```

- **One launcher on both computers.** There is no robot launcher and no
  remote launcher. Which computer a word is for is up to the word.
- **`--do "<words>"`** is the normal interface. A bare word can't be used:
  better_launch drops it silently (tested 2026-12-05).
- **`--options "<names>"`** is the rarely used direct route. Full names
  only; no prefixes.
- Given both, or several words, the selection is the union; a name starts
  once.

### The file

`config/do.yaml` holds both levels. Python holds no lists.

```yaml
do:                # --do word → options
  base:    [drivers, battery]
  explore: [drivers, battery, slam, nav2, explorer]
  vm:      [viz, llm, pad_buttons]

options:           # option → the package launch file it includes
  drivers: [dome2, drivers.launch.py]
  slam:    [dome_nav, robot.launch.py, {unit: slam}]
  viz:     [dome_viz, remote.launch.py, {teleop: true}]
```

- **`do` is the user's.** A few words ship by default; the user adds,
  changes and deletes them. The list is not meant to be complete.
- **`options`** changes when a package is added or a launch file is renamed.
- **A rebuild after each edit.** The workspace is built without
  `--symlink-install` (2026-12-05), so the installed copy changes only on
  `colcon build`. Revisit if this feature is picked up: an edit-and-go list
  may want to be read from the source tree instead.
- The file is tracked in git, so both computers share it by `make pull`.

### What the launcher does

1. Reads `do.yaml` and checks it.
2. Expands the words and options to a list of launch files.
3. Includes each one with better_launch. `--map_name` and `--sim_time` reach
   the files that declare them, as before.

A package's own launch file still starts that package's nodes. dome2 starts
no node itself, apart from `drivers.launch.py`.

### Refused before anything starts

- neither `--do` nor `--options` is given (the words and options are listed);
- an unknown word or option;
- a `do.yaml` that can't be read, or with a word that names a missing option
  or a badly formed entry. The message names the entry.

### Not checked any more

- **`--map_name` and `ANTHROPIC_API_KEY` are not checked up front.** dome2 no
  longer knows what an option needs. The package's launch file still
  complains, but other entries may have started by then.
- **Nothing stops a robot word on the VM**, or the same option on both
  computers.

### Later in this feature: no "robot" and "remote" in names

There are still two computers, the Pi and the VM, and the docs still say
which is which. What goes is `robot` and `remote` as *names*: of launch
files and of a registry field.

- **Package launch files are named for what they start**, not where:
  for example `speech.launch.py` and `llm.launch.py` in dome_voice.
- **dome_nav gets one launch file per piece** (`slam`, `nav2`, `explorer`,
  `announcer`), so `unit` disappears from `do.yaml`. This replaces dome_nav's
  open F40.
- **The announcer stops being a separate node.** dome_nav's event emitter,
  used by both `slam_manager` and `explorer_manager`, publishes the spoken
  phrase itself. The `announcer` option and launch file then go. Until that
  step, `announcer` is an ordinary option.
- **Left alone:** dome_nav's `robot_nav`, `robot_explore` and `sim_*` files
  and dome_mission's `mission_explore`, which are blocked on dome_nav I13 or
  belong to F06.
- **`runs_on` leaves the registry.** The tools already ignore it.
- This touches eight other repos, so it comes after the launcher works.

## The two READMEs

- **`README.md`**: how this repo works and how to use it.
- **`stack/README.md`**: how the stack works, how to add a package or make a
  change, and what is defined in dome2 as against a `dome_xxx` repo.

Both are drafted by hand and settled with the user before any code (TF12.0).

## Out of scope

- Drivers and battery as a boot service on the Pi.
- Listing nodes and their parameters directly in the YAML.
- `/cmd_vel` arbitration between the pad, Nav2 and the viz page.

## How to Demo

**Setup**: both computers pulled and built once after `do.yaml` is added.

**Steps**:
1. On the VM: `bl dome2 bringup.launch.py`. It lists the words and options
   and starts nothing.
2. On the VM: `bl dome2 bringup.launch.py --do vm`. The map page opens.
3. On the Pi: `bl dome2 bringup.launch.py --do base`. Drivers and battery
   telemetry start.
4. Edit `config/do.yaml`: add a word `mapping: [drivers, battery, slam]`.
   Without rebuilding, run `--do mapping --map_name demo`. slam starts.
5. Run `--do nosuchword`. It is refused, and the words are listed.

**Expected output**: each word starts exactly the launch files its options
name; an edit to the file takes effect on the next run; a bad word or a bad
file starts nothing.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
