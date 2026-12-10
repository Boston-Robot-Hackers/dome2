# TF06 results

Run results and measurements for `TF06-simulation.md`, by step.

## TF06.0 — Survey the sim pieces, check the VM, settle the decisions

**`twist_mux` tried by hand against a running sim (2026-12-09).** The sim
was `sim_nav_full.launch.py` (`multi_room`) plus `station.launch.py`, both
already up; `twist_mux` 4.5.0 was installed from apt and started by hand
with dome2's `config/twist_mux.yaml`, `cmd_vel_out` remapped to `/cmd_vel`.
Nav2 kept its own path to `/cmd_vel`, by the user's choice, so the gate was
only ever over the page's inputs.

- **The page's drive path works through the mux.** Before it, `/cmd_vel_page`
  and `/cmd_vel_stop` had **no subscriber at all**; after it, `/cmd_vel_page`
  relayed to `/cmd_vel` at about 10 Hz and the sim robot drove at exactly the
  commanded 0.15 m/s. So nothing is missing from `dome_viz` or the page —
  the sim simply has no `twist_mux`, because `drivers.launch.py` is robot-only.

- **A lost publisher is a runaway robot in sim.** When every mux input timed
  out, `twist_mux` went silent, and Gazebo's diff drive **latched the last
  command**: the robot kept driving at 0.15 m/s indefinitely. It took an
  explicit zero on `/cmd_vel_page` to stop it. By then it had run into a wall
  and wheel odom had slipped 5.3 m from the slam pose (odom x 14.0 against
  `map → base_footprint` 8.7).

  On the robot the base firmware has its own watchdog, so this failure cannot
  happen there. **The sim needs an equivalent** — a watchdog, or the diff
  drive plugin configured to expire a command — or any dropped publisher
  leaves the sim robot driving. This is a stage-5 requirement, not a detail.

- **`twist_mux` defaults to `use_sim_time: False`.** Started plainly it reads
  the wall clock, while its input timeouts are 0.5 s. Wired into the sim
  launch it needs `use_sim_time: True`.

- **The lidar's sim config is correct**, so "no laser beams" is a viewing
  question, not a model one: `<visualize>true</visualize>` is set in both
  `dome3_sim.urdf:293` and `minimal_sim.urdf:226`, and `sim_robot.launch.py:31`
  spawns `minimal_sim.urdf` by default. `/scan` ran at 10.5 Hz with real
  data (closest return 0.185 m against the wall). How to toggle ray drawing
  in this Gazebo version is **unverified**.

- **`dome_viz` needs `--sim_time True` in sim.** Its bridge makes every scan
  wait for its transform (`bridge_node.py:27`; scans are stamped about 45 ms
  ahead), which cannot succeed on the wall clock against a `/clock` sim,
  while the latched map still draws. Suspected cause of a map page with no
  scan on it; **not yet confirmed** by a run with the flag on.

**Sim health while all this ran:** `/scan` 10.5 Hz, `/odom` 20.1 Hz,
`/clock` 567 Hz, `/map` 2.0 Hz, and `slam_toolbox`, `bt_navigator`,
`controller_server` and `collision_monitor` all `active [3]`.

**Two VM gotchas that cost time:**

- **The `ros2` daemon lies here.** `ros2 lifecycle get` and `ros2 param get`
  answered `Node not found` for live nodes; the same calls with
  `--no-daemon --spin-time 8` returned `active [3]`. `ros2 daemon stop`
  first, as `dome_nav`'s `notes.md` already says for `ros2 node list`.
- **Killing the launches leaves `gz sim` running.** `gz sim server` and
  `gz sim gui` survived, which is the orphan-process collision `dome_nav`'s
  `notes.md` warns about. Check `pgrep -af "gz sim"` before restarting.
