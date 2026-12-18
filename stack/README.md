# The DOME Software Stack

This folder holds what is true of the DOME stack as a whole, robot and remote. Each package's own docs cover that package only.

**Agents asked about the whole stack, or for an architectural critique, start here.**

## Two computers

- **The robot**: a Raspberry Pi 5 running ROS 2 Kilted (`/opt/ros/kilted`). It runs the drivers, control, navigation, mission, perception, voice and telemetry. It has little CPU to spare.
- **The remote computer**: an Ubuntu VM in VMware on the Mac mini, on the same Wi-Fi DDS network (bridged networking). It runs `dome_viz`, dome_voice's LLM node (F14), `dome_pad`'s button node, and, with `station.launch.py --explorer True`, dome_nav's explorer. It can also run dome_nav's slam (`bl dome_nav remote.launch.py --unit slam`). Work that doesn't have to be on the robot should move here over time.

dome2 is checked out on both. **Both computers keep every DOME package checked out**, whichever computer it runs on.

## The registry

[`packages.yaml`](packages.yaml) is the single list of DOME packages: name, repo, and `runs_on` (`robot`, `remote` or `both`). Cross-package tools act on every entry; `runs_on` records where a package runs, not where it is checked out.

When a package is added or moves between computers:

- Update `packages.yaml`.
- Update the table in `process/02-doc/spec.md`.
- Update the package list below.

`test/test_stack_registry.py` fails if any of these three disagree.

## Packages

Each package keeps its spec and session handoff in its own repo, in `process/02-doc/`.

| Package | Runs on | Spec and `current.md` |
|---|---|---|
| `dome2` | both | `process/02-doc/` |
| `dome_common` | both | none (its `README.md`; its work is tracked in `dome2`) |
| `dome_control` | robot | `process/02-doc/` |
| `dome_mission` | robot | `process/02-doc/` |
| `dome_mission_msgs` | both | none (interfaces only: `Intent`) |
| `dome_nav` | both | `process/02-doc/` |
| `dome_nav_msgs` | both | none (interfaces only: `ExploreArea` action) |
| `dome_pad` | both | `process/02-doc/` |
| `dome_semantic` | both | `process/02-doc/` |
| `dome_semantic_msgs` | both | none (interfaces only: `SemanticTarget`, `SemanticTargetArray`) |
| `dome_telemetry` | robot | `process/02-doc/` |
| `dome_telemetry_msgs` | both | none (interfaces only: `BatteryStats`, `OakStats`) |
| `dome_vision` | robot | `process/02-doc/` |
| `dome_viz` | remote | `process/02-doc/` |
| `dome_voice` | both | `process/02-doc/` |
| `dome_voice_msgs` | both | none (interfaces only: `Announcement`) |

All of them sit side by side in the workspace `src/` directory (`~/ros2_ws/src/<package>`).

## Launching

dome2 has one launch file per activity. On the robot, `base.launch.py` (drivers, battery and the pad's driving) runs first and stays up; then one of `explore`, `semantic`, `pad` or `dev`. On the remote computer, `station.launch.py`.

- [dome2's `README.md`](../README.md#running-the-robot): the common runs, the arguments, and the files.
- [`launch_conventions.md`](launch_conventions.md): the rules, and what each dome2 file includes.
- **No DOME node publishes `/cmd_vel`.** Base's `twist_mux` is its only publisher; each source has its own `/cmd_vel_<source>` input ([`launch_conventions.md`](launch_conventions.md#runtime-behaviour)).

## Cross-package operations

Run from the dome2 checkout:

- `make pull` runs `git pull --ff-only` in every registered package. One that isn't checked out yet is cloned, next to dome2 (`../<name>`).
- `make pull` and `make status-repos` also cover `~/rosutils`, the shared shell setup. It is not a DOME package and not in the registry; a computer without it prints `SKIP`.
- **`dm <target>` runs any of dome2's make targets from any directory.** It is a shell function in `~/rosutils/ros2_dome_bashrc.bash`, so it exists in every interactive terminal, with no `cd` and no sourced workspace. `dm help` lists the targets. **They are the way to start every normal run**: `dm explore MAP=kitchen` on the robot, `dm station` on the VM. `dm test PKG=<package>` runs that package's tests. Scripts and services have no `dm`; they use `make -C ~/ros2_ws/src/dome2 <target>`.
- `make backlog` prints the stack's open work: the ten features ranked in [`backlog-rank.md`](backlog-rank.md) as a numbered table, then every other open feature by package. It prints no issues: each package lists its own. It reads the local checkouts and writes nothing. `backlog-rank.md` is the only ranking across packages; its header says how to edit it.
- `make status-repos` fetches, then prints `CLEAN  <name>` or `DIRTY  <name>` per package. DIRTY means uncommitted files, commits to push or commits to pull; a failure (no upstream, fetch failed, not checked out) prints `FAIL   <name>: <why>`.

Both keep going past a failure, list every failure at the end, and exit nonzero if there was any.

## Setting up the remote computer

1. Clone dome2 into the workspace: `git clone git@github.com:Boston-Robot-Hackers/dome2.git ~/ros2_ws/src/dome2`.
2. Run `make pull` in `~/ros2_ws/src/dome2`. It clones every other registered package next to dome2.
3. From `~/ros2_ws`, run `colcon build`, then `source install/setup.bash`. The workspace is built without `--symlink-install`, so any edit, `config/` included, takes effect only after a rebuild ([`config_conventions.md`](config_conventions.md)).
4. Run `dm station`: the map view, the LLM node and the Yellow Pad's buttons. For the map view alone, `dm station ARGS="--llm False --pad False"`.

## Other stack-wide docs

- [`launch_conventions.md`](launch_conventions.md): the rules every DOME launch file follows.
- [`config_conventions.md`](config_conventions.md): where config files live, what they're called, and how nodes find them.
- [`launch_inventory.md`](launch_inventory.md): every DOME launch file, whether it has been shown to work, and its F05 verdict.
- [`dome_developer_onboarding.md`](dome_developer_onboarding.md): topics, services, messages, intent flow, and how to add CLI and voice commands. **It predates `dome_nav`, `dome_mission`, `dome_semantic` and `dome_viz`**, so check claims about those against their specs.

## Architectural critique: what to cover

Read the registry and each package's spec first, then look at the code. Cover:

- **Ownership:** does each topic, service and action have one clear owner? Known gap: `/intent` has two uncoordinated subscribers (`dome_control`'s F19).
- **Dependencies:** do they point one way? Pure logic should stay free of ROS, and `*_msgs` packages should be the only shared types.
- **Robot vs. remote:** what runs on the Pi that could move to the remote computer, given the Pi's CPU budget?
- **Duplication:** logic or config repeated across packages.
- **Failure and startup:** what happens when a subsystem is absent or late (hardware missing, DDS link lost)?
- **Drift:** where package docs and code disagree, starting with the onboarding guide.
