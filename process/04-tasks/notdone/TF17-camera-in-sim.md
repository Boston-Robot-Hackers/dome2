# TF17 A camera in the sim, for Feature F17

**Date Created:** 2026-12-09

## Status

| Step | Title | Status |
|---|---|---|
| TF17.0 | Check the VM, settle the decisions | not done |
| TF17.1 | A camera sensor on the sim robot | not done |
| TF17.2 | Objects in the world | not done |
| TF17.3 | The sim camera on the map page | not done |
| TF17.4 | The `--camera` argument on `vm_sim.launch.py` | not done |
| TF17.5 | Write the F17 test suite | not done |
| TF17.6 | End-to-end demo on the VM | not done |

## TF17.0 — Check the VM, settle the decisions

**Description**:

- Confirm what is installed on the VM. Seen 2026-12-10 with `dpkg -l`:
  `ros-kilted-ros-gz-image` 2.1.19 and
  `ros-kilted-compressed-image-transport` 5.1.3.
- Read how F06 built the sim URDF (TF06.2) and where its sensors go.
- Settle F17's two decisions with the user: how the page gets the sim
  image, and which world gets the objects.

Record the results here.

**No code before this step is approved.**

**Test**: none — a survey and decisions.

## TF17.1 — A camera sensor on the sim robot

**Description**: Add a Gazebo camera sensor to the sim URDF at the real
`camera_link` pose from `config/dome3.durdf`, and bridge it with `ros_gz`
to `/oak/image_raw` and `/oak/camera_info`.

**Test**: a unit test that the sim URDF has a camera sensor on
`camera_link`. On the VM, by running it: both topics publish, and the
image is the sim world seen from the robot's front.

## TF17.2 — Objects in the world

**Description**: Add a few simple objects to the chosen Gazebo world, in
places the explorer reaches.

**Test**: by running it — the objects show in Gazebo and in the camera
image. No automated test: it needs Gazebo running.

## TF17.3 — The sim camera on the map page

**Description**: Get the sim image onto the page, as TF17.0 decided:
either republish it compressed on `/oak/image_annotated_compressed`, or
give dome_viz an image-topic argument.

**Test**: if dome_viz gains an argument, a unit test that the bridge
subscribes to the topic it is given. On the VM: the page shows the sim
camera.

## TF17.4 — The `--camera` argument on `vm_sim.launch.py`

**Description**: Add a `camera: bool` argument to `vm_sim.launch.py`,
following the F13 convention: an `if camera:` around the includes it
needs, documented in the docstring.

**Test**: a test that `vm_sim.launch.py` declares `camera` as a `bool` and
that `test_launch_conventions.py` still passes on it.

## TF17.5 — Write the F17 test suite

**Description**: Collect and finish F17's automated tests in dome2: the
sim URDF's camera, the launch argument, and dome_viz's image topic if
TF17.3 added one. Run them with `/usr/bin/python3 -m pytest`.

**Test**: this task is the test suite.

## TF17.6 — End-to-end demo on the VM

**Description**: Run F17's demo by hand — the sim with the camera, the
page showing the robot's view while it explores past the objects. Record
the commands and results in the feature file.

**Test**: manual only. It needs Gazebo and a browser.
