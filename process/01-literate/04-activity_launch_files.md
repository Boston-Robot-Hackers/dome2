---
version: "1.5"
generated: "2026-12-15"
covers:
  - launch/explore.launch.py
  - launch/navigate.launch.py
  - launch/semantic.launch.py
  - launch/pad.launch.py
  - launch/dev.launch.py
  - launch/station.launch.py
---

# The Activity Files: explore, navigate, semantic, pad, dev, station

## What These Files Do

An **activity** is what the robot is being used for. Each activity has one launch file, and the file is nothing but the list of package launch files that activity needs.

| File | Computer | Includes | Optional parts |
|---|---|---|---|
| `explore.launch.py` | robot | slam, Nav2, explorer | `--explorer False`, `--camera`, `--goals person`, `--low_obstacles`, `--floor_clutter`, `--voice`, `--foxglove` |
| `navigate.launch.py` | robot | slam in localization mode on a saved map, Nav2, camera | `--low_obstacles`, `--floor_clutter`, `--voice`, `--foxglove` |
| `semantic.launch.py` | robot | slam, vision, semantic map | `--voice`, `--foxglove` |
| `pad.launch.py` | robot | control, voice | `--foxglove` |
| `dev.launch.py` | robot | control, vision | `--foxglove` |
| `station.launch.py` | remote | map view, LLM node, pad buttons | `--viz False`, `--llm False`, `--pad False`, `--explorer True` |

All six assume `base.launch.py` is already running on the robot (chapter 2).

## Why a File per Activity

The alternative is to make "what runs together" **data**: a list of subsystems typed on the command line, or named presets in a table. Data needs an interpreter: a resolver, an ambiguity check, a requirements check, and a test that nothing starts twice.

With about six configurations, writing each one out is shorter than the interpreter would be. The operator also doesn't have to remember which pieces make a working robot: the list of includes *is* the file.

## Anatomy of a File

`explore.launch.py` shows every technique the files use:

```python
@launch_this(ui=True)
def explore_launch(
    map_name: str = "",
    explorer: bool = True,
    camera: bool = False,
    goals: str = "explorer",
    low_obstacles: bool = False,
    floor_clutter: bool = False,
    voice: bool = False,
    foxglove: bool = False,
    sim_time: bool = False,
):
    bl = BetterLaunch()
    if not map_name:
        refuse(bl, "explore.launch.py needs --map_name <name>.")
        return
    if goals not in ("explorer", "person"):
        refuse(bl, f'explore.launch.py: --goals is "explorer" or "person", not {goals!r}.')
        return
    bl.include("dome_nav", "robot.launch.py", unit="slam")
    nav2_args = {"unit": "nav2"}
    if goals == "person":
        nav2_args["goals"] = goals
    bl.include("dome_nav", "robot.launch.py", **nav2_args)
    if explorer:
        bl.include("dome_nav", "robot.launch.py", unit="explorer")
    if camera or low_obstacles or floor_clutter:
        bl.include("dome_vision_ros", "robot.launch.py")
    if low_obstacles:
        bl.include("dome_nav", "robot.launch.py", unit="depth_cloud")
    if floor_clutter:
        bl.include("dome_nav", "robot.launch.py", unit="floor_clutter")
    if voice:
        bl.include("dome_nav", "robot.launch.py", unit="announcer")
        bl.include("dome_voice", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
```

Read top to bottom, it has four parts.

### The signature is the interface

Each parameter is a command-line flag, and the docstring's *Parameters* section is its `--help` text. There is no separate declaration to keep in step.

### The guard comes before the first include

`map_name` and `goals` are checked **before anything starts**. Order matters: if slam were included first and refused later, the operator would be left with half a robot running.

### The body is the composition

The unconditional includes are the activity. Each `if` is an optional part, defaulting to whatever the common case is: the explorer is on unless turned off, the rest are off unless turned on.

### Two optional parts share the camera

The lidar misses whatever is below it, so `explore.launch.py` can add what the camera sees to Nav2's local costmap:

- **`--low_obstacles`** starts the `depth_cloud` unit, which marks things from the camera's depth. The docstring says 4 to 30 cm high.
- **`--floor_clutter`** starts the `floor_clutter` unit, which marks flat things on the floor from the colour image.
- **Either one starts the camera first**, once: `dome_vision_ros`'s launch file is included when `camera or low_obstacles or floor_clutter`, so asking for both does not start it twice. **`--camera True`** starts the camera with neither marking option, for a person watching the picture.

Nav2's local costmap *always* listens for both sources; these flags only decide whether anything is publishing to them. From the Makefile, `LOW` is **on by default** (`dm explore MAP=kitchen` passes `--low_obstacles True`; `LOW=0` turns it off) and `CLUTTER=1` adds floor clutter (chapter 8).

### Who sends the goals

`--goals` picks **Nav2's goal tolerances**, and the right ones depend on who is choosing the goals:

- **`explorer`** (the default): loose tolerances, any heading and 0.5 m. A frontier goal is "somewhere over there", and insisting on the exact spot or heading wastes time. A needless turn on the spot can even graze something beside the robot.
- **`person`**: 0.25 m and 0.25 rad. A person who clicks a spot and an arrow in rviz means them.

`nav2_args` only gets a `goals` key for `person`, so dome_nav's own default stays in charge otherwise. `dm slam` is this file with `--explorer False --camera True --goals person`: mapping by hand, with goals clicked in rviz.

### Two arguments are never mentioned again

`map_name` is tested but never passed to an include, and `sim_time` is not used at all. better_launch forwards every argument of this file to every file it includes, and dome_nav declares both names (chapter 1). Declaring them here is what puts them on the command line.

## Refusing

The one piece of code the files share is `dome2/launch_refusal.py`:

```python
BOX_RULE = "*" * 72

def refuse(bl, reason: str) -> None:
    bl.logger.error(f"\n{BOX_RULE}\nNothing launched: {reason}\n{BOX_RULE}")
    bl.shutdown("nothing launched")
```

A few lines, each there for a reason:

- **It can't `sys.exit`.** Under better_launch's UI the launch function runs in a worker thread. `sys.exit` there would end only that thread, not the launch.
- **It can't ask.** The UI owns the terminal, so an `input()` prompt hangs the launch.
- **It logs after `BetterLaunch()` is built.** The constructor prints better_launch's banner. Logging afterwards makes the reason the last thing on screen, and the box of stars makes it findable.
- **`bl.shutdown` makes the UI quit on its own.** The caller then just returns.

A refusal through `bl` exits with status 0, so a script can't tell it from success. That matters only if the files are ever scripted.

### Why not just raise?

An exception in a launch file also stops the whole launch: better_launch shuts down with exit status 1. That is what happens when an *included* file refuses, for example dome_semantic without a map name. But it prints a traceback, and the reason is buried in it. `refuse` is for the mistakes an operator makes daily, where the message should be one readable line.

## station.launch.py: Defaults the Other Way

The remote computer's file inverts the pattern. Its three parts are **on by default** and each has a flag to turn it off:

```python
if explorer and not map_name:
    refuse(bl, "station.launch.py --explorer True needs --map_name <name>.")
    return
if viz:
    bl.include("dome_viz", "remote.launch.py", teleop=True, sim_time=sim_time)
if llm:
    bl.include("dome_voice", "remote.launch.py")
if pad:
    bl.include("dome_pad", "remote.launch.py")
if explorer:
    bl.include(
        "dome_nav",
        "remote.launch.py",
        unit="explorer",
        map_name=map_name,
        sim_time=sim_time,
    )
```

- **One command does the usual thing.** `bl dome2 station.launch.py` is the remote half of every run in the README.
- **The requirement is conditional.** `map_name` is needed only when the explorer is on, so the guard tests both.
- **`teleop=True` is a fixed argument**, a real Python `bool`, because include values are not converted from strings.
- **`sim_time` and `map_name` are passed explicitly**, unlike in the robot's activity files. better_launch forwards the *top-level* file's arguments (chapter 1), and station is not always the top: `vm_sim.launch.py` includes it, and `vm_sim` has no `sim_time`. Passing them by hand makes station behave the same either way.
- **`--sim_time True` means the Gazebo sim**, where the page's arrows drive the simulated robot. A bag replay goes through dome_viz's own `replay` target (`dm replay BAG=...` forwards to it), which adds `--replay True` and so turns the arrows off.

## navigate.launch.py: Driving on a Saved Map

`navigate.launch.py`, run by `dm nav2`, takes a saved map and drives on it, **without changing it**:

```python
bl.include("dome_nav", "robot.launch.py", unit="slam_localize")
bl.include("dome_nav", "robot.launch.py", unit="nav2", goals="person")
bl.include("dome_vision_ros", "robot.launch.py")
```

- **`slam_localize`** puts slam_toolbox in its *localization mode* on the saved map. It matches scans against the map but **never changes the saved file**.
- **Nav2 always gets `goals="person"`**, because the goals always come from rviz's "2D Goal Pose".
- **The camera always starts.** `--low_obstacles` and `--floor_clutter` add their units as in `explore.launch.py`. There is no `--camera` flag, because there is nothing to turn off.

### The pose problem

Localization has to start *somewhere*. slam_toolbox assumes the robot is at the **map's (0, 0)**, which is where odometry was zero, usually where base last started. That is rarely where the robot stands, and it can even lie outside the map.

**A wrong start pose stays wrong, with no warning.** So the person must set the pose in rviz ("2D Pose Estimate", which publishes `/initialpose`) before the first goal. The file's docstring says this in bold, and `dm nav2` prints it before it launches.

## Splitting the Explorer

Running the explorer off the robot is the one configuration that spans both computers:

```bash
bl dome2 explore.launch.py --map_name kitchen --explorer False     # robot
bl dome2 station.launch.py --explorer True --map_name kitchen      # remote
```

```mermaid
sequenceDiagram
    participant R as robot: explore.launch.py
    participant V as remote: station.launch.py
    R->>R: slam, Nav2
    V->>V: explorer (plus map view, LLM, pad buttons)
    V-->>R: Nav2 goals over DDS
    R-->>V: /map, TF, goal results
```

The two flags must agree, and nothing checks that they do. Forget `--explorer False` and two explorers send goals to one Nav2.

## Testing a File Without Launching It

Launching can move the robot, so the tests never do. `test/test_activity_launch.py` swaps `BetterLaunch` for a stand-in that only records:

```python
class RecordingLaunch:
    def include(self, package, launch_file, **fixed_args):
        self.includes.append((package, launch_file, fixed_args))

    def shutdown(self, reason):
        self.shutdown_reasons.append(reason)
```

Because a launch file is an ordinary function, the test calls it with ordinary arguments and compares the recorded list:

```python
("explore", {"explorer": False}, [SLAM, NAV2]),
("explore", {"voice": True}, [SLAM, NAV2, EXPLORER, ANNOUNCER, SPEECH]),
```

This is the *test double* technique in its plainest form, a **spy**: it replaces the collaborator and remembers the calls. It works here because the launch files do nothing *but* call their collaborator.

- A refusal is checked by its effect, **no includes and one shutdown**, never by the wording of the message.
- `test_no_activity_starts_base` turns every boolean on and checks that nothing base starts appears.

## Observations

1. **The optional parts repeat.** The `voice` and `foxglove` blocks are copied into three or four files. A helper would remove six lines and hide the composition, which is the thing the files exist to show. Worth revisiting if a fifth optional part appears.
2. **Split exploration relies on two flags agreeing.** A check in `station.launch.py` that no explorer is already on the graph would catch the double start.
3. **The launch files do not check the computer.** A robot file run by hand with `bl` starts on the remote computer without complaint; only `dm` refuses (chapter 8). A one-line hostname check per file would close that, at the cost of naming hosts in code.
4. **Nothing checks that base is up** (chapter 2).
5. **`--voice True` beside `pad.launch.py` starts voice twice.** The README forbids it; the files can't see each other.
6. **A refusal exits 0.** Returning a failing status would need better_launch to carry the shutdown reason into the process exit code.
