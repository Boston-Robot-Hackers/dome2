---
version: "1.2"
generated: "2026-12-15"
covers:
  - launch/vm_sim.launch.py
  - dome2/command_watchdog.py
  - dome2/sim_cmd_watchdog.py
  - dome2/explore_server_up.py
---

# The Simulation: vm_sim.launch.py, the Command Watchdog and `dm sim`

## What This Chapter Covers

The remote computer can run the whole robot in **Gazebo**: a simulated DOME drives around a world, and slam, Nav2, the explorer and station run on it as they would on the real robot. This chapter covers the four pieces that make that work:

- **`launch/vm_sim.launch.py`** starts Gazebo, the simulated robot, the sim's velocity gate, dome_nav's units and station.
- **`dome2/command_watchdog.py`** is a pure timing rule: when to stop a robot whose commands have stopped.
- **`dome2/sim_cmd_watchdog.py`** is the ROS node that applies that rule between `twist_mux` and Gazebo.
- **`dome2/explore_server_up.py`** checks that the explorer is answering, before `dm sim-go` (or `dm explore-start` on the robot) sends it a goal.

The operator sees two commands:

```bash
dm sim WORLD=house MAP=house1     # everything
dm sim-go                         # start exploring
```

## The Shape of It

`vm_sim` replaces two things on the robot: **base** (drivers, twist_mux) and an **activity** (slam, Nav2, explorer). It then includes station, so the page, voice and pad buttons come up too.

```mermaid
graph LR
    subgraph gz["Gazebo (headless)"]
        world["house.world"]
        robot["dome2 model<br/>DiffDrive, lidar"]
    end
    bridge["ros_gz_bridge"]
    rsp["robot_state_publisher<br/>dome3_sim.urdf"]
    mux["twist_mux"]
    wd["sim_cmd_watchdog"]
    nav["dome_nav: slam, Nav2,<br/>explorer (sim=True)"]
    st["station: page, LLM, pad buttons"]

    robot -- "/scan /odom /tf /clock" --> bridge
    bridge --> nav
    bridge --> rsp
    nav -- "cmd_vel_nav2" --> mux
    st -- "cmd_vel_page, /stop" --> mux
    mux -- "/cmd_vel" --> wd
    wd -- "/cmd_vel_base" --> bridge
    bridge --> robot
```

The command path has the same shape as on the robot: **every source goes into `twist_mux`, and only `twist_mux` publishes `/cmd_vel`**. What differs is what comes after it. On the robot, the base firmware reads `/cmd_vel`. In the sim, the watchdog does, and hands it on to Gazebo.

## Isolation: Never Drive the Real Robot

The robot runs on **ROS domain 0**, and it obeys any `/cmd_vel_*` it hears there. A sim on the same domain would put two robots on one set of topics, and a page arrow meant for Gazebo would move the real one.

So `vm_sim` refuses to start on domain 0, before it starts anything:

```python
ROBOT_DOMAIN_ID = "0"

def is_isolated() -> bool:
    """True if this terminal's ROS domain is not the robot's."""
    return os.environ.get("ROS_DOMAIN_ID", ROBOT_DOMAIN_ID) not in (
        "",
        ROBOT_DOMAIN_ID,
    )
```

- **Unset counts as 0**, because that is what ROS does with it.
- **An empty string also counts as 0.** `export ROS_DOMAIN_ID=` is easy to type by mistake, and ROS treats it as the default.
- **Any other domain is accepted.** The check is about not being the robot, not about being 42.

`dm sim` sets the domain to 42 itself, so the operator never sees the refusal unless they run `bl` by hand. Two other facts sit beside the refusal:

- **Gazebo's own transport ignores `ROS_DOMAIN_ID`.** Two sims on one computer would still collide, so run one at a time.
- **Other terminals need `export ROS_DOMAIN_ID=42`** to see the sim at all.

## Gazebo Inline, Not an Include

Gazebo, the robot's spawn and the topic bridge are started directly in `vm_sim`, with better_launch's `gazebo` helpers. They stand in for the robot's drivers, which `drivers.launch.py` also starts directly. Everything above the drivers comes from dome_nav's own `robot.launch.py`, with a `sim` argument that picks the sim's parameter files.

```python
def start_gazebo(world_name: str, urdf_path: str, gui: bool) -> None:
    spawn_x, spawn_y = world_spawn_xy(world_name)
    gz_args = ["-r"] if gui else ["-r", "-s"]
    gazebo.gazebo_launch("dome_nav", f"{world_name}.world", gz_args=gz_args)
    gazebo.spawn_model("dome2", urdf_path, spawn_args=...)
    gazebo.spawn_topic_bridge(
        GazeboBridge.clock_bridge(),
        GazeboBridge("/scan", "sensor_msgs/msg/LaserScan", "gz2ros"),
        GazeboBridge("/odom", "nav_msgs/msg/Odometry", "gz2ros", gazebo_type="gz.msgs.Odometry"),
        ...
        GazeboBridge("/cmd_vel_base", "geometry_msgs/msg/Twist", "ros2gz"),
    )
```

### Headless by default

`-s` runs the Gazebo server with no window. On the VM, the window renders in software and takes more than four of eight cores, enough to starve Nav2 until its heartbeat fails. The map page shows everything the sim needs to show. `--gui True` (or `GUI=1`) brings the window back for when you want to look.

### Three details that fail silently

- **The Odometry type is named by hand.** better_launch maps `nav_msgs/Odometry` to `gz.msgs.OdometryWithCovariance`, but Gazebo's DiffDrive publishes plain `gz.msgs.Odometry`. A mismatched bridge carries nothing and logs nothing.
- **The URDF goes in a params file.** Passed as one command-line argument, the robot description hangs the process spawn, so `start_robot_model` writes it to a file with `write_config`.
- **The laser frame gets a static transform.** Gazebo merges fixed-jointed links into their topmost fixed ancestor and names the sensor's frame after it, so scans arrive stamped `dome2/base_footprint/lidar`, not `laser`. A zero transform between the two lets the rest of the stack keep using `laser`.

### The robot model is a copy, kept honest by a test

`config/dome3_sim.urdf` is a hand-kept copy of the robot's `dome3.urdf`, plus Gazebo's plugins (DiffDrive on `/cmd_vel_base`, joint states, the lidar). `test_sim_urdf.py` compares the two, joint by joint: same types, parents, children and origins, apart from a short list of marker links that exist only on the robot. If someone moves the lidar on the robot and forgets the sim, a test fails.

## The Sim's Own Gate

On the robot, `twist_mux` is part of base, so `vm_sim` starts one too, from the same `twist_mux.yaml`:

```python
bl.node(
    "twist_mux", "twist_mux", "twist_mux",
    param_files=bl.find("dome2", "twist_mux.yaml"),
    params={"use_sim_time": True},
    remaps={"cmd_vel_out": "/cmd_vel"},
)
```

- **Same inputs and priorities as the robot.** The page's arrows (`cmd_vel_page`), the page's stop (`cmd_vel_stop`, `/stop`) and Nav2 (`cmd_vel_nav2`) all go through it.
- **`use_sim_time: True`** is essential. twist_mux's input timeouts are half a second; on the wall clock against a sim's `/clock`, every input would look stale or fresh at the wrong times.
- **dome_nav's sim Nav2 params send the collision monitor's output to `cmd_vel_nav2`**, so Nav2 is gated like every other source.

## The Watchdog

### Why the sim needs one

Gazebo's **DiffDrive plugin keeps the last command it got**. If whatever is publishing stops, the simulated robot carries on at that speed until something sends a zero. A crashed node, a closed browser tab or a killed terminal would leave it driving into a wall.

The real robot can't do this. Its base firmware stops the motors when no command has arrived for **200 ms** (`linorobot2_hardware/firmware/src/firmware.cpp`). The watchdog gives the sim the same rule.

### The rule, without ROS

The timing decision is a pure class, so it can be tested with plain numbers:

```python
class CommandWatchdog:
    def __init__(self, timeout_s: float):
        self.timeout_s = timeout_s
        self.last_command_s: float | None = None

    def on_command(self, now_s: float) -> None:
        self.last_command_s = now_s

    def is_stop_due(self, now_s: float) -> bool:
        """True once per silence: the first check after the timeout expires."""
        if self.last_command_s is None:
            return False
        if now_s - self.last_command_s < self.timeout_s:
            return False
        self.last_command_s = None
        return True
```

It is a two-state machine:

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Commanded: on_command
    Commanded --> Commanded: on_command (resets the time)
    Commanded --> Idle: is_stop_due after timeout → True, once
```

- **`None` means "idle"**: nothing to stop. A robot that was never commanded is never sent a stop.
- **The stop is sent once per silence.** Clearing `last_command_s` after reporting a stop means the next check returns `False`. A stream of zeros would be harmless, but it would also look, on `/cmd_vel_base`, like a source still driving.
- **Time comes in as an argument.** The class never reads a clock, so the tests pass made-up seconds and need no sleeping.

### The node around it

```python
def on_cmd_vel(self, msg: Twist) -> None:
    self.watchdog.on_command(self.now_s())
    self.base_pub.publish(msg)

def on_check(self) -> None:
    if self.watchdog.is_stop_due(self.now_s()):
        self.base_pub.publish(Twist())
```

- **It relays, then watches.** Every `/cmd_vel` goes straight on to `/cmd_vel_base`; the watchdog only adds the zero.
- **It checks every 50 ms**, so a stop goes out between 200 and 250 ms after the last command.
- **Its clock is the node's**, and the node runs with `use_sim_time: True`. The 200 ms is sim time, which is what the simulated robot experiences.

### Why downstream of twist_mux

The watchdog sits after the gate, not in front of each source. twist_mux already publishes whatever source wins, so one watchdog on its output covers them all. And `/cmd_vel` keeps exactly one publisher, `twist_mux`, as on the robot. `dm check-cmd-vel` gives the same answer in sim and on the robot.

## Station Inside the Sim

`vm_sim` includes station by default:

```python
if station:
    bl.include(
        "dome2", "station.launch.py", pass_launch_func_args=False, sim_time=True
    )
```

`pass_launch_func_args=False` is not decoration. better_launch normally forwards the **top-level** file's arguments to every include (chapter 1). Here the top-level file is `vm_sim`, which has `explorer=True`, so station would have started a second explorer. Station also passes `sim_time` to its own includes by hand, because `vm_sim` has no `sim_time` for better_launch to forward.

The page's arrows work in the sim: dome_viz turns them off only when told `--replay True`, which only a bag replay says.

## `dm sim` and `dm sim-go`

### `dm sim`

```make
sim: WORLD ?= house
sim: ## The whole stack in Gazebo, on ROS domain 42
	@$(SOURCE_WS); \
	LIBGL_ALWAYS_SOFTWARE=1 ROS_DOMAIN_ID=$(SIM_DOMAIN) bl dome2 vm_sim.launch.py \
		--world_name $(WORLD) --map_name $(or $(MAP),$(WORLD))$(if $(filter 1,$(GUI)), --gui True)
```

- **`WORLD ?= house` and `MAP` defaults to the world's name.** `WORLD ?=` lets the command line override it; `$(or $(MAP),$(WORLD))` does the same for the map.
- **`GUI=1`** (it must be `0` or `1`) adds `--gui True`.
- **The domain is set for this command only**, not exported to the operator's shell. `sim` is a VM-only target: the Makefile refuses it unless `DOME_MODE` is `remote`.
- **One `bl` process**, so Ctrl-C stops the sim, the nav stack and station together.

### `dm sim-go` and the server check

The explorer sits idle until a goal arrives on its `/explore_area` action. `sim-go` sends one, but first checks that something will answer:

```make
sim-go: ## Start exploring in the sim
	@$(SOURCE_WS); export ROS_DOMAIN_ID=$(SIM_DOMAIN); \
	python3 -m dome2.explore_server_up || exit 1; \
	$(EXPLORE_GOAL)
```

`dm explore-start` on the robot runs the same check, on the domain the shell is already on, then sends the same goal (`EXPLORE_GOAL`, with an empty `map_name`). The check is shared, so its failure message names both ways to start an explorer: `dm explore MAP=<name>` on the robot, `dm sim` on the VM.

Without the check, a goal sent with no sim running waits forever. The obvious check, `ros2 action list`, gives the wrong answer both ways:

| Method | With the sim stopped | With the sim running |
|---|---|---|
| `ros2 action list` (through the daemon) | still lists `/explore_area` for a while | lists it |
| `ros2 action list --no-daemon` | doesn't list it | **also doesn't list it**: returns before discovery finishes |
| `ActionClient.wait_for_server(timeout_sec=5)` | waits 5 s, then false | true as soon as discovery finds it (about 3 s for the whole `dm sim-go` start) |

So `explore_server_up` asks the action server itself:

```python
def is_server_up(timeout_s: float = TIMEOUT_S) -> bool:
    rclpy.init()
    try:
        node = rclpy.create_node("explore_server_up")
        client = ActionClient(node, ExploreArea, ACTION_NAME)
        return client.wait_for_server(timeout_sec=timeout_s)
    finally:
        rclpy.shutdown()
```

`wait_for_server` spins until the server's own endpoints are matched, which is a direct answer to the question being asked. The daemon's cache is never involved.

## Testing Without Gazebo

None of these tests starts Gazebo:

- **`test_vm_sim_launch.py`** replaces `BetterLaunch` with a recorder, and stubs `start_gazebo` and `start_robot_model`. It checks the refusals (domain unset, empty or 0; no map name), the default nodes and includes, `--station False`, and the robot-only mode.
- **`test_command_watchdog.py`** drives `CommandWatchdog` with made-up times.
- **`test_sim_urdf.py`** compares the sim URDF with the robot's, joint by joint, and checks the plugin topics.
- **`test_explore_server_up.py`** runs on a private ROS domain: no server means false, a stand-in `ActionServer` means true.
- **`test_makefile_forwarding.py`** dry-runs the targets: `sim` and `sim-go` (the domain, the world, the map and `--gui`) and `explore-start`, which must check the server before it sends the goal.

Running the sim itself is a manual check.

## Observations

- **The sim URDF is a copy.** The parity test catches drift, but generating the sim file from `dome3.urdf` plus a plugin block would remove the copy altogether.
- **Domain 42 appears in two places**: `SIM_DOMAIN` in the Makefile and the README. `vm_sim` only checks "not 0". If a second sim domain is ever needed, the Makefile is the one place to change.
- **`sim-go` holds the terminal for the whole exploration.** Ctrl-C there cancels the goal. A `--detach` mode that sends the goal and returns would suit scripted runs better.
- **The watchdog's 200 ms is a copy of a firmware constant.** If the firmware's timeout changes, the sim won't follow; a comment points at the line, but nothing checks it.
- **Two sims on one computer would still collide** in Gazebo's transport, which ignores the ROS domain. A `GZ_PARTITION` set from the domain would separate them.
