# Dome architecture review

Reviewed 2026-11-13 against the code in `~/mydev` (`dome2`, the seven `dome_*` subsystems and the three `_msgs` packages). The question, from `prompt.md`: is the existing code a solid foundation for a hierarchical semantic map of pickable objects on the floor, or should it change course?

## Verdict

**The system around the semantic map is a solid foundation. The semantic map itself is not, and it is the part to change.**

The package split, the typed interfaces, the pure-logic and thin-node convention, and the navigation stack (slam_toolbox, Nav2, your frontier explorer) are sound and can carry a hierarchical map without rework. Keep them.

`dome_semantic` as built is a closed-set, flat, point tracker. Three of its design choices block the goal, and none of them can be tuned away:

1. Objects are stored as free points in the `map` frame, with no link to the SLAM pose graph. This is the root cause of the failed TF33.0 run, and F36 as scoped treats the symptom.
2. A fixed class label is load-bearing at every stage, from the detector to the mission layer. "Something I could pick up" cannot be expressed.
3. An object is a position and a count. There is no extent, no stored evidence, no place or room, and so nothing to build a hierarchy from.

I do not recommend adopting one of the full scene-graph research systems (Hydra, ConceptGraphs, HOV-SG, DualMap). They assume an NVIDIA GPU, dense 3D reconstruction and Ubuntu, and your only capable offboard machine is a Mac. The better course is to keep your stack and rebuild `dome_semantic` around three well-known ideas those systems share: anchor observations to pose-graph nodes, keep observations as evidence, and layer objects under places and rooms.

### The findings that matter most, ranked

| # | Finding | Consequence |
|---|---|---|
| 1 | Object positions are not anchored to the SLAM pose graph | The same can gets a new ID after every loop. Wider radii and merge passes will hide this in one room and fail across several. |
| 2 | Closed-set labels gate detection, association, the message and mission lookup | An open-ended "pickable object" has no label to match on, so it cannot enter the map at all. |
| 3 | The map keeps a running mean and discards the evidence | No re-identification, no later relabelling, no way to recompute positions after SLAM corrects itself. |
| 4 | There is no hierarchy and nothing that produces one | Rooms and places have to be added, but the raw material already exists in slam_toolbox and the occupancy grid. |
| 5 | The Mac mini can only use its GPU from native macOS | The offboard model service must be a macOS process, not a Linux container, which shapes the whole offboard design. |
| 6 | Small floor objects are probably invisible to navigation | Navigation's only obstacle source is the lidar scan, so the robot may drive over the things it is meant to find. Inferred, needs a check on the robot. |

## The architecture as it is

```mermaid
flowchart TD
    subgraph Robot["Raspberry Pi 5"]
        LINO[linorobot2_bringup<br/>ESP32 driver, EKF, URDF]
        SLAM[slam_toolbox<br/>async mapping]
        NAV2[Nav2<br/>SmacPlanner2D + MPPI]
        EXP[dome_nav<br/>explorer_manager, slam_manager]
        VIS[dome_vision<br/>OAK-D Lite, 2-class YOLO, SORT]
        SEM[dome_semantic<br/>WorldTracker]
        MIS[dome_mission<br/>mission FSM]
        CTL[dome_control<br/>CLI, behavior_manager]
        VOI[dome_voice<br/>Vosk, keyword intents]
        TEL[dome_telemetry]
    end

    LINO -- "/odom, TF odom→base" --> SLAM
    LINO -- "/scan" --> SLAM
    SLAM -- "/map, TF map→odom" --> NAV2
    SLAM -- "/map" --> EXP
    EXP -- "NavigateToPose" --> NAV2
    VIS -- "/oak/detections_3d" --> SEM
    SLAM -. "TF map→camera_link" .-> SEM
    SEM -- "/semantic/targets" --> MIS
    MIS -- "ExploreArea action" --> EXP
    MIS -- "NavigateToPose" --> NAV2
    VOI -- "/intent (JSON)" --> MIS
    VOI -- "/intent (JSON)" --> CTL
    CTL -- "/intent (JSON)" --> MIS
    CTL -- "/describe_scene" --> SEM
```

What each subsystem owns, from the code:

| Package | Owns | Depends on |
|---|---|---|
| `dome2` | Launch orchestration only. Starts drivers, control, vision, voice, Foxglove, battery by token (`launch/robot.launch.py`). Nav and SLAM are launched separately from `dome_nav`. | all subsystems, at launch time |
| `dome_nav` | `slam_manager_node` (saves and restores the slam_toolbox pose graph by `map_name`), `explorer_manager_node` (frontier exploration behind an `ExplorationAlgorithm` protocol), Nav2 and slam_toolbox parameters. | `dome_nav_msgs`, Nav2, slam_toolbox |
| `dome_vision` | OAK-D Lite pipeline: a Roboflow-trained YOLO blob on the camera, SORT tracking, stereo depth sampled as a median over the box centre, optional MobileNetV3 embeddings. Publishes images, depth, `Detection2DArray`, `Detection3DArray`. | `dome_telemetry_msgs`, `vision_msgs` |
| `dome_semantic` | `WorldTracker`: potential targets are promoted to confirmed targets after enough sightings; association is by label and distance. Publishes `SemanticTargetArray`, saves JSON per `map_name`. | `dome_semantic_msgs`, TF |
| `dome_mission` | Pure FSM (`IDLE / EXPLORING / LOCATING / GOING_TO_TARGET`), `/intent` parsing, label to pose lookup. | `dome_nav_msgs`, `dome_semantic_msgs`, Nav2 |
| `dome_control` | CLI, process control, calibration, `behavior_manager` (motion and describe-scene intents), spin survey, host telemetry. | `dome_vision` (class profiles) |
| `dome_voice` | Wake word, Vosk speech-to-text, keyword to intent, speech output. | none |
| `dome_telemetry` | UPS and Pi power telemetry. | `dome_telemetry_msgs` |

The three interface packages are small: one action (`ExploreArea`), two semantic messages (`SemanticTarget`, `SemanticTargetArray`), two telemetry messages.

**ROS distribution.** The Nav2 parameter files carry `# KILTED:` migration comments and configure `nav2_route`, which first shipped in Kilted, so `dome_nav` targets Kilted. You have confirmed the Pi runs Kilted and that changing distribution is easy. I found no Lyrical references anywhere in the code.

## Assessment of the existing code

### What is sound

**The dependency rules hold.** I checked every cross-package import. `dome_nav` imports nothing from mission or semantics. `dome_semantic` imports only its own modules and `dome_semantic_msgs`. `dome_mission` is the only package that knows both `dome_nav_msgs` and `dome_semantic_msgs` (`mission_node.py:27-28`). This is the right shape: a semantic layer can be replaced without touching navigation.

**The pure and ROS split is real, not aspirational.** `mission_fsm.py`, `label_resolver.py`, `intent_parser.py`, `frontier_explorer.py`, `world_tracker.py` and `association.py` have no ROS imports. That is why `dome_semantic` can have 160 tests and be replayed from a bag. Keep this convention in whatever replaces the tracker.

**The navigation stack is conventional and well chosen.** slam_toolbox async mapping with loop closure on, SmacPlanner2D, MPPI, a frontier explorer exposed as a cancellable action. Nothing here is home-made where a standard component exists, except the explorer, and the explorer is behind a clean protocol seam.

**`dome_vision` already publishes what an offboard model needs.** Compressed RGB, depth and camera info are on topics (`node.py:217-235`), so a new consumer can be added without changing the camera node.

**The engineering habits are a real asset.** The bag-replay method in `dome_semantic/process/02-doc/notes.md`, and the honest failure write-up in `current.md`, are what make it possible to change the semantic core safely.

### Finding 1: object positions are not tied to the SLAM pose graph

`semantic_map_node.py:174` transforms each detection from `camera_link` to `map` at the observation stamp, and `world_tracker.py:179-181` folds the result into a running mean. From then on the object is a bare `(x, y, z)` in `map`. The link to the robot pose it was seen from is gone.

slam_toolbox does not keep `map` fixed. When it closes a loop it re-optimises every past pose, and the points you recorded from those poses should move with them. They cannot, because the tracker no longer knows which pose each observation came from.

`map_rebasing.py` tried to compensate by applying jumps in `map → odom` to all stored targets. Your own review in `current.md` is correct that this is wrong: `map → odom` describes the robot's current drift, not how old poses moved. On 2026-11-12 the same can came back 0.36 m off after a loop and was given a new ID each time.

F36 removes re-basing, widens the association radius to about 0.4 m, adds a merge pass and keeps unseen targets. Removing re-basing and keeping unseen targets are right. But widening and merging are a workaround, and F36 explicitly puts "per-graph-node anchoring" out of scope. That is the piece I would put first, because:

- A 0.4 m radius merges two distinct small objects that sit close together, which is the normal case for things on a floor.
- The error grows with the size of the mapped area. It will be worse across several rooms than in the one-room test.
- Every hierarchical map system I surveyed solves this the same way: an object is attached to the keyframe it was seen from, and its map position is recomputed when the graph is optimised.

**Contributing cause, not verified:** your notes record `map → odom` growing to about 1 m and 25° in one session. `dome2/config/ekf.yaml` fuses wheel linear velocity and yaw rate from the encoders plus yaw rate from the IMU, and nothing else. That is the stock linorobot2 arrangement, but drift that large makes every downstream problem harder. Since firmware changes are allowed, it is worth measuring where the yaw error comes from (wheel-base calibration, gyro bias, or slip) before tuning anything in the semantic layer. I could not determine the cause from the code.

### Finding 2: a fixed class label is load-bearing everywhere

| Stage | Where the label is required |
|---|---|
| Detector | A Roboflow model with two classes, cups and cans (`dome_vision/examples/configs/roboflow_oak.yaml:7-9`) |
| Association | Candidates are skipped unless `canonical_class` equals the observation's label (`association.py:69`, `:80`, `:99`) |
| Tuning | Per-class physical priors and radii, written by hand for `can` and `cup` (`dome_semantic/config/class_profiles.yaml`) |
| Message | `SemanticTarget.label` is a single string (`dome_semantic_msgs/msg/SemanticTarget.msg`) |
| Mission | Go-to-target matches the label exactly (`label_resolver.py:54`) |
| Speech | `/describe_scene` counts targets per label (`semantic_map_node.py:275-277`) |

This is a reasonable design for "find the cans". It cannot represent "an object I could pick up" because such an object has no class before it is found, and hand-written class profiles do not scale past a handful of classes. The label has to become an attribute that is assigned late and can change, with identity resting on geometry and appearance instead.

### Finding 3: the map keeps a summary and throws away the evidence

- The published and saved record is position, label, count, timestamps and track IDs. There is no extent, no uncertainty, no image and no embedding in `SemanticTarget.msg`.
- `WorldTracker.to_json` (`world_tracker.py:309-326`) saves seven fields. Position statistics, size and history are not restored (`:332-333`).
- A lost target is dropped from the published array (`semantic_map_node.py:204`) and deleted after a timeout (`world_tracker.py:237-243`). F36 fixes this.
- The tracker has embedding and size logic, but the live path never feeds it. The node passes a four-field tuple with no size or embedding (`semantic_map_node.py:180`), `update_embedding` (`world_tracker.py:300`) has no caller in the package, and the size and stationarity weights are set to 0 in `config/semantic_map.yaml`. `dome_vision` does publish embeddings, as base64 inside a JSON `String` on `/oak/embeddings` (`node.py:191`), and nothing in `dome_semantic` subscribes.
- Persistence is keyed only by a `map_name` string (`semantic_persistence.py:36-38`), so a new SLAM map under an old name restores objects into the wrong frame. Your notes already record this.

A map that only holds a summary cannot be corrected, relabelled or re-associated later. A map that holds observations (which pose, where in that pose's frame, a crop, an embedding) can be re-derived whenever SLAM or the labelling model improves. For research use, that flexibility matters more than any single algorithm choice.

### Finding 4: there is no hierarchy, but the raw material is there

Nothing in the code represents a place or a room, and nothing segments the occupancy grid. `SemanticTargetArray` is a flat list. Two things you already run could supply the middle and top layers:

- slam_toolbox's pose-graph nodes are a ready-made "places" layer: positions the robot has actually stood, connected by traversed edges.
- The occupancy grid can be segmented into rooms with classical methods (see the survey).

### Finding 5: integration seams that are leaky today

These do not block the semantic map, but they will confuse any new consumer, so they are worth clearing first.

- **Two uncoordinated `/intent` subscribers.** `behavior_manager_node.py:61-63` and `mission_node.py:65-66` both consume it. Your `dome2/02-doc/current.md` already tracks this as `dome_control` F19.
- **The voice vocabulary does not match the mission vocabulary.** `dome_voice/intent_mapper.py:13` emits `explore`; `dome_mission/intent_parser.py:36` accepts `exploration_start`. As far as I can tell from the code, saying "explore" does not start a mission.
- **Three servers for `/describe_scene`:** `dome_semantic` (`semantic_map_node.py:135-137`), the old `dome_vision_ros/semantic_map_node.py:110`, and a stub in `dome_control`.
- **Two copies of `WorldTracker`.** `dome_vision` still contains the original (333 lines, plus its own `semantic_map_node.py`), and your notes say `dome2`'s vision launch still starts it beside the new one. `dome_vision` F71 retires it. I did not trace the launch file to confirm.
- **`dome_control` imports `dome_vision`.** `behavior_manager_node.py:55` loads class profiles from the vision library, the one place where the dependency rules are broken.
- **`/intent` and `/oak/embeddings` are JSON in a `String`.** You fixed this once for targets, with good reasons recorded in F33 G2. The same reasoning applies here.

### Finding 6 (inferred): floor objects are probably invisible to navigation

Everything navigation knows about obstacles comes from the lidar. The local costmap's only observation source is `/scan` (`dome_nav/config/nav2_params_explore_real.yaml:185`), the global costmap has only a static layer fed by the SLAM map plus inflation (its obstacle layer was dropped, per the comment in the same file), and the collision monitor also lists only `scan`. The lidar sees a single horizontal plane. An object shorter than the lidar's mounting height never appears in the costmap, so the planner may route straight through the objects the robot is surveying. I do not know the lidar height, and a soda can may be tall enough to be seen; a sock or a pen is not. This needs a check on the robot. If it is true, the object map has to feed the costmap, which is a second consumer of the semantic layer and an argument for objects having an extent.

A related point about the camera: it sits 8 cm above the floor and is pitched up 8.7° (`roboflow_oak.yaml`, `urdf.xyz` and `pitch_deg`). From there the floor is seen at a grazing angle, where stereo depth is at its worst. Fitting the floor plane from depth, as the Drive proposal suggests, will be unreliable. The floor's position is already known from TF, so use that instead.

## Survey of the field

I searched for current work and checked each repository's status on 2026-11-13. "Runs on your hardware" means a Pi 5 and OAK-D Lite on the robot, with an M4 Mac mini (Metal, no CUDA) offboard.

### Full hierarchical scene-graph systems

| System | What it does | Status | Fit for Dome |
|---|---|---|---|
| [Hydra](https://github.com/MIT-SPARK/Hydra) with [Hydra-ROS](https://github.com/MIT-SPARK/Hydra-ROS) | The reference real-time 3D scene graph: mesh, objects, places, rooms, buildings, with loop-closure-aware deformation. | Very active. ROS 2 is now the default, tested on Jazzy and Iron; the README calls the ROS 2 version "unstable" and says the authors cannot help with new applications. | **No, as a dependency.** Needs dense RGB-D mesh reconstruction and per-pixel semantic segmentation (TensorRT path), on Ubuntu. Too heavy for the Pi and not buildable on macOS. **Yes, as the design to copy**: its layers and its anchoring of objects to the pose graph are the model to follow. |
| [Khronos](https://github.com/MIT-SPARK/Khronos), [Clio](https://github.com/MIT-SPARK/Clio) | Hydra descendants: Khronos handles objects that move over time; Clio keeps only task-relevant objects using CLIP. | Khronos active, Clio last pushed 2025-09. | Same hardware objection. Clio's idea, keep only what a task cares about, maps well onto "interesting means pickable". |
| [S-Graphs](https://github.com/snt-arg/lidar_situational_graphs) | Four-layer factor graph of keyframes, walls, rooms and floors, optimised jointly. ROS 2. | Active, GPL-3.0. | **No.** Tested with 3D lidars (Ouster, Velodyne); I found no 2D lidar mode. Its room definition (four bounding wall planes) is a useful idea. |
| [ConceptGraphs](https://concept-graphs.github.io), [HOV-SG](https://arxiv.org/abs/2403.17846) | Open-vocabulary scene graphs from posed RGB-D using SAM and CLIP; HOV-SG adds floor, room, object levels. | Research code, both still receive pushes. No ROS 2 port found. | **No.** Offline or slow, CUDA assumed, large models. A later paper, ["The Bare Necessities"](https://arxiv.org/abs/2412.01539), argues they are needlessly heavy and gets comparable results over three times faster. |
| [DualMap](https://github.com/Eku127/DualMap) | Online open-vocabulary object map built for changing scenes: YOLO-style detection, a light segmenter, MobileCLIP, object-level status checks instead of costly 3D merging. | Code released 2025-08, Apache-2.0, tested on ROS 2 Humble and Ubuntu 22.04. | **Not as is** (Humble, GPU assumed). **The closest published design to what you need**, and worth reading before redesigning the tracker. |
| [canopy](https://github.com/Adyansh04/canopy) | Rooms, doorways, objects and camera coverage on top of a SLAM map, with models in a separate non-ROS server. ROS 2 Jazzy. | Six weeks old, 4 stars, one author, TensorRT. | **Not a dependency.** But it is nearly your target architecture, built by one person, and its split (world model in ROS, models behind a socket) is exactly what the Mac mini forces on you. Read it for ideas. |

Two more worth knowing about: [FindAnything](https://arxiv.org/abs/2504.08603) (open-vocabulary object-centric mapping aimed at resource-constrained platforms, tied to a visual-inertial SLAM system) and [osmAG-Nav](https://jiajiezhang7.github.io/osmAG-Nav) (a hierarchical topometric map standard with a ROS 2 stack that keeps Nav2 as the executor).

### Pieces you can use directly

**Pose-graph access in slam_toolbox.** This is the most useful thing I found. slam_toolbox gained a pose-graph publisher on 2025-11-25 ([PR #818](https://github.com/SteveMacenski/slam_toolbox)): `/slam_toolbox/new_node_event` (node ID, stamp, pose), `/slam_toolbox/loop_closure_event`, and `/slam_toolbox/pose_graph` (all nodes and edges). I checked the branches: the messages exist on `ros2` and `lyrical`, and **not on `kilted` or `jazzy`**. This gives you keyframe anchoring without changing SLAM systems, and it is a concrete reason to move to Lyrical. Two cautions: the README does not say outright that the published poses are post-optimisation (it is implied, since the graph is published on loop closure), and a post from 2026-05-23 listed `ros-lyrical-slam-toolbox` as not yet released as a binary. Both need checking before you commit.

**RTAB-Map as the alternative.** [rtabmap_ros](https://github.com/introlab/rtabmap_ros) is very active, has Kilted builds, supports 2D lidar with RGB-D, and publishes `MapGraph` (node IDs with optimised poses). It also accepts external landmarks that enter the graph optimisation. It would replace slam_toolbox and add visual loop closure, which a low camera in feature-poor rooms may not help much. I would only go this way if slam_toolbox's pose graph proves unusable.

**Rooms from the occupancy grid.** The classic package is [ipa_room_segmentation](https://mirror.umd.edu/roswiki/ipa_room_segmentation.html) (morphological, distance-transform, Voronoi and learned variants), which is ROS 1. I found no maintained ROS 2 port. The algorithms are small and well described, so a pure-Python distance-transform or Voronoi segmenter over `/map` fits your pure and ROS split and is a few hundred lines.

**A places graph that Nav2 understands.** The [Nav2 Route Server](https://docs.nav2.org/configuration/packages/configuring-route-server.html), new in Kilted and already present in your parameter file, plans over a navigation graph loaded from GeoJSON, with semantic metadata on nodes and edges. If rooms and doorways are exported as a route graph, "go to the kitchen" becomes a standard Nav2 request. A 2026 Sensors paper reports limits with metadata persistence and gaps between graph and free space, so treat it as an experiment.

**Open-vocabulary detection.** [YOLOE](https://arxiv.org/abs/2503.07465) (2025) is the current fast option: text-prompted or prompt-free detection and segmentation, reported faster and more accurate than YOLO-World, with CoreML figures in the paper. Luxonis lists YOLOE for its newer RVC4 devices; the OAK-D Lite is the older RVC2, and I could not confirm an open-vocabulary model for it. Plan on running such models on the Mac mini and keeping the camera for depth and a cheap proposal stage.

**ROS 2 on the Mac mini.** [RoboStack](https://anaconda.org/robostack-kilted/ros-kilted-ros-base) publishes Kilted packages for `osx-arm64`, so a native macOS node is possible. Metal is not available inside a Linux container or VM on a Mac, so anything that needs the GPU must run natively. The lower-risk choice is a plain model server on the Mac (HTTP or ZMQ) with a thin ROS client on the Pi, which is what canopy does.

**Exploration.** [m-explore-ros2](https://github.com/robo-friends/m-explore-ros2) is the common Nav2 frontier explorer, and a newer [frontier_exploration_ros2](https://discourse.openrobotics.org/t/frontier-exploration-ros2-modern-autonomous-exploration-system-for-ros-2/57222) offers a C++ library with better frontier ordering. Neither does anything your explorer cannot. The interesting gap is different: frontier exploration completes the lidar map, not the camera's view of the floor. Canopy's second pass, visiting viewpoints until the cameras have covered each room, is the idea to borrow.

## Recommendations for each piece

| Piece | Verdict | Why |
|---|---|---|
| Package layout, `_msgs` packages, pure and ROS split | **Keep** | The boundaries hold and make the semantic layer replaceable. |
| slam_toolbox, Nav2 configuration | **Keep**, move to Lyrical when binaries allow | Standard, working, and Lyrical's slam_toolbox exposes the pose graph. |
| linorobot2 base, EKF | **Keep, investigate drift** | Fixed by your constraints. The yaw drift deserves a measurement before anything is built on top. |
| `dome_nav` explorer | **Keep, extend later** | Sound and behind a protocol. Add a camera-coverage pass as a second algorithm once rooms exist. |
| `dome_vision` camera node | **Keep** | It already publishes RGB, depth and detections. Retire its old semantic layer (F71). |
| Two-class Roboflow detector | **Demote to a hint** | Useful as a cheap on-camera proposal and for cans and cups. It cannot be the gate for what counts as an object. |
| MobileNetV3 embeddings on the Pi | **Replace** | ImageNet features cannot be queried with text. Compute CLIP-family embeddings on the Mac mini instead and drop the Pi-side torch load. |
| `WorldTracker` and `association.py` | **Replace the core, keep the ideas** | Two-tier confirmation and the test discipline carry over. Label-gated association, running means, and class profiles do not. |
| `map_rebasing.py` | **Delete** | Already agreed in F36. |
| `SemanticTarget.msg` | **Replace with a richer schema** | Needs extent, uncertainty, anchor node, labels with scores, and a parent place or room. Version it as you did before. |
| JSON persistence keyed by name | **Replace** | Use SQLite holding observations, objects, places and rooms, tied to the SLAM graph it was built with. |
| `dome_mission` FSM | **Keep for now** | Four states do not need a behaviour tree. Revisit when missions gain branches and retries; Nav2's BT navigator is already in your stack. |
| `/intent` contract, voice mapping | **Adapt** | One owner, one vocabulary, a typed message. Finish `dome_control` F19. |
| Full scene-graph package (Hydra, DualMap and others) | **Do not adopt** | Wrong hardware assumptions. Copy the structure, not the code. |

What you give up by replacing `WorldTracker`: about 400 lines of well-tested association code and its tuning history. What you keep: the node shell, TF handling, the bag-replay method and most of the test scaffolding.

## A path from here to a hierarchical semantic map

Sizes are rough: small is days, medium is one to two weeks, large is several weeks of part-time work.

1. **Clear the seams** (small). Finish F71 so one `WorldTracker` and one `/describe_scene` server remain, land `dome_control` F19 so `/intent` has one owner, and align the voice vocabulary.
2. **Measure the odometry drift** (small). A square-path and a spin test with the bag-replay method, to learn whether the 25° comes from encoders, gyro or slip. Fix what is cheap, in firmware if needed.
3. **Confirm the pose-graph route** (small). The Pi runs Kilted, whose slam_toolbox lacks the pose-graph topics. Either move the Pi to Lyrical, or stay on Kilted and build slam_toolbox's `ros2` branch from source in the workspace, which is the quicker way to run the test. Then record `new_node_event`, `loop_closure_event` and `pose_graph` during a loop, and check that node poses move after a closure. This decides between slam_toolbox and RTAB-Map.
4. **Anchor observations to graph nodes** (medium). Store each observation as: nearest graph node, position relative to that node, stamp, and whatever evidence is available. Recompute object positions from node poses on every loop closure. Re-run TF33.0. This replaces the widening and merging parts of F36, and it is the step that turns the tracker into a foundation.
5. **Change the data model** (medium). Objects, observations, places (graph nodes) and rooms in SQLite; a new versioned message with extent, uncertainty, label scores and parent. Keep labels optional.
6. **Segment rooms** (medium). A pure-Python segmenter over `/map`, with doorways as the connections. Assign each place and object to a room. At this point the map is hierarchical, even with only cans and cups in it.
7. **Find objects without a class** (large). Propose candidates from geometry: depth points that stand above the known floor plane, within a size range, clustered. Use the YOLO detector as a second proposal source. Confirm with repeated sightings from different graph nodes, as the Drive proposal describes.
8. **Label on the Mac mini** (medium). A native macOS model server that takes a crop and returns a segmentation mask, an embedding and a "pickable" judgement. A thin client node on the Pi queues best views and writes results back. The robot must keep working when the Mac is unreachable.
9. **Use the map** (medium, open-ended). Feed object extents to the costmap, add a camera-coverage exploration pass per room, and try exporting rooms and doorways to the Nav2 Route Server.

Steps 1 to 6 need no new models and no offboard compute, and each one can be tested with the bag-replay method you already have.

## What I verified and what I did not

**Verified by reading the code or the source repository:** every file and line reference above; the cross-package import graph; the slam_toolbox message lists per branch and the date of the pose-graph change; the rtabmap `MapGraph` and `LandmarkDetection` message definitions; the last-push dates and licences of the surveyed repositories.

**Taken from your own notes, not re-derived:** the TF33.0 measurements, the odometry drift figures, and that `dome2` still launches the old semantic node.

**Inferred, needs checking on the robot:**
- Whether small floor objects are missing from the costmap. Put a low object in front of the robot and look at the local costmap in RViz.
- Whether saying "explore" starts a mission.

**Not determined:**
- Whether slam_toolbox's published graph poses are post-optimisation, and whether Lyrical binaries for slam_toolbox, Nav2 and rtabmap now exist.
- Whether any open-vocabulary detector can be compiled for the OAK-D Lite.
- Model speeds on the M4. I found no trustworthy benchmarks for SAM-family or SigLIP models on Apple silicon, so step 8 should begin with a timing test.
- How well OAK-D Lite stereo depth resolves objects a few centimetres tall at one to two metres from an 8 cm camera height. This decides how far step 7 can go and is worth a bench test early.
