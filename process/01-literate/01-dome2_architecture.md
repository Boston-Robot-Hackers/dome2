---
version: "2.1"
generated: "2026-12-04"
---

# dome2: A Meta-Package and the better_launch Abstraction

## What dome2 Is

`dome2` contains no publishers, subscribers or nodes. It is **orchestration**: launch files that bring the robot's subsystems up in the right combination.

Think of it as a conductor. The musicians (nodes) live in `dome_control`, `dome_vision_ros`, `dome_voice` and the rest. dome2 decides which of them play.

## better_launch

Stock ROS 2 Python launch files are ceremony: `LaunchDescription`, `DeclareLaunchArgument`, `IncludeLaunchDescription`, substitutions. DOME uses **better_launch**, where a launch file is a decorated function:

```python
from better_launch import BetterLaunch, launch_this

@launch_this(ui=True)
def robot_launch(map_name: str = ""):
    bl = BetterLaunch()
    bl.include("dome_control", "robot.launch.py")
```

- **`@launch_this`** turns the function into the launch entry point. Its **signature is the command line**: each parameter becomes a `--flag`.
- **`ui=True`** brings up a terminal UI that shows each node's state and lets you stop the launch.
- **`bl.include(package, file, **kwargs)`** includes another launch file. Python, XML and YAML launch files all work, which is how dome2 includes `foxglove_bridge_launch.xml` directly.
- **`bl.find(package, file)`** resolves a file in a package's installed `share/` directory.

### A constraint that shapes every signature

better_launch reads the arguments by **parsing the source**, not by running it. Defaults must therefore be literals, and annotations must be types click can build an option from. Chapter 4 shows how the launchers work around that.

## Composition

```mermaid
graph TD
    PRE["--preset<br/>same name on both computers"]
    robot["dome2 robot.launch.py<br/>LAUNCH_FILES"]
    remote["dome2 remote.launch.py<br/>LAUNCH_FILES"]

    drivers["dome2 drivers.launch.py"]
    nav["dome_nav<br/>robot.launch.py"]
    sem["dome_semantic<br/>robot.launch.py"]
    lino["linorobot2_bringup<br/>bringup.launch.py"]
    dc["dome_control<br/>robot.launch.py"]
    dvr["dome_vision_ros<br/>robot.launch.py"]
    dv["dome_voice<br/>robot.launch.py"]
    fox["foxglove_bridge<br/>foxglove_bridge_launch.xml"]
    tel["dome_telemetry<br/>robot.launch.py"]
    pad["dome_pad<br/>robot.launch.py"]
    viz["dome_viz<br/>remote.launch.py"]
    dvl["dome_voice<br/>remote.launch.py"]
    padr["dome_pad<br/>remote.launch.py"]
    navr["dome_nav<br/>remote.launch.py"]

    PRE -->|robot half| robot
    PRE -->|remote half| remote
    robot --> drivers --> lino
    robot -->|"slam, nav2, explorer, announcer"| nav
    robot --> sem
    robot --> dc
    robot --> dvr
    robot --> dv
    robot --> fox
    robot --> tel
    robot --> pad
    remote --> viz
    remote --> dvl
    remote --> padr
    remote -->|"slam, explorer"| navr
```

Each arrow from a launcher is one row of its `LAUNCH_FILES` table, except dome_nav's: its one file per computer serves several rows, told apart by a fixed `unit` argument. **Only one of the targets is a dome2 file**: the driver bringup, because dome2 owns that configuration.

## Robot versus remote

There used to be one launcher and a `DOME_MODE` environment variable. Each wrapper read it and decided what to do on which computer.

Now **the launcher is the mode**:

- `robot.launch.py` lists what *can* run on the Pi.
- `remote.launch.py` lists what *can* run on the remote computer.

A subsystem that can't run on a computer simply isn't in that computer's table. There is no variable to forget and no guard to keep in sync.

Some subsystems can run on either: dome_nav's `slam` and `explorer` are in both tables. **A preset settles which side gets them** (chapter 4). With `--options`, the operator does.

## Where things are checked

`test/test_launch_conventions.py` enforces the convention across every DOME package checked out next to dome2:

- the file header, usage lines and docstrings
- literal defaults
- no cross-package includes outside dome2
- every `LAUNCH_FILES` target exists
- forwarded and per-entry arguments fit the files that receive them
- the README's subsystem tables match `LAUNCH_FILES`
- no doc mentions a deleted launch file

## Observations

1. **The tables depend on other packages' file names.** Renaming a package's launch file breaks dome2. The existence test catches it, but only for packages checked out on that computer.
2. **Forwarding is by name, implicitly.** better_launch hands the launcher's arguments to every included file that declares the same name, so `--map_name` reaches both `slam` and `semantic` with no code in dome2. The price is that a name must mean the same thing in every package; a convention test checks the names and types.
3. **Forwarded arguments are all-or-nothing.** An entry can carry fixed arguments of its own, but not under a name the launcher also declares. So one command can't use a different `map_name` for SLAM and for the semantic map.
4. **`package.xml` serves both computers.** It exec-depends on `dome_telemetry`, which only the robot runs, so `rosdep install` can complain on the remote computer about something nothing there needs.
