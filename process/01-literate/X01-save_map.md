---
version: "1.1"
generated: "2026-12-15"
covers:
  - dome2/save_map.py
---

# Saving the Map from the Command Line: `save_map.py`

## What it does

`dm save-map` runs this module. It asks slam_manager to save the map slam is building, waits for the result, and prints one line. It exits with **0** for saved, **1** for failed or not started, and **2** when no result arrived in time.

It exists because **slam_manager's save is asynchronous**. The `/dome_nav/save_map` service (`std_srvs/Trigger`) answers "save started" right away. How the save actually ended arrives later as a JSON row on `/dome_nav/events`, with `event` set to `map_saved` or `map_save_failed`.

## Subscribe first, then ask

The key ordering decision is to **subscribe to the events topic before calling the service**. If the call came first, a fast save could publish its `map_saved` before the subscription existed, and the tool would wait 60 s for an event it had already missed.

```mermaid
sequenceDiagram
    participant T as save_map
    participant M as slam_manager
    T->>T: subscribe /dome_nav/events
    T->>M: wait_for_service (10 s)
    T->>M: Trigger /dome_nav/save_map
    M-->>T: success: save started
    M--)T: event row: map_saved / map_save_failed
    T->>T: print line, exit 0 / 1 / 2
```

```python
node.create_subscription(String, EVENTS_TOPIC, on_event, 10)
client = node.create_client(Trigger, SERVICE)
if not client.wait_for_service(timeout_sec=service_wait_s):
    ...
future = client.call_async(Trigger.Request())
```

## Filtering the event stream

`/dome_nav/events` carries every kind of event, so `outcome()` keeps only the two that end a save. It is **tolerant by design**: a row that isn't JSON, or isn't an object, is ignored rather than raising.

```python
if isinstance(row, dict) and row.get("event") in ("map_saved", "map_save_failed"):
    return row
```

The pure functions `outcome()` and `describe()` hold all the decision logic. `ask_for_save()` only does the ROS plumbing, which keeps the logic testable without a graph.

## What "saved" means

**`map_saved` vouches for the pose graph** (`.posegraph`, `.data`), which `dm slam` and `dm nav2` resume from. The `.pgm`/`.yaml` picture is written just after and is not reported. The success message says so, so that you don't assume the picture is already there.

## Failure messages that point at the cause

- **No service:** the message names `ROS_DOMAIN_ID` and asks "Is dm slam or dm explore running?". A wrong domain is the usual reason.
- **The service refused:** it echoes slam_manager's own `message`.
- **No result in 60 s:** it tells you to look for `map_saved` or `map_save_failed` in the robot's log.

`rclpy.shutdown()` sits in a `finally`, so every path leaves ROS cleanly.

## Observations

- **Only the first ending is used.** If two saves overlap (two `dm save-map` runs at once), the tool can report the other save's result. Matching on `map_name`, or on a request id, would close that gap.
- **The 60 s timeout is fixed.** Large maps on the Pi can take longer. An option, or a value taken from slam_manager, would help.
- **Exit code 2 is easy to miss.** It means the save may still finish; the Makefile target could say so.
