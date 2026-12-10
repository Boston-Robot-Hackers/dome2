# TF18 Voice in base, for Feature F18

**Date Created:** 2026-12-10

## Status

| Step | Title | Status |
|---|---|---|
| TF18.0 | Check failure handling, settle the `--voice` name | not done |
| TF18.1 | `voice` argument on `base.launch.py` | not done |
| TF18.2 | Take voice out of `pad`, `explore` and `semantic` | not done |
| TF18.3 | Spec and README | not done |
| TF18.4 | Write the F18 test suite | not done |
| TF18.5 | Demo on the robot | not done |

## TF18.0 — Check failure handling, settle the `--voice` name

**Description**:

- Find out what better_launch does when an included node exits at startup:
  does the rest of `base.launch.py` keep running? If not, voice in base puts
  the drivers at risk, and F18 needs a way to isolate it.
- Settle with the user whether `explore` / `semantic` keep `--voice` (now
  meaning the announcer only) or rename it `--announcer`.

**No code before this step is approved.**

**Test**: none — a check and a decision.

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
