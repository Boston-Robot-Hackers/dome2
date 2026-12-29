# DOME Launch File Conventions

The rules every DOME launch file follows. They were decided in F05
(2026-11-17); dome2's own files were redone in F13 (2026-12-05).
`test/test_launch_conventions.py` checks the ones a test can check.

See [`launch_inventory.md`](launch_inventory.md) for every launch file and
its status.

## Two levels

- **A DOME package's launch files start only its own nodes.** They may also
  start or include outside (non-DOME) packages they need, such as
  `slam_toolbox`, `nav2_bringup` or `tf2_ros`.
- **They never include another DOME package.**
- **Anything that combines DOME packages is global and lives in dome2.**
  That covers dome2's activity files and the sim (F06).

## File names

- **Package level:** `robot.launch.py` if the package runs on the robot,
  `remote.launch.py` if it runs on the remote computer. Nothing else.
- **dome2:** one file per activity, named for the activity
  (`explore.launch.py`, `station.launch.py`), plus `base.launch.py` and
  `drivers.launch.py`, because dome2 owns the driver bringup. See *dome2's
  launch files*.
- **Variants are arguments, not files.** A choice of what to start, config
  or sim time is a launch argument (e.g. `dome_nav`'s `--unit slam`), never a
  second file.

### Known exceptions

`test/test_launch_conventions.py` skips these. Its `KNOWN_EXCEPTIONS` list
mirrors this section.

These are blocked on `dome_nav` I13 and left untouched until it is fixed:

- `dome_nav`: `robot_nav.launch.py`

## Only demonstrated configurations

A launch file or launch option stays only if the configuration it starts
has been shown to work, with the evidence recorded (in the inventory or a
feature file). Anything else is deleted; git history keeps it.

## better_launch only

- Every DOME launch file uses better_launch (`@launch_this`).
- No DOME launch file imports `launch` or `launch_ros`, or builds a
  `LaunchDescription`.
- Outside packages' own ROS launch files may still be included with
  `bl.include`.

## Arguments

better_launch reads launch arguments by parsing the source, and hands each
annotation to `click`. So:

- **Literal defaults only.** `map_name: str = ""`, never a name such as
  `DEFAULT_MAP` or a call such as `os.environ.get(...)`. Read the
  environment in the body instead.
- **Plain types only.** `str`, `bool`, `int`, `float`, or a `Literal[...]`.
  No unions such as `str | None`.
- **Every argument is documented** in the entry function's docstring.

## dome2's launch files

Redone 2026-12-05 (F13). It replaces the two top-level launchers, their
`--preset` / `--options` selection and the `LAUNCH_FILES` tables.

| File | Computer | Includes |
|---|---|---|
| `base.launch.py` | robot | `drivers.launch.py`, battery telemetry, pad driving, mission, speech output (dome_voice `speak`) |
| `explore.launch.py` | robot | slam, Nav2, explorer; vision with `--camera` (F21: `dm slam` runs it with the explorer off; every `dm` target that runs it passes `--detector False`, F28); discovery with `--discovery` (F26: `dm discover`), and with `--naming` (default) the model server, which sends object crops to Roboflow |
| `navigate.launch.py` | robot | slam_toolbox localization on a saved map, Nav2, vision (F21: `dm nav2`, with `--detector False`, F28) |
| `semantic.launch.py` | robot | slam, vision, semantic map |
| `pad.launch.py` | robot | voice input (dome_voice `listen`) |
| `dev.launch.py` | robot | vision |
| `station.launch.py` | remote | map view, LLM node, pad buttons |
| `vm_sim.launch.py` | remote | the simulated robot in Gazebo (F06) |

- **One file per activity.** Each is a plain list of `bl.include` calls
  that point **directly** at package-level files, with `if` on its boolean
  arguments. There is no table, no selection code and no wrapper file.
- **A new activity is a new file.** An optional part of an existing
  activity is a boolean argument on its file.
- **Base runs first and once.** `base.launch.py` starts the drivers,
  battery telemetry, the pad's driving (dome_pad's `robot.launch.py`), the
  mission node (dome_mission) and speech output (dome_voice's `speak` unit,
  F18), and stays up. Voice input is not base's: `pad.launch.py` starts it.
  **No other file includes what base starts**, so activities can't start the
  drivers twice. The pad drives in every activity.
- **Base includes only what always starts.** A failed include stops the
  whole launch, base's drivers with it.
- **A required argument is checked before any include.** A file that needs
  `--map_name` and doesn't get it logs why, boxed, and shuts down with
  nothing started (`dome2.launch_refusal`).
- **No prompts.** better_launch's UI owns the terminal, so a question asked
  under it hangs the launch.
- **Arguments are forwarded.** better_launch's `include` passes a file's
  arguments to every file it includes, and a better_launch file keeps only
  the names its entry function declares. That is how `--map_name` and
  `--sim_time` reach the packages.
  - **A forwarded name means the same thing everywhere**: the same type in
    the dome2 file and in every included file that declares it.
  - Non-better_launch targets (XML, stock ROS launch) receive the same
    arguments as launch arguments and ignore the ones they don't declare.
- **Fixed arguments go on the include**, where they win over the forwarded
  ones, so one package file can serve several pieces:

  ```python
  bl.include("dome_nav", "robot.launch.py", unit="slam")
  bl.include("dome_nav", "robot.launch.py", unit="nav2")
  ```

  A fixed argument must be declared by its target with a matching Python
  type: include values are passed as-is, not converted by click.
- **Boolean arguments take a value**: `--explorer False`, not a bare flag.

## Placement: robot or remote

Where a node runs is part of its design: robot only, remote only, or either.

- **Each dome2 file is written for one computer.** The table above and
  dome2's README say which. Nothing checks it.
- A piece that can run on either computer (dome_nav's explorer) is a boolean
  on a file for each: `--explorer False` on the robot's `explore.launch.py`
  and `--explorer True` on `station.launch.py`.
- A robot-only piece (e.g. a safety stop) appears only in robot files.
- **What may run together** is in dome2's README. One of `explore`,
  `semantic` and `dev` at a time; `pad` may run beside `explore` or
  `semantic`.
- **Double starts are the operator's responsibility**, apart from the
  drivers. Two files that include the same piece, on one computer or on
  both, start it twice; nothing guards against it.

## Entry function

- The `@launch_this` entry function is named after its file:
  `robot_launch` in `robot.launch.py`, `explore_launch` in
  `explore.launch.py`, `drivers_launch` in `drivers.launch.py`.

## Header and docstring

Every launch file has:

- the style-guide file header (module name and description, `Author`,
  `Version`, `Created`, `Updated`, license); the pre-commit hook stamps
  `Version`, `Created` and `Updated`
- usage examples in the header comment
- a docstring on the entry function

## Runtime behaviour

- **Lifecycle nodes must reach `active`.** Use
  `lifecycle_target=LifecycleStage.ACTIVE`. For an outside launch that
  activates its own node, such as `slam_toolbox`, check and activate it if
  needed; on Kilted it sometimes stays `inactive`.
- **Missing hardware.** A package launch file whose hardware is missing should say so
  and skip, not crash half-way (spec). dome_voice doesn't do this
  yet.
- **Never publish `/cmd_vel`.** dome2's base runs `twist_mux`, the only
  publisher of `/cmd_vel`, so the map page's Stop can block every source.
  A node that drives publishes on its own `/cmd_vel_<source>` topic, and
  that topic gets an entry in dome2's `config/twist_mux.yaml`. For an
  outside node that publishes `/cmd_vel`, remap it in the package's launch
  file: `-r /cmd_vel:=/cmd_vel_<source>`.
- **Clean stop.** Every node `main()` treats `ExternalShutdownException` like
  `KeyboardInterrupt`, then calls `destroy_node()` and
  `rclpy.try_shutdown()`, so stopping a launch prints no traceback.
