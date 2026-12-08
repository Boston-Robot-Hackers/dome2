# TF14 — A master stop on the map page that no `/cmd_vel` can override

**Date Created:** 2026-12-05

Feature: `process/03-features/done/F14-master-stop.md`.

## Status

| Step | Title | Status |
|---|---|---|
| TF14.0 | Settle the topics, priorities and the page's control with the user | done (2026-12-05) |
| TF14.1 | Check twist_mux on the VM | done (2026-12-05) |
| TF14.2 | twist_mux in base, and its config | done (2026-12-05); runs on the Pi |
| TF14.3 | dome_viz: Stop/Release, and the arrows on their own topic | done (2026-12-05), as dome_viz F06; run with the robot in TF14.7 |
| TF14.4 | Remap the other publishers | done (2026-12-05); pad and Nav2 checked on the robot in TF14.7 |
| TF14.5 | Docs, spec and the topic contract | done (2026-12-05) |
| TF14.6 | Write the tests | done (2026-12-05) |
| TF14.7 | Verify on the robot | done (2026-12-05) |

## TF14.0 — Settle the topics, priorities and the page's control with the user

**Description**: By hand, agree:

- the input topic names (`/cmd_vel_pad`, `/cmd_vel_page`,
  `/cmd_vel_control`, `/cmd_vel_nav2`), the zeros' topic (`/cmd_vel_stop`)
  and the lock topic (`/stop`);
- how many zeros the stop sends, and over how long;
- the priority order and each input's timeout;
- what the page shows: where the control sits, how Stop and Release look,
  and what it says when the stop state is unknown (no base, no `/stop` yet).
  A mock-up from the real page, changed with the user until settled.

**Test**: none; agreed by reading.

## TF14.1 — Check twist_mux on the VM

**Description**: Install `ros-kilted-twist-mux` on the VM and run it with a
throwaway config and fake publishers, no robot. Record in
`process/04-tasks/results/TF14-results.md`:

- whether it publishes `Twist` or `TwistStamped`, and how to choose;
- what it publishes by itself when the lock turns on, and when it turns
  off;
- that zeros on an input whose priority is above the lock reach
  `/cmd_vel` while the lock is on;
- whether a lock with no timeout keeps its value;
- that the highest-priority active input wins.

If one fails, bring the design back to the user before going on.

**Test**: manual; observations of a third-party package.

## TF14.2 — twist_mux in base, and its config

**Description**: `config/twist_mux.yaml` with the settled inputs, priorities
and lock. `drivers.launch.py`, which base includes, starts twist_mux with
it, publishing `/cmd_vel`.
Add `twist_mux` to `package.xml` and the README's prerequisites.

**Test**: base's include list has twist_mux; the config's input topics and
lock match the settled names; `/cmd_vel_stop`'s priority is above the
lock's and every other input's is below it; only base starts twist_mux.

## TF14.3 — dome_viz: Stop/Release, and the arrows on their own topic

**Description**: Create the dome_viz feature (F06) and its task file, and
bring them to the user first. Then: the page's Stop/Release control as
settled in TF14.0; the bridge node publishes `/stop` and reports its
current value to the page; pressing Stop also sends the settled burst of
zeros on `/cmd_vel_stop`; while stopped, the bridge republishes `/stop`
true once a second; the arrows publish on `/cmd_vel_page`. One
commit in dome_viz.

**Test**: in dome_viz, the stop state's rules are tested without ROS
(toggle, unknown until `/stop` is seen, Stop sends the zeros and Release
sends none, republish only while stopped); the arrows' topic name is checked.

## TF14.4 — Remap the other publishers

**Description**: dome_pad's teleop to `/cmd_vel_pad`; dome_control's nodes
to `/cmd_vel_control`; collision_monitor's `cmd_vel_out_topic` to
`cmd_vel_nav2` in dome_nav's real-robot Nav2 configs. Launch-file remaps or
config only, no node code. One commit per repo.

**Test**: a dome2 static test finds every `/cmd_vel` publisher in the
registered packages' launch files and configs, and fails on any not
remapped to an input topic (sim files excepted).

## TF14.5 — Docs, spec and the topic contract

**Description**: dome2's README (Driving, Prerequisites), the spec's base
item, `stack/README.md` and `stack/launch_conventions.md` gain the rule that
DOME nodes never publish `/cmd_vel` directly. The affected packages' docs
name their new topic.

**Test**: the stale-reference test passes; the convention doc names the
rule.

## TF14.6 — Write the tests

**Description**: The suite for TF14.2 to TF14.5, written once the behaviour
has settled, plus a `make` target or script that checks on a running robot
that `/cmd_vel` has exactly one publisher.

**Test**: this step is the tests. The full suite passes.

## TF14.7 — Verify on the robot

**Description**: The feature's demo, on the Pi and the VM. Results in the
results file.

**Test**: manual only; it moves the robot.
