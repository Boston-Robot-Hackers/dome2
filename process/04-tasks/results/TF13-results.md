# TF13 — Results

## TF13.1 — Check four better_launch behaviours

Run on the VM (`vm`) on 2026-12-05, with throwaway launch files that start
no node.

| Question | Result |
|---|---|
| How is a boolean given? | `--explorer False` or `--explorer false`. A value is required: bare `--explorer` and `--no-explorer` are refused with exit 2 |
| Does `--help` list the arguments? | Yes, through `bl <package> <file> --help`: each argument, its docstring text and its default |
| What if an included file raises? | The whole launch shuts down with exit 1. Nothing after the failed include runs |
| Does a `ui=True` file run with no terminal? | No: it exits 1 and runs nothing. With `BL_UI=false` in the environment, or `--bl-ui False`, it runs |

**Consequences for the design**

- The README's `--explorer False` form is right.
- A package file that refuses (dome_semantic without `--map_name`) stops the
  whole launch, not just itself.
- **The systemd unit must set `BL_UI=false`.**

**Also seen**

- An argument is forwarded to an included file that declares the same name:
  `--map_name kitchen` on the outer file reached the inner one.
- The refusal pattern (log an error, `bl.shutdown(...)`, return) prints its
  message and exits 1 with no terminal. The old launcher's docstring says
  the exit status is 0 under the UI; not rechecked.
- Running a launch file directly (`python3 file.launch.py --help`) crashes
  in click 8.5.1. `bl ... --help` is not affected.

## TF13.2 and TF13.3 — the launch files, on the VM

Run on the VM on 2026-12-05 with `--bl-ui False`. Only commands that start
no node were run; the rest is TF13.7.

| Command | Result |
|---|---|
| `bl dome2 explore.launch.py` | Refused: needs `--map_name`. Nothing included |
| `bl dome2 semantic.launch.py` | Refused: needs `--map_name`. Nothing included |
| `bl dome2 station.launch.py --explorer True` | Refused: needs `--map_name`. Nothing included |
| `bl dome2 station.launch.py --viz False --llm False --pad False` | Ran, started nothing, exited |
| `bl dome2 explore.launch.py --help` | Listed all five arguments with their text and defaults |

- A refusal through `bl` exits with status 0.
- **The first build after pulling fails** with `can't copy
  '.../build/dome2/launch/robot.launch.py'`: the deleted launchers leave
  dangling links. Fix, from `~/ros2_ws`:
  `find build/dome2 install/dome2 -xtype l -delete`, then build again. The
  Pi will need the same.

## TF13.8 — the boot service

Written, not installed. **Unverified until TF13.9**, on the Pi:

- that `bash -ic` under systemd gets the full terminal environment from
  `~/.bashrc` (`ROS_DISTRO`, the workspace, `LINOROBOT2_LASER_SENSOR`);
- that stopping the service with SIGINT stops every node within 20 s;
- that the service starts cleanly at boot, after the network is up.

## TF13.7 — runs on the robot

### `pad.launch.py` (2026-12-05)

- **First try failed:** dome_control's `telemetry` node died on import with
  `undefined symbol: dome_control__msg__announcement__convert_to_py`. The
  Pi's install still held type support for `Announcement.msg`, which moved
  to dome_voice_msgs on 2026-11-24. An incremental build doesn't remove it.
- **Fix:** `rm -rf build/dome_control install/dome_control`, then
  `colcon build --symlink-install --packages-up-to dome_control`.
- **After the fix:** `bl dome2 pad.launch.py` works (user's report).
- **Then moved** (user, 2026-12-05): the pad's driving (`dome_pad
  robot.launch.py`) now runs in `base.launch.py`, so the pad drives in every
  activity. `pad.launch.py` keeps control and voice. Not yet run on the
  robot in this shape.

### `semantic.launch.py` (2026-12-05)

- `bl dome2 semantic.launch.py --map_name <name>` with base running: works
  (user's report). Which of the three checks were made (node up, targets on
  `/semantic/targets`, file saved on stop) was not recorded.

### `station.launch.py` on the VM (2026-12-05)

- `bl dome2 station.launch.py`: the map page works (user's report).
- The user asked for the page to open in Firefox by itself, then decided
  to skip it (2026-12-05).

### `dev`, `explore` and pad driving from base (2026-12-05)

- After pulling and restarting base, the pad drives from base with no
  `pad.launch.py` running (user's report).
- `bl dome2 dev.launch.py` and `bl dome2 explore.launch.py --map_name test`
  with a goal: work (user's report).
- **TF13.7 done.** F05 closed by the user as covered by these runs.

## TF13.9 — the boot service on the robot

### First install (2026-12-05)

- The unit started and exited at once with status 127: `bl: command not
  found`. `bash -ic` reads `~/.bashrc`, which runs the `~/rosutils` scripts,
  but **none of them sources the workspace**: on the robot that is done by
  the `cw` alias. So `bl`, in `install/better_launch/bin`, was not on the
  PATH.
- bash's "cannot set terminal process group" and "no job control" lines
  come from `-i` with no terminal. Harmless.
- **Fix:** the unit runs `source @WS@/install/setup.bash && bl dome2
  base.launch.py`; `make base-install` fills in `@WS@` with the workspace
  dome2 is built in. Regression tests check the line and that install fills
  in every placeholder.
- Checked on the VM with a bare environment and no terminal: the command
  finds `bl` and prints base's help.

### Second install, with the fix (2026-12-05)

- `make base-install`, then a reboot. Checked by the user: the service is
  active without a login, the pad drives, an activity starts no second
  driver, and `make base-restart` restarts it cleanly. **TF13.9 done.**
