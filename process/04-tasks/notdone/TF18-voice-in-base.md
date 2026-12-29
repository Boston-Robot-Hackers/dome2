# TF18 Voice in base, for Feature F18

**Date Created:** 2026-12-10

## Status

| Step | Title | Status |
|---|---|---|
| TF18.0 | Check failure handling, settle the `--voice` name | done |
| TF18.1 | `voice` argument on `base.launch.py` | done |
| TF18.2 | Take voice out of `pad`, `explore` and `semantic` | done |
| TF18.3 | Spec and README | done |
| TF18.4 | Write the F18 test suite | done |
| TF18.5 | Demo on the robot | not done |
| TF18.6 | Base speaks only; `pad` listens (redoes TF18.1 to TF18.4) | done |
| TF18.7 | Mission node from `pad` into base | done (2026-12-29): include tests; not built or run |
| TF18.8 | `pad_buttons` from `station` into base | done (2026-12-29): include tests; built; the user pressed the pad's Status key with base alone and it spoke |

## TF18.0 — Check failure handling, settle the `--voice` name

**Description**:

- Find out what better_launch does when an included node exits at startup:
  does the rest of `base.launch.py` keep running? If not, voice in base puts
  the drivers at risk, and F18 needs a way to isolate it.
- Settle with the user whether `explore` / `semantic` keep `--voice` (now
  meaning the announcer only) or rename it `--announcer`.

**No code before this step is approved.**

**Test**: none — a check and a decision.

**Done** (2026-12-28): `--announcer`; a voice node that exits does not stop
base. See `../results/TF18-results.md`.

## TF18.1 — `voice` argument on `base.launch.py`

**Description**: Add `voice: bool = True` to `base.launch.py`, documented
in the docstring, with `if voice:` around the include of `dome_voice`'s
`robot.launch.py`. Update the file's usage comment.

**Test**: `test_activity_launch.py` — base includes `SPEECH` by default and
not with `voice=False`.

## TF18.2 — Take voice out of `pad`, `explore` and `semantic`

**Description**: Remove the `dome_voice` include from `pad.launch.py`. On
`explore` and `semantic`, the voice argument (as named in TF18.0) includes
only dome_nav's announcer. Update their docstrings.

**Test**: `test_activity_launch.py` — no activity file includes
`dome_voice`'s `robot.launch.py`; with the argument on, `explore` and
`semantic` include `ANNOUNCER` only.

## TF18.3 — Spec and README

**Description**: Add voice to the spec's base rule. In the README, update
the launch tables, the `--voice` row and the note that `pad` already starts
voice. Update `stack/launch_conventions.md`'s table of dome2's files.

**Test**: none — docs.

## TF18.4 — Write the F18 test suite

**Description**: Collect and finish F18's tests in `test_activity_launch.py`
and run the suite with `/usr/bin/python3 -m pytest`.

**Test**: this task is the test suite.

## TF18.5 — Demo on the robot

**Description**: Run F18's demo on the Pi: voice up after a restart of
`dome-base.service`, one copy only with `pad` and `explore` running. Watch
the EKF for "Failed to meet update rate" and note whether it is worse than
before. Record the results in `process/04-tasks/results/TF18-results.md`.

**Test**: manual only. It needs the robot, its microphone and its speaker.

## TF18.6 — Base speaks only; `pad` listens

**Added 2026-12-29.** The user: "i want the base always to be able to speak but
listening and acting on commands can be enabled through a different launch."

**Description**: Redoes parts of the steps above, which stay as the record of
what was built first.

- TF18.1: base includes `robot.launch.py` with `unit="speak"` (dome_voice F16).
- TF18.2: `pad.launch.py` starts voice again, `unit="listen"`, with the mission
  node. `explore`, `semantic` and `navigate` are unchanged.
- TF18.3: README, spec, launch conventions and inventory say the same.
- TF18.4: the include lists in `test_activity_launch.py`, plus a test that only
  `pad` listens.

**TF18.5 changes:** after a restart of `dome-base.service` only `speech_output`
is up. Start `pad.launch.py` before speaking to the robot.

**Test**: `test_activity_launch.py`.

## TF18.7 — Mission node from `pad` into base

**Added 2026-12-29 (decision D5: "b").** The pad's Status and Joke buttons
publish `/intent`, which nothing acted on unless `pad.launch.py` was running.

**Description**:

- `base.launch.py` includes dome_mission's `robot.launch.py`, with or without
  `--voice False`: that argument stays about speech output only.
- `pad.launch.py` starts only `voice_input`.
- README, spec, launch conventions and inventory say the same.
- **TF18.5 also checks:** with base alone, `ros2 node list` shows one
  `mission_node` and the pad's Status button is answered aloud; with `pad` up
  there is still one.

**Test**: `test_activity_launch.py`; `test_launch_conventions.py` lists
dome_mission among what only base includes.

## TF18.8 — `pad_buttons` from `station` into base

**Added 2026-12-29.** The user, after Status stayed silent with the mission
node in base: "that should be running if voice (speaking) is running and if
the pad is running." Nothing published `/intent`: `pad_buttons` ran only from
`station.launch.py`.

**Description**:

- dome_pad's `robot.launch.py`, which base includes, starts `pad_buttons`
  (dome_pad F03), and dome_pad's `remote.launch.py` is deleted.
- `station.launch.py` drops that include and its `pad` argument.
- **The remote computer must pull and build dome2 and dome_pad**, or its
  `station` starts a second `pad_buttons` and Status is said twice.
- **TF18.5 also checks:** one `pad_buttons` with `station` up; Status spoken
  once with base alone.

**Test**: `test_activity_launch.py`, station's include lists.
