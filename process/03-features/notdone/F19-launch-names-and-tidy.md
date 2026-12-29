# F19 — Launch files named for what they start, and fewer commands

**Priority**: Medium

**Date Created:** 2026-12-12

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Make the launch files and make targets easier to follow.
Each DOME package's launch file is named for what it starts, not for a
computer. `--unit` goes away. Everything a normal run needs is reachable from
a dome2 activity file, and the overlapping make targets are removed.

### Why

**The user's aim** (2026-12-10): make targets and launch files that are all
useful, not redundant, few enough to keep track of, and easy to remember.

- **`robot` and `remote` don't say what starts.** They are also no longer
  true: the sim runs dome_nav's `robot.launch.py` on the VM.
- **dome_nav's two files overlap.** `remote.launch.py` offers two of the
  units `robot.launch.py` has, and lacks its `sim` and `explore_params`.
- **`--unit` is needed for ordinary drives.** No dome2 file starts
  `depth_cloud` or `floor_clutter`.
- **18 make targets**, some of which overlap.

### Part 1: package launch files

| Package | Today | Becomes | Runs on |
|---|---|---|---|
| dome_nav | `robot`, `remote` with `--unit` | `slam`, `explorer` | either |
| | | `nav2`, `announcer`, `depth_cloud`, `floor_clutter` | robot, or the VM in the sim |
| dome_voice | `robot` | `listen` (`voice_input`), `speak` (`speech_output`) | robot |
| | `remote` | `llm` | remote |
| dome_pad | `robot` | `drive` (rosbridge, teleop, watchdog) | robot |
| | `remote` | `buttons` | remote |
| dome_control | `robot` | `control` | robot |
| dome_vision_ros | `robot` | `vision` | robot |
| dome_semantic | `robot` | `semantic_map` | either |
| dome_telemetry | `robot` | `battery` | robot |
| dome_viz | `remote` | `map_page` | remote |

- Every name above is followed by `.launch.py`.
- **Each file declares only its own arguments.** dome_nav's files keep
  sharing the code in `launch_units.py`.
- **Each file's header says where it runs.** dome2's activity files still
  decide the computer.
- What the nodes do does not change.

> **Note, 2026-12-29:** dome_voice's `robot.launch.py` now takes `--unit listen`
> or `speak` (dome_voice F16, for F18: base speaks, `pad` listens). Part 1
> turns those two units into `listen.launch.py` and `speak.launch.py`.

### Part 2: dome2's activity files

- They include the new files. `explore.launch.py` reads as a list: slam,
  nav2, explorer.
- **`explore.launch.py` gains `--depth` and `--clutter`**, both off by
  default. They start `depth_cloud` and `floor_clutter`, and vision once if
  either is on.
- `station.launch.py` gains `--explore_params`, so the explorer can be tuned
  when it runs on the VM.

> **Note, 2026-12-12:** F20 (`F20-dm-front-door.md`) took over
> Part 3 below, with TF19.5 and decision 6, and reversed its rule: `dm` is
> the front door and starts the runs. Parts 1 and 2 stay
> here. Decision 3 (`--announce`) overlaps F20's `VOICE=1`.

### Part 3: make targets

**The rule: `bl` starts nodes; `make` does everything else.** The exceptions
are `sim` and `sim-explore` (agreed 2026-12-10), and `replay`.

| Today | Proposed |
|---|---|
| `clone`, `pull` | `pull`, which also clones what is missing |
| `base-start`, `base-restart` | `base-restart` |
| `base-status`, `base-log` | `base-log`: the status, then the log |
| `viz-view`, `viz-drive` | dropped; `station.launch.py` does it |
| `viz-stop` | dropped; Ctrl-C stops the station or the replay |
| `viz-replay` | `replay` |
| `status-repos`, `backlog`, `test`, `base-install`, `base-stop`, `check-cmd-vel`, `sim`, `sim-explore` | kept |

That is 12 targets in place of 18, not counting `help`.

### Decisions for the user (TF19.0)

1. **The names in Part 1.**
2. **`--depth` and `--clutter`** as the argument names.
3. **Announcements without the microphone.** `--voice` starts the announcer,
   `listen` and `speak` today. *Recommended:* add `--announce` (announcer and
   `speak`) and leave `--voice` as it is. This also answers F18's TF18.0
   question about the name.
4. **`dev.launch.py`:** *recommended:* keep it; it is the only way to run
   vision without mapping.
5. **A page with no arrows.** Dropping `viz-view` removes it. *Recommended:*
   add `--teleop True|False` to `station.launch.py`, on by default.
6. **The make list in Part 3.** `viz-view` and `viz-drive` refuse to start
   while a bag is replaying; `station.launch.py` has no such check.

#### Answers (user, 2026-12-15)

1. **Names: accepted as listed** in Part 1.
2. **Superseded.** F37 and F20 gave `explore.launch.py` `--low_obstacles`
   and `--floor_clutter`, driven by `dm`'s `LOW=` and `CLUTTER=`. Keep them.
3. **Add `--announce`** (announcer and `speak`); `--voice` stays as it is.
   This also settles F18's TF18.0 name question.
4. **Keep `dev.launch.py`.**
5. **No arrowless page.** `station.launch.py` gets no `--teleop`; the page
   always has the arrows.
6. **Moved to F20** (see the note above Part 3).

### The changeover

**The danger:** base includes dome_telemetry's and dome_pad's files, and one
failed include stops the whole launch, the drivers with it. A robot with a
new dome2 and an old dome_pad would boot without drivers.

**So it is done in three stages, each safe by itself:**

1. Add the new files beside the old ones, in every package.
2. Switch dome2 to the new files, once stage 1 is built on both computers.
3. Delete the old files, once stage 2 has run on both.

### Out of scope

- **Voice and `dome_control` in base, and deleting `pad.launch.py`:** F18.
  `pad.launch.py` can only go once voice is in base. F18 comes after this
  feature and uses the new names.
- **dome_nav's `robot_explore` and `robot_nav` launch files:** dome_nav F36
  retires them. Its planned `localization` unit becomes a file of its own.
- **`dome_mission`'s `mission_explore.launch.py`:** still a known exception.
- **The Nav2 start-up hang** (dome_nav I31). A new file name doesn't fix it.

## How to Demo

**Setup**: both computers pulled and built, base restarted.

**Steps**:

1. `ls ~/ros2_ws/src/dome_*/launch`: the names say what each file starts.
2. Reboot the Pi. The drivers are up, and the pad drives.
3. Pi: `bl dome2 explore.launch.py --map_name f19 --depth True --clutter True`.
   slam, Nav2, the explorer, vision and both obstacle nodes start.
4. VM: `bl dome2 station.launch.py`. The map page, the LLM node and the pad's
   buttons work.
5. VM: `dm sim WORLD=house MAP=f19sim`, then `dm sim-explore`.
6. `dm help` prints the short list.

**Expected output**: every activity works as before, no command needs
`--unit`, and no DOME package has a `robot.launch.py` or `remote.launch.py`.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
