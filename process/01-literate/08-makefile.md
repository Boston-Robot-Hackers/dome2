---
version: "1.0"
generated: "2026-12-15"
covers:
  - Makefile
---

# The Makefile: `dm`, the Front Door

## What It Is

`dm`, a shell function in `~/rosutils`, is `make -C ~/ros2_ws/src/dome2 "$@"`: dome2's Makefile, run from any directory. So the Makefile is the stack's one list of commands, and `dm help` is how an operator finds them.

## What the Makefile does before any target

The Makefile is also a *gate*. Five checks run at parse time, before make considers any recipe, and each stops with `$(error ...)` and a sentence saying what to do:

- **Unknown options.** Each target lists the options it takes (`OPTIONS_explore := MAP LOW CLUTTER VOICE ARGS`). Any variable given on the command line that no requested target lists is refused, so a misspelt `MPA=kitchen` cannot be silently ignored. make's own `-*` record of the command line is filtered out first.
- **On/off options** (`LOW`, `CLUTTER`, `VOICE`, `GUI`) must be `0` or `1`.
- **Which computer.** `ROBOT_TARGETS` need `DOME_MODE=robot` and `VM_TARGETS` need `DOME_MODE=remote`. If `DOME_MODE` is unset the message says so rather than guessing. The target list is checked against `$(MAKECMDGOALS)`, so `dm help` works anywhere.
- **Required options.** `explore`, `semantic`, `slam` and `nav2` need `MAP`, and `test` needs `PKG`.
- **A saved map for `nav2`.** `need_saved_map` checks that `$(MAPS_DIR)/$(MAP).posegraph` and `.data` both exist; `MAPS_DIR` is `$DOME_HOME/slam_maps`, defaulting to `~/.dome/slam_maps`. Those two files are what slam_toolbox loads, so a missing or misspelt map is refused at the keyboard, with a pointer to `dm maps`.

The aim is that a mistyped command fails at the keyboard, not after a launch has started moving the robot.

## Sections that `help` prints

Targets are grouped by where they run: on the robot, on the VM, while slam runs (either computer), while Nav2 runs (either computer), the boot service, and the repos. The target pattern allows digits, so `nav2` is listed. A `##@` line opens a section, `##` after a target's colon describes it, and `##|` is printed as it is, which is how option lists and examples appear:

```make
help:
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^##\| / {print substr($$0, 5)} \
		/^[a-zA-Z0-9_-]+:.*## / {printf "  %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
```

The `awk` program reads the Makefile itself, so **the description lives on the rule line** and nothing else has to be kept in step with it. The first line `help` prints names this computer's `DOME_MODE`.

## Run targets are one `bl` line

A run target is built with the `launch` macro, which echoes the `bl dome2 ...` line and then runs it after sourcing the workspace. `dm explore MAP=kitchen` becomes `bl dome2 explore.launch.py --map_name kitchen --low_obstacles True`. **`LOW` is on unless it is `0`**, because the lidar misses whatever is below it; `CLUTTER` and `VOICE` turn into flags only when set to `1`. `ARGS="..."` passes anything else through.

```make
# LOW is on unless it is 0: the lidar misses whatever is below it.
LOW_ARG = $(if $(filter 0,$(LOW)),, --low_obstacles True)
CLUTTER_ARG = $(if $(filter 1,$(CLUTTER)), --floor_clutter True)
```

The asymmetry is deliberate: the safe choice is the default, and turning it off has to be said out loud. Printing the line first means an operator can always copy it and run `bl` by hand.

## Two-step exploring

Starting the explorer and sending it a goal are separate targets, because the second one moves the robot:

- **`explore`** launches slam, Nav2 and the explorer, which idles.
- **`explore-start`** runs `dome2.explore_server_up` and, only if the explorer answers, sends the `/explore_area` goal. `sim-go` does the same on the sim's domain. Chapter 6 covers the check.

## Driving by hand: `slam`, `nav2`, `rviz`, `save-map`

Four targets are for driving to goals that a person clicks in rviz:

| Target | Computer | What it runs |
|---|---|---|
| `slam` | robot | `explore.launch.py --explorer False --camera True --goals person`: mapping without the explorer |
| `nav2` | robot | `navigate.launch.py`: localization on a saved map, never changing it |
| `rviz` | VM | `rviz2 -d config/dome_nav.rviz`, to set the pose and send goals |
| `save-map` | either | `python3 -m dome2.save_map` (appendix X01) |

**Each robot target prints its warning before it launches.**

- `slam` says whether the map is new or being continued. A continued map needs the robot to **start at the dock where it began**, because the saved pose graph's origin is there.
- `slam` also reminds you to `dm save-map` before Ctrl-C.
- `nav2` says, in capitals, to set the pose in rviz before the first goal. It starts at the map's (0, 0), and a wrong pose stays wrong (chapter 4).

These are `echo` lines, not checks. They are the cheapest place to put knowledge an operator needs at exactly that moment.

## The sim targets

`sim` and `sim-go` are the places where the ROS domain must be set before anything starts. Both set `ROS_DOMAIN_ID=$(SIM_DOMAIN)` for their own commands only. The whole Makefile runs under `SHELL := /bin/bash`, because every recipe that launches something first `source`s ROS's `setup.bash`. Chapter 6 covers what they start.

## Forwarding, and the rest

`replay` runs `make replay` in `../dome_viz` and passes `BAG` through. `station` is a plain launch of `station.launch.py`. `dm test PKG=dome_nav` runs one package's tests after checking that `PKG` is set and has a `test/` folder. `clear-costmap` calls Nav2's `clear_entirely_local_costmap` service under `timeout 10`, because `ros2 service call` waits forever when nothing offers the service. `maps` lists the saved maps in `$DOME_HOME/slam_maps`, or `~/.dome/slam_maps`.

The `base-*` targets manage the robot's boot service (chapter 2). `pull`, `status-repos` and `check-cmd-vel` run the stack tools (chapter 5).

## Observations

- **The checks know the files, not the graph.** They catch a bad option, the wrong computer or a missing map, but not what is already running. A check of the live graph would have to run in the recipe, as `explore-start` does.
- **Adding a target touches several lists**: `.PHONY`, `ROBOT_TARGETS` or `VM_TARGETS`, and an `OPTIONS_` line. The file's header says so, but nothing checks that a new target is in them.
- **The gate is written in make's own functions.** Nested `$(if $(filter ...))` is hard to read and to debug. A small Python front end could do the same checks with ordinary tests, at the cost of one more layer.
