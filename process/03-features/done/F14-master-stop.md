# F14 — A master stop on the map page that no `/cmd_vel` can override

**Priority**: High

**Date Created:** 2026-12-05

**Done:** yes

**Tasks File Created:** yes

**Tests Written:** yes

**Test Passing:** yes

**Description**: The map page (dome_viz, "the monitor") gets a **Stop**
button. While it is on, **the robot does not drive**, whatever publishes
velocity commands: the pad, the page's own arrows, Nav2, or dome_control's
behaviours. **Release** lets them drive again.

## Why the page alone can't do it

Six nodes in four packages publish straight onto `/cmd_vel`, and the ESP32
base obeys whichever spoke last. A page that publishes zeros only wins
between other messages. A real stop needs **one gate between every
publisher and the base**.

## Design (user's choice, 2026-12-05)

```mermaid
graph LR
    pad["teleop_twist_joy"] -->|/cmd_vel_pad| mux
    page["dome_viz arrows"] -->|/cmd_vel_page| mux
    ctl["dome_control"] -->|/cmd_vel_control| mux
    nav["Nav2 collision_monitor"] -->|/cmd_vel_nav2| mux
    stop["page: Stop / Release"] -->|/stop, Bool| mux
    stop -->|/cmd_vel_stop, zeros| mux
    mux["twist_mux<br/>(in base)"] -->|/cmd_vel| esp["ESP32 base"]
```

- **`twist_mux` runs in base.** It is a stock ROS package (`apt install
  ros-kilted-twist-mux`), started by `drivers.launch.py`, which base
  includes, with a config file in dome2, the way the drivers use
  `ekf.yaml`. dome2 still writes no node.
- **Every DOME publisher gets its own input topic**, by a remap in its
  package's launch file or config. Node code doesn't change, apart from
  dome_viz's page.
- **A lock topic, `/stop` (`std_msgs/Bool`)**, blocks every input while it
  is true. It is twist_mux's own *lock* mechanism.
- **Stopping sends zeros** (user, 2026-12-05). Blocking new commands is not
  enough: the base would keep its last velocity until something else
  stopped it. (*Correction, 2026-12-30:* the firmware stops it about half a
  second after the last command, measured; see `process/02-doc/notes.md`,
  *The velocity gate*. The zeros skip its 200 ms wait.) So the moment
  Stop is pressed, a zero `Twist` reaches
  `/cmd_vel`. It goes through twist_mux on one more input, `/cmd_vel_stop`,
  whose priority is **above** the lock, so the lock never blocks it. Only
  the stop control publishes there, and only zeros: a burst of a few over
  about half a second, so one lost message over Wi-Fi doesn't matter.
  twist_mux stays the only publisher of `/cmd_vel`.
- **The page shows the state and toggles it.** It reads `/stop`, so a
  reloaded page, or a second one, shows the truth.
- **The stop holds until released.** If the page or the VM goes away while
  stopped, the robot stays stopped.
- **The page republishes `/stop` once a second while stopped** (user,
  2026-12-05). TF14.1 found that a restarted twist_mux starts unlocked; the
  republish puts the stop back within a second, and the page stays
  truthful. If the VM is gone *and* base restarts, the robot comes back
  released: accepted, since restarting base is deliberate.
- **Priorities.** Without a stop, twist_mux passes the highest-priority
  input that is active, not the last one. Proposed: pad, then page, then
  dome_control, then Nav2, so a person always beats the machine. Settled in
  TF14.0.

## Settled in TF14.0 (2026-12-05)

| Input | Topic | Priority | Timeout |
|---|---|---|---|
| Stop zeros | `/cmd_vel_stop` | 255 | 0.5 s |
| *Lock* | `/stop` (`std_msgs/Bool`) | 200 | none |
| Pad | `/cmd_vel_pad` | 100 | 0.5 s |
| Page arrows | `/cmd_vel_page` | 90 | 0.5 s |
| dome_control | `/cmd_vel_control` | 50 | 0.5 s |
| Nav2 | `/cmd_vel_nav2` | 10 | 0.5 s |

- **Zeros:** 5 at 10 Hz each time Stop is pressed.
- **Nav2's input is `/cmd_vel_nav2`, not `/cmd_vel_nav`** (changed in
  TF14.4). Nav2 already uses `cmd_vel_nav` inside itself: the controller and
  behaviour server publish there, before the velocity smoother and the
  collision monitor. Listening there would skip the collision monitor, and
  sending the collision monitor's output there would loop.
- **The page:** as in `dome_viz/mockup/master_stop.html`. A red STOP in the
  top bar, always pressable; while stopped it becomes Release, with a
  STOPPED label, a red rule under the top bar and a banner on the map; an
  "unknown" state before `/stop` is heard. `Esc` stops; nothing on the
  keyboard releases.
- **Release** is the page's button, or `ros2 topic pub --once /stop
  std_msgs/msg/Bool "{data: false}"`. Whatever is still sending, Nav2
  mid-goal for example, drives at once on Release (user: fine).

## Spec change

dome2's spec says base is drivers, battery and the pad's driving. It gains
the gate: **base also runs `twist_mux`, the only publisher of `/cmd_vel`**.
The stack docs gain the topic contract: DOME nodes publish velocity on their
own `/cmd_vel_<source>` topic, never on `/cmd_vel`.

## Work in other repos

One commit per repo, as in F13:

- **dome_viz:** the Stop/Release control, its state from `/stop`, and the
  arrows on `/cmd_vel_page`. Written under its own dome_viz feature (F06),
  created when TF14.3 starts.
- **dome_pad:** remap teleop to `/cmd_vel_pad`.
- **dome_control:** remap its nodes to `/cmd_vel_control`.
- **dome_nav:** collision_monitor's output becomes `/cmd_vel_nav2` in the
  real-robot Nav2 configs.

## Not covered

- **A hand-typed `ros2 topic pub /cmd_vel`** still reaches the base: only a
  firmware change could stop that. dome2 gains a check that `/cmd_vel` has
  exactly one publisher.
- **A stop button on the pad.** Easy to add later: a button that publishes
  `/stop`.
- The sim (`sim_*` files, F06).

## Unverified, checked in TF14.1

- That twist_mux's Kilted release publishes plain `Twist` (the ESP32 and
  collision_monitor here use `Twist`), or can be told to.
- What twist_mux publishes by itself when a lock turns on. The zeros on
  `/cmd_vel_stop` are sent either way.
- That an input whose priority is above the lock passes while the lock is
  on.
- That a lock with no timeout keeps its last value indefinitely.

## How to Demo

**Setup**: base running on the Pi with the new config; `station.launch.py`
on the VM; the robot on blocks or with room.

**Steps**:
1. `ros2 topic info /cmd_vel` on the Pi: one publisher, `twist_mux`.
2. Drive with the page's arrows, then with the pad: the robot moves.
3. Drive with the pad and press **Stop** on the page mid-move: the robot
   halts at once, and `ros2 topic echo /cmd_vel` shows a zero. Hold a pad
   button and an arrow: nothing moves.
4. Start `explore.launch.py` and send a goal: Nav2 plans, the robot stays
   still.
5. Reload the page: it still shows Stop.
6. Press **Release**: Nav2's goal and the pad move the robot again.

**Expected output**: while stopped, nothing drives the robot from any DOME
source; the page always shows the true state.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
