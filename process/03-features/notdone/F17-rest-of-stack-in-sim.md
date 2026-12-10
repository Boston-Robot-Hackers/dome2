# Feature description for feature F17

Feature file name must be `FNN-<slug>.md` where `NN` matches the feature number.

# F17 — The rest of the stack in sim: mission, vision and voice

**Priority**: Medium

**Date Created:** 2026-12-09

**Done:** no

**Tasks File Created:** yes

**Tests Written:** no

**Test Passing:** no

**Description**: Extend the VM simulation to the three parts F06 leaves
out — `dome_mission`, `dome_vision` with `dome_semantic`, and voice — so
that the **whole** DOME stack can be run in sim on the remote computer,
from one command.

### Why

F06 gets the robot, SLAM, Nav2, exploration and the map page into sim.
That covers navigation work, but the behaviours built on top of it still
need the physical robot: a patrol cannot be tried without driving to real
objects, an `/intent` path cannot be exercised end to end, and a change to
the semantic map waits for a session in the room.

With this feature, every stack change can be tried on the VM, which has CPU
to spare, before it goes near the robot.

### Depends on F06

F17 starts only once F06's five stages work on the VM. It adds stages to
F06's launch; it does not create a second sim.

### Built in stages

As in F06, each stage is shown to work on the VM before the next starts.

1. **A pose for mission.** `mission_node` subscribes to `/amcl_pose`, which
   has no publisher in the explore or sim launch (dome_mission/I02). Mission
   in sim needs a pose source decided and wired.
2. **Mission in sim.** An `/intent` makes the robot drive to a target and
   report, exercising go-to (dome_mission F07) and the patrol (F04) without
   the robot.
3. **A camera in the world.** A camera sensor on the sim URDF and its
   bridge, plus objects in the Gazebo world to look at. `dome3_sim.urdf`
   has one sensor today, the lidar.
4. **Detections in sim.** `dome_vision`'s detections published from sim
   images. Both of its pipelines (`pipeline.py`, `hosted_pipeline.py`)
   capture from the OAK-D through `depthai`, so sim needs a different source
   of detections — see the decisions below.
5. **The semantic map in sim.** `dome_semantic` records targets from stage
   4 and the map page shows them.
6. **Voice in sim.** The LLM node and speech output on the VM, with turns
   fed in rather than spoken: `/intent` published directly, and
   `dome_voice`'s recorded-turn replay (dome_voice F05) once it exists. A
   microphone on the VM is not assumed.
7. **One command.** All of F06's and F17's stages selectable from the one
   dome2 sim launch, and the demo below.

### Decisions to settle first (TF17.0)

- **Where mission's pose comes from.** Run `amcl` in sim against the slam
  map, publish `/amcl_pose` from the sim's ground truth, or change
  `mission_node` to take the pose it can get? The third would change the
  robot's behaviour too, so it is not a sim-only choice. This decision also
  settles dome_mission/I02, so it is made with that issue, not around it.
- **Where sim detections come from.** Run the detector on the host against
  the sim camera's images (a third pipeline beside the two `depthai` ones),
  or publish detections from Gazebo's own knowledge of what is in the world
  and skip the detector? The first tests more of the real path; the second
  is far less work and still exercises mission and the semantic map.
- **Whether sim detections must be believable.** If the point is to test
  mission and the semantic map, approximate boxes are enough. If it is to
  test the detector, they are not. Pick one; it decides the stage above.
- **How much of voice belongs in sim at all.** Injecting `/intent` needs no
  voice nodes whatsoever. Stage 6 is only worth building for the LLM and
  speech path; say plainly what it is for.

### Out of scope

- Tuning the sim to match the real robot (as in F06).
- A simulated microphone, or wake-word detection on synthetic audio.
- The OAK-D's own hardware behaviour: USB power draw, depth error, focus.
  Those are measured on the robot (dome_vision I02, I04).
- Simulating failure modes (EKF stalls, brownouts) to reproduce dome2/I02
  or dome_vision/F69.

## How to Demo

**Setup**: the VM, with F06's sim working, the workspace pulled and built,
and `LIBGL_ALWAYS_SOFTWARE=1` set in every terminal.

**Steps**:
1. Start the sim with every stage from the one dome2 launch. The exact
   command comes from F06's TF06.0.
2. Check the readiness topics: `/scan`, `/odom`, `/clock`, `/map`, and the
   camera and detection topics.
3. Publish an `exploration_start` intent and let the map grow past one
   object.
4. Publish a go-to intent for a target the semantic map recorded.
5. Open dome_viz and watch the drive, the map and the targets.

**Expected output**: the robot explores the Gazebo world, records the
objects in it, and then drives to one by name, with the map page showing
the map, the robot and its targets throughout. Nothing in the run needs the
physical robot. Stopping the launch exits cleanly.

## Process Gate

After creating this feature file and the corresponding task file, **stop and present the plan to the user**. Do not write any code or content until the user gives explicit approval to proceed.
