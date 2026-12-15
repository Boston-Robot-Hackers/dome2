---
version: "3.3"
generated: "2026-12-15"
covers: []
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

They come from how better_launch works, not from ROS 2:

- **Defaults must be literals, and types must be plain.** better_launch reads the arguments by **parsing the source**, not by running it, and hands each annotation to `click`.
- **A boolean takes a value.** `--explorer False`, never a bare `--explorer` or `--no-explorer`.
- **The UI needs a terminal.** A `ui=True` file exits at once when there is none. Under systemd, `BL_UI=false` turns the UI off (chapter 2).

## Composition

```mermaid
graph TD
    base["base.launch.py"]
    explore["explore.launch.py"]
    navigate["navigate.launch.py"]
    semantic["semantic.launch.py"]
    padf["pad.launch.py"]
    dev["dev.launch.py"]
    station["station.launch.py<br/>(remote computer)"]
    vmsim["vm_sim.launch.py<br/>(remote computer, domain 42)"]

    drivers["dome2 drivers.launch.py"]
    lino["linorobot2_bringup"]
    tel["dome_telemetry robot"]
    nav["dome_nav robot<br/>unit = slam | slam_localize | nav2 | explorer<br/>| announcer | depth_cloud | floor_clutter"]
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
    base --> pad
    explore --> nav
    navigate --> nav
    navigate --> dvr
    semantic --> nav
    semantic --> dvr
    semantic --> sem
    padf --> dc
    padf --> dv
    dev --> dc
    dev --> dvr
    station --> viz
    station --> llm
    station --> padr
    station -.->|"--explorer True"| navr
    vmsim -->|"sim=True"| nav
    vmsim --> station
```

Each arrow is one `bl.include` line. The optional includes (`--voice`, `--foxglove`, `explore`'s `--camera`, and the `--low_obstacles` and `--floor_clutter` of `explore` and `navigate`) are left out of the picture.

**Only two targets are dome2 files**: the driver bringup, because dome2 owns that configuration, and station, which the simulation includes whole (chapter 6). Gazebo itself is not an include: `vm_sim` starts it inline. Every other arrow points straight at a package's own `robot.launch.py` or `remote.launch.py`, with no wrapper in between.

## Arguments Travel by Name

`bl.include` passes the **top-level** file's arguments to the included file: the arguments of the file you named on the `bl` command line, with every default filled in. A better_launch target keeps the names its entry function declares and drops the rest.

So `explore.launch.py` never mentions `map_name` in an include:

```python
bl.include("dome_nav", "robot.launch.py", unit="slam")
```

`--map_name kitchen` reaches dome_nav anyway, because both files declare `map_name`. The keyword argument, `unit="slam"`, is a *fixed* argument: it is set by the file, not the operator, and wins over a forwarded one.

### Top-level, not the parent

The pass-through comes from one class attribute, set once when the top-level file starts (`better_launch/wrapper.py:325`) and read by every include at any depth (`launcher.py:2220`):

```python
# better_launch, simplified
BetterLaunch._launch_func_args = dict(kwargs)   # the top file's args, defaults included
...
include_args = {}
if pass_launch_func_args:
    include_args.update(self.launch_args)       # always the top file's
include_args.update(**kwargs)                   # then the fixed ones
```

This matters only when a file that includes others is **itself included**. `station.launch.py` is that file, because `vm_sim.launch.py` includes it:

```mermaid
graph TD
    top["vm_sim.launch.py<br/>world_name, map_name, slam,<br/>nav2, explorer=True, gui, station"]
    st["station.launch.py<br/>viz, llm, pad, explorer, map_name, sim_time"]
    viz["dome_viz remote<br/>sim_time, teleop, replay"]
    top -->|"pass_launch_func_args=False<br/>sim_time=True"| st
    st -->|"sim_time=sim_time<br/>(explicit)"| viz
```

Left alone, the pass-through would do two wrong things:

- **A second explorer.** `vm_sim`'s `explorer=True` would reach station's own `explorer` argument, and station would start one.
- **Wall time on the page.** Station's includes would get `sim_time` from the top file, and `vm_sim` has none. The page, voice and pad would ignore `/clock`.

So `vm_sim` includes station with `pass_launch_func_args=False`, and **station passes `sim_time` and `map_name` to its own includes explicitly**. Station then behaves the same whether it is the top file or not.

### The rules the tests enforce

- **A fixed argument must be declared by its target, with a matching Python type.** Include values are passed as they are, not converted by click, so `teleop="true"` would arrive as a string.
- **A forwarded name must have the same type in both files.** An include with `pass_launch_func_args=False` forwards nothing, so only its fixed arguments are checked; the test treats that keyword as an option of `include`, not an argument of the target.

## Robot versus Remote

**Each file is written for one computer**, and its header and the README say which.

A piece that can run on either, dome_nav's explorer, is a boolean on a file for each: `--explorer False` on the robot's `explore.launch.py` and `--explorer True` on `station.launch.py`.

The launch files don't check which computer they run on, a deliberate trade for simplicity. `dm` does check, through `DOME_MODE` (chapter 8).

## Where Things Are Checked

`test/test_launch_conventions.py` enforces the convention, statically, across every DOME package checked out next to dome2:

- the file header, usage lines and docstrings
- literal defaults and plain types
- no cross-package includes outside dome2
- every dome2 include names a launch file that exists
- fixed and forwarded arguments fit the files that receive them
- only `base.launch.py` includes the drivers
- the README's table lists exactly the files in `launch/`
- no doc mentions a launch file that does not exist

`test/test_activity_launch.py` runs each entry function against a recording stand-in for `BetterLaunch` and checks the include list (chapter 4).

## Observations

1. **The includes depend on other packages' file names.** Renaming a package's launch file breaks dome2. The existence test catches it, but only for packages checked out on that computer.
2. **Forwarding is implicit.** Nothing in `explore.launch.py` shows that `map_name` reaches dome_nav; you have to know the rule. A linter complaining about the unused parameter would be wrong.
3. **Forwarded arguments are all-or-nothing.** One command can't use a different `map_name` for SLAM and for the semantic map.
4. **Every file receives every argument.** `linorobot2_bringup` and the Foxglove XML are handed names they never declared. They ignore them, but the names show up in their logs.
5. **`package.xml` serves both computers.** It exec-depends on `dome_telemetry` and `dome_pad`; the first runs only on the robot, so `rosdep install` can complain on the remote computer about something nothing there needs.
