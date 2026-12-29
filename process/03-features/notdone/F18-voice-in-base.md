# Feature description for feature F18

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F18 — Voice in base

**Priority**: Medium

**Date Created:** 2026-12-10

**Done:** no

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: Start the robot's voice — `dome_voice`'s `robot.launch.py`,
which runs `voice_input` and `speech_output` — from `base.launch.py`, so it
is up from boot with the drivers, battery telemetry and the pad's driving.
No other launch file starts it any more.

### Changed 2026-12-29: base speaks, `pad` listens

**The user's words** (2026-12-29): "i want the base always to be able to
speak but listening and acting on commands can be enabled through a different
launch."

The approved plan, which replaces what the sections below say about
`voice_input`:

| | Base (always) | `pad.launch.py` |
|---|---|---|
| Speak (`speech_output`) | yes | |
| Listen (`voice_input`) | | yes |
| Act on commands (mission node) | yes (since D5, below) | |

- base includes dome_voice's `robot.launch.py` with `unit="speak"` (dome_voice
  F16). `--voice False` leaves out speech output only.
- `pad.launch.py` includes it with `unit="listen"`. It has no argument to turn
  listening off: with no microphone `voice_input` exits.
- **The demo changes:** after a boot, `ros2 node list` shows `speech_output`
  and no `voice_input`. With `pad.launch.py` also up it shows one of each, and
  only then does the robot answer to the wake word.

> **Note, 2026-12-29 (decision D5: "b"):** the mission node moves from
> `pad.launch.py` into `base.launch.py`, so the pad's Status and Joke buttons
> work whenever base is up, and `pad.launch.py` only listens. As first built
> that day they did nothing unless `pad` was running. `--voice False` still
> governs speech output only; the mission node starts either way (TF18.7).

> **Note, 2026-12-29:** the pad's button node, `pad_buttons`, moves from
> `station.launch.py` on the remote computer into base, through dome_pad's
> `robot.launch.py` (dome_pad F03). The user: "that should be running if voice
> (speaking) is running and if the pad is running." `station` loses its `pad`
> argument (TF18.8). Joke still needs `llm_node` on the remote computer.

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

> **Note, 2026-12-12:** F20 (`F20-dm-front-door.md`)
> adds no `PAD` option, because this feature makes the pad's keys work from
> boot. F20's `VOICE=1` is the make name for the announcer argument that
> TF18.0 is to settle.

### Notes: the wider tidy

- **Moved to F19** (2026-12-12): launch file names, `--unit` and the make
  targets. F19 comes first, so this feature will use its names (`listen`,
  `speak`).
- **Still open here: move `dome_control` into base with voice?** The pad's
  Status and Joke buttons would then need nothing more on the Pi, and
  `pad.launch.py` could be deleted. They still need `station.launch.py` on
  the VM.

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
5. Start `bl dome2 explore.launch.py --map_name f18 --announcer True`; the
   announcer starts and voice is not started a second time.

**Expected output**: voice works from boot with no launch file run by hand,
and no launch file starts a second copy of it.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
