# DOME Launch File Conventions

The rules every DOME launch file follows. They were decided in F05
(2026-11-17). `test/test_launch_conventions.py` (TF05.6) checks the ones a
test can check.

See [`launch_inventory.md`](launch_inventory.md) for every launch file and
its status.

## Two levels

- **A DOME package's launch files start only its own nodes.** They may also
  start or include outside (non-DOME) packages they need, such as
  `slam_toolbox`, `nav2_bringup` or `tf2_ros`.
- **They never include another DOME package.**
- **Anything that combines DOME packages is global and lives in dome2.**
  That covers dome2's `robot.launch.py`, `remote.launch.py`, and the sim
  (F06).

## File names

- **Package level:** `robot.launch.py` if the package runs on the robot,
  `remote.launch.py` if it runs on the remote computer. Nothing else.
- **dome2:** `robot.launch.py` and `remote.launch.py` (top level), plus
  `drivers.launch.py`, because dome2 owns the driver bringup.
- **Variants are arguments, not files.** A choice of what to start, config
  or sim time is a launch argument (e.g. `dome_nav`'s `--unit slam`), never a
  second file.

### Known exceptions

`test/test_launch_conventions.py` skips these. Its `KNOWN_EXCEPTIONS` list
mirrors this section.

These are blocked on `dome_nav` I13 and left untouched until it is fixed:

- `dome_nav`: `robot_nav.launch.py`, `robot_explore.launch.py`
- `dome_mission`: `mission_explore.launch.py`, which also breaks the
  two-level rule

The `dome_nav` `sim_*.launch.py` files are untested and belong to F06.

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

- **Literal defaults only.** `preset: str = ""`, never a name such as
  `DEFAULT_PRESET` or a call such as `os.environ.get(...)`. Read the
  environment in the body instead.
- **Plain types only.** `str`, `bool`, `int`, `float`, or a `Literal[...]`.
  No unions such as `str | None`.
- **Every argument is documented** in the entry function's docstring.

## Top-level launchers (dome2)

- Each launcher declares an ordered `LAUNCH_FILES` table that maps a
  subsystem name to a package and launch file. It points **directly** at
  the package-level file, with no wrapper files in between.
- **Subsystems are chosen** with `--preset` (named common runs, see
  *Presets*), `--options` (subsystem-name prefixes), or both. The selection
  is their union.
- **No prompts.** better_launch's UI owns the terminal, so a question asked
  under it hangs the launch. `--is_interactive` was removed for that
  (2026-12-04, F05's E5).
- **Selection is strict** (F11). The launcher lists the allowed presets and
  subsystems and starts nothing when:
  - a preset or option is unknown or ambiguous (every bad name is reported,
    not just the first);
  - neither `--preset` nor `--options` is given;
  - the presets given have nothing for this computer.
- **Requirements are checked before anything starts** (F11):
  - `slam`, `explorer` and `semantic` need `--map_name`;
  - `voice` on the remote computer needs `ANTHROPIC_API_KEY`.
- **One word: *subsystem*.** What the operator selects is a subsystem,
  whichever package file serves it. "Unit" is only the name of `dome_nav`'s
  own argument.
- **Arguments are forwarded** (`--sim_time`, `--map_name`). The launcher
  only declares them: better_launch's `include` passes the top launcher's
  arguments to every included file, and a better_launch file keeps only the
  names its entry function declares.
  - **A forwarded name means the same thing everywhere.** It must be declared
    by at least one target, with the same type in every target that has it.
    `test_forwarded_args_reach_a_target_with_the_same_type` checks this.
  - **No target may declare `preset` or `options`**, or
    it would receive the launcher's selection arguments.
  - Non-better_launch targets (XML, stock ROS launch) receive the same
    arguments as launch arguments and ignore the ones they don't declare.
- **Per-entry arguments** (F10). An entry may carry a third element, a dict
  of fixed arguments for that subsystem alone, so one package file can serve
  several subsystems:

  ```python
  "slam": ("dome_nav", "robot.launch.py", {"unit": "slam"}),
  "nav2": ("dome_nav", "robot.launch.py", {"unit": "nav2"}),
  ```

  `launch_subsystems` passes them to `bl.include`, where they win over the
  forwarded arguments. `test_per_entry_args_fit_their_target` checks that
  each one:
  - is **declared by its target**, with a **matching Python type** —
    include values are passed as-is, not converted by click;
  - is **not a selection argument** (`preset`, `options`);
  - **doesn't share a name with an argument the launcher declares**, which
    it would silently override for that entry.

## Presets

Added 2026-12-02 (F11). `PRESETS` in `dome2/launch_options.py` is the one
table of common runs. Each preset has a robot half and a remote half, as
option strings.

- **Type the same `--preset` on both computers.** Each launcher takes its own
  half, so the table decides where each node runs.
- **Presets compose.** `--preset "explore-split voice viz"` is the union of
  the three; a subsystem named twice starts once.
- **Two kinds.** An *activity* is what the robot is doing. A *service* is
  orthogonal to it. Combine them; don't add an activity-with-service preset.
- **Nothing is on by default.** Only what is named starts.
- A preset name may be shortened to an unambiguous prefix. An exact name
  wins, so `explore` is not ambiguous with `explore-split`.

| Kind | Preset | Robot | Remote |
|---|---|---|---|
| activity | `pad` | `d c vo p` | `vo p` |
| activity | `explore` | `d sl n e` | none |
| activity | `explore-split` | `d sl n` | `e` |
| activity | `semantic` | `d b sl vi se` | none |
| activity | `dev` | `d c vi` | none |
| activity | `drivers` | `d` | none |
| service | `voice` | `vo a` (speech in and out, nav announcements) | `vo` (LLM node) |
| service | `viz` | none | `vi` |
| service | `foxglove` | `f` | none |
| service | `battery` | `b` | none |

`pad` carries voice itself because button A needs the LLM. `voice` includes
`announcer`, which speaks dome_nav's events through the robot's speech output. The tests in
`test_launch_selection.py` (`TestPresetTable`) check that every token
resolves to one subsystem on its side and that no preset starts a node on
both.

Services can run in their own launch and stay up while an activity is
restarted, e.g. `--preset "voice viz"` in one terminal on the remote
computer and `--preset explore-split` in another.

## Placement: robot or remote

Decided 2026-11-23. Where a node runs is part of its design: robot only,
remote only, or either.

- **`robot.launch.py` offers every sub-launch that *can* run on the robot**;
  **`remote.launch.py` offers every one that *can* run remotely.**
- A sub-launch that can run on either machine is listed in **both**. A
  preset fixes where it runs; with `--options` the operator picks, by which
  side selects it.
- A robot-only sub-launch (e.g. a safety stop) is listed only in
  `robot.launch.py`, so it can't be placed remotely by mistake.
- **Double starts are the operator's responsibility** outside the presets.
  Selecting the same sub-launch on both sides with `--options`, or in two
  launches on one computer, starts it twice; nothing guards against it.

## Entry function

- The `@launch_this` entry function is named after its file:
  `robot_launch` in `robot.launch.py`, `remote_launch` in `remote.launch.py`,
  `drivers_launch` in `drivers.launch.py`.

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
- **Missing hardware.** A subsystem whose hardware is missing should say so
  and skip, not crash half-way (spec). The voice subsystem doesn't do this
  yet.
- **Clean stop.** Every node `main()` treats `ExternalShutdownException` like
  `KeyboardInterrupt`, then calls `destroy_node()` and
  `rclpy.try_shutdown()`, so stopping a launch prints no traceback.
