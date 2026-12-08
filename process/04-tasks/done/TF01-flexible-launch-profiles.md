# TF01 — Flexible Launch Profiles and Subsystem Selection

**Date Created:** 2026-07-08

## Status

| Step | Title | Status |
|---|---|---|
| TF01.0 | Add dome_nav.launch.py wrapper | done |
| TF01.1 | Strip env var gating from subsystem launch files | done |
| TF01.2 | Implement token parser | done |
| TF01.3 | Implement profile table and launch arg wiring | done |
| TF01.4 | Implement conditional includes | done |
| TF01.5 | Implement interactive mode | done |
| TF01.6 | Write unit tests | done |
| TF01.7 | Update feature file | done |

## TF01.0 — Add dome_nav.launch.py wrapper
**Description**: Create `launch/dome_nav.launch.py` in dome2 that unconditionally includes `dome_nav/robot.launch.py`. Follow same pattern as existing subsystem wrappers.
**Test**: File exists and `bl.include` target resolves without error (import check).

## TF01.1 — Strip env var gating from subsystem launch files
**Description**: Remove `DOME_MODE` and `DOME_CAMERA` env var reads and early-return guards from `dome_control.launch.py`, `dome_vision.launch.py`, `dome_voice.launch.py`, `gendrv.launch.py`. Each file becomes an unconditional include of its subsystem launch file.
**Test**: Each stripped file imports and executes without referencing `os.environ` for mode/camera (grep check).

## TF01.2 — Implement token parser
**Description**: Write `resolve_tokens(options_str) -> list[str]` in `robot.launch.py`. Splits string on whitespace, matches each token as prefix of subsystem name. Warns via `logging.warning` and skips on zero or multiple matches. Returns list of resolved subsystem names.
**Test**: Unit tests covering: exact match, prefix match, ambiguous token (warning + skip), unknown token (warning + skip), empty string returns empty list.

## TF01.3 — Implement profile table and launch arg wiring
**Description**: Add `PROFILES` dict and `SUBSYSTEMS` list to `robot.launch.py`. Add `_default_profile = os.environ.get("DOME_PROFILE", "robot")`. Update `@launch_this(ui=True)` function signature with `profile: str = _default_profile` and `options: str = None` and `interactive: bool = False`. Resolve active token list: `options` wins over profile lookup.
**Test**: Manual `--help` shows all three args with correct defaults.

## TF01.4 — Implement conditional includes
**Description**: Replace unconditional `bl.include` calls in `robot.launch.py` with conditional includes driven by resolved subsystem list from TF01.2/TF01.3. Map subsystem names to their launch files.
**Test**: `--options "c f"` starts only control and foxglove nodes (verified via `ros2 node list` — manual test, note hardware dependency).

## TF01.5 — Implement interactive mode
**Description**: When `interactive=True`, after resolving cfg from profile/options, loop over all subsystems and call `click.confirm(f"Launch {name}?", default=<resolved bool>)` to let user override each.
**Test**: Not unit-testable (interactive stdin). Manual test: `--interactive True` prompts for each subsystem and respects y/n input.

## TF01.6 — Write unit tests
**Description**: Write `test/test_launch_profiles.py` covering: `resolve_tokens` (TF01.2 cases), profile lookup returns correct subsystem set, unknown profile raises or warns, env var default respected. Run with plain `pytest`.
**Test**: `pytest test/test_launch_profiles.py` passes with no skips.

## TF01.7 — Update feature file
**Description**: Set `Tasks File Created: yes` in F01. After all tasks done, set `Done: yes`, `Tests Written: yes`, `Test Passing: yes` and move files to done folders.
**Test**: N/A — process bookkeeping.
