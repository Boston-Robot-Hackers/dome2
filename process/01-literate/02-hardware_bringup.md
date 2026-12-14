---
version: "2.3"
generated: "2026-12-13"
---

# Base: drivers.launch.py, base.launch.py and the Boot Service

## Three Layers

Everything else on the robot depends on what this chapter brings up. It comes in three layers, each a thin shell around the one below:

```mermaid
graph TD
    unit["systemd: dome-base.service<br/>at boot, once"] --> base["base.launch.py"]
    base --> drivers["drivers.launch.py"]
    base --> battery["dome_telemetry robot.launch.py<br/>battery_telemetry"]
    base --> pad["dome_pad robot.launch.py<br/>rosbridge, teleop, joy_watchdog"]
    drivers --> lino["linorobot2_bringup bringup.launch.py<br/>micro-ROS agent, EKF, robot_state_publisher, lidar"]
    drivers --> mux["twist_mux<br/>the only publisher of /cmd_vel"]
```

- **`drivers.launch.py`** holds the hardware decisions and starts the gate in front of the motors.
- **`base.launch.py`** adds battery telemetry and the Yellow Pad's driving, and is the one place the drivers are started from.
- **`dome-base.service`** runs base at boot, so it is up before anyone logs in.

## drivers.launch.py

The lowest-level launch file in dome2. It does two things: it includes `linorobot2_bringup`, a community ROS 2 package for differential-drive robots, and it starts `twist_mux`, the one node dome2 launches directly (see *The cmd_vel Gate* below). dome2 owns this file, rather than a package, because dome2 owns the config files it passes.

```python
bl.include(
    "linorobot2_bringup",
    "bringup.launch.py",
    rviz=False,
    sim=False,
    base_serial_port="/dev/esp32",
    micro_ros_baudrate="921600",
    madgwick="false",
    orientation_stddev="0.01",
    joy="false",
    urdf=bl.find("dome2", "dome3.urdf"),
    ekf_config_path=bl.find("dome2", "ekf.yaml"),
)
```

`bl.find()` resolves the two files to the installed share path at launch time, so the paths survive a rebuild.

Each argument reflects a hardware decision:

| Argument | Value | Why |
|----------|-------|-----|
| `rviz` | `False` | No display on the robot; visualization runs remotely |
| `sim` | `False` | Real hardware, not Gazebo |
| `base_serial_port` | `/dev/esp32` | The base MCU is an ESP32 on USB serial; a udev rule gives it this stable name |
| `micro_ros_baudrate` | `921600` | Must match the firmware |
| `madgwick` | `false` | IMU fusion is done by the EKF instead |
| `orientation_stddev` | `0.01` | Low orientation noise, tuned for this IMU |
| `joy` | `false` | The Yellow Pad has its own path (dome_pad) |
| `urdf` | resolved path | The model `robot_state_publisher` uses |
| `ekf_config_path` | resolved path | EKF config for odometry and IMU fusion |

### The ESP32 and micro-ROS

```mermaid
graph LR
    ESP32["ESP32<br/>/dev/esp32<br/>921600 baud"]
    microros["micro-ROS agent"]
    ekf["robot_localization EKF<br/>(ekf.yaml)"]
    ESP32 -->|"micro-ROS serial"| microros
    microros -->|/odom| ekf
    microros -->|/imu/data| ekf
    ekf -->|/odometry/filtered| nav["navigation"]
```

The ESP32 runs micro-ROS firmware that publishes wheel odometry and IMU data. The agent bridges the serial link into ROS 2 topics, and the EKF fuses the two into a filtered pose.

**Why only one agent may run.** The agent owns the serial port. A second one fights it for `/dev/esp32`, and both see garbage. That single fact drives the rest of this chapter.

## The cmd_vel Gate

Several things can drive the robot: the Yellow Pad, the map page's arrows, dome_control and Nav2. Until F14 each published straight to `/cmd_vel`, and whoever spoke last won. The map page's Stop button could therefore be overridden by any of the others.

The fix is a classic one, a *multiplexer with a lock*. **twist_mux is the only publisher of `/cmd_vel`.** Every source publishes on its own topic, and twist_mux decides which one reaches the motors:

```python
bl.node(
    "twist_mux",
    "twist_mux",
    "twist_mux",
    param_files=bl.find("dome2", "twist_mux.yaml"),
    remaps={"cmd_vel_out": "/cmd_vel"},
)
```

The remap is the whole trick: twist_mux's output topic *becomes* `/cmd_vel`, and nothing else in the stack is remapped onto it.

### Priorities and the lock

`config/twist_mux.yaml` lists the inputs. Among the sources that sent a message within their `timeout` (0.5 s each), **the highest priority wins**:

| Input topic | Source | Priority |
|---|---|---|
| `/cmd_vel_stop` | the stop control's zeros (dome_viz) | 255 |
| *lock on* `/stop` | true while stopped | 200 |
| `/cmd_vel_pad` | Yellow Pad (dome_pad) | 100 |
| `/cmd_vel_page` | map page arrows (dome_viz) | 90 |
| `/cmd_vel_control` | dome_control | 50 |
| `/cmd_vel_nav2` | Nav2, after its collision monitor | 10 |

```mermaid
graph LR
    stop["/cmd_vel_stop (255)"] --> mux
    pad["/cmd_vel_pad (100)"] --> mux
    page["/cmd_vel_page (90)"] --> mux
    control["/cmd_vel_control (50)"] --> mux
    nav["/cmd_vel_nav2 (10)"] --> mux
    lock["/stop lock (200)"] -.->|blocks everything below 200| mux
    mux["twist_mux"] --> cmd["/cmd_vel"] --> esp["ESP32"]
```

- **A person outranks a planner.** The pad and the page sit above dome_control and Nav2, so a hand on the stick takes over from autonomy without stopping it first.
- **The lock is a priority too.** While `/stop` is true it blocks every input below 200. Only `/cmd_vel_stop`, at 255, gets through, and it carries zeros.
- **The lock's `timeout` is 0.0**, meaning it never expires by itself: the robot stays stopped until `/stop` goes false.
- **A restarted twist_mux starts unlocked.** The map page republishes `/stop` while stopped to cover that.
- **The Nav2 input is `cmd_vel_nav2`, not `cmd_vel_nav`.** The latter is Nav2's own internal topic, *before* its collision monitor; taking that one would bypass the safety stop.

Why the gate lives in drivers, the lowest layer: it must be up whenever the motors can move, and base is the one thing every activity assumes.

Two guards keep the rule true. `test_cmd_vel_gate.py` checks statically that every DOME velocity publisher uses a mux input and that only `drivers.launch.py` starts twist_mux. `dm check-cmd-vel` checks a *running* robot (chapter 5).

## base.launch.py

```python
@launch_this(ui=True)
def base_launch(bluetooth: bool = False):
    bl = BetterLaunch()
    bl.include("dome2", "drivers.launch.py")
    bl.include("dome_telemetry", "robot.launch.py")
    bl.include("dome_pad", "robot.launch.py")
```

Three includes. `bluetooth` is never used in the body: better_launch forwards it to dome_pad, which declares it. The file's value is the rule that goes with it:

- **Base runs first, once, and stays up.**
- **No other dome2 launch file includes what base starts.**

Earlier designs listed `drivers` inside every run (`explore` = drivers + slam + Nav2 + explorer). Starting a second run in another terminal then started a second micro-ROS agent. Pulling the drivers out into a layer that every activity *assumes* makes that mistake impossible between activities.

It also means an activity can be stopped and restarted, a common thing while debugging navigation, without restarting the odometry and TF tree underneath it.

### Why the pad drives from base

The pad was first an activity of its own. It moved into base on 2026-12-05, on a simple argument: **if the map page's arrows can drive, the pad should too.** The page's arrows work whenever `station.launch.py` runs; the pad now works whenever the robot is up.

- **The pad publishes `/cmd_vel_pad`**, the highest-priority driving input of the gate above, so it overrides the page, dome_control and Nav2, and is itself blocked by a stop.
- **The cost is coupling.** A failed include stops the whole launch, so if rosbridge fails to start, the drivers stop with it. Base should hold only what always starts.

`test_only_base_includes_what_base_starts` and `test_no_activity_starts_base` hold the rule in place.

## The Boot Service

`systemd/dome-base.service` is the usual way base is started:

```ini
[Service]
Type=simple
User=@USER@
Environment=BL_UI=false
ExecStart=/bin/bash -ic "source @WS@/install/setup.bash && bl dome2 base.launch.py"
KillSignal=SIGINT
TimeoutStopSec=20
```

Each line answers a specific problem:

- **`BL_UI=false`.** better_launch's terminal UI exits immediately when there is no terminal. Without this line the service would start and stop in the same second.
- **`bash -ic`.** An *interactive* shell reads `~/.bashrc`, which is where the robot's ROS environment is set (through `~/rosutils/`). The service therefore sees what a terminal sees, including `LINOROBOT2_LASER_SENSOR`, with no second copy of the environment to maintain.
- **`source @WS@/install/setup.bash`.** `~/.bashrc` sets up ROS but not the workspace; in a terminal, the `cw` alias does that. The first install on the robot failed with `bl: command not found` for exactly this reason.
- **`KillSignal=SIGINT`.** Ctrl-C is how a launch is stopped by hand, and it shuts the nodes down cleanly. SIGINT is the same signal, so the service stops the way a terminal does, in place of systemd's default SIGTERM.
- **`@USER@` and `@WS@`** are filled in by `dm base-install`: whoever runs it, and the workspace dome2 is built in.

systemd also supplies the guarantee the launch files can't: **it will not run two copies of one unit.**

```bash
dm base-install     # once, on the robot; asks for sudo
dm base-restart     # after a pull and rebuild, or to start it again
dm base-stop        # down until base-restart or the next boot, e.g. for a sim run
dm base-log         # is it running? then follow its output
```

These are robot-only targets: the Makefile refuses them unless `DOME_MODE` is `robot` (chapter 5). `base-log` runs `systemctl status` first and then `journalctl -f`, so its first lines say whether base is up. `base-stop` exists because killing base's processes by hand leaves the unit in the `failed` state; stopping it through systemd does not.

The one remaining way to double-start the drivers is to run `base.launch.py` by hand while the service is active. Nothing checks for that.

## Observations

1. **A dead twist_mux means a robot that can't move.** It is a single point of failure by design: failing closed is the right way round for a safety gate, but nothing reports it. `dm check-cmd-vel` printing `none` is the symptom.
2. **Nothing tells an activity that base is down.** `explore.launch.py` starts happily with no drivers; slam then waits for scans that never come. A check for a driver topic before the first include would turn that into a clear refusal.
3. **No automatic restart.** The unit has no `Restart=`. If the agent dies, base stays down until `dm base-restart`. That is deliberate while the service is new, but a robot left running would want `Restart=on-failure`.
4. **The serial port and baud rate are hard-coded.** They match the ESP32's udev rule and firmware; a second robot would need them as arguments.
5. **A rebuild does not restart base.** A changed launch file or `twist_mux.yaml` is live only after `colcon build` *and* `dm base-restart`, which is easy to forget after a pull.
6. **The priorities live in two places.** `twist_mux.yaml` holds them and each package hard-codes its own input topic. The static test ties the two together, but adding a source still means editing two repos.
