# TF24 Remove what nothing uses; one copy of what is shared

**Date Created:** 2026-12-17

## Status

| Step | Title | Status |
|---|---|---|
| TF24.0 | Settle D1 and D2 | not done |
| TF24.1 | Remove the small unused things | not done |
| TF24.2 | Trim dome_semantic | not done |
| TF24.3 | Shared maths in dome_common | not done |
| TF24.4 | One base Nav2 file | not done |
| TF24.5 | Split the two big nodes | not done |
| TF24.6 | Tests | not done |
| TF24.7 | Demo | not done |

## TF24.0 — Settle D1 and D2

**Description**: The user decides. **Test**: none; a decision.

## TF24.1 — Remove the small unused things

**Description**: F24's *Remove* list, all but dome_semantic. Look for a reader of each again
before it goes. Tests that only cover removed code go with it.

**Test**: each package's suite; the launch tests of dome_mission and dome_nav.

## TF24.2 — Trim dome_semantic

**Description**: After D1. Saved target files must still load.

**Test**: a target file saved by today's code loads; a recorded run gives the same targets
before and after.

## TF24.3 — Shared maths in dome_common

**Description**: Move the functions, then have the packages use them. `dome_common` keeps to the
standard library, so `rotation_matrix` must return plain numbers or stay in dome_nav as one copy.

**Test**: points just outside each edge of a map; a known rotation.

## TF24.4 — One base Nav2 file

**Description**: A base file and the differences. The merged result must equal today's files,
apart from what D2 changes.

**Test**: merged settings equal the old files, key by key.

## TF24.5 — Split the two big nodes

**Description**: Move code without changing it. In the explorer: the goal in progress (sending,
stuck, timeout, results), and the diagnostics. In dome_vision: publishing, and the timing
statistics.

**Test**: the existing suites pass unchanged.

## TF24.6 — Tests

**Description**: Write the tests named above.

**Test**: all suites pass.

## TF24.7 — Demo

**Description**: F24's *How to Demo*. **The robot moves**; the user runs it.

**Test**: manual. Record the command, setup, expected and actual results.
