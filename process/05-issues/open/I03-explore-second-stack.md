# I03 `dm explore` starts a second stack while one is already running

Raised 2026-12-13; filed 2026-12-15 (user).

## Symptom

- `dm explore` launches `explore.launch.py` without checking whether a
  stack is already up.
- If one is running, a second set of nodes starts beside it: two slam,
  two Nav2, two explorers, all on the same topics.
- This spoiled robot run `low4` (2026-12-13).

## What is known

- The `explore` target (`Makefile`) is just `$(call launch, ...)`, which
  runs `bl dome2 explore.launch.py`. Nothing checks first.
- `slam`, `nav2` and `semantic` use the same `launch` macro, so they
  probably have the same gap. Unverified.
- No details of `low4` itself were recorded beyond the one line in the
  2026-12-13 handoff.

## Tests done

- None yet.

## Theory / fix to consider

- **Refuse to start when a stack is already up.** Check for a running
  node (e.g. `slam_toolbox` or `bt_navigator`) before launching, and
  print what is running and how to stop it.
- dome2 already has `dome2/launch_refusal.py`. See whether it can do this
  check before writing a new one.
- The fix needs a test: a refusal when a stack is up, a normal start when
  none is.
