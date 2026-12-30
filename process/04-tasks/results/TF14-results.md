# TF14 — Results

## TF14.1 — Check twist_mux on the VM

Run on the VM on 2026-12-05. `ros-kilted-twist-mux` 4.5.0 was not installed
(no sudo from the session): its `.deb` and `twist-mux-msgs` were fetched with
`apt-get download` and unpacked into the session scratchpad. It ran on
`ROS_DOMAIN_ID=87` with discovery limited to localhost, so nothing reached the
robot. Config: the table settled in TF14.0, `use_stamped: false`, output
remapped from `cmd_vel_out` to `/cmd_vel`. A Python probe published on the
inputs and recorded `/cmd_vel`.

| Case | What reached `/cmd_vel` |
|---|---|
| Output type with `use_stamped: false` | `geometry_msgs/msg/Twist` |
| Nav alone, 0.1 | 0.1 |
| Nav 0.1 and pad 0.5 together | 0.5 only: the higher priority wins |
| Pad 0.5, lock turned on halfway | 0.5 until the lock, then **nothing**: no zero |
| Lock on; pad, page, control, nav all sending | nothing |
| Lock on; 5 zeros on `/cmd_vel_stop` at 10 Hz | 5 zeros |
| Lock on, 3 s wait, then pad | nothing: a lock with no timeout holds |
| Release, nav sending | 0.1 at once |
| Fresh twist_mux, no `/stop` heard yet, pad 0.5 | 0.5: **a new twist_mux starts unlocked** |
| Publishers on `/cmd_vel` | 1 |

**Consequences**

- **The stop zeros are needed.** twist_mux sends nothing itself when the lock
  turns on; without them the base keeps its last command.

  *Correction, 2026-12-30:* the last clause is wrong for the real robot. This
  test watched twist_mux's output, not the base. Measured since: the firmware
  stops the base about half a second after the last `/cmd_vel`
  (`process/02-doc/notes.md`, *The velocity gate*). The zeros are still
  wanted, because they skip the firmware's 200 ms wait.
- **Priorities and the lock work as settled.** An input passes the lock only if
  its priority is above the lock's (the code masks `priority < lock`).
- **A restarted twist_mux forgets a stop.** Restarting base (a pull, `make
  base-restart`, a reboot) releases the robot, while a page that saw `/stop`
  true would still show STOPPED. Decision for the user: see below.
- The Pi needs `sudo apt install ros-kilted-twist-mux` before TF14.2 runs
  there.

## TF14.2 — twist_mux in base

`config/twist_mux.yaml` holds the settled table; `drivers.launch.py` starts
twist_mux with it. Checked on the VM on 2026-12-05 with the same `bl.node`
call in a throwaway launch file, on the isolated domain: `/cmd_vel` has one
publisher of type `Twist`, twist_mux subscribes to the five inputs and
`/stop`, and `topics.stop.priority` reads 255.

**The Pi must have `ros-kilted-twist-mux` installed before it pulls this.**
Without it, starting twist_mux fails and takes base, drivers included, down
with it. Not yet run on the Pi.

## TF14.4 — Remap the other publishers (2026-12-05)

- **dome_pad:** `teleop_twist_joy` remapped `cmd_vel` → `/cmd_vel_pad` in `launch/robot.launch.py`.
- **dome_control:** `behavior_manager` and `spin_survey` remapped `/cmd_vel` → `/cmd_vel_control` in `launch/robot.launch.py`.
- **dome_nav:** `collision_monitor`'s `cmd_vel_out_topic` is `cmd_vel_nav2` in the four `*_real*` Nav2 configs. The sim configs are unchanged.

**The Nav2 input was renamed from `/cmd_vel_nav` to `/cmd_vel_nav2`.** `cmd_vel_nav` is Nav2's own topic: `navigation_launch.py` remaps the controller's and the behaviour server's output there, before the velocity smoother and the collision monitor. A mux listening there would skip the collision monitor, and the collision monitor publishing there would loop.

### Checked on an isolated domain

`bl dome_pad robot.launch.py` and `bl dome_control robot.launch.py`, on `ROS_DOMAIN_ID=87` limited to this machine:

| Topic | Publishers |
|---|---|
| `/cmd_vel` | none |
| `/cmd_vel_pad` | `teleop_twist_joy_node` |
| `/cmd_vel_control` | `spin_survey` |

`behavior_manager` died on the VM: `~/.dome/config/control.yaml` exists only on the robot. Its command line carried `-r /cmd_vel:=/cmd_vel_control`, the same rule that moved spin_survey.

### Still publishing `/cmd_vel` directly

- **`ros2 run dome_control run`**, the interactive CLI. It is not started by a launch file, so no remap reaches it. Fix: run it with `--ros-args -r /cmd_vel:=/cmd_vel_control`, or change the topic in `movement_api.py`.

## TF14.7 — Verify on the robot (2026-12-05)

### Before the demo: twist_mux was not installed on the Pi

- **Symptom:** after the pull, rebuild and `make base-restart`, `/cmd_vel` had no publisher and nothing drove the robot.
- **Cause:** base's journal had `PackageNotFoundError: package 'twist_mux' not found`. `package.xml` already exec-depends on `twist_mux`; `rosdep install` had not been run after F14 added it.
- **Fix:** `sudo apt install ros-kilted-twist-mux` (4.5.0), then `make base-restart`.
- **Aside:** right after the restart, `ros2 topic info --no-daemon` showed zero endpoints on `/cmd_vel` and `/cmd_vel_pad`. That was discovery lag; with the daemon restarted, both showed the right counts.

### The demo (F14's *How to Demo*)

Base as the boot service on the Pi, `station.launch.py` on the VM, `explore.launch.py --map_name f14` on the Pi for steps 4 to 6.

| Step | Check | Result |
|---|---|---|
| 1 | `/cmd_vel` has one publisher | pass: `twist_mux`; one subscriber, `gendrv` |
| 2 | page arrows, then the pad, drive the robot | pass |
| 3 | Stop mid-move halts the robot and `/cmd_vel` shows zeros; pad + arrow while stopped move nothing | pass |
| 4 | while stopped, Nav2 plans but the robot stays still | pass |
| 5 | reloading the page still shows Stop | pass |
| 6 | Release lets Nav2's goal and the pad drive again | pass |

The user reported each step as expected; no remarks on how the page's Stop control looks.

## TF14.6 — Write the tests (2026-12-05)

- **`test/test_cmd_vel_gate.py`** (6 tests), static, across every checked-out registered package (sim, test and hidden dirs left out). Twist publishers are found in code (`create_publisher`), launch remaps of `cmd_vel`, and config `cmd_vel_out_topic`. On 2026-12-05 it found exactly the five inputs and the `/stop` lock, each in the package that owns it.
- **`dome2/cmd_vel_check.py`** and **`make check-cmd-vel`**: the live one-publisher check. On the robot: `OK  /cmd_vel publishers: twist_mux`. Its parser is tested in `test/test_cmd_vel_check.py` against the robot's real `ros2 topic info -v` output.
- **Each gate test can fail**, checked by breaking one thing and restoring it:

| Break | Failing test |
|---|---|
| `movement_api.py` back on `/cmd_vel` | every Twist publisher uses a mux input |
| dome_pad's remap to a new name | the same, and every input has a publisher |
| the lock's priority raised to 255 | stop outranks the lock, which outranks the inputs |
| a README *Driving* row removed | the README table lists every input and lock |
| dome_control's launch starts a second twist_mux onto `/cmd_vel` | only twist_mux remapped onto `/cmd_vel`; only drivers starts twist_mux |

- Full suite: 204 passed, 14 skipped. ruff clean.
