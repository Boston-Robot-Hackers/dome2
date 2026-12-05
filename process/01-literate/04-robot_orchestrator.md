---
version: "2.0"
generated: "2026-12-04"
---

# The Orchestrators: robot.launch.py and remote.launch.py

## What These Files Do

dome2 has **two top-level launchers**, one per computer:

- **`robot.launch.py`** runs on the Pi. It offers twelve subsystems, from the hardware drivers to the Yellow Pad.
- **`remote.launch.py`** runs on the remote computer, a VM on the Mac mini. It offers five: the map view, the LLM node, the pad's button node, and dome_nav's `slam` and `explorer`.

The interesting question is not how to start a node. It is **how an operator says what to start, on two computers, without starting a node twice or forgetting one**. That is what this chapter is about.

The answer has three parts:

- **Presets** name a common run and say where each piece goes.
- **Options** pick subsystems one by one.
- **Strict checking** refuses anything doubtful before a single node starts.

## How the Pieces Fit

The launch files hold only data. The policy lives in two small modules in the `dome2` Python package.

```mermaid
flowchart LR
    R["robot.launch.py<br/>LAUNCH_FILES: 12 subsystems"] -->|"LaunchRequest('robot', ...)"| L["subsystem_launcher<br/>launch_subsystems"]
    M["remote.launch.py<br/>LAUNCH_FILES: 5 subsystems"] -->|"LaunchRequest('remote', ...)"| L
    L --> O["launch_options (pure)<br/>select_subsystems<br/>check_requirements"]
    L --> B["BetterLaunch.include"]
```

- **`launch_options`** is *pure*: no ROS, no prompts, and it receives the environment as an argument. Every rule in this chapter can be tested with plain strings and dicts.
- **`subsystem_launcher`** is the *adapter*: it reads `os.environ`, logs and calls better_launch.

This is the *functional core, imperative shell* pattern. The decisions are in the core, and the shell is thin enough to read in one go.

What the operator asked for travels as one value:

```python
@dataclass(frozen=True)
class LaunchRequest:
    side: str       # "robot" or "remote"
    preset: str
    options: str
    map_name: str
```

`side` is the only thing that differs between the two launchers' calls. It decides which half of a preset applies.

## The Subsystem Tables

Each launcher declares an **ordered dict** from subsystem name to a package and launch file. This is the remote one:

```python
LAUNCH_FILES = {
    "viz": ("dome_viz", "remote.launch.py", {"teleop": True}),
    "voice": ("dome_voice", "remote.launch.py"),
    "pad": ("dome_pad", "remote.launch.py"),
    "slam": ("dome_nav", "remote.launch.py", {"unit": "slam"}),
    "explorer": ("dome_nav", "remote.launch.py", {"unit": "explorer"}),
}

SUBSYSTEMS = list(LAUNCH_FILES)
```

`SUBSYSTEMS` is *derived*, not a second list to maintain. Python dicts keep insertion order, so the table also fixes the include order.

The robot's table has the same shape; chapter 3 goes through its entries.

### One package in two tables

`voice` and `pad` appear in both tables because each package has a half on each computer. The pad shows how the line is drawn:

- **On the robot:** rosbridge, which the pad connects to over Wi-Fi, plus teleop and a joystick watchdog. Driving, and the dead-man button, must not depend on the VM.
- **On the remote:** `pad_buttons`, which turns key presses into questions and commands.

`slam` and `explorer` are in both tables for a different reason: **they can run on either computer**, and someone has to choose. `nav2` is only on the robot, because upstream Nav2 also starts the safety stop.

### Per-entry arguments

The optional third element holds **fixed arguments for that subsystem alone**. It has two uses:

- **Several subsystems from one file.** dome_nav's `robot.launch.py` serves `slam`, `nav2`, `explorer` and `announcer`, picked by its `unit` argument.
- **A different default.** `viz` turns on dome_viz's drive arrows, which are off when that file runs by itself.

`entry_parts` normalizes the two shapes, so nothing else has to know that the third element is optional:

```python
if len(entry) == 2:
    package, launch_file = entry
    return package, launch_file, {}
package, launch_file, entry_args = entry
return package, launch_file, entry_args
```

A tuple of any other length fails to unpack and raises, which is the intent.

## Presets: One Name, Two Halves

A run such as "explore, with the explorer off the robot" needs different subsystems on each computer. Asking the operator to remember both lists invites two mistakes: starting a node on both sides, or on neither.

A **preset** stores both halves under one name:

```python
PRESETS = {
    "pad": {"kind": "activity", "robot": "d c vo p", "remote": "vo p"},
    "explore": {"kind": "activity", "robot": "d sl n e", "remote": ""},
    "explore-split": {"kind": "activity", "robot": "d sl n", "remote": "e"},
    ...
    "voice": {"kind": "service", "robot": "vo a", "remote": "vo"},
    "viz": {"kind": "service", "robot": "", "remote": "vi"},
}
```

**The operator types the same `--preset` on both computers**, and each launcher takes its own half. Compare `explore` with `explore-split`: the only difference is which side holds the `e`.

Two design choices make the table small:

- **Presets compose.** `--preset "explore-split voice viz"` is the *union* of the three.
- **There are two kinds.** An *activity* is what the robot is doing. A *service* is orthogonal to it. Without that split, every activity would need a variant with voice, one with the viewer, one with both, and so on.

The halves are written in the same prefix language the operator uses for `--options`. One resolver therefore handles both, and a preset is nothing more than a saved option string.

## Resolving Names

Names can be shortened to any **unambiguous prefix**, for presets and subsystems alike. One function decides what a token matches:

```python
def match_names(token: str, names: list[str]) -> list[str]:
    lowered = token.lower()
    if lowered in names:
        return [lowered]
    return [name for name in names if name.startswith(lowered)]
```

**The exact-match rule comes first for a reason.** `explore` is also a prefix of `explore-split`, so without that rule its own full name would be ambiguous and could never be typed.

The function returns a *list*, and its length carries the verdict:

- one match: resolved
- none: unknown
- several: ambiguous, and the list says between what

Which prefixes are unambiguous depends on the table. `s` means `slam` on the remote, but on the robot it could also be `semantic`. `v` is ambiguous on both.

This is a linear scan per token. A *trie* is the textbook structure for prefix lookup, but with a dozen names it would only add code.

### Collect every mistake, then report once

`resolve_names` doesn't stop at the first bad token. It returns the good names and the bad ones side by side:

```python
for token in tokens.split():
    matches = match_names(token, names)
    if len(matches) == 1:
        resolved.append(matches[0])
    else:
        bad_names.append((token, matches))
```

An operator with two typos sees both at once. Keeping `matches` next to the token also **separates the decision from its wording**: `bad_name_lines` turns the pairs into sentences later, and the tests check the pairs.

## Selecting the Subsystems

`select_subsystems` puts it together:

```mermaid
flowchart TD
    P["--preset"] --> RP["resolve against PRESETS"]
    RP --> H["take this side's half"]
    H --> U["join with --options"]
    O["--options"] --> U
    U --> RS["resolve against this launcher's subsystems"]
    RS --> Q{"any bad name?"}
    Q -->|yes| X["SelectionError:<br/>every problem, plus what is allowed"]
    Q -->|no| E{"anything chosen?"}
    E -->|no| X
    E -->|yes| T["return in table order"]
```

The last line does more than it seems to:

```python
return [name for name in subsystems if name in chosen]
```

Walking the *table* instead of the choices gives two properties at once. A subsystem named twice, by two presets or by a preset and an option, **starts once**. And the order is always the table's, whatever order the operator typed.

### An empty selection is an error too

There are two ways to select nothing, and they get different messages:

- neither `--preset` nor `--options` was given
- the preset exists, but its half for this computer is empty, such as `explore` on the remote

An empty half is fine *next to* a full one. `--preset "explore-split viz"` works on the robot, although `viz` starts nothing there.

## Why Strict?

Until F11 (2026-12), a bad token was skipped with a warning, on the theory that a typo shouldn't keep the rest of the robot from starting.

F11 reversed that: the launcher should refuse a wrong selection, not quietly skip part of it. The trade-off is between two kinds of failure. **A refused launch is obvious and takes seconds to correct.** A launch that is missing one subsystem looks much like a good one.

So the rule is now *all or nothing*: any doubt starts nothing, and the message lists every preset and subsystem that would have been accepted. Running a launcher with no arguments is therefore also how you ask it for help.

## Checking What the Subsystems Need

A valid selection can still be bound to fail. `check_requirements` catches the two known cases before anything starts:

- **`slam`, `explorer` and `semantic` need `--map_name`.** Their own launch files raise without it, but by then other nodes may be running.
- **`voice` on the remote needs `ANTHROPIC_API_KEY`**, because its LLM node calls the Claude API.

```python
def check_requirements(request, chosen, environ: Mapping[str, str]) -> None:
```

The environment is a parameter, so a test passes `{}` instead of patching `os.environ`. Like the name checks, it gathers every missing requirement before raising.

## Launching, or Refusing

`launch_subsystems` is the whole imperative shell:

```python
try:
    chosen = select_subsystems(request, list(launch_files))
    check_requirements(request, chosen, os.environ)
except SelectionError as error:
    bl = BetterLaunch()
    bl.logger.error(boxed(str(error)))
    bl.shutdown("nothing launched")
    return

bl = BetterLaunch()
for name in chosen:
    pkg, launch_file, entry_args = entry_parts(launch_files[name])
    bl.include(pkg, launch_file, **entry_args)
```

**Everything that can refuse comes before the first `include`.** By the time a node starts, the whole selection has been accepted.

### Refusing is harder than it looks

better_launch runs the launch function in a worker thread, under a terminal UI that owns the screen. That rules out the obvious ways to stop:

- **Prompting for the missing choice** doesn't work: the UI takes the keyboard and the launch hangs. An `--is_interactive` option was removed for this reason (F05).
- **`sys.exit`** ends only the worker thread, and the UI keeps running.
- **Logging before creating `BetterLaunch`** puts the reason *above* its startup banner, where it is easily missed.

Hence the sequence in the code: create the instance, log the reason between two rules of stars so that it is the last thing on screen, then shut the instance down. The UI then quits by itself.

**The cost is the exit status**, which is 0 even for a refusal. A script can't tell a refused launch from a clean one.

## Why the Signatures Look Odd

```python
@launch_this(ui=True)
def remote_launch(
    preset: str = "",
    options: str = "",
    sim_time: bool = False,
    map_name: str = "",
):
    request = LaunchRequest("remote", preset, options, map_name)
    launch_subsystems(request, LAUNCH_FILES)
```

**better_launch reads the arguments by parsing the source**, not by running it. Two constraints follow, and tests pin both:

- **Defaults must be literals.** A name or a call can't be evaluated by a parser, so "not given" is `""`.
- **Annotations must be plain types.** They go straight to `click`, which can't build an option from a union such as `str | None`.

### Arguments nobody seems to use

`sim_time` never appears in the body, and `map_name` is used only for the requirements check. Yet both reach the subsystems:

- `bl.include` passes the **top launcher's arguments** to every file it includes.
- An included better_launch file **keeps only the names its entry function declares**.

```mermaid
flowchart LR
    CLI["--options 'sl se'<br/>--map_name kitchen"] --> R["robot_launch"]
    R -->|"all launcher args"| N["dome_nav<br/>keeps map_name, sim_time"]
    R -->|"all launcher args"| S["dome_semantic<br/>keeps map_name"]
    E["per-entry {'unit': 'slam'}"] -->|"wins over forwarded"| N
```

This is *implicit wiring by name*: convenient, and fragile unless a name means the same thing everywhere. `test_launch_conventions.py` guards it:

- every forwarded argument is declared by at least one target, with the same type in each
- no target declares `preset` or `options`
- a per-entry argument exists in its target, has a matching Python type, and doesn't share a name with a launcher argument

The type check matters because include values are passed **as they are**. Only the command line goes through click's conversion.

## Observations

1. **A refusal exits with status 0.** A nonzero status would let scripts and `make` targets notice.
2. **Double starts are prevented only inside presets.** A test checks that no preset starts a node on both sides. With `--options` on two computers, or two launches on one, nothing checks.
3. **The preset table is copied into `launch_conventions.md` by hand.** The README's subsystem tables are tested against the code, but the preset tables are not.
