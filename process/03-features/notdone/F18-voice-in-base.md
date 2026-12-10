# Feature description for feature F18

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F18 — Voice in base

**Priority**: Medium

**Date Created:** 2026-12-10

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Start the robot's voice — `dome_voice`'s `robot.launch.py`,
which runs `voice_input` and `speech_output` — from `base.launch.py`, so it
is up from boot with the drivers, battery telemetry and the pad's driving.
No other launch file starts it any more.

### Why

The user asked for voice in the basic launch (2026-12-10). Today voice runs
only when someone starts `pad.launch.py`, or `explore` / `semantic` with
`--voice True`, so the robot cannot be spoken to after a plain boot.

### What changes

- **`base.launch.py` gains `voice: bool = True`**, which includes
  `dome_voice`'s `robot.launch.py`. The boot unit passes no arguments, so
  voice is on at boot. The flag matters only when base is started by hand.
- **`pad.launch.py` stops starting voice.** It keeps `dome_control`.
- **`--voice` on `explore` and `semantic` starts only dome_nav's announcer**
  from then on, since voice is already running. Whether the argument keeps
  its name or becomes `--announcer` is decided in TF18.0.
- **The spec's base rule** ("Base is a boot service") lists voice among what
  base starts.
- **The README** tables and the note that `pad` already starts voice are
  updated to match.

### Spec rule this keeps

"No other launch file starts what base starts" (`spec.md`). Moving voice into
base without taking it out of `pad`, `explore` and `semantic` would start
`voice_input` and `speech_output` twice.

### Risks

- **CPU on the Pi.** The undiagnosed EKF "Failed to meet update rate" errors
  (`current.md`, *Ready, not approved*) name `voice_input`'s wake word and
  STT, and Piper, as suspects. With voice always on, every run carries that
  load.
- **Power.** Measurements for dome2/I02 and dome_vision/F69 would now run
  with voice on. To measure without it: `make base-stop`, then
  `bl dome2 base.launch.py --voice False`.
- **Boot.** If a voice node fails at startup (no Piper, no microphone), it
  must not take the drivers down with it. TF18.0 checks how better_launch
  handles a failing included node.

### Out of scope

- The LLM node on the VM (`station.launch.py`): unchanged.
- Voice in the VM sim (F06, F17): still out of scope.
- dome_voice's own nodes and config.

### Notes: a wider tidy of launches and make targets (proposal, not decided)

The user's aim (2026-12-10): **make targets and launch files that are all
useful, not redundant, few enough to keep track of, and easy to remember.**
Recorded here because F18 changes base, where the first decision lands.
**Nothing here is approved; the user is not happy with it yet.**

**The rule proposed:** `bl` starts nodes; `make` does everything else (the
repos, the boot service, checks).

**Launch files**

- **Move `dome_control` into base with voice.** The pad's Status and Joke
  buttons then always work, and `pad.launch.py` has nothing left: delete
  it, with the README's "pad beside explore, but then no `--voice`" rule.
- **Drop `--voice` from explore and semantic**: voice is always up. The
  announcer always runs with explore.
- **`dev.launch.py`** would be vision plus Foxglove. Keep it for
  developers, or make vision an argument. Undecided.
- **`drivers.launch.py`** stays as the file base includes, out of the
  README's user-facing table.
- **`vm_sim` gains `station: bool = True`**, including
  `station.launch.py` on sim time: the whole VM-side simulation in one
  command. Would be F06's TF06.12.
- **Station gains `teleop: bool = True`**, for a page with no arrows.

**Make targets (17 today → 10)**

- `clone` folds into `pull` (pull clones what is missing).
- `base-start` folds into `base-restart`; `base-status` into `base-log`
  (print status, then follow).
- `viz-view`, `viz-drive`: drop; station's arguments do the same.
  `viz-stop`: drop; Ctrl-C stops station.
- `viz-replay` → `replay`. Or a launch file with a `bag` argument, which
  keeps the rule clean and leaves dome_viz no Makefile. Undecided.
- Kept: `pull`, `status-repos`, `backlog`, `test`, `check-cmd-vel`,
  `base-install`, `base-restart`, `base-stop`, `base-log`, `replay`.

- **Agreed exception (2026-12-10, F06 TF06.12):** `make sim` and
  `make sim-explore` start the VM sim and its exploration, because the
  domain must be set first and one command is easier to remember.

**Result**

- Robot, with `bl`: `base` (at boot: drivers, telemetry, pad, voice,
  control), `explore`, `semantic`, perhaps `dev`.
- VM, with `bl`: `station`, `vm_sim`.
- `make`: about 10 targets, none starting nodes.

**Open questions:** control into base; `dev` kept or an argument;
`replay` as make or launch. The launch and make changes beyond voice would
be their own feature, written once decided.

## How to Demo

**Setup**: the Pi with the workspace pulled and built, and
`dome-base.service` installed (`make base-install`).

**Steps**:
1. Reboot the Pi, or `make base-stop` then `make base-start`.
2. `ros2 node list` shows `voice_input` and `speech_output` alongside the
   drivers.
3. Say the wake word and a command; the robot answers.
4. Start `bl dome2 pad.launch.py`; `ros2 node list` shows one
   `voice_input`, not two.
5. Start `bl dome2 explore.launch.py --map_name f18 --voice True`; the
   announcer starts and voice is not started a second time.

**Expected output**: voice works from boot with no launch file run by hand,
and no launch file starts a second copy of it.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
