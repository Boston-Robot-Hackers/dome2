---
version: "2.0"
generated: "2026-12-13"
---

# The Stack Tools: stack_registry, stack_ops, cmd_vel_check and the Makefile

## What These Modules Do

dome2 is also the **hub for the whole DOME stack**: more than a dozen repos that live side by side in `~/ros2_ws/src`, on both the robot and the remote computer. Three modules turn that into something you can act on:

- **`stack_registry`** loads `stack/packages.yaml`, the single list of DOME packages, and validates it.
- **`stack_ops`** is a small command-line tool that runs one git operation across every registered package. It backs `dm pull` and `dm status-repos`.
- **`cmd_vel_check`** asks a running robot who publishes `/cmd_vel` and fails unless the answer is twist_mux alone. It backs `dm check-cmd-vel`.

A fourth module, `backlog`, backs `dm backlog` (the stack's open work in ranked order). It reads the same registry but is not covered in this chapter.

The Makefile's `base-*` targets manage the robot's boot service and are covered in chapter 2.

The typical use, starting on a fresh computer:

```
git clone git@github.com:Boston-Robot-Hackers/dome2.git ~/ros2_ws/src/dome2
cd ~/ros2_ws/src/dome2 && make pull     # clones the others next to it
dm pull                                 # later: fast-forward all of them
dm status-repos                         # CLEAN or DIRTY, per repo
```

## The Registry as Data

Each entry has three fields:

```yaml
- name: dome_viz
  repo: git@github.com:Boston-Robot-Hackers/dome_viz.git
  runs_on: remote
```

**`runs_on` is descriptive, not a filter.** It records where a package *runs* (`robot`, `remote` or `both`). `both` covers a package with a half on each computer, such as `dome_pad`, and one that can be placed on either, such as `dome_nav`. Both computers keep *every* package checked out, so the tools ignore it. An earlier version selected packages by a host role; it was dropped as soon as the real need was clear: the whole stack, everywhere.

In Python each entry becomes a frozen dataclass:

```python
@dataclass(frozen=True)
class StackPackage:
    name: str
    repo: str
    runs_on: str
```

*Frozen* makes the values hashable and stops anything downstream from editing them, which fits their role as validated, trusted input.

## Validate Once, at the Boundary

The registry is a **hand-edited file**, so it is checked in one place, at load time, and trusted afterwards. `parse_registry` is split from `load_registry` so the checks can be tested on plain dicts without touching the disk:

```python
def load_registry(registry_path: Path) -> list[StackPackage]:
    return parse_registry(yaml.safe_load(registry_path.read_text()))
```

The checks, each raising `RegistryError` naming the bad entry:

1. **The list is non-empty.** `None` (an empty file), `{}` and `{"packages": []}` all fail; an empty registry is always a mistake.
2. **Every field is present** and non-empty.
3. **`runs_on` is one of** `robot`, `remote`, `both`.
4. **Names are unique.** A duplicate would make the two entries fight over one directory.

`yaml.safe_load` is used rather than `yaml.load` because it only builds plain data (dicts, lists, strings), never arbitrary Python objects.

## One Engine, Two Operations

`stack_ops` runs one *operation* across all packages. An operation is a function from a package and the `src/` directory to a result:

```python
OPERATIONS: dict[str, Callable[[StackPackage, Path], PackageResult]] = {
    "pull": pull_package,
    "status": status_package,
}
```

This *dispatch table* replaces an if-chain: argparse's `choices` come from its keys, and adding an operation is one function plus one entry.

```mermaid
flowchart TD
    A[dm pull / status-repos] --> B[main: operation, --registry, --src]
    B --> C[load_registry]
    C --> D[for each package]
    D --> E[OPERATIONS operation]
    E --> F[PackageResult name, is_ok, detail]
    F --> D
    D --> G[summary_lines, or status_lines]
    G --> H{any failed?}
    H -->|yes| I[exit 1]
    H -->|no| J[exit 0]
```

Each package produces exactly one `PackageResult`, so **one failure never stops the others**. The summary names every failure, and the exit status tells `make` and scripts whether the run was clean.

### Repos that are not packages

`~/rosutils`, the shared shell setup, is a git repo that must stay in step on both computers but is not a ROS package, so it has no place in the registry. `--extra <dir>` adds such a repo to `pull` and `status`; the Makefile passes `~/rosutils` to both:

```python
for extra_dir in extra_dirs:
    if extra_dir.is_dir():
        extra = StackPackage(extra_dir.name, "", "both")
        results.append(package_op(extra, extra_dir.parent))
    else:
        print(f"SKIP   {extra_dir.name}: not at {extra_dir}")
```

- **It reuses the package operations unchanged.** An extra is dressed up as a `StackPackage` whose "src" is its parent directory, so `pull_package` and `status_package` need no second code path.
- **An extra is never cloned.** The made-up package has no repo URL, but `pull_package` only reaches for it when the directory is missing, and `run_operation` has already skipped missing extras. Where `~/rosutils` comes from is not dome2's business.
- **A missing extra is `SKIP`, not `FAIL`.** A computer without `~/rosutils` is unusual but legitimate, so it does not turn the exit status to 1.

## Pull, and Pull's Clone

Until F20 (2026-12-12) there was a separate `clone` operation. It is gone: **`pull` now clones what is missing**, so one command brings a bare workspace and an old one to the same state.

```python
def pull_package(package, src_dir):
    package_dir = src_dir / package.name
    if not package_dir.is_dir():
        return run_git(package.name, ["clone", package.repo, str(package_dir)])
    return run_git(package.name, ["-C", str(package_dir), "pull", "--ff-only"])
```

- **The test is `is_dir()`.** A stray *file* at the path, which the old `clone` called "already present", now goes to `git clone` and fails with git's own message.
- **`--ff-only`** means a pull either fast-forwards or fails. It never creates a merge commit in a package with local work; that is left to a person.
- **`status` still never clones.** A missing package is a failure that says `run: make pull`.

## Status: Is Each Repo in Step?

`status` answers one question per repo: *is there anything here I haven't committed, pushed or pulled?*

```python
fetched = run_git(package.name, ["-C", str(package_dir), "fetch", "--quiet"])
...
counts = behind_ahead(package_dir)        # git rev-list --left-right --count @{u}...HEAD
```

- **It fetches first.** Without a fetch, "behind" compares against whatever the last pull saw, which can be days old.
- **`@{u}...HEAD` with `--left-right --count`** prints two numbers in one call: commits only on the upstream (to pull) and commits only here (to push). The *symmetric difference* `...` is what makes both sides come out at once.
- **Uncommitted files** are the lines of `git status --porcelain`, which is git's stable, script-friendly format.
- **A repo with no upstream is a failure, not "clean".** There is nothing to compare against, and guessing a branch would hide that.

### Output formats

`pull` prints one labelled line per package plus a summary line. `result_label` picks the label from git's first line:

- **`CLONED`** when the line starts `Cloning into`.
- **`CLEAN`** when git said `Already up to date.`.
- **`PULLED`** when commits came down.
- **`FAIL`** otherwise, so a glance shows which repos actually changed.

```
CLEAN  dome_a: Already up to date.
PULLED dome_b: Updating 1a2b..3c4d
CLONED dome_c: Cloning into '/home/robot/ros2_ws/src/dome_c'...
```

`status` prints only one line per repo, the format the user asked for:

```
DIRTY  dome2
CLEAN  dome_nav
FAIL   dome_x: no upstream branch
```

`status_package` still builds the full detail (`2 uncommitted, 1 to push`); `status_lines` reduces it to CLEAN or DIRTY. The counts are kept because the tests check them, and showing them again is a one-line change.

## Turning git Output into One Line

`run_git` runs git without a shell and reduces its output to one line per package:

```python
lines = (completed.stdout + completed.stderr).strip().splitlines()
detail = (lines[0] if is_ok else lines[-1]) if lines else ""
```

The asymmetry is the point. **On success git's first line says what happened** (`Updating 1a2b..3c4d`, `Already up to date.`, `Cloning into ...`); **on failure the error is the last line** (`fatal: Not possible to fast-forward`). The first version always took the last line, which printed `create mode 100644 ...` for a package that had just updated.

The command is passed as an argument list, not a string, so repo URLs and paths are never interpreted by a shell.

## Testing Without git

The tests replace `subprocess.run` with a fake that records each git argument list and fails on request:

- pull builds `["clone", <repo>, <src>/<name>]` for exactly the missing packages, and uses `--ff-only` for the rest;
- one failing package still lets the rest run, and the exit status becomes 1.
- status is driven by a *scripted* fake that answers each git subcommand (`status`, `rev-list`, `fetch`) per repo, so clean, dirty, ahead, behind, no upstream and fetch failure are each one line of setup.

A separate test reads the real `packages.yaml` and checks that **every package appears in the spec's table and in `stack/README.md`**, so the three lists can't drift apart unnoticed.

## cmd_vel_check: Asking the Running Robot

twist_mux, started by base, must be the **only** publisher of `/cmd_vel`, because it holds the master stop (chapter 2). A static test can check DOME's own code for that. It can't see a node someone started by hand, or a third-party package. `dm check-cmd-vel` covers that gap by asking the ROS graph itself.

The module is split the same way as the others: **a pure parser, and a thin shell around one subprocess call.**

`ros2 topic info -v /cmd_vel` prints one block per endpoint. The node's name comes first and whether it is a publisher or a subscriber comes a few lines later, so the parser carries the name forward until it meets the type:

```python
def publisher_nodes(topic_info: str) -> list[str]:
    publishers = []
    node_name = None
    for line in topic_info.splitlines():
        key, _, value = line.partition(":")
        if key == "Node name":
            node_name = value.strip()
        elif key == "Endpoint type" and value.strip() == "PUBLISHER":
            publishers.append(node_name)
    return publishers
```

This is a tiny *state machine* with one variable of state. `partition(":")` splits on the first colon only, so values that contain colons are left whole.

The verdict is one comparison, after dropping the publishers known to be idle:

```python
IDLE_PUBLISHERS = ("docking_server",)

def gated(publishers: list[str]) -> bool:
    return [name for name in publishers if name not in IDLE_PUBLISHERS] == [GATE_NODE]
```

Comparing against a one-element list rejects all three bad cases at once: **no publisher** (base is down, or twist_mux died), **a different publisher**, and **twist_mux plus another**.

**`docking_server` is the one exception.** Nav2's upstream `navigation_launch.py` loads it with no `cmd_vel` remap and no switch to leave it out, so it holds a `/cmd_vel` publisher it never uses unless asked to dock. The choice was to allow it here rather than copy and maintain our own Nav2 launch: an upstream file that changes would leave the copy silently out of date. The exception is a named list, so a new publisher still fails. The command prints `OK` or `FAIL` with the names, and exits 0 or 1.

- **It only reads.** Nothing is published, so it is safe to run with the robot on the floor.
- **It needs base up.** With no ROS graph it reports `none` and fails, which is the right answer to the question it asks.
- **The tests feed the parser captured output**, including the subscribers-only case, with no ROS running.

## The Makefile as the Front Door

`dm`, a shell function in `~/rosutils`, is `make -C ~/ros2_ws/src/dome2 "$@"`: dome2's Makefile, run from any directory. So the Makefile is the stack's one list of commands, and `dm help` is how an operator finds them.

### What the Makefile does before any target

The Makefile is also a *gate*. Four checks run at parse time, before make considers any recipe, and each stops with `$(error ...)` and a sentence saying what to do:

- **Unknown options.** Each target lists the options it takes (`OPTIONS_explore := MAP LOW CLUTTER VOICE ARGS`). Any variable given on the command line that no requested target lists is refused, so a misspelt `MPA=kitchen` cannot be silently ignored. make's own `-*` record of the command line is filtered out first.
- **On/off options** (`LOW`, `CLUTTER`, `VOICE`, `GUI`) must be `0` or `1`.
- **Which computer.** `ROBOT_TARGETS` need `DOME_MODE=robot` and `VM_TARGETS` need `DOME_MODE=remote`. If `DOME_MODE` is unset the message says so rather than guessing. The target list is checked against `$(MAKECMDGOALS)`, so `dm help` works anywhere.
- **Required options.** `explore` and `semantic` need `MAP`, and `test` needs `PKG`.

The aim is that a mistyped command fails at the keyboard, not after a launch has started moving the robot.

### Sections that `help` prints

Targets are grouped by where they run: on the robot, on the VM, while Nav2 runs (either computer), the boot service, and the repos. A `##@` line opens a section, `##` after a target's colon describes it, and `##|` is printed as it is, which is how option lists and examples appear:

```make
help:
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@ / {printf "\n%s\n", substr($$0, 5)} \
		/^##\| / {print substr($$0, 5)} \
		/^[a-zA-Z_-]+:.*## / {printf "  %-13s %s\n", $$1, $$2}' $(MAKEFILE_LIST)
```

The `awk` program reads the Makefile itself, so **the description lives on the rule line** and nothing else has to be kept in step with it. The first line `help` prints names this computer's `DOME_MODE`.

### Run targets are one `bl` line

A run target is built with the `launch` macro, which echoes the `bl dome2 ...` line and then runs it after sourcing the workspace. `dm explore MAP=kitchen LOW=1` becomes `bl dome2 explore.launch.py --map_name kitchen --low_obstacles True`: the `LOW`, `CLUTTER` and `VOICE` options turn into flags only when set to `1`, and `ARGS="..."` passes anything else through. Printing the line first means an operator can always copy it and run `bl` by hand.

### Two-step exploring

Starting the explorer and sending it a goal are separate targets, because the second one moves the robot:

- **`explore`** launches slam, Nav2 and the explorer, which idles.
- **`explore-start`** runs `dome2.explore_server_up` and, only if the explorer answers, sends the `/explore_area` goal. `sim-go` does the same on the sim's domain. Chapter 6 covers the check.

### The sim targets

`sim` and `sim-go` are the places where the ROS domain must be set before anything starts. Both set `ROS_DOMAIN_ID=$(SIM_DOMAIN)` for their own commands only. The whole Makefile now runs under `SHELL := /bin/bash`, since every recipe that launches something first `source`s ROS's `setup.bash`. Chapter 6 covers what they start.

### Forwarding, and the rest

`replay` runs `make replay` in `../dome_viz` and passes `BAG` through. The old `viz-*` forwarding family is gone; `station` is a plain launch of `station.launch.py`. `dm test PKG=dome_nav` runs one package's tests after checking that `PKG` is set and has a `test/` folder. `clear-costmap` calls Nav2's `clear_entirely_local_costmap` service under `timeout 10`, because `ros2 service call` waits forever when nothing offers the service. `maps` lists the saved maps in `$DOME_HOME/slam_maps`, or `~/.dome/slam_maps`.

## Observations

- **Git runs one package at a time.** Each pull waits on the network, and the waits add up over the whole stack. A thread pool would cut that a lot, since each git call is I/O-bound and independent.
- **A failed clone can leave a partial directory**, which the next `pull` would then try to `git pull` in and fail with git's own message. Removing the target after a failed clone would close that gap.
- **DIRTY doesn't say why.** The counts are computed and then dropped; `git status` in that repo, or printing the detail after the name, tells uncommitted from unpushed.
- **Two git runners.** `run_git` (one-line result) and `git` (raw process) both wrap `subprocess.run`; folding them together would be small but worthwhile.
- **`--src ..` assumes dome2 lives in the workspace `src/`.** That is true by convention; the Makefile states it explicitly rather than guessing, but it is still an assumption about layout.
- **`cmd_vel_check` depends on the wording of `ros2 topic info -v`.** A ROS release that renames `Node name:` would make it report `none`. It fails closed, but querying the graph through `rclpy` (`get_publishers_info_by_topic`) would not depend on text at all.
