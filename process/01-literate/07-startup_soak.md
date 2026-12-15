---
version: "1.1"
generated: "2026-12-15"
covers:
  - tools/startup_soak.py
  - tools/startup_trace.py
---

# Start-up Soak Testing: `startup_soak.py` and `startup_trace.py`

## What these tools are for

Some robot start-ups fail **only sometimes**. Nav2's container comes up with nothing loaded, slam_toolbox never becomes active, or the camera aborts or leaves processes behind. One good start proves nothing.

**`tools/startup_soak.py`** starts and stops the same part of the stack many times, checks each start, and counts the failures. **`tools/startup_trace.py`** is a thin wrapper that runs one launch file the way `bl` does, with extra logging around the step where an include can get lost.

Both are **diagnostic tools** run by hand on a still robot. Neither one is part of a normal run.

```mermaid
flowchart LR
    soak[startup_soak.py] -->|per cycle, per unit| trace[startup_trace.py]
    trace -->|runpy| launch[dome_nav robot.launch.py --unit slam / nav2]
    soak -->|GraphProbe node| graph[(ROS graph)]
    soak -->|psutil| procs[(process tree)]
    soak -->|reads| shm[/dev/shm Fast DDS locks/]
    soak --> csv[results.csv + logs + traces]
```

## `startup_trace.py`: watching the include queue

### The problem it instruments

better_launch hands a ROS 2 include to a **forked launch service through a multiprocessing queue**. When Nav2's container stays empty, its include may never have arrived. The question is *how far it got*: was it queued, was it sent down the pipe, and did the service read it?

The tool answers that **without editing better_launch or dome_nav**. It patches two methods of `Ros2LaunchWrapper` at runtime, then runs the real launch file with `runpy`.

### One trace file shared by two processes

The trace file is opened **line-buffered and before the fork**, so the launcher and the forked service both append to it. Each line carries its pid.

`faulthandler.register(SIGUSR1, all_threads=True)` turns the file into a stack dump target as well. Sending SIGUSR1 to either process writes every thread's stack to it.

```python
class Trace:
    def __init__(self, path: str):
        self.stream = open(path, "a", buffering=1, encoding="utf-8")
        faulthandler.register(signal.SIGUSR1, file=self.stream, all_threads=True)
```

### Patching both ends of the queue

The patch is a classic *monkey-patching wrapper*: save the original, call it, then log.

- **Sender side:** `queue_ros2_actions` logs "include queued". It then starts a 5 s timer that reports the queue's internals: unsent items in `_buffer`, whether the feeder thread is alive, and whether bytes are waiting unread in the pipe.
- **Receiver side:** the patched `__init__` wraps the queue's `get` so that the service logs "waiting" and "received". It also replaces `_on_queue_feeder_error`, so that a pickling failure in the feeder thread is logged instead of silently dropped.

```python
def traced_queue_actions(self, *actions):
    original_queue_actions(self, *actions)
    trace.log(f"launcher: include queued, service pid {self.pid}")
    threading.Timer(STUCK_CHECK_S, log_queue_state,
                    (trace, self._launch_action_queue)).start()
```

The three numbers from `log_queue_state` narrow down where an include is stuck. This reading is inferred from how `multiprocessing.Queue` works, not from a captured case of each:

| `unsent` | `sender_alive` | `unread_in_pipe` | Meaning |
|---|---|---|---|
| > 0 | False | — | the feeder thread died; the include never left |
| 0 | — | True | it was sent, but the service never read it |
| 0 | — | False | it was read; the hang is later |

**This reads private attributes** (`_buffer`, `_thread`, `_reader`) of `multiprocessing.Queue`. That is acceptable in a diagnostic, but it breaks on a Python that renames them.

### The `process` fallback

With `process` as the mode, `BetterLaunch._include_ros2_launchfile` is replaced. Each ROS 2 include then becomes its own `ros2 launch` subprocess, and the queue is not used at all.

dome_nav's `slam` and `nav2` units start their upstream files as `ros2 launch` processes themselves (`launch_units.start_ros2_launch`). So for them **both modes run the same real launch files**, and `include` only adds a trace of a queue they don't use.

## `startup_soak.py`: many cycles, each one judged

### Two kinds of cycle

- **`nav`:** start dome_nav's `slam` and `nav2` units as two separate launches, wait for both to be lifecycle-active, count Nav2's components, check the map files, then stop both.
- **`camera`:** start dome_vision_ros, wait for `dome_vision` to be active, let it run 5 s, then stop it. Odd cycles stop it with Ctrl-C and even cycles with SIGTERM straight to the node, so both shutdown paths are exercised.

```mermaid
sequenceDiagram
    participant S as startup_soak
    participant L as Launch (pty)
    participant G as ROS graph
    S->>L: start slam, start nav2
    loop every 0.5 s, up to 90 s
        S->>G: get_state slam_toolbox / bt_navigator
        alt > 40 s and nav2_container empty
            S->>L: SIGUSR1 (stack dump, once)
        end
    end
    S->>G: list_nodes on nav2_container
    S->>S: wait up to 30 s for map files
    S->>L: Ctrl-C, Enter; kill survivors after 20 s
    S->>S: check map files again, record row
    S->>G: why_stop? (locks, nodes left, base data)
```

### A launch in a pseudo-terminal

better_launch's UI **reads keys from a terminal**. Running it under a pipe would not behave like `bl`. So `Launch` gives each one a real pty:

- **`start_new_session=True`** puts it in its own session, as `bl` would be.
- **A daemon thread** copies the pty master to a log file. When every holder of the slave side exits, `os.read` raises `EIO`, which ends the loop.
- **Stopping** writes `0x03` (Ctrl-C) to the pty, waits half a second, then writes Enter, because better_launch asks "quit?" before it quits.

```python
os.write(self.terminal, b"\x03")
time.sleep(QUIT_DIALOG_S)
os.write(self.terminal, b"\r")
_, left = psutil.wait_procs(self.family, timeout=STOP_TIMEOUT_S)
```

### Remembering the process family

Leftovers are counted against `family`, a psutil snapshot of the launcher and all its descendants. **The snapshot must be taken while the launcher is alive.** Once it dies, its children are re-parented to init and can no longer be found from it. So `remember_family()` is called just before signalling, and it keeps the old snapshot if the launcher has already exited.

The known gap is that a process started after the snapshot is not seen.

### Asking the graph, not the process table

`GraphProbe` is the script's own ROS node. It never spins on its own; every wait is a `spin_once` poll in one thread. Its checks are:

- **`is_active(name)`**: calls `/<name>/get_state` and compares the result to `PRIMARY_STATE_ACTIVE`.
- **`component_count()`**: calls `/nav2_container/_container/list_nodes`. **No answer counts as 0**, so a dead container reads the same as a live one with nothing loaded.
- **`missing_base_data()`**: subscribes to `/scan` and `/odom` with sensor-data QoS and checks the `odom → base_link` transform for 5 s, then tears all of that down again.
- **`wait_until_gone(names)`**: polls the node list for up to 20 s, because a node stays on the graph briefly after its process ends.

Each service call makes a **fresh client and destroys it**, so a client for a dead node does not pile up.

### Stuck Fast DDS locks

A process killed at the wrong moment can leave a Fast DDS **shared-memory lock shut**, and then every new ROS program hangs. Those locks are glibc named semaphores, stored as files `/dev/shm/sem.fastdds_*_mutex`.

The script reads them directly. **The first four bytes of a glibc `sem_t` are its value**, and 0 means someone holds it.

```python
def is_shut(lock: Path) -> bool:
    return struct.unpack("I", lock.read_bytes()[:4])[0] == 0
```

A lock held for a moment is normal, so `stuck_locks()` samples ten times over one second and **reports only locks shut at every sample**. This check runs before any ROS call, because with a lock stuck those calls hang.

This depends on glibc's internal layout of `sem_t`. It is a pragmatic hack that works on the Pi and the VM.

### When to stop early

After each cycle, `why_stop()` asks three questions in a fixed order:

1. **Is a lock stuck?** This comes first, because the next two questions are ROS calls.
2. **Are the cycle's nodes still on the graph** after 20 s?
3. **(nav only) Has base data stopped arriving?**

Any "yes" ends the run, because another cycle would prove nothing. `--stop-after-hangs N` also ends a nav run after N cycles with zero components.

### Judging the map files

`has_map_files()` needs `.posegraph`, `.pgm` and `.yaml`, and **the picture no older than the pose graph**. slam_manager writes them separately, so an older picture means the save was cut short. The check runs again **after** the stop, so a save during shutdown is also judged.

### The results

Each cycle is a dataclass, `NavResult` or `CameraResult`. Its fields, plus `good`, become one printed line and one CSV row. The header row is written on first use.

Output goes under `~/startup_soak/<stamp>-<part>/`. Each nav run gets **its own `DOME_HOME`** inside that folder, so soak maps never mix with the robot's own maps.

**The exit status is always 0**, even when the run stops early. You read the last lines printed.

## Observations

- **Private attributes everywhere.** `multiprocessing.Queue._buffer`/`_thread`/`_reader`, `BetterLaunch._include_ros2_launchfile` and glibc's `sem_t` layout are all internals. A short comment naming the Python, better_launch and glibc versions they were checked against would make a future breakage easier to diagnose.
- **The `include` mode has little left to trace.** The units start their upstream launches as processes, so the queue trace records nothing useful for them. `startup_trace.py` could shrink to the stack-dump hook alone.
- **`component_count()` conflates "dead" and "hung".** Returning `None` for no answer would let the CSV tell an empty container from a missing one.
- **Exit status.** A non-zero status for "stopped early" or "any bad cycle" would let the tool run unattended in a loop.
- **The launch path is hard-wired** to each package's `robot.launch.py`, so renaming those files breaks the tool without a test noticing.
