# TF18 results

## TF18.0 — Check failure handling, settle the `--voice` name

Checked 2026-12-28 by reading better_launch's source (`b660975`; the installed
copy in `~/ros2_ws/install` is identical). Nothing was launched, so this is
**not shown by a run**.

### A voice node that exits does not stop base

- A node that cannot be spawned is logged and marked finished; `start` does not
  raise (`elements/node.py`, `start`, `except Exception`).
- A node that dies is logged "Process has died". With `max_respawns=0` (the
  default, which dome_voice keeps) and no `on_exit`, nothing else happens
  (`elements/node.py`, `_watch_process` and `_handle_exit`).
- The launch ends by itself only when **every** node has finished
  (`launcher.py`, `spin`: `all(n.is_finished for n in nodes)`).
- `node()` waits up to 3 s (`ros_waittime`) for a node to appear in ROS, then
  carries on (`elements/abstract_node.py`, `is_ros2_connected` returns False).

So a missing Piper or microphone leaves the drivers running, and **F18 needs no
isolation**.

### A failed include would stop base

`include` re-raises (`launcher.py`, `include`), and the wrapper then shuts the
whole launch down (`wrapper.py`, `launch_func_wrapper`). For voice this means
dome_voice not installed, or its `voice.yaml` not found (`bl.find` in
`robot.launch.py`). That is a broken build, not a node failing at startup, and
is the same for base's other includes. Voice is included last.

### The argument's name

The user decided (2026-12-28): `--voice` is renamed `--announcer`, and starts
only dome_nav's announcer. `navigate.launch.py`, added after this task file,
had the same argument and was changed the same way.

## TF18.6 — Base speaks only; `pad` listens

2026-12-29. Nothing was built or launched.

- base: `speech_output` only; `pad.launch.py`: `voice_input` and the mission
  node. dome_voice gained `--unit listen|speak` (F16).
- **Build `dome_voice` and `dome2` together.** An installed dome_voice without
  `unit` would ignore it and start both nodes from base and again from `pad`.
