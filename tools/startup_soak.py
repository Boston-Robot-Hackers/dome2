#!/usr/bin/env python3
# startup_soak.py — start and stop slam, Nav2 or the camera many times, and check each
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-13
# Updated: 2026-12-13
# Open Source Under MIT license
"""The still-robot parts of the one session for six issues.

Starts and stops the same part of the robot software many times, and checks each start.

  startup_soak.py nav --start include --count 10 --stop-after-hangs 2
  startup_soak.py nav --start process --count 30
  startup_soak.py camera --count 10

Why: some start-ups fail only sometimes, so one run proves nothing. This runs
many cycles and counts the failures: dome_nav I31 (Nav2's container comes up
with no parts loaded), I36 (slam_toolbox never becomes active) and dome_vision
I06 (the camera aborts or leaves processes behind). `nav` also checks the map
files slam_manager writes (I16).

One nav cycle:
  1. Start dome_nav's `slam` unit and `nav2` unit as two separate launches
     (`dome_nav robot.launch.py --unit ...`), each in its own pseudo-terminal.
  2. Poll until slam_toolbox and bt_navigator are both lifecycle-active, for
     at most START_TIMEOUT_S. If Nav2's container still has no components
     after HANG_AFTER_S, ask the launcher for its thread stacks (SIGUSR1).
  3. Count the components in /nav2_container. Wait up to MAP_FILES_TIMEOUT_S
     for the map files (only if slam became active).
  4. Ctrl-C both launches, kill any process of theirs that survives
     STOP_TIMEOUT_S, and count those as leftovers.
  5. Check the map files once more, after the stop, so a save at shutdown is judged.

One camera cycle: start dome_vision_ros's launch, poll until the `dome_vision`
node is active, let it run CAMERA_RUN_S, then stop it. Odd cycles stop with
Ctrl-C to the launch, even ones with SIGTERM straight to the camera node.

Result line, printed and appended to results.csv (every field, then `good`):
  cycle             1, 2, ...
  slam_active_s     seconds until slam_toolbox was active; None: never
  nav2_active_s     seconds until bt_navigator was active; None: never
  nav2_components   components in nav2_container; 0 is the I31 hang
  has_map_files     .posegraph, .pgm and .yaml exist and the picture is no
                    older than the pose graph
  leftovers         processes that had to be killed after the stop
  stop              (camera) ctrl-c or sigterm
  active_s          (camera) seconds until the node was active; None: never
  bad_lines         (camera) log lines with a crash marker (BAD_CAMERA_OUTPUT)
  good              nav: both active, map files, no leftovers. camera: active,
                    no bad lines, no leftovers
nav2_components == 0 counts as a hang for --stop-after-hangs (0: never stop).

--start picks the mode of startup_trace.py, which wraps each launch. Today
dome_nav's slam and nav2 units start their upstream launch files themselves
as `ros2 launch` processes (launch_units.start_ros2_launch), so both modes
run the same real launch files, as they are. `include` only adds a trace of
better_launch's include queue, which these units no longer use; `process` is
the older experiment that made every `bl.include` of a ROS 2 launch file a
`ros2 launch` process, and now changes nothing for them. The trace goes to
<cycle>_<unit>.trace.

Before running:
  - Base is running and its /scan, /odom and the odom to base_link transform
    arrive.
  - No slam_toolbox, Nav2, explorer or camera is running (a second
    slam_toolbox answers the first one's configure request, one of the I36
    failures). The script refuses to start otherwise, and stops only what it
    started.
  - Nav2 is live: no goal is sent, but keep the wheels off the floor or the
    robot safe to move, and the pad in hand.

It refuses to start if a Fast DDS lock is stuck or the above is false. After
each cycle (before the next) it stops if a lock is stuck, the cycle's nodes are
still on the graph after STOP_TIMEOUT_S, or (nav) base data stopped arriving;
also after --stop-after-hangs hangs. Stopping early still exits with code 0:
read the last lines printed, not the exit status.

A stuck lock: Fast DDS guards its shared memory in /dev/shm with semaphore
files (sem.fastdds_*_mutex). A process killed while holding one leaves it shut,
and every new ROS program then hangs, as on 2026-12-12. Hence the checks.

Results go to ~/startup_soak/<YYYYmmdd-HHMMSS>-<nav|camera>/: results.csv,
one <cycle>_<unit>.log per launch (nav; the camera's is <cycle>.log), the
.trace files (nav), and dome/ (nav), the DOME_HOME of the cycles, with their
maps under dome/slam_maps/soak_<start>_<cycle>.
"""

import argparse
import datetime
import os
import pty
import shlex
import signal
import struct
import subprocess
import sys
import threading
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import psutil
import rclpy
from ament_index_python.packages import get_package_share_directory
from composition_interfaces.srv import ListNodes
from lifecycle_msgs.msg import State
from lifecycle_msgs.srv import GetState
from nav_msgs.msg import Odometry
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformListener

# Timeouts: START_TIMEOUT_S limits waiting for "active"; HANG_AFTER_S is when an
# empty Nav2 container is judged hung; STOP_TIMEOUT_S is the grace after Ctrl-C.
TRACER = Path(__file__).with_name("startup_trace.py")
NAV_NODES = ("slam_toolbox", "nav2_container", "bt_navigator", "explore_manager")
CAMERA_NODE = "dome_vision"
CAMERA_EXECUTABLE = "dome_vision_ros_node"
START_TIMEOUT_S = 90.0
HANG_AFTER_S = 40.0
MAP_FILES_TIMEOUT_S = 30.0
STOP_TIMEOUT_S = 20.0
QUIT_DIALOG_S = 0.5  # pause between Ctrl-C and Enter in better_launch's quit dialog
CAMERA_RUN_S = 5.0
BASE_DATA_S = 5.0
LOCK_SAMPLES = 10  # lock reads over one second; a lock must stay shut in all
SHARED_MEMORY = Path("/dev/shm")
BAD_CAMERA_OUTPUT = (b"terminate called", b"Aborted", b"usbPlatformRead", b"core dump")


@dataclass
class NavResult:
    """One nav cycle; field order is the column order of the output."""

    cycle: int
    slam_active_s: float | None
    nav2_active_s: float | None
    nav2_components: int
    has_map_files: bool
    leftovers: int

    def is_hung(self) -> bool:
        """The I31 symptom: Nav2's container has no components loaded."""
        return self.nav2_components == 0

    def is_good(self) -> bool:
        return (
            self.slam_active_s is not None
            and self.nav2_active_s is not None
            and self.has_map_files
            and self.leftovers == 0
        )


@dataclass
class CameraResult:
    cycle: int
    stop: str
    active_s: float | None
    bad_lines: int
    leftovers: int

    def is_good(self) -> bool:
        return self.active_s is not None and self.bad_lines == 0 and not self.leftovers


# One launch process, run as `bl` would run it: in its own session (setsid) with
# a pseudo-terminal as stdin, stdout and stderr, because better_launch's UI reads
# keys from the terminal. A daemon thread copies everything the launch writes on
# the pty master into log_path. `family` is the launcher plus all its descendants,
# captured by remember_family() and later used to signal and to count leftovers.
class Launch:
    """One launch file in its own pseudo-terminal, as better_launch's UI needs."""

    def __init__(self, command: list[str], log_path: Path, env: dict[str, str]):
        self.log_path = log_path
        self.terminal, launch_side = pty.openpty()
        self.process = subprocess.Popen(
            command,
            stdin=launch_side,
            stdout=launch_side,
            stderr=launch_side,
            env={**os.environ, **env},
            start_new_session=True,
        )
        os.close(launch_side)
        self.family: list[psutil.Process] = []
        self.copier = threading.Thread(target=self.copy_output, daemon=True)
        self.copier.start()

    # Thread body: copy the pty master to the log file, 64 KiB at a time. os.read
    # raises OSError (EIO) once every process holding the slave side has exited;
    # that ends the loop and closes the file.
    def copy_output(self) -> None:
        with open(self.log_path, "wb") as log:
            while True:
                try:
                    log.write(os.read(self.terminal, 65536))
                except OSError:  # the launch closed its end
                    break

    # Snapshot the process tree with psutil (launcher first, then all descendants).
    # Must run while the parent links exist: once the launcher dies its children are
    # re-parented and can no longer be found from it. Each call replaces `family`;
    # if the launcher has already exited the previous snapshot is kept.
    def remember_family(self) -> None:
        """Note every process of this launch while the parent links still exist."""
        if self.process.poll() is None:
            launcher = psutil.Process(self.process.pid)
            self.family = [launcher, *launcher.children(recursive=True)]

    # Diagnostic for a hung start: take a fresh snapshot, then send SIGUSR1 to every
    # member whose command line contains startup_trace.py (the launcher and the
    # service it forked). startup_trace.py registered faulthandler on SIGUSR1, so
    # each one writes all its thread stacks to the .trace file. Nothing else is
    # signalled.
    def dump_stacks(self) -> None:
        """Ask the launcher and its forked launch service for their stacks."""
        self.remember_family()
        for member in self.family:
            if TRACER.name in " ".join(member.cmdline()):
                member.send_signal(signal.SIGUSR1)

    # Stop the launch and return how many processes had to be killed.
    #  1. Snapshot the family.
    #  2. If the launcher is alive, write Ctrl-C (0x03) to the pty, wait
    #     QUIT_DIALOG_S, write Enter: better_launch's UI reads Ctrl-C as a key
    #     and then asks for confirmation.
    #  3. psutil.wait_procs() gives the family STOP_TIMEOUT_S to exit; survivors are
    #     SIGKILLed and counted.
    #  4. Reap the launcher, join the copier thread (5 s), close the pty master.
    # Only processes in the snapshot are touched; a process started after step 1 is
    # not seen.
    def stop(self) -> int:
        """Ctrl-C the launch; kill and count whatever it leaves behind."""
        self.remember_family()
        if self.process.poll() is None:
            # better_launch's UI reads Ctrl-C as a key, then asks; Enter is "yes".
            os.write(self.terminal, b"\x03")
            time.sleep(QUIT_DIALOG_S)
            os.write(self.terminal, b"\r")
        _, left = psutil.wait_procs(self.family, timeout=STOP_TIMEOUT_S)
        for member in left:
            print(f"    left behind, killing: {member}")
            member.kill()
        self.process.wait()
        self.copier.join(timeout=5.0)
        os.close(self.terminal)
        return len(left)


# The script's own ROS 2 node ("startup_soak"). All graph checks go through it:
# service calls, topic subscriptions, the TF buffer and the node list. It does
# not spin on its own; the methods below spin it with rclpy.spin_once or
# spin_until_future_complete, so every wait here is polling in this one thread.
class GraphProbe:
    """The script's own ROS node, asking the live graph about the launches."""

    def __init__(self):
        rclpy.init()
        self.node = rclpy.create_node("startup_soak")

    def spin(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            rclpy.spin_once(self.node, timeout_sec=0.1)

    # Call a service with an empty request and return the reply, or None. A fresh
    # client is made per call and destroyed afterwards, so a service of a node that
    # has since died leaves nothing behind. None means the service was not on the
    # graph within 0.5 s, or did not answer within 2 s; callers cannot tell those
    # apart, and treat both as "not there / not ready".
    def call(self, service_type, name: str):
        """The service's reply, or None when it is absent or does not answer."""
        client = self.node.create_client(service_type, name)
        try:
            if not client.wait_for_service(timeout_sec=0.5):
                return None
            future = client.call_async(service_type.Request())
            rclpy.spin_until_future_complete(self.node, future, timeout_sec=2.0)
            return future.result() if future.done() else None
        finally:
            self.node.destroy_client(client)

    # True when the node's lifecycle state is ACTIVE, from /<node>/get_state
    # (lifecycle_msgs/GetState). False for any other state and for no answer. Used
    # for the lifecycle nodes slam_toolbox and bt_navigator, and for dome_vision.
    def is_active(self, node_name: str) -> bool:
        reply = self.call(GetState, f"/{node_name}/get_state")
        return (
            reply is not None and reply.current_state.id == State.PRIMARY_STATE_ACTIVE
        )

    # How many components Nav2's composition container has loaded, from
    # /nav2_container/_container/list_nodes (composition_interfaces/ListNodes).
    # 0 when the call gets no answer, so a dead container reads the same as the
    # I31 hang, an alive one with nothing loaded.
    def component_count(self) -> int:
        reply = self.call(ListNodes, "/nav2_container/_container/list_nodes")
        return 0 if reply is None else len(reply.full_node_names)

    # Listen for BASE_DATA_S and return what did not arrive: /scan (LaserScan) and
    # /odom (Odometry), subscribed with the sensor-data QoS (best effort) so a
    # best-effort publisher matches, plus the odom to base_link transform, looked up
    # at time 0 (latest) in a TF buffer fed by a TransformListener. The subscriptions
    # and listener are removed again, so nothing from this check keeps running.
    # Empty list means base is alive.
    def missing_base_data(self) -> list[str]:
        """What base should be sending and isn't, over a few seconds."""
        arrived = set()
        subscriptions = [
            self.node.create_subscription(
                message_type,
                topic,
                lambda _, topic=topic: arrived.add(topic),
                qos_profile_sensor_data,
            )
            for topic, message_type in (("/scan", LaserScan), ("/odom", Odometry))
        ]
        transforms = Buffer()
        listener = TransformListener(transforms, self.node)
        self.spin(BASE_DATA_S)
        missing = [topic for topic in ("/scan", "/odom") if topic not in arrived]
        if not transforms.can_transform("odom", "base_link", Time()):
            missing.append("the odom to base_link transform")
        listener.unregister()
        for subscription in subscriptions:
            self.node.destroy_subscription(subscription)
        return missing

    # Which of `names` are on the ROS graph now (graph node names, from the node's
    # discovery, not from the process table). A node name can appear more than once
    # if two copies run; callers dedupe when they print.
    def running(self, names: tuple[str, ...]) -> list[str]:
        return [name for name in self.node.get_node_names() if name in names]

    # Poll running(names) every 0.5 s, for at most STOP_TIMEOUT_S, until none is
    # left; return those still there. A node can stay on the graph for a short
    # while after its process ends, so one look right after a stop is not enough.
    def wait_until_gone(self, names: tuple[str, ...]) -> list[str]:
        end = time.monotonic() + STOP_TIMEOUT_S
        while self.running(names) and time.monotonic() < end:
            self.spin(0.5)
        return self.running(names)


# Find Fast DDS shared-memory locks that are held shut. Fast DDS keeps named
# POSIX semaphores in /dev/shm as files named sem.fastdds_*_mutex. A lock held
# for a moment is normal, so the files are read LOCK_SAMPLES times over one
# second and only those shut at every sample are reported (file names, sorted).
def stuck_locks(directory: Path = SHARED_MEMORY) -> list[str]:
    """Fast DDS's shared-memory locks that stay shut for a whole second."""
    shut = set(directory.glob("sem.fastdds_*_mutex"))
    for _ in range(LOCK_SAMPLES):
        shut = {path for path in shut if is_shut(path)}
        time.sleep(1.0 / LOCK_SAMPLES)
    return sorted(path.name for path in shut)


# Read a semaphore file directly: its first four bytes are the glibc sem_t value
# (native byte order, unsigned), the count of free slots. 0 means a holder has
# it. A file that disappears between listing and reading counts as open.
def is_shut(lock: Path) -> bool:
    """A glibc semaphore starts with its value: 0 while somebody holds it."""
    try:
        return struct.unpack("I", lock.read_bytes()[:4])[0] == 0
    except FileNotFoundError:  # its last user just left
        return False


# Decide whether another cycle would still mean something, in this order: a
# stuck lock first (while one is stuck, the ROS calls below hang, so they must
# not run); then the cycle's own nodes still on the graph after STOP_TIMEOUT_S;
# then, if is_base_needed, base data not arriving. Returns the reason as text,
# or "" when the next cycle may start. Does not itself kill anything.
def why_stop(probe: GraphProbe, names: tuple[str, ...], is_base_needed: bool) -> str:
    """Why another cycle would prove nothing; empty when all is well."""
    if locks := stuck_locks():  # first: with one stuck, the ROS calls below hang
        return f"stuck shared-memory lock: {', '.join(locks)}"
    if still_there := probe.wait_until_gone(names):
        return f"still on the graph: {', '.join(still_there)}"
    if is_base_needed and (missing := probe.missing_base_data()):
        return f"not arriving from base: {', '.join(missing)}"
    return ""


# Pre-flight at start-up: spin 5 s so discovery settles, then exit the script
# with a message if any `forbidden` node is already on the graph, or (when
# is_base_needed) base data is missing. Exits through sys.exit(str), which
# prints the message to stderr and returns status 1.
def check_ready(probe: GraphProbe, forbidden: tuple[str, ...], is_base_needed: bool):
    probe.spin(5.0)
    if found := probe.running(forbidden):
        sys.exit(f"Already running, stop them first: {', '.join(sorted(set(found)))}")
    if is_base_needed and (missing := probe.missing_base_data()):
        sys.exit(f"Not arriving from base: {', '.join(missing)}")


def launch_file(package: str) -> str:
    return os.path.join(
        get_package_share_directory(package), "launch", "robot.launch.py"
    )


# True when <stem>.posegraph, .pgm and .yaml all exist and the picture's mtime is
# not older than the pose graph's. slam_manager saves the pose graph and the
# picture separately; a picture older than the pose graph means the save was cut
# short. Compares modification times only, not contents.
def has_map_files(stem: Path) -> bool:
    """True when the picture is there and no older than the pose graph."""
    paths = [stem.with_suffix(s) for s in (".posegraph", ".pgm", ".yaml")]
    if not all(path.exists() for path in paths):
        return False
    pose_graph, picture, _ = (path.stat().st_mtime for path in paths)
    return picture >= pose_graph


# Poll every 0.5 s, for at most START_TIMEOUT_S, until both slam_toolbox and
# bt_navigator are lifecycle-ACTIVE; each is recorded once, as seconds since the
# call began. Once more than HANG_AFTER_S has passed and Nav2's container has no
# components, dump the Nav2 launcher's stacks (once) for the I31 trace. Returns
# (slam_s, nav2_s); None for one that never became active. bt_navigator stands
# for "Nav2 up".
def wait_for_nav(probe: GraphProbe, nav2: Launch) -> tuple[float | None, float | None]:
    """Seconds until slam and Nav2 were active; None for one that never was."""
    start = time.monotonic()
    active_s: dict[str, float] = {}
    is_dumped = False
    while len(active_s) < 2 and time.monotonic() - start < START_TIMEOUT_S:
        for name in ("slam_toolbox", "bt_navigator"):
            if name not in active_s and probe.is_active(name):
                active_s[name] = round(time.monotonic() - start, 1)
        waited_s = time.monotonic() - start
        if not is_dumped and waited_s > HANG_AFTER_S and not probe.component_count():
            nav2.dump_stacks()
            is_dumped = True
        probe.spin(0.5)
    return active_s.get("slam_toolbox"), active_s.get("bt_navigator")


# One nav cycle, as NavResult. Starts two Launch objects, each running
# startup_trace.py around `dome_nav robot.launch.py --unit slam|nav2`
# (--launch-args are appended), with DOME_HOME pointing into the output
# directory so maps land there. Waits for both to be active, counts Nav2's
# components, then waits up to MAP_FILES_TIMEOUT_S for the map files (no wait
# if slam never became active). The `finally` always stops both launches, Nav2
# first, and adds their leftovers. The map files are checked once more after
# the stop, so a save made during shutdown also counts.
def nav_cycle(probe: GraphProbe, cycle: int, args, out: Path) -> NavResult:
    """One start, check and stop of slam and Nav2; see the module docstring."""
    map_name = f"soak_{args.start}_{cycle}"
    # A fresh DOME_HOME per run keeps the soak's maps apart from the robot's own.
    env = {"DOME_HOME": str(out / "dome")}

    def start(unit: str, *unit_args: str) -> Launch:
        name = f"{cycle:02d}_{unit}"
        tracer = [sys.executable, str(TRACER), str(out / f"{name}.trace"), args.start]
        command = [*tracer, launch_file("dome_nav"), "--unit", unit, *unit_args]
        command += shlex.split(args.launch_args)
        return Launch(command, out / f"{name}.log", env)

    slam = start("slam", "--map_name", map_name)
    nav2 = start("nav2")
    try:
        slam_active_s, nav2_active_s = wait_for_nav(probe, nav2)
        components = probe.component_count()
        stem = out / "dome" / "slam_maps" / map_name
        end = time.monotonic() + (MAP_FILES_TIMEOUT_S if slam_active_s else 0)
        while not has_map_files(stem) and time.monotonic() < end:
            probe.spin(0.5)
    finally:
        leftovers = nav2.stop() + slam.stop()
    # Checked after the stop, so a save at shutdown is judged too.
    return NavResult(
        cycle, slam_active_s, nav2_active_s, components, has_map_files(stem), leftovers
    )


# Run --count nav cycles in a row, recording each. After each cycle, stop early
# if --stop-after-hangs (when above 0) hangs have been seen, or if why_stop()
# gives a reason. Returns the results so far. A start-up that fails is a result
# with good=False; an unexpected exception ends the run.
def run_nav(probe: GraphProbe, args, out: Path) -> list[NavResult]:
    results: list[NavResult] = []
    while len(results) < args.count:
        results.append(nav_cycle(probe, len(results) + 1, args, out))
        record(results[-1], out)
        if 0 < args.stop_after_hangs <= sum(r.is_hung() for r in results):
            print("Enough hangs recorded; stopping early.")
            break
        if reason := why_stop(probe, NAV_NODES, is_base_needed=True):
            print(f"Stopping here, {reason}")
            break
    return results


# One camera cycle, as CameraResult. Starts dome_vision_ros's robot.launch.py,
# polls dome_vision until active (or START_TIMEOUT_S), then lets it run for
# CAMERA_RUN_S. On even cycles it finds the dome_vision_ros_node process in the
# family (the executable name in the first two command-line words) and sends the
# last match SIGTERM, waiting up to STOP_TIMEOUT_S, before launch.stop(); on
# odd cycles launch.stop() alone does the Ctrl-C. This exercises both ways the
# camera gets shut down. The log is then scanned for crash markers.
def camera_cycle(probe: GraphProbe, cycle: int, out: Path) -> CameraResult:
    """Stop by Ctrl-C on odd cycles, by SIGTERM straight to the node on even ones."""
    stop = "ctrl-c" if cycle % 2 else "sigterm"
    launch = Launch(
        [sys.executable, launch_file("dome_vision_ros")], out / f"{cycle:02d}.log", {}
    )
    start = time.monotonic()
    active_s = None
    try:
        while active_s is None and time.monotonic() - start < START_TIMEOUT_S:
            if probe.is_active(CAMERA_NODE):
                active_s = round(time.monotonic() - start, 1)
            probe.spin(0.5)
        probe.spin(CAMERA_RUN_S)
        launch.remember_family()
        camera = [
            member
            for member in launch.family
            if any(CAMERA_EXECUTABLE in part for part in member.cmdline()[:2])
        ]
        if stop == "sigterm" and camera:
            camera[-1].send_signal(signal.SIGTERM)
            psutil.wait_procs(camera, timeout=STOP_TIMEOUT_S)
    finally:
        leftovers = launch.stop()
    return CameraResult(
        cycle, stop, active_s, count_bad_lines(launch.log_path.read_bytes()), leftovers
    )


# Count lines of the launch log that contain any BAD_CAMERA_OUTPUT marker
# (a plain byte-string search; one line counts once however many match).
def count_bad_lines(output: bytes) -> int:
    return sum(
        any(bad in line for bad in BAD_CAMERA_OUTPUT) for line in output.splitlines()
    )


# Run --count camera cycles, recording each, and stop early if why_stop() gives a
# reason. The camera needs no base data, so that check is off. Returns the
# results so far.
def run_camera(probe: GraphProbe, args, out: Path) -> list[CameraResult]:
    results = []
    for cycle in range(1, args.count + 1):
        results.append(camera_cycle(probe, cycle, out))
        record(results[-1], out)
        if reason := why_stop(probe, (CAMERA_NODE,), is_base_needed=False):
            print(f"Stopping here, {reason}")
            break
    return results


# Print one result as key=value pairs and append it to results.csv in `out`.
# The header row (the dataclass fields plus `good`) is written when the file
# does not exist yet. Values go in as str() with no quoting, which is safe as
# no field holds a comma.
def record(result: NavResult | CameraResult, out: Path) -> None:
    """Print one result and append it to results.csv."""
    row = asdict(result) | {"good": result.is_good()}
    print("  ".join(f"{key}={value}" for key, value in row.items()), flush=True)
    path = out / "results.csv"
    if not path.exists():
        names = [f.name for f in fields(result)] + ["good"]
        path.write_text(",".join(names) + "\n", encoding="utf-8")
    with open(path, "a", encoding="utf-8") as table:
        table.write(",".join(str(value) for value in row.values()) + "\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parts = parser.add_subparsers(dest="part", required=True)
    nav = parts.add_parser("nav", help="slam and nav2 units, side by side")
    nav.add_argument("--start", choices=("include", "process"), required=True)
    nav.add_argument("--count", type=int, default=10)
    nav.add_argument("--stop-after-hangs", type=int, default=0, help="0: never")
    nav.add_argument(
        "--launch-args", default="", help='e.g. "--sim True --sim_time True" on the VM'
    )
    camera = parts.add_parser("camera", help="dome_vision")
    camera.add_argument("--count", type=int, default=10)
    return parser.parse_args()


# Order: parse arguments; refuse if a lock is stuck (before any ROS call, which
# would hang); start the probe node; build the output directory name from the
# local time; pre-flight with check_ready(); create the directory; run the
# cycles; print the count of good ones. Returns normally, so the exit status
# is 0 even when a run stopped early or had failures.
def main():
    args = parse_args()
    if locks := stuck_locks():
        sys.exit(f"Stuck shared-memory lock: {', '.join(locks)}")
    probe = GraphProbe()
    stamp = datetime.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    out = Path.home() / "startup_soak" / f"{stamp}-{args.part}"
    if args.part == "nav":
        check_ready(probe, NAV_NODES, is_base_needed=True)
        run = run_nav
    else:
        check_ready(probe, (CAMERA_NODE,), is_base_needed=False)
        run = run_camera
    out.mkdir(parents=True)
    print(f"Results in {out}")
    results = run(probe, args, out)
    print(f"{sum(r.is_good() for r in results)} of {len(results)} good. {out}")


if __name__ == "__main__":
    main()
