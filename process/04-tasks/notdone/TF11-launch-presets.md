# TF11 Launch presets, and strict checking of presets and options (Feature F11)

**Date Created:** 2026-12-02

Pure logic goes in `dome2/launch_options.py` (no ROS imports) and is tested
with plain pytest. The better_launch side, `dome2/subsystem_launcher.py`,
only calls it and shuts down on an error.

## TF11.0 — Settle the open decisions

**Status**: done (2026-12-02)

**Description**: The user decided: retire `--profile`; the preset names are
approved; `announcer` joins the robot table; presets compose, with service
presets. Recorded in F11's *Decisions*.

**Test**: none (a decision).

## TF11.1 — Strict option resolution

**Status**: done (2026-12-02) — `resolve_names` returns the resolved names and the bad tokens; `select_subsystems` raises `SelectionError`.

**Description**: Replace `resolve_tokens`'s warn-and-skip with a resolver
that returns the resolved subsystems *and* the list of bad tokens, each
marked unknown or ambiguous (with its matches).

- A pure `bad_selection_message` builds one message: every bad token, then
  the allowed subsystems for this launcher.
- `launch_subsystems` logs it and shuts down before any include, the way it
  does today for a missing profile.

**Test**: unit tests for unknown, ambiguous, mixed and all-good token
strings, and for the message text. A launcher-level test that a bad token
leads to no `bl.include` call (extend the existing `launch_subsystems` tests).

## TF11.2 — The `PRESETS` table and its resolver

**Status**: done (2026-12-02) — `PRESETS` and `match_names` (exact name first). Preset resolution is inside `select_subsystems`, sharing `resolve_names` with the options, so there is no separate `resolve_presets`.

**Description**: Add `PRESETS` to `launch_options.py`: preset name → its
kind (`activity` or `service`) and a token string for each side, with F11's
ten presets.

- `resolve_presets(names, side)` takes the space-separated `--preset` value
  and returns the joined token strings of that side's halves, plus the list
  of bad names.
- Per name: an exact match wins; otherwise an unambiguous prefix.
- A pure message lists every bad name, then the allowed presets grouped as
  activities and services.
- An empty half is a valid result, distinct from an error.

**Test**: unit tests for exact, prefix, the `explore` / `explore-split` case,
unknown, ambiguous, empty half, two presets combined, and two presets that
share a subsystem.

## TF11.3 — `--preset` on both launchers

**Status**: done (2026-12-02) — both launchers build a `LaunchRequest` (side, preset, options, map_name).

**Description**: Add `preset: str = ""` to `robot_launch` and
`remote_launch` and pass it, with the launcher's side, to
`launch_subsystems`.

- The selection is the union of the presets' halves and any `--options`
  tokens; each subsystem is included once, in `LAUNCH_FILES` order.
- A bad preset name shuts down with the allowed presets listed. Bad presets
  and bad option tokens in one command are reported together.
- An empty selection for this machine says "nothing to start on this
  machine" and shuts down.
- The no-selection message (F04) lists presets as well as subsystems.
- Update both launchers' usage headers and docstrings.

**Test**: launcher-level tests for one preset, several presets, preset +
options, bad preset, bad preset + bad option, empty selection, and no
selection.

## TF11.4 — `--map_name` check before launch

**Status**: done (2026-12-02) — **Finding:** `slam` and `explorer` raise in `dome_nav/launch_units.py` (`require_map_name`), `semantic` raises in `dome_semantic/launch/robot.launch.py`. `nav2` and `announcer` don't use it. So `NEEDS_MAP_NAME = {slam, explorer, semantic}`, checked in `check_requirements`.

**Description**: First read the target launch files (dome_nav's units,
dome_semantic) to find which subsystems fail or misbehave without
`map_name`, and record the finding here. Then pass `map_name` into
`launch_subsystems` and refuse, before any include, a selection that contains
such a subsystem with an empty `map_name`. The message names the subsystems
that need it.

**Test**: unit tests for a needing subsystem with and without a map name, and
a selection that needs none. A convention test that every name in the
needs-map set is a real subsystem in a launcher table.

## TF11.5 — `ANTHROPIC_API_KEY` check for remote `voice`

**Status**: done (2026-12-02) — **Finding:** `llm_node.py` builds `anthropic.Anthropic()` with no key argument, so the key can only come from the environment and the node can't answer without it. Whether it fails at start or at the first request is unverified. The check is kept.

**Description**: First read dome_voice's `remote.launch.py` and LLM node to
see what happens without the key, and record the finding here. If the node
can't work without it, refuse a remote selection containing `voice` when the
variable is unset, before any include. If the node already degrades cleanly,
drop this step and say why.

**Test**: unit tests with and without the variable, through an injected
environment mapping, and for a selection without `voice`.

## TF11.6 — Retire `--profile`

**Status**: done (2026-12-02)

**Description**: Remove the `profile` argument, `DEFAULT_PROFILE`,
`token_string` and the env-var lookup from both launchers and the shared
modules. The no-selection message no longer suggests `export`.

**Test**: remove or rewrite the profile tests; the convention test for the
launchers' shared arguments is updated to the new argument list.

## TF11.7 — Add `announcer` to the robot table

**Status**: done (2026-12-02) — no existing token became ambiguous; `a` selects it.

**Description**: Add `"announcer": ("dome_nav", "robot.launch.py",
{"unit": "announcer"})` to `robot.launch.py`'s `LAUNCH_FILES`. Check that no
token used in a preset or in the docs becomes ambiguous.

**Test**: the existing per-entry-args convention test covers the entry; add a
check that every documented example token string still resolves.

## TF11.8 — Test-writing pass

**Status**: done (2026-12-02) — dome2 suite 215 passed, 9 skipped. The third convention check became "no target declares `preset`" (`SELECTION_ARGS`): preset names that equal subsystem names (`voice`, `pad`) are intended, and the two flags keep them apart.

**Description**: Make sure every behavior from TF11.1–TF11.7 has a test, and
add the convention tests:

- every token of every preset resolves to exactly one subsystem on its side;
- no preset places the same subsystem on both sides, except where the two
  sides' subsystems are different nodes under one name (`voice`, `pad`),
  which the test lists explicitly;
- every preset has a kind, and no preset name is also a subsystem prefix that
  would read differently as an option.

Run the whole dome2 suite.

**Test**: this step is the tests.

## TF11.9 — Docs and vocabulary

**Status**: done (2026-12-02) — also the package `README.md`.

**Description**:

- `process/02-doc/spec.md`: the launch interface line becomes `--preset` /
  `--options` / `--is_interactive`.
- `stack/launch_conventions.md`: a *Presets* section (activity and service,
  composition, nothing on by default), the strict-checking rule, and the
  `--map_name` and API-key rules.
- `stack/README.md` and `stack/launch_inventory.md`: common runs shown as
  presets, with both machines' commands.
- Operator-facing text says *subsystem*; "unit" only for dome_nav's argument.

**Test**: none (documents). TF11.8's convention tests enforce the checkable
parts.

## TF11.10 — Verify on the robot and the VM

**Status**: not done

**Description**: Run F11's demo steps on the Pi and the VM. Check the three
refusals start nothing, and that `"explore-split voice viz"` runs each node
once, on the intended machine. Also run services in their own launch on the
VM (`--preset "voice viz"`) next to an activity launch. Record the results
here.

**Test**: manual. Launching moves a physical robot, so it is not part of the
plain test run.

### Results so far (Pi, 2026-12-02, after a rebuild)

- `bl dome2 robot.launch.py --preset bogus`: **refused.** Printed "Preset
  'bogus' is unknown", the activities, the services and the 12 robot
  subsystems, then "Shutdown requested: nothing launched".
- `bl dome2 robot.launch.py --options "zz v"`: **refused**, same shutdown.
  (Run without the `d` of demo step 2, so that nothing could start even if
  the check had been wrong.)
- Both were run from a non-terminal shell. Still to do, by the operator in a
  real terminal: demo steps 2 to 5 and the services-in-their-own-launch run.

