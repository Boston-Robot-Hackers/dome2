# F13 — One launch file per activity, and base as a boot service

**Priority**: High

**Date Created:** 2026-12-05

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The conventional ROS 2 bringup layout, written with
better_launch. dome2 holds **a few fixed launch files, one per activity**.
Each is a short list of includes. There is no selection language: no presets,
no `--options`, no `do.yaml`.

It **replaces F12** (deferred, never started) and **F11's presets**. The old
launchers and their selection code were deleted on 2026-12-05. **F05's
remaining robot runs are done here** (TF13.7), and F05 then closes.

## What changes

### The commands

```bash
# Pi: base is already running, started at boot
bl dome2 explore.launch.py --map_name kitchen
bl dome2 pad.launch.py
# VM
bl dome2 station.launch.py
```

`ls launch/` is the list of what can be run. Each file's help lists its
arguments.

### The files

| File | Computer | Includes | Arguments |
|---|---|---|---|
| `base.launch.py` | Pi | drivers, battery, pad driving | `bluetooth` |
| `explore.launch.py` | Pi | slam, nav2, explorer | `map_name` (required), `explorer` |
| `semantic.launch.py` | Pi | slam, vision, semantic | `map_name` (required) |
| `pad.launch.py` | Pi | control, speech | none |
| `dev.launch.py` | Pi | control, vision | none |
| `station.launch.py` | VM | viz, llm, pad buttons | `viz`, `llm`, `pad`, `explorer`, `map_name` |

- `drivers.launch.py` stays; `base.launch.py` includes it.
- **Optional parts are boolean arguments**: for example `--voice` (speech and
  the announcer) and `--foxglove` on the Pi files, and `--explorer false` on
  `explore.launch.py` when the explorer runs on the VM.
- `sim_time` is forwarded where the included files take it.
- **The table is a starting point.** The exact includes and arguments are
  settled with the user in TF13.0, from the old presets and the real package
  files.

### Each file is plain Python

- A list of `bl.include(package, file, ...)` calls, with `if` on its boolean
  arguments. No table, no lookup, no shared launcher.
- **Arguments are declared in the file that uses them**, in its signature and
  docstring.
- **A required argument is checked on the first line**, before any include.
  A missing `--map_name` starts nothing: the reason is logged after
  better_launch's banner and the launch shuts down.
- The one shared piece of code is that refusal, a few lines in a dome2
  module.

### Base is a boot service on the Pi

- A systemd unit, kept in this repo, runs `base.launch.py` at boot.
- **No other launch file includes drivers, battery or pad driving.** They
  assume base is up.
- **The pad drives whenever base is up** (user, 2026-12-05): if the map
  page's arrows can drive, so can the pad. One operator, so no `/cmd_vel`
  arbitration is needed. `pad.launch.py` keeps what the pad's buttons need.
- This is what prevents a double start of the drivers: systemd runs one copy.
- `make` targets install the unit and restart it (after a pull and rebuild).
  Installing needs `sudo` and is done by the user.
- **Until the unit is installed**, base is run by hand in its own terminal.
  The launch files don't depend on how base was started.

### Rules for the operator

- **One activity per computer at a time.** The files are complete, not
  layers: `explore` and `semantic` both start slam.
- A combination that is really used gets a boolean argument on one file, not
  a second terminal. Which ones is settled in TF13.0.

### Not checked

- **Nothing stops a Pi file being run on the VM.** The file table says which
  computer each is for.
- Nothing checks that base is running before an activity starts.

## Sibling packages

- **Docs only.** Their READMEs, current docs and usage comments name
  `bl dome2 robot.launch.py` and `remote.launch.py`; these change to the new
  file names.
- **Their launch files are not renamed and no node changes.** dome2's files
  include today's `robot.launch.py` and `remote.launch.py`, with dome_nav's
  `unit` argument.

## Out of scope

- Renaming package launch files for what they start, and one file per
  dome_nav piece. A later dome2 feature.
- Folding the announcer into dome_nav's event emitter. A dome_nav feature.
- Dropping `runs_on` from the registry.
- A check of which computer a file is run on.
- `/cmd_vel` arbitration between the pad, Nav2 and the viz page: one
  operator, so not needed.

## How to Demo

**Setup**: both computers pulled and built. Base running on the Pi, by the
service or by hand.

**Steps**:
1. On the Pi: `systemctl status dome-base`. It is active, and
   `ros2 node list` shows the driver and battery nodes.
2. On the VM: `bl dome2 station.launch.py`. The map page opens.
3. On the Pi: `bl dome2 explore.launch.py`. It is refused for want of
   `--map_name`, and nothing starts.
4. On the Pi: `bl dome2 explore.launch.py --map_name demo`. slam, Nav2 and
   the explorer start; no second driver starts.
5. On the Pi: `bl dome2 explore.launch.py --help`. The arguments are listed.

**Expected output**: each file starts exactly the includes in its table row;
a missing required argument starts nothing; the drivers run once.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
