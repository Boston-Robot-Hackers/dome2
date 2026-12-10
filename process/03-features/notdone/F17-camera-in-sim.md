# Feature description for feature F17

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F17 — A camera in the sim

**Priority**: Medium

**Date Created:** 2026-12-09

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Add the robot's camera to F06's simulation on the VM. A
Gazebo camera, mounted where the OAK-D is on the real robot, publishes on
the same image topics as `dome_vision`, so the map page shows the sim
robot's view. It is one more boolean argument on `vm_sim.launch.py`.

### Scope (user, 2026-12-10)

The sim covers the basics, `dome_nav` and exploration (all F06), plus
`dome_vision`'s camera (this feature). **Nothing else.**

- **No object detection.** No `dome_vision` node runs in sim; the Gazebo
  camera stands in for it.
- **No battery telemetry.** `dome_telemetry`'s only node reads the UPS over
  I2C, which the VM does not have.
- **No mission, semantic map or voice.**

### Why

F06 gives the sim robot a lidar only. With a camera, the map page shows
what the robot sees as it explores, the same as on the real robot, and
camera mounting or field-of-view questions can be looked at on the VM.

### Depends on F06

F17 starts only once F06's stages work on the VM. It adds a stage to
F06's `vm_sim.launch.py`; it does not create a second sim.

### The launch

**`vm_sim.launch.py` follows the F13 convention**
(`stack/launch_conventions.md`): a plain list of `bl.include` calls with
`if` on boolean arguments. The camera is one boolean, e.g. `--camera`.

### Built in stages

As in F06, each stage is shown to work on the VM before the next starts.

1. **A camera on the sim robot.** A Gazebo camera sensor on the sim URDF at
   the real `camera_link` (`config/dome3.durdf`: 13 cm forward, 7.5 cm up,
   5° down), with the `ros_gz` image bridge publishing `/oak/image_raw` and
   `/oak/camera_info`.
2. **Objects in the world.** A few objects in the Gazebo world, so the
   camera has something to show.
3. **The camera on the map page.** dome_viz shows the sim camera. The page
   reads `/oak/image_annotated_compressed`; how sim images reach it is a
   decision below.
4. **The `--camera` argument** on `vm_sim.launch.py`.

### Decisions to settle first (TF17.0)

- **How the page gets the sim image.** The page subscribes to
  `/oak/image_annotated_compressed`, which only `dome_vision` publishes.
  Republish the sim camera's image, compressed, on that name (it is not
  annotated, but nothing in sim annotates)? Or give dome_viz an argument
  for the image topic, so sim uses `/oak/image_compressed`?
- **Which world gets the objects**: `multi_room`, `simple_room`, or
  whatever F06 settles on.

### Out of scope

- Object detection, `dome_semantic`, mission, voice and battery telemetry
  (see *Scope*).
- Depth. The OAK-D's depth image is used only by detection.
- The OAK-D's own hardware behaviour: USB power draw, depth error, focus.
- Tuning the sim camera to match the OAK-D's image.

## How to Demo

**Setup**: the VM, with F06's sim working, the workspace pulled and built,
and `LIBGL_ALWAYS_SOFTWARE=1` set in every terminal.

**Steps**:
1. Start the sim with every stage and the camera, e.g.
   `bl dome2 vm_sim.launch.py --camera True`. The exact arguments come from
   F06's TF06.0.
2. Check that `/oak/image_raw` and `/oak/camera_info` are publishing.
3. Open dome_viz in a browser.
4. Publish an `exploration_start` intent, or drive with the page's arrows,
   past one of the objects.

**Expected output**: the page shows the sim camera's view next to the map,
and the objects in the world come into view as the robot moves. Stopping
the launch exits cleanly.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
