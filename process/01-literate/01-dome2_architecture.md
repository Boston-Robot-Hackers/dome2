---
version: "3.0"
generated: "2026-12-05"
---

# dome2: A Meta-Package and the better_launch Abstraction

## What dome2 Is

`dome2` contains no publishers, subscribers or nodes. It is **orchestration**: launch files that bring the robot's packages up in the right combination.

Think of it as a conductor. The musicians (nodes) live in `dome_control`, `dome_vision_ros`, `dome_voice` and the rest. dome2 decides which of them play together.

## better_launch

Stock ROS 2 Python launch files are ceremony: `LaunchDescription`, `DeclareLaunchArgument`, `IncludeLaunchDescription`, substitutions. DOME uses **better_launch**, where a launch file is a decorated function:

```python
from better_launch import BetterLaunch, launch_this

@launch_this(ui=True)
def dev_launch(foxglove: bool = False):
    bl = BetterLaunch()
    bl.include("dome_control", "robot.launch.py")
    bl.include("dome_vision_ros", "robot.launch.py")
    if foxglove:
        bl.include("foxglove_bridge", "foxglove_bridge_launch.xml")
```

That is the whole of `dev.launch.py`, less its docstring.

- **`@launch_this`** turns the function into the launch entry point. Its **signature is the command line**: each parameter becomes a `--flag`, and the docstring becomes `--help`.
- **`ui=True`** brings up a terminal UI that shows each node's state and lets you stop the launch.
- **`bl.include(package, file, **kwargs)`** includes another launch file. Python, XML and YAML launch files all work, which is how dome2 includes `foxglove_bridge_launch.xml` directly.
- **`bl.find(package, file)`** resolves a file in a package's installed `share/` directory.

### Conditions are plain Python

In stock ROS 2 launch, an optional part needs an `IfCondition` wrapped around a substitution, because the launch description is built before the arguments are known. In better_launch the function *runs* with the argument values, so an optional part is an `if`.

This is what makes one-file-per-activity cheap: a variant costs two lines, not a new file.

### Three constraints that shape every file

Each was checked by experiment on 2026-12-05 (`process/04-tasks/results/TF13-results.md`):

- **Defaults must be literals, and types must be plain.** better_launch reads the arguments by **parsing the source**, not by running it, and hands each annotation to `click`.
- **A boolean takes a value.** `--explorer False`, never a bare `--explorer` or `--no-explorer`.
- **The UI needs a terminal.** A `ui=True` file exits at once when there is none. Under systemd, `BL_UI=false` turns the UI off (chapter 2).

## Composition

```mermaid
graph TD
    base["base.launch.py"]
    explore["explore.launch.py"]
    semantic["semantic.launch.py"]
    padf["pad.launch.py"]
    dev["dev.launch.py"]
    station["station.launch.py<br/>(remote computer)"]

    drivers["dome2 drivers.launch.py"]
    lino["linorobot2_bringup"]
    tel["dome_telemetry robot"]
    nav["dome_nav robot<br/>unit = slam | nav2 | explorer | announcer"]
    sem["dome_semantic robot"]
    dc["dome_control robot"]
    dvr["dome_vision_ros robot"]
    dv["dome_voice robot"]
    pad["dome_pad robot"]
    viz["dome_viz remote"]
    llm["dome_voice remote"]
    padr["dome_pad remote"]
    navr["dome_nav remote<br/>unit = explorer"]

    base --> drivers --> lino
    base --> tel
    explore --> nav
    semantic --> nav
    semantic --> dvr
    semantic --> sem
    padf --> dc
    padf --> dv
    padf --> pad
    dev --> dc
    dev --> dvr
    station --> viz
    station --> llm
    station --> padr
    station -.->|"--explorer True"| navr
```

Each arrow is one `bl.include` line. The optional includes (`--voice`, `--foxglove`) are left out of the picture.

**Only one target is a dome2 file**: the driver bringup, because dome2 owns that configuration. Every other arrow points straight at a package's own `robot.launch.py` or `remote.launch.py`, with no wrapper in between.

## Arguments Travel by Name

`bl.include` passes **all** of the including file's arguments to the included file. A better_launch target keeps the names its entry function declares and drops the rest.

So `explore.launch.py` never mentions `map_name` in an include:

```python
bl.include("dome_nav", "robot.launch.py", unit="slam")
```

`--map_name kitchen` reaches dome_nav anyway, because both files declare `map_name`. The keyword argument, `unit="slam"`, is a *fixed* argument: it is set by the file, not the operator, and wins over a forwarded one.

Two rules keep this safe, and a test enforces each:

- **A fixed argument must be declared by its target, with a matching Python type.** Include values are passed as they are, not converted by click, so `teleop="true"` would arrive as a string.
- **A forwarded name must have the same type in both files.**

## Robot versus Remote

There used to be a `DOME_MODE` environment variable, then a launcher per computer. Now **each file is written for one computer**, and its name and the README say which.

A piece that can run on either, dome_nav's explorer, is a boolean on a file for each: `--explorer False` on the robot's `explore.launch.py` and `--explorer True` on `station.launch.py`.

Nothing stops the operator running a robot file on the remote computer. That was a deliberate trade for simplicity.

## Where Things Are Checked

`test/test_launch_conventions.py` enforces the convention, statically, across every DOME package checked out next to dome2:

- the file header, usage lines and docstrings
- literal defaults and plain types
- no cross-package includes outside dome2
- every dome2 include names a launch file that exists
- fixed and forwarded arguments fit the files that receive them
- only `base.launch.py` includes the drivers
- the README's table lists exactly the files in `launch/`
- no doc mentions a deleted launch file

`test/test_activity_launch.py` runs each entry function against a recording stand-in for `BetterLaunch` and checks the include list (chapter 4).

## Observations

1. **The includes depend on other packages' file names.** Renaming a package's launch file breaks dome2. The existence test catches it, but only for packages checked out on that computer.
2. **Forwarding is implicit.** Nothing in `explore.launch.py` shows that `map_name` reaches dome_nav; you have to know the rule. A linter complaining about the unused parameter would be wrong.
3. **Forwarded arguments are all-or-nothing.** One command can't use a different `map_name` for SLAM and for the semantic map.
4. **Every file receives every argument.** `linorobot2_bringup` and the Foxglove XML are handed names they never declared. They ignore them, but the names show up in their logs.
5. **`package.xml` serves both computers.** It exec-depends on `dome_telemetry` and `dome_pad`; the first runs only on the robot, so `rosdep install` can complain on the remote computer about something nothing there needs.
